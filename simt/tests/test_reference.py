"""Directed expectations independent of the implementation's ADD calculation."""

import unittest

from simt.isa import decode
from simt.reference import Core, LANES, REGISTERS
from simt.tests.cases import CASES, initial_registers, run_case


class ReferenceTests(unittest.TestCase):
    def test_directed_programs(self):
        for case in CASES:
            with self.subTest(case=case.name):
                observed_masks = []
                for index, (record, core) in enumerate(run_case(case)):
                    self.assertEqual(record.pc, index)
                    self.assertEqual(record.word, case.words[index])
                    observed_masks.append(sum(1 << lane for lane, _, _ in record.writes))
                    self.assertEqual(core.pc, index if core.done else index + 1)
                    self.assertEqual(core.busy, not core.done)
                self.assertEqual(tuple(observed_masks), case.write_masks)
                self.assertTrue(core.done)
                self.assertEqual(core.fault, case.fault)
                expected = initial_registers(case)
                for lane, value in enumerate(case.expected_dest):
                    expected[lane][case.dest] = value
                self.assertEqual(core.registers, expected)

    def test_decode_and_mask(self):
        self.assertEqual(decode(0x1650), ("ADD", 3, 1, 2))
        self.assertEqual(decode(0x2005), ("SETMASK", 5))
        with self.assertRaises(ValueError):
            decode(0x1651)
        core = Core()
        core.start(0x5)
        self.assertEqual(core.effective_mask, 0x5)
        core.step(0x2000)
        self.assertEqual(core.effective_mask, 0)
        core.step(0x200F)
        self.assertEqual(core.effective_mask, 0x5)
        core.step(0xF000)
        self.assertEqual(core.pc, 2)
        self.assertTrue(core.done)

    def test_lifecycle(self):
        core = Core()
        core.start(0x1)
        core.registers[0][0] = 42
        with self.assertRaises(RuntimeError):
            core.start(0xF)
        core.reset()
        self.assertEqual(core.registers, [[0] * REGISTERS for _ in range(LANES)])
        self.assertEqual((core.pc, core.effective_mask, core.busy, core.done, core.fault),
                         (0, 0, False, False, False))
        core.start(0)
        self.assertTrue(core.busy)
        core.step(0xF000)
        self.assertTrue(core.done)
        self.assertFalse(core.fault)
        core.start(0xF)
        self.assertEqual((core.pc, core.effective_mask, core.busy, core.done, core.fault),
                         (0, 0xF, True, False, False))


def print_trace():
    for case in CASES:
        print(f"\n{case.name} dispatch=0x{case.dispatch_mask:x}")
        for record, core in run_case(case):
            writes = ", ".join(f"L{lane}.r{reg}=0x{value:08x}"
                               for lane, reg, value in record.writes) or "-"
            print(f"pc={record.pc} word=0x{record.word:04x} {record.instruction:7}"
                  f" mask=0x{record.effective_mask:x} writes={writes}")
        print(f"r{case.dest}={[bank[case.dest] for bank in core.registers]}"
              f" final_pc={core.pc} done={int(core.done)} fault={int(core.fault)}")


if __name__ == "__main__":
    print_trace()
