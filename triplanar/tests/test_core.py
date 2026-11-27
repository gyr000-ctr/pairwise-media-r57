import math

import pytest

import triplanar

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

T = [[0.2, 0.4], [0.6, 0.8]]


def _t():
    return triplanar.Triplanar(4.0)

CASES = [
    ("sum_one", lambda: abs(sum(_t().weights((1.0, 0.0, 0.0))) - 1.0) < 1e-12),
    ("axis_x", lambda: _t().weights((1.0, 0.0, 0.0))[0] > 0.99),
    ("axis_y", lambda: _t().weights((0.0, 1.0, 0.0))[1] > 0.99),
    ("continuity", lambda: max(abs(a - b) for a, b in zip(_t().weights((0.7, 0.7, 0.1)), _t().weights((0.7001, 0.6999, 0.1)))) < 1e-2),
    ("zero_normal", lambda: _raises(lambda: _t().weights((0.0, 0.0, 0.0)))),
    ("bad_sharp", lambda: _raises(lambda: triplanar.Triplanar(0.0))),
    ("sample", lambda: 0.0 <= _t().sample((0.5, 0.5, 0.5), (0.0, 0.0, 1.0), T) <= 1.0),
    ("bad_tex", lambda: _raises(lambda: _t().sample((0.5, 0.5, 0.5), (0.0, 0.0, 1.0), []))),
    ("type", lambda: isinstance(_t().weights((0.3, 0.6, 0.1)), tuple)),
    ("det", lambda: _t().weights((0.3, 0.6, 0.1)) == _t().weights((0.3, 0.6, 0.1))),
    ("nan", lambda: _raises(lambda: _t().weights((float('nan'), 0.0, 0.0)))),
    ("no_mut", lambda: _t().sample((0.1, 0.2, 0.3), (0.0, 1.0, 0.0), T) is not None),
    ("range", lambda: all(0.0 <= w <= 1.0 for w in _t().weights((0.3, 0.6, 0.1)))),
    ("sharp_effect", lambda: _t().weights((0.6, 0.8, 0.0)) != triplanar.Triplanar(1.0).weights((0.6, 0.8, 0.0))),
    ("sample_type", lambda: isinstance(_t().sample((0.5, 0.5, 0.5), (1.0, 0.0, 0.0), T), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
