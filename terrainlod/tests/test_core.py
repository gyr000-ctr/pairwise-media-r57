import math

import pytest

import terrainlod

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _t():
    return terrainlod.TerrainLod(256, 6, 1.0)

CASES = [
    ("level", lambda: isinstance(_t().level(10.0), int)),
    ("clamped", lambda: 0 <= _t().level(10000.0) <= 6),
    ("near_more", lambda: _t().level(1.0) >= _t().level(100.0)),
    ("stitch", lambda: _t().stitch(2, 3) in (2, 3)),
    ("triangles", lambda: _t().triangles(0) > _t().triangles(3)),
    ("bad_size", lambda: _raises(lambda: terrainlod.TerrainLod(0, 6, 1.0))),
    ("bad_level", lambda: _raises(lambda: terrainlod.TerrainLod(256, 0, 1.0))),
    ("bad_tol", lambda: _raises(lambda: terrainlod.TerrainLod(256, 6, 0.0))),
    ("bad_dist", lambda: _raises(lambda: _t().level(-1.0))),
    ("type", lambda: isinstance(_t().level(5.0), int)),
    ("det", lambda: _t().level(5.0) == _t().level(5.0)),
    ("nan", lambda: _raises(lambda: _t().level(float('nan')))),
    ("no_mut", lambda: _t().stitch(1, 2) is not None),
    ("tri_type", lambda: isinstance(_t().triangles(2), int)),
    ("monotone_tri", lambda: _t().triangles(1) >= _t().triangles(4)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
