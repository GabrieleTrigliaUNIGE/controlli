"""Finite-gain root locus for a continuous-time loop with unity negative feedback."""

import numpy as np


def remaining_factors(zeros, poles):
    """Cancel exact matches in the entered factors, respecting multiplicity."""
    remaining_zeros = []
    remaining_poles = list(poles)
    for zero in zeros:
        if zero in remaining_poles:
            remaining_poles.remove(zero)
        else:
            remaining_zeros.append(zero)
    return remaining_zeros, remaining_poles


def _polynomial(real, pairs, origin_order):
    polynomial = np.r_[1.0, np.zeros(origin_order)]
    for tau in real:
        polynomial = np.convolve(polynomial, [tau, 1.0])
    for wn, damping in pairs:
        polynomial = np.convolve(polynomial, [1 / wn**2, 2 * damping / wn, 1.0])
    if not np.all(np.isfinite(polynomial)):
        raise ValueError("Pole or zero coefficients exceed the numeric range.")
    return polynomial


class RootLocus:
    def __init__(self, tf):
        zeros, poles = remaining_factors(tf.real_zeros, tf.real_poles)
        zero_pairs, pole_pairs = remaining_factors(tf.complex_zeros, tf.complex_poles)
        self.numerator = _polynomial(zeros, zero_pairs, max(tf.g, 0))
        self.denominator = _polynomial(poles, pole_pairs, max(-tf.g, 0))
        self.zeros = np.roots(self.numerator)
        self.poles = np.roots(self.denominator)

    def closed_loop_poles(self, gain):
        """Finite roots of D(s) + K N(s), using the selected gain exactly once."""
        if not np.isfinite(gain):
            raise ValueError("Enter a finite gain.")
        polynomial = np.polyadd(self.denominator, gain * self.numerator)
        if not np.any(polynomial):
            raise ValueError("The characteristic polynomial is zero at this gain.")
        return np.roots(polynomial)

    def sample(self, end_gain):
        """Sample independent pole locations without connecting across infinity."""
        magnitude = abs(end_gain)
        gains = np.unique(np.r_[np.linspace(0, magnitude, 501),
                                magnitude * np.geomspace(1e-8, 1, 201)])
        # Include real breakaway gains, where branches meet at a repeated root.
        n, d = self.numerator, self.denominator
        derivative = np.polysub(np.polymul(np.polyder(d), n),
                                np.polymul(d, np.polyder(n)))
        extra = []
        for root in np.roots(derivative):
            if abs(root.imag) > 1e-8 * max(1, abs(root.real)):
                continue
            value = np.polyval(n, root.real)
            if value != 0:
                k = -np.polyval(d, root.real) / value
                if 0 < k / end_gain < 1:
                    extra.append(abs(k))
        # Resolve short arcs between consecutive real-axis break points.
        boundaries = np.unique([0, *extra, magnitude])
        fraction = (1 - np.cos(np.linspace(0, np.pi, 151))) / 2
        for start, stop in zip(boundaries[:-1], boundaries[1:]):
            gains = np.union1d(gains, start + (stop - start) * fraction)
        gains = np.sign(end_gain) * np.union1d(gains, extra)
        points = []
        for gain in gains:
            if np.any(np.polyadd(d, gain * n)):
                points.extend(self.closed_loop_poles(gain))
        return np.asarray(points, dtype=complex)
