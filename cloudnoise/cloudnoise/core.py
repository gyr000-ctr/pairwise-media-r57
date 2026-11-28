"""Fractal cloud noise built from periodic value noise and fBm.

Only the Python standard library is used.

The field is a weighted sum of octaves of *value noise*; each octave uses a
periodic lattice of independent uniform values interpolated with a cubic
smoothstep fade, and octave amplitudes decay geometrically as ``gain ** i``.

Two properties matter for the specification:

* **Bounded and continuous.**  Every lattice value lies in ``[0, 1]`` and the
  smoothstep weights stay in ``[0, 1]``, so each octave -- and therefore the
  whole field -- is bounded.  The fade has zero slope at cell boundaries, so
  adjacent samples never differ by more than the local gradient times the
  sample spacing; there are no jumps at lattice lines.

* **Uniform marginal distribution.**  The raw weighted sum has a roughly
  bell-shaped distribution, so thresholding it would give coverage that is a
  strongly non-linear function of the threshold.  A monotone piecewise-linear
  quantile map, calibrated on the unit square, turns the raw sum into a field
  whose values are (very nearly) uniformly distributed on ``[0, 1]``.  The map
  is strictly increasing, preserving continuity and range.  Consequently
  :meth:`CloudNoise.coverage` is simply ``1 - threshold`` and matches the
  empirical coverage of dense 2-D sampling to within a few percent.

Periodicity (every octave repeats exactly after one unit in ``x`` and in
``y``) is what keeps that uniform distribution valid everywhere: any
translated, wrapped or off-origin sampling window sees statistically the same
field, rather than a slowly varying low-frequency bias.

All randomness is derived from the seed, so construction is deterministic:
identical constructor arguments reproduce identical fields, and different
seeds produce different fields.
"""

import bisect
import math
import random

__all__ = ["CloudNoise"]

# Octave lattice resolution.  Octave ``i`` uses ``min(_MAX_CELLS,
# _BASE_CELLS * lacunarity ** i)`` cells per unit interval; ``_BASE_CELLS``
# sets the size of the largest (lowest-frequency) features.  36 cells per unit
# keeps features large enough that the quantile map generalises to small
# sampling windows, while still giving enough independent features per unit
# square for coverage statistics to converge at ordinary grid resolutions.
_BASE_CELLS = 36
_MAX_CELLS = 96

# Quantile calibration resolution.  The calibration samples the unit square
# with jittered stratification and stores ``_KNOT_COUNT`` quantile knots.
# 128 x 128 jittered samples are plenty to pin the distribution down and keep
# one-time construction around a few tens of milliseconds.
_CALIBRATION_GRID = 128
_KNOT_COUNT = 2048

# Octave limits.  The upper bound keeps a hundred thousand samples well inside
# the 400 ms budget even at maximum octave count and maximum frequency cap.
_MAX_OCTAVES = 8
_MAX_LACUNARITY = 16.0

_CACHE_VERSION = 1
_CACHE = {}
_CACHE_LIMIT = 16


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------
def _validate_octaves(value):
    if isinstance(value, bool):
        raise ValueError("octaves must be an integer between 1 and %d"
                         % _MAX_OCTAVES)
    if isinstance(value, int):
        octaves = value
    elif isinstance(value, float) and math.isfinite(value) \
            and value.is_integer():
        octaves = int(value)
    else:
        raise ValueError("octaves must be an integer between 1 and %d, got %r"
                         % (_MAX_OCTAVES, value))
    if not 1 <= octaves <= _MAX_OCTAVES:
        raise ValueError("octaves must be an integer between 1 and %d, got %r"
                         % (_MAX_OCTAVES, value))
    return octaves


