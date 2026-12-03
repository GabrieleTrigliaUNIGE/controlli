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

    def test_repeated_factors_and_static_loop(self):
        model = RootLocus(TransferFunction(real_zeros=[1], real_poles=[1, 1]))
        np.testing.assert_allclose(model.closed_loop_poles(1), [-2])
        model = RootLocus(TransferFunction())
        self.assertEqual(model.closed_loop_poles(1).size, 0)
        with self.assertRaises(ValueError):
            model.closed_loop_poles(-1)
