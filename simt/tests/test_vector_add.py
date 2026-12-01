"""Compare the Python vector program with fixed expected output words."""

import unittest

from simt.run_vector_add import kernel_trials, model_trial


class VectorAddTests(unittest.TestCase):
    def test_kernel_outputs_and_tail(self):
        expected = (
            ([11, 22, 33, 44, 99, 99, 99, 99], ((0, 0xF),)),
            ([11, 22, 33, 44, 55, 99, 99, 99], ((0, 0xF), (4, 1))),
            ([0, 0, 33, 44, 3, 99, 99, 99], ((0, 0xF), (4, 1))),
        )
        for trial, (c, groups) in zip(kernel_trials(), expected, strict=True):
            with self.subTest(trial=trial.name):
                self.assertEqual(trial.groups, groups)
                accesses, actual = model_trial(trial)
                self.assertEqual(actual, c)
                self.assertEqual(len(accesses), 3 * len(trial.a))
                if len(groups) > 1:
                    self.assertEqual([event.address for event in accesses if event.group == 1],
                                     [0x1010, 0x2010, 0x3010])
