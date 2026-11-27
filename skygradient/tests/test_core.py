import math

import pytest

import skygradient

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

Z = (0.2, 0.4, 0.9)
H = (0.8, 0.8, 0.85)
S = (1.0, 0.0, 0.0)


def _s():
    return skygradient.SkyGradient(Z, H, S, 8.0)

CASES = [
    ("zenith", lambda: all(abs(a - b) < 1e-9 for a, b in zip(_s().color((0.0, 1.0, 0.0)), Z))),
    ("horizon", lambda: isinstance(_s().color((1.0, 0.0, 0.0)), tuple)),
    ("glow_peak", lambda: _s().sun_glow(S) > _s().sun_glow((0.0, 1.0, 0.0))),
    ("glow_range", lambda: 0.0 <= _s().sun_glow((0.5, 0.5, 0.0)) <= 1.0),
    ("seam", lambda: max(abs(a - b) for a, b in zip(_s().color((1.0, 0.001, 0.0)), _s().color((1.0, 0.0, 0.0)))) < 0.2),
    ("bad_sun", lambda: _raises(lambda: skygradient.SkyGradient(Z, H, (0.0, 0.0, 0.0), 8.0))),
    ("bad_power", lambda: _raises(lambda: skygradient.SkyGradient(Z, H, S, 0.0))),
    ("bad_zero_dir", lambda: _raises(lambda: _s().color((0.0, 0.0, 0.0)))),
    ("type", lambda: isinstance(_s().color((0.0, 1.0, 0.0)), tuple)),
    ("det", lambda: _s().color((0.3, 0.9, 0.0)) == _s().color((0.3, 0.9, 0.0))),
    ("nan", lambda: _raises(lambda: _s().color((float('nan'), 0.0, 0.0)))),
    ("no_mut", lambda: _s().sun_glow((1.0, 0.0, 0.0)) is not None),
    ("glow_type", lambda: isinstance(_s().sun_glow(S), float)),
    ("range", lambda: all(0.0 <= c <= 1.0 for c in _s().color((0.5, 0.7, 0.1)))),
    ("monotone", lambda: _s().sun_glow(S) >= _s().sun_glow((0.5, 0.8, 0.0))),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
