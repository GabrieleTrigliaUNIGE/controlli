"""Numerical checks for root-locus plots."""

import unittest
import numpy as np

from root_locus import RootLocus
from transfer_function import TransferFunction


class RootLocusTests(unittest.TestCase):
    def test_gain_in_time_constant_form(self):
        # K/[s(1 + 0.5s)] has characteristic polynomial s² + 2s + 2K.
        model = RootLocus(TransferFunction(K=2, g=-1, real_poles=[0.5]))
        for gain, expected in [(0, [-2, 0]), (0.5, [-1, -1]),
                               (2, [-1-1j*np.sqrt(3), -1+1j*np.sqrt(3)])]:
            np.testing.assert_allclose(np.sort_complex(model.closed_loop_poles(gain)), expected)
        self.assertLess(np.min(abs(model.sample(7) + 1)), 1e-7)

    def test_coefficients_reproduce_complex_frequency_response(self):
        tf = TransferFunction(K=-3, g=1, real_poles=[-0.1],
                              complex_zeros=[(2, 0.4)], complex_poles=[(5, -0.3)])
        model = RootLocus(tf)
        s = 1j * np.array([0.1, 1, 9])
        np.testing.assert_allclose(tf.K * np.polyval(model.numerator, s) /
                                   np.polyval(model.denominator, s), tf.response(s.imag))

    def test_negative_gain_and_degree_loss(self):
        model = RootLocus(TransferFunction(real_zeros=[1], real_poles=[2]))
        self.assertEqual(model.closed_loop_poles(-2).size, 0)
        np.testing.assert_allclose(model.closed_loop_poles(-3), [-2])
        self.assertTrue(np.all(np.isfinite(model.sample(-3))))

    def test_course_example_branches(self):
        model = RootLocus(TransferFunction(g=-1, real_zeros=[2], real_poles=[0.05, -0.5]))
        for end_gain in (-10, 10):
            paths = model.branch_paths(end_gain)
            self.assertEqual(len(paths), 3)
            np.testing.assert_allclose(sorted(path[0].real for path in paths), [-20, 0, 2])
            for path in paths:
                self.assertLess(np.max(abs(np.diff(path))), 1)
            if end_gain > 0:
                self.assertTrue(all(np.all(path.imag == 0) for path in paths))

    def test_course_asymptotes_and_signs(self):
        model = RootLocus(TransferFunction(g=-1, real_zeros=[2], real_poles=[0.05, -0.5]))
        for gain, direct, angles in [(-1, True, [90, 270]), (1, False, [0, 180])]:
            self.assertEqual(model.is_direct(gain), direct)
            center, directions = model.asymptotes(gain)
            self.assertAlmostEqual(center, -8.75)
            np.testing.assert_allclose(np.degrees(directions), angles)

    def test_no_segment_across_infinity(self):
        model = RootLocus(TransferFunction(real_zeros=[1], real_poles=[2]))
        paths = model.branch_paths(-3)
        self.assertEqual(len(paths), 2)
        self.assertTrue(np.all(paths[0].real >= -0.5))
        self.assertTrue(np.all(paths[1].real <= -2))

    def test_repeated_factors_and_static_loop(self):
        model = RootLocus(TransferFunction(real_zeros=[1], real_poles=[1, 1]))
        np.testing.assert_allclose(model.closed_loop_poles(1), [-2])
        model = RootLocus(TransferFunction())
        self.assertEqual(model.closed_loop_poles(1).size, 0)
        with self.assertRaises(ValueError):
            model.closed_loop_poles(-1)
