"""Gain crossovers and signed phase margins for unity negative feedback."""

from typing import NamedTuple

import numpy as np


class Crossover(NamedTuple):
    frequency: float
    phase: float
    margin: float


def _squared_magnitude(real, pairs, order, scale):
    """Ascending coefficients in x = (omega / scale)² for one side of |L|²."""
    poly = np.array([1], dtype=np.longdouble)
    for tau in real:
        poly = np.convolve(poly, [1, (scale * tau)**2])
    for wn, damping in pairs:
        ratio = (scale / wn)**2
        poly = np.convolve(poly, [1, (4 * damping**2 - 2) * ratio, ratio**2])
    return np.pad(poly * scale**(2 * order), (order, 0))


def phase_margins(tf, low, high):
    """Return all isolated positive gain crossovers in range, or None for unity throughout."""
    scale = np.sqrt(np.longdouble(low)) * np.sqrt(np.longdouble(high))
    zeros, poles = tf._active_pairs()
    with np.errstate(over="raise", invalid="raise"):
        num = _squared_magnitude(tf.real_zeros, zeros, max(tf.g, 0), scale)
        den = _squared_magnitude(tf.real_poles, poles, max(-tf.g, 0), scale)
        equation = np.polynomial.polynomial.polysub(np.longdouble(tf.K)**2 * num, den)
    if not np.any(equation):
        return None
    coefficients = np.asarray(equation / np.max(abs(equation)), dtype=float)
    roots = np.polynomial.polynomial.polyroots(coefficients)
    results = []
    for root in sorted(roots, key=lambda value: value.real):
        if root.real <= 0 or abs(root.imag) > 1e-7 * root.real:
            continue
        frequency = float(scale * np.sqrt(root.real))
        if frequency < low * (1 - 1e-12) or frequency > high * (1 + 1e-12):
            continue
        frequency = float(np.clip(frequency, low, high))
        magnitude, phase = tf.bode(frequency)
        if not np.isfinite(phase) or abs(magnitude) > 1e-7 or not np.isfinite(magnitude):
            continue
        if results and np.isclose(frequency, results[-1].frequency, rtol=1e-7, atol=0):
            continue
        # Signed separation from the nearest odd multiple of 180 degrees.
        margin = float(phase % 360 - 180)
        if margin == -180:
            margin = 180.0
        results.append(Crossover(frequency, float(phase), margin))
    return results
