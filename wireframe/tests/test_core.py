import math

import pytest

import wireframe

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

V = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 1.0, 0.0), (0.0, 1.0, 0.0)]
F = [(0, 1, 2), (0, 2, 3)]


def _w():
    return wireframe.Wireframe(0.01)

CASES = [
    ("edges", lambda: len(_w().edges(F)) == 5),
    ("unique", lambda: len(set(_w().edges(F))) == len(_w().edges(F))),
    ("tri_edges", lambda: len(_w().edges([(0, 1, 2)])) == 3),
    ("lines", lambda: len(_w().lines(V, F)) == 10),
    ("offset", lambda: _w().offset() == 0.01),
    ("bad_offset", lambda: _raises(lambda: wireframe.Wireframe(-0.01))),
    ("bad_faces", lambda: _raises(lambda: _w().edges([]))),
    ("bad_verts", lambda: _raises(lambda: _w().lines([], F))),
    ("type", lambda: isinstance(_w().edges(F), list)),
    ("det", lambda: _w().edges(F) == _w().edges(F)),
    ("index_valid", lambda: all(0 <= i < 4 for e in _w().edges(F) for i in e)),
    ("no_mut", lambda: _w().lines(list(V), list(F)) is not None),
    ("lines_type", lambda: isinstance(_w().lines(V, F), list)),
    ("float", lambda: isinstance(_w().lines(V, F)[0][0], float)),
    ("scale", lambda: wireframe.Wireframe(0.02).offset() > _w().offset()),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
