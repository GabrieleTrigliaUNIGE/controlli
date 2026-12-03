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

    def is_direct(self, gain):
        """Use normalized (monic) factors to distinguish RL from CRL."""
        return np.sign(gain) * np.sign(self.numerator[0]) * np.sign(self.denominator[0]) > 0

    def asymptotes(self, gain):
        count = len(self.denominator) - len(self.numerator)
        if count <= 0:
            return None, []
        center = (self.poles.sum() - self.zeros.sum()).real / count
        angles = (2 * np.arange(count) + int(self.is_direct(gain))) * np.pi / count
        return center, angles

    def closed_loop_poles(self, gain):
        """Finite roots of D(s) + K N(s), using the selected gain exactly once."""
        if not np.isfinite(gain):
            raise ValueError("Enter a finite gain.")
        polynomial = np.polyadd(self.denominator, gain * self.numerator)
        if not np.any(polynomial):
            raise ValueError("The characteristic polynomial is zero at this gain.")
        return np.roots(polynomial)

    def _gain_grid(self, end_gain):
        """Cluster samples around the real-axis break points."""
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
        return np.sign(end_gain) * np.union1d(gains, extra)

    def branch_paths(self, end_gain):
        """Return ordered pole paths, splitting the sweep at degree loss."""
        gains = self._gain_grid(end_gain)
        n, d = self.numerator, self.denominator
        # The leading coefficient vanishes at this gain for equal-degree loops.
        split = -d[0] / n[0] if len(n) == len(d) else None
        paths = []
        rows = []
        previous_gain = None
        for gain in gains:
            if gain == split:
                continue
            polynomial = np.polyadd(d, gain * n)
            roots = np.roots(polynomial).astype(complex)
            if rows:
                crossed = split is not None and min(previous_gain, gain) < split < max(previous_gain, gain)
                if crossed or len(roots) != len(rows[-1]):
                    paths.extend(np.asarray(rows).T)
                    rows = []
                elif roots.size > 1:
                    # Root solver order is arbitrary. Match the closest unused
                    # pairs on neighboring slices before drawing line segments.
                    distances = abs(rows[-1][:, None] - roots)
                    ordered = np.empty_like(roots)
                    for _ in roots:
                        i, j = np.unravel_index(distances.argmin(), distances.shape)
                        ordered[i] = roots[j]
                        distances[i, :] = np.inf
                        distances[:, j] = np.inf
                    roots = ordered
            rows.append(roots)
            previous_gain = gain
        if rows:
            paths.extend(np.asarray(rows).T)
        return paths

    def sample(self, end_gain):
        """Return finite samples without a drawing order."""
        paths = self.branch_paths(end_gain)
        return np.concatenate(paths) if paths else np.array([], dtype=complex)