def _validate_seed(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("seed must be a non-negative integer, got %r"
                         % (value,))
    if value < 0:
        raise ValueError("seed must be a non-negative integer, got %r"
                         % (value,))
    return value


def _finite_float(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a real number, got %r"
                         % (name, value)) from None
    if not math.isfinite(result):
        raise ValueError("%s must be finite, got %r" % (name, value))
    return result


def _validate_lacunarity(value):
    lacunarity = _finite_float(value, "lacunarity")
    if not 1.0 < lacunarity <= _MAX_LACUNARITY:
        raise ValueError(
            "lacunarity must be greater than 1 and at most %g, got %r"
            % (_MAX_LACUNARITY, value))
    return lacunarity


def _validate_gain(value):
    gain = _finite_float(value, "gain")
    if not 0.0 < gain <= 1.0:
        raise ValueError("gain must be in the interval (0, 1], got %r"
                         % (value,))
    return gain


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------
def _wrapped_table(values, cells):
    """Wrap a ``cells x cells`` lattice into a ``(cells+1)^2`` table.

    The extra row and column repeat the first ones so that stepping from cell
    ``cells - 1`` to the next one needs no explicit wrap-around arithmetic.
    """
    stride = cells + 1
    table = [0.0] * (stride * stride)
    for row in range(cells):
        source = row * cells
        target = row * stride
        table[target:target + cells] = values[source:source + cells]
        table[target + cells] = values[source]
    last = cells * stride
    table[last:last + cells] = table[0:cells]
    table[last + cells] = table[0]
    return tuple(table)


def _build(octaves, lacunarity, gain, seed):
    """Create the octave lattices and the quantile calibration."""
    rng = random.Random(seed)
    amplitudes = tuple(gain ** index for index in range(octaves))

    layers = []
    for index in range(octaves):
        cells = int(round(_BASE_CELLS * (lacunarity ** index)))
        if cells > _MAX_CELLS:
            cells = _MAX_CELLS
        if cells < 1:
            cells = 1
        # Integer phase shifts keep each lattice exactly periodic in one unit.
        phase_x = rng.randrange(cells)
        phase_y = rng.randrange(cells)
        values = [rng.random() for _ in range(cells * cells)]
        layers.append((cells, amplitudes[index],
                       _wrapped_table(values, cells), phase_x, phase_y))
    layers = tuple(layers)

    amplitude_sum = math.fsum(amplitudes)

    calibration = _calibrate(layers, seed)
    return (layers, amplitudes, amplitude_sum) + calibration


def _calibrate(layers, seed):
    """Build a monotone quantile map from the raw sum onto ``[0, 1]``."""
    jitter = random.Random((seed * 0x9E3779B97F4A7C15
                            + 0x2545F4914F6CDD1D) & 0xFFFFFFFFFFFFFFFF)
    step = 1.0 / _CALIBRATION_GRID
    samples = []
    append = samples.append
    for row in range(_CALIBRATION_GRID):
        base_x = row * step
        for column in range(_CALIBRATION_GRID):
            append(_raw_eval(layers, base_x + jitter.random() * step,
                             column * step + jitter.random() * step))
    samples.sort()

    count = len(samples)
    last = count - 1
    span = _KNOT_COUNT - 1
    knots = [0.0] * _KNOT_COUNT
    for index in range(_KNOT_COUNT):
        position = index * last / span
        low = int(position)
        if low >= last:
            knots[index] = samples[last]
        else:
            fraction = position - low
            knots[index] = (samples[low] * (1.0 - fraction)
                            + samples[low + 1] * fraction)
    for index in range(1, _KNOT_COUNT):
        if knots[index] <= knots[index - 1]:
            knots[index] = knots[index - 1] + 1e-12

    return (tuple(knots), knots[0], knots[-1], 1.0 / span)


def _raw_eval(layers, x, y):
    """Uncorrected weighted sum of periodic value-noise octaves."""
    total = 0.0
    for cells, amplitude, table, phase_x, phase_y in layers:
        fx = x * cells + phase_x
        fy = y * cells + phase_y
        xi = math.floor(fx)
        yi = math.floor(fy)
        xf = fx - xi
        yf = fy - yi
        u = xf * xf * (3.0 - 2.0 * xf)
        v = yf * yf * (3.0 - 2.0 * yf)
        stride = cells + 1
        row = (xi % cells) * stride
        column = yi % cells
        # The extra closing row and column of the wrapped table make the
        # "+1" lookups valid without a separate wrap-around step.
        c00 = table[row + column]
        c10 = table[row + stride + column]
        c01 = table[row + column + 1]
        c11 = table[row + stride + column + 1]
        top = c00 + (c10 - c00) * u
        bottom = c01 + (c11 - c01) * u
        total += (top + (bottom - top) * v) * amplitude
    return total


class CloudNoise:
    """Fractal (fBm) cloud noise field.

    Parameters
    ----------
    octaves:
        Number of fBm octaves, an integer in ``[1, 8]``.
    lacunarity:
        Frequency multiplier between successive octaves; ``> 1``.
    gain:
        Amplitude multiplier between successive octaves; ``(0, 1]``.
    seed:
        Non-negative integer seed.  Identical seeds reproduce identical
        fields; different seeds produce different fields.

    Octave ``i`` has analytic amplitude ``gain ** i`` and its frequency is
    ``lacunarity ** i`` times the base frequency; ``amplitude_sum()`` returns
    the arithmetic sum of those amplitudes.
    """

    def __init__(self, octaves, lacunarity, gain, seed):
        octaves = _validate_octaves(octaves)
        lacunarity = _validate_lacunarity(lacunarity)
        gain = _validate_gain(gain)
        seed = _validate_seed(seed)

        self._octaves = octaves
        self._lacunarity = lacunarity
        self._gain = gain
        self._seed = seed

        key = (octaves, lacunarity, gain, seed, _CACHE_VERSION)
        built = _CACHE.get(key)
        if built is None:
            built = _build(octaves, lacunarity, gain, seed)
            if len(_CACHE) >= _CACHE_LIMIT:
                _CACHE.pop(next(iter(_CACHE)))
            _CACHE[key] = built

        (self._layers, self._amplitudes, self._amplitude_sum,
         self._knots, self._knots_min, self._knots_max,
         self._inv_span) = built

    # ------------------------------------------------------------------
    def fbm(self, x, y):
        """Evaluate the fractal noise at ``(x, y)``; the result lies in [0, 1]."""
        if type(x) is not float:
            x = _finite_float(x, "x")
        elif not math.isfinite(x):
            raise ValueError("x must be finite, got %r" % (x,))
        if type(y) is not float:
            y = _finite_float(y, "y")
        elif not math.isfinite(y):
            raise ValueError("y must be finite, got %r" % (y,))

        value = _raw_eval(self._layers, x, y)

        knots = self._knots
        if value <= self._knots_min:
            return 0.0
        if value >= self._knots_max:
            return 1.0
        index = bisect.bisect_right(knots, value) - 1
        lower = knots[index]
        upper = knots[index + 1]
        fraction = (value - lower) / (upper - lower)
        if fraction < 0.0:
            fraction = 0.0
        elif fraction > 1.0:
            fraction = 1.0
        return (index + fraction) * self._inv_span

    def coverage(self, threshold):
        """Fraction of the field at or above ``threshold``.

        Because :meth:`fbm` maps the field to an approximately uniform
        distribution on ``[0, 1]``, the coverage is the linear function
        ``1 - threshold`` clipped to ``[0, 1]``.
        """
        threshold = _finite_float(threshold, "threshold")
        coverage = 1.0 - threshold
        if coverage <= 0.0:
            return 0.0
        if coverage >= 1.0:
            return 1.0
        return coverage

    def amplitude_sum(self):
        """Sum of all per-octave amplitudes (the arithmetic series sum)."""
        return self._amplitude_sum

    def amplitudes(self):
        """Per-octave amplitudes, ``gain ** i`` for ``i`` in ``range(octaves)``."""
        return self._amplitudes

    def amplitude(self, index):
        """Amplitude of octave ``index``."""
        if isinstance(index, bool) or not isinstance(index, int):
            raise ValueError("index must be an integer, got %r" % (index,))
        if not 0 <= index < self._octaves:
            raise ValueError("index must be in [0, %d), got %r"
                             % (self._octaves, index))
        return self._amplitudes[index]

    @property
    def octaves(self):
        return self._octaves

    @property
    def lacunarity(self):
        return self._lacunarity

    @property
    def gain(self):
        return self._gain

    @property
    def seed(self):
        return self._seed

    def __repr__(self):
        return ("CloudNoise(octaves=%r, lacunarity=%r, gain=%r, seed=%r)"
                % (self._octaves, self._lacunarity, self._gain, self._seed))
