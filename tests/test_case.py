from copy import deepcopy
import json
from pathlib import Path
import unittest

from prepare_case import prepare, read_config, report_date


SNAPSHOT = Path(__file__).parents[1] / "case.json"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        self.blocks = self.snapshot["blocks"]

    def test_extracts_two_distinct_dates_and_preserves_hashes(self):
        case = prepare(self.snapshot)
        self.assertIn(report_date(self.blocks[0]), case["statement"])
        self.assertIn(report_date(self.blocks[-1]), case["statement"])
        self.assertEqual(case["party_b"]["records"], self.blocks[1:])

    def test_rejects_non_adjacent_transition(self):
        snapshot = deepcopy(self.snapshot)
        snapshot["blocks"][-1]["parent"] = self.blocks[0]["hash"]
        with self.assertRaisesRegex(ValueError, "adjacent"):
            prepare(snapshot)

    def test_rejects_an_advertisement_already_running_the_upgrade(self):
        snapshot = deepcopy(self.snapshot)
        snapshot["blocks"][0]["active_version"] = snapshot["version"]
        with self.assertRaisesRegex(ValueError, "earlier support"):
            prepare(snapshot)

    def test_rejects_configuration_from_the_wrong_network(self):
        block = self.blocks[0]
        with self.assertRaisesRegex(ValueError, "requested NEAR Testnet"):
            read_config(block["hash"], lambda *_: {"chain_id": "mainnet"})


if __name__ == "__main__":
    unittest.main()
