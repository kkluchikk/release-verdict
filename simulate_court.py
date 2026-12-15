"""Run the case without signing or broadcasting a Studionet transaction."""

import argparse
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

from genlayer_py.abi import calldata
from genlayer_py.abi.transactions import serialize
from genlayer_py.types import CalldataAddress

from prepare_case import prepare


ROOT = Path(__file__).parent
STUDIONET = "https://studio.genlayer.com/api"
UPSTREAM_REVISION = "764454f95bb1fe02faf311b82e49e622c66e7216"
UPSTREAM_SHA256 = "81f05122014fc0d31ae6c1efb18e35bddbe703408495d1fcf690b4ae2129ab15"
UPSTREAM_URL = (
    "https://raw.githubusercontent.com/genlayer-foundation/internetcourt/"
    f"{UPSTREAM_REVISION}/contracts/InternetCourt.py"
)


def simulate(call):
    request = Request(
        STUDIONET,
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "sim_call", "params": [call]}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "ReleaseVerdict-Demo/1.0"},
    )
    with urlopen(request, timeout=90) as response:
        return json.load(response)


def upstream_simulation(case, terms):
    with urlopen(UPSTREAM_URL, timeout=20) as response:
        original = response.read(250_000)
    if sha256(original).hexdigest() != UPSTREAM_SHA256:
        raise SystemExit("Pinned Internet Court source hash does not match")
    code = original.decode().replace("\r\n", "\n")
    # Only the simulation entry point and the runner compatibility change.
    # The upstream jury prompt, equivalence principle and verdict stay intact.
    code = code.replace(
        "py-genlayer:latest",
        "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6", 1,
    )
    code = code.replace(
        "evidence_deadline_seconds: int = 0,",
        'evidence_deadline_seconds: int = 0,\n        demo_a: str = "",\n        demo_b: str = "",',
        1,
    )
    code = code.replace(
        '        self.dispute_timestamp = ""\n',
        '        self.dispute_timestamp = ""\n'
        '        self.status = "disputed"\n'
        "        self.evidence_a = demo_a\n"
        "        self.evidence_b = demo_b\n"
        "        self._do_resolve()\n",
        1,
    )
    code = code.replace(
        "        def nondet():\n            ev_defs = self.evidence_defs",
        "        ev_defs = self.evidence_defs\n\n        def nondet():",
        1,
    )
    return code.encode(), [
        CalldataAddress("0x" + "22" * 20),
        case["statement"],
        terms + " " + case["guidelines"],
        json.dumps(case["evidence_defs"]),
        0,
        json.dumps(case["party_a"]),
        json.dumps(case["party_b"]),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terms", help="test a different reporting agreement against the same evidence")
    parser.add_argument("--expect", choices=("PARTY_A", "PARTY_B", "UNDETERMINED"))
    parser.add_argument("--upstream", action="store_true", help="run the pinned Internet Court jury")
    args = parser.parse_args()
    snapshot = json.loads((ROOT / "case.json").read_text(encoding="utf-8"))
    case = prepare(snapshot)
    default_terms = case.pop("terms")
    terms = args.terms if args.terms is not None else default_terms
    evidence = json.dumps(case, separators=(",", ":"))
    if args.upstream:
        code, constructor = upstream_simulation(case, terms)
    else:
        code = (ROOT / "contracts" / "release_court.py").read_bytes().replace(b"\r\n", b"\n")
        constructor = [terms, evidence, True]
    calldata_bytes = calldata.encode({"args": constructor})
    payload = serialize([code, calldata_bytes, False])
    call = {
        "type": "deploy",
        "to": "0x" + "00" * 20,
        "from": "0x" + "11" * 20,
        "data": payload,
    }
    response = simulate(call)
    if "error" in response:
        raise SystemExit(json.dumps(response["error"]))
    receipt = response["result"]
    if receipt.get("execution_result") != "SUCCESS":
        detail = b64decode(receipt.get("result") or "").decode(errors="replace")
        raise SystemExit(f"Simulation failed: {receipt.get('execution_result')}: {detail}")
    outcomes = {b"PARTY_A", b"PARTY_B", b"UNDETERMINED"}
    matches = {
        value for slot in receipt["contract_state"].values()
        if (value := b64decode(slot).rstrip(b"\x00")) in outcomes
    }
    if len(matches) != 1:
        raise SystemExit("The successful simulation did not expose a unique verdict slot.")
    verdict = matches.pop().decode()
    print(json.dumps({
        "status": "resolved",
        "verdict": verdict,
        "execution_result": receipt["execution_result"],
        "mode": "Studionet simulation",
        "contract_state_hash": receipt["contract_state_hash"],
        "calldata_sha256": sha256(calldata_bytes).hexdigest(),
        "contract_sha256": sha256(code).hexdigest(),
        "upstream_revision": UPSTREAM_REVISION if args.upstream else None,
    }, indent=2))
    if args.expect and verdict != args.expect:
        raise SystemExit(f"Expected {args.expect}, observed {verdict}")


if __name__ == "__main__":
    main()
