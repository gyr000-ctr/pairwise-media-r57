import math

import pytest

import cloudnoise

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _c():
    return cloudnoise.CloudNoise(4, 2.0, 0.5, 1)

CASES = [
    ("range", lambda: 0.0 <= _c().fbm(0.3, 0.7) <= 1.0),
    ("det", lambda: _c().fbm(0.3, 0.7) == _c().fbm(0.3, 0.7)),
    ("seed_diff", lambda: _c().fbm(0.3, 0.7) != cloudnoise.CloudNoise(4, 2.0, 0.5, 2).fbm(0.3, 0.7)),
    ("continuity", lambda: abs(_c().fbm(0.3, 0.7) - _c().fbm(0.3001, 0.7)) < 0.05),
    ("amplitude", lambda: abs(_c().amplitude_sum() - 1.875) < 1e-9),
    ("coverage", lambda: 0.0 <= _c().coverage(0.5) <= 1.0),
    ("bad_octaves", lambda: _raises(lambda: cloudnoise.CloudNoise(0, 2.0, 0.5, 1))),
    ("bad_gain", lambda: _raises(lambda: cloudnoise.CloudNoise(4, 2.0, 1.5, 1))),
    ("bad_seed", lambda: _raises(lambda: cloudnoise.CloudNoise(4, 2.0, 0.5, -1))),
    ("type", lambda: isinstance(_c().fbm(0.1, 0.1), float)),
    ("nan", lambda: _raises(lambda: _c().fbm(float('nan'), 0.1))),
    ("no_mut", lambda: _c().coverage(0.4) is not None),
    ("coverage_type", lambda: isinstance(_c().coverage(0.5), float)),
    ("amp_type", lambda: isinstance(_c().amplitude_sum(), float)),
    ("monotone", lambda: _c().coverage(0.8) <= _c().coverage(0.2)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
