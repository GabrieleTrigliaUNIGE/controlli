"""Analytical checks for gain crossover and phase margin calculations."""

import unittest
import numpy as np

from phase_margin import phase_margins
from transfer_function import TransferFunction


class PhaseMarginTests(unittest.TestCase):
    def test_integrator_and_pole(self):
        tf = TransferFunction(2, -1, real_poles=[1])
        result, = phase_margins(tf, .01, 100)
        self.assertAlmostEqual(result.frequency, np.sqrt((np.sqrt(17)-1)/2))
        self.assertAlmostEqual(result.margin, 38.67, places=2)
        self.assertEqual(phase_margins(tf, 2, 10), [])

    def test_multiple_crossovers_at_resonance(self):
        tf = TransferFunction(.5, complex_poles=[(1, .1)])
        matches = phase_margins(tf, .01, 100)
        self.assertEqual(len(matches), 2)
        self.assertLess(matches[0].frequency, 1)
        self.assertGreater(matches[1].frequency, 1)

    def test_zero_and_negative_margins(self):
        for gain, expected_sign in [(3, 0), (4, -1)]:
            tf = TransferFunction(gain, -1, real_poles=[1, .5])
            match, = phase_margins(tf, .01, 100)
            self.assertEqual(np.sign(round(match.margin, 8)), expected_sign)

    def test_endpoint_and_unity_magnitude(self):
        result, = phase_margins(TransferFunction(1, -1), 1, 10)
        self.assertEqual(result.margin, 90)
        self.assertIsNone(phase_margins(TransferFunction(-1), .01, 10))
        self.assertEqual(phase_margins(TransferFunction(.5), .01, 10), [])
