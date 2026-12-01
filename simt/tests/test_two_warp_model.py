"""Check the scheduling oracle against manually derived bus edges and results."""

import unittest

from simt.two_warp_model import CASES, isolated_results, model


class TwoWarpModelTest(unittest.TestCase):
    def setUp(self):
        self.runs = {case.name: model(case) for case in CASES}

    def test_masks_and_round_robin(self):
        trace, words = self.runs["dual_add"]
        self.assertEqual(words, (0, 224, 336, 448, 1560, 99, 1784, 99))
        reads = [line.split()[1:3] for line in trace if line.startswith("REQ ")][:8]
        self.assertEqual(reads, [[str(2 + 2 * i), str(i % 2)] for i in range(8)])

    def test_blocked_request_keeps_owner(self):
        trace, words = self.runs["held_request"]
        requests = [line for line in trace if line.startswith("REQ ")]
        self.assertEqual(requests[:6], [f"REQ {i} 1 0 0 00001010 00000000" for i in range(2, 7)]
                         + ["REQ 7 1 1 0 00001010 00000000"])
        self.assertIn("RSP 11 1 0000022b", trace)
        self.assertIn("REQ 12 0 1 0 00001000 00000000", trace)
        self.assertEqual(words, (0xFFFFFFFF, 99, 99, 99, 555, 99, 99, 99))

    def test_reset_drops_response_and_restores_priority(self):
        trace, _ = self.runs["reset_drain"]
        self.assertIn("REQ 2 1 1 0 00001010 00000000", trace)
        self.assertIn("RESET 4", trace)
        self.assertEqual([line for line in trace if line.startswith("RSP ")],
                         ["RSP 8 0 ffffffff", "RSP 10 1 0000022b"])

    def test_fault_isolated_from_zero_mask(self):
        trace, words = self.runs["fault_and_zero"]
        self.assertFalse(any(line.startswith(("REQ ", "RSP ")) for line in trace))
        self.assertIn("STATE 5 0 0 1 1 4 0 1 0", trace)
        self.assertEqual(words, (99,) * 8)

    def test_blocked_store_preserves_payload(self):
        trace, _ = self.runs["held_store"]
        stores = [line for line in trace if line.startswith("REQ ") and line.split()[4] == "1"]
        self.assertEqual(stores, [f"REQ {i} 0 0 1 00003000 ffffffff" for i in range(6, 9)]
                         + ["REQ 9 0 1 1 00003000 ffffffff", "REQ 10 1 1 1 00003010 0000022b"])

    def test_all_results_match_isolated_programs(self):
        for case in CASES:
            with self.subTest(case=case.name):
                self.assertEqual(self.runs[case.name][1], isolated_results(case))


if __name__ == "__main__":
    unittest.main()
