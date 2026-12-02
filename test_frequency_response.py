"""Regression tests for second-order factors on or across the imaginary axis."""

import unittest

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from plots import plot_bode, plot_nyquist
from transfer_function import TransferFunction, make_freq_vector


class SecondOrderResponseTests(unittest.TestCase):
    def test_phase_ramp_direction(self):
        for kind, sign in (("complex_zeros", 1), ("complex_poles", -1)):
            for damping in (0.2, -0.2):
                with self.subTest(kind=kind, damping=damping):
                    tf = TransferFunction(**{kind: [(1, damping)]})
                    expected = sign * np.sign(damping) * np.array([0, 90, 180])
                    np.testing.assert_allclose(tf.bode([0.1, 1, 10], True)[1], expected)
                    self.assertAlmostEqual(tf.bode([1])[1][0], expected[1])

    def test_pole_is_sampled_and_breaks_both_nyquist_branches(self):
        tf = TransferFunction(complex_poles=[(1, 0)])
        for w in (make_freq_vector(tf), make_freq_vector(tf, 0.3, 5, n=20)):
            idx, = np.flatnonzero(w == 1)
            mag, phase = tf.bode(w)
            self.assertTrue(np.isposinf(mag[idx]) and np.isnan(phase[idx]))
            np.testing.assert_array_equal(phase[[idx - 1, idx + 1]], [0, -180])
            fig = Figure()
            ax = fig.subplots()
            plot_nyquist(tf, w, fig)
            for line in ax.lines[:2]:
                self.assertTrue(np.isnan(line.get_xdata()[idx]))
                self.assertTrue(np.isfinite(line.get_xdata()[[idx - 1, idx + 1]]).all())
            FigureCanvasAgg(fig).draw()
            fig = Figure()
            fig.subplots(2)
            plot_bode(tf, w, fig)
            self.assertIn("Pole at 1 rad/s", fig.axes[0].get_legend_handles_labels()[1])
            FigureCanvasAgg(fig).draw()

    def test_undamped_zero_and_cancelled_pole(self):
        tf = TransferFunction(complex_zeros=[(2, 0)])
        self.assertEqual(tf.response(2), 0)
        self.assertTrue(np.isneginf(tf.bode([2])[0][0]))
        tf = TransferFunction(complex_zeros=[(2, 0)], complex_poles=[(2, 0)])
        self.assertEqual(tf.axis_frequencies(), ([], []))
        np.testing.assert_allclose(tf.response([1, 2, 3]), 1)
        np.testing.assert_allclose(tf.bode([1, 2, 3]), 0)

    def test_manual_range_includes_only_relevant_poles(self):
        tf = TransferFunction(complex_poles=[(1, 0), (3, 0), (8, 0)])
        w = make_freq_vector(tf, 1, 3)
        self.assertEqual((w[0], w[-1]), (1, 3))
        self.assertTrue(np.isnan(tf.response(w[[0, -1]])).all())


if __name__ == "__main__":
    unittest.main()
