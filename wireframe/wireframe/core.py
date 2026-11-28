"""wireframe 核心 API（仅标准库）。

提供三角网格的线框边提取与沿顶点法线的深度偏移：

* ``Wireframe.edges(faces)`` 为每个三角形产生 3 条边，共享边去重，
  结果边数为 ``3F - E_shared``；
* ``Wireframe.lines(verts, faces)`` 返回去重后的线段顶点，顶点沿
  顶点法线外移 ``offset``，位移量与世界尺度成线性关系；
* 非法偏移（构造期）与非法网格（调用期）抛出可区分的异常。
"""

import math

__all__ = ["Wireframe", "OffsetError", "MeshError"]


class OffsetError(ValueError):
    """非法偏移量：构造 ``Wireframe`` 时抛出。"""


class MeshError(ValueError):
    """非法网格：``edges``/``lines`` 输入不合法时抛出。

    继承 :class:`ValueError` 以兼容按 ``ValueError`` 捕获的调用方，
    同时与 :class:`OffsetError` 在类型上可区分。
    """


def _as_offset(value):
    """校验并归一化偏移量。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OffsetError("offset must be a real number, got %r" % (value,))
    offset = float(value)
    if not math.isfinite(offset) or offset < 0.0:
        raise OffsetError("offset must be finite and non-negative, got %r" % (value,))
    return offset


def _as_tris(faces, vert_count=None):
    """校验面列表，返回规范化的三元组列表。

    ``vert_count`` 为 ``None`` 时只校验索引非负；否则同时校验上界。
    """
    if faces is None:
        raise MeshError("faces must not be None")
    try:
        raw = list(faces)
    except TypeError:
        raise MeshError("faces must be an iterable of triangles") from None
    if not raw:
        raise MeshError("faces must not be empty")

    tris = []
    for face in raw:
        try:
            tri = tuple(face)
        except TypeError:
            raise MeshError("each face must be a sequence of 3 indices") from None
        if len(tri) != 3:
            raise MeshError("each face must have exactly 3 indices, got %d" % len(tri))
        for idx in tri:
            if isinstance(idx, bool) or not isinstance(idx, int):
                raise MeshError("face indices must be integers, got %r" % (idx,))
            if idx < 0:
                raise MeshError("face indices must be non-negative, got %d" % idx)
            if vert_count is not None and idx >= vert_count:
                raise MeshError(
                    "face index %d out of range for %d vertices" % (idx, vert_count)
                )
        if tri[0] == tri[1] or tri[1] == tri[2] or tri[0] == tri[2]:
            raise MeshError("triangle indices must be distinct, got %r" % (tri,))
        tris.append(tri)
    return tris


def _unique_edges(tris):
    """按首次出现顺序提取去重后的无向边。"""
    seen = set()
    edges = []
    for a, b, c in tris:
        for i, j in ((a, b), (b, c), (c, a)):
            key = (i, j) if i < j else (j, i)
            if key not in seen:
                seen.add(key)
                edges.append(key)
    return edges


def _vertex_normals(verts, tris):
    """面积加权顶点法线（未归一化）。"""
    normals = [[0.0, 0.0, 0.0] for _ in verts]
    for a, b, c in tris:
        ax, ay, az = verts[a]
        bx, by, bz = verts[b]
        cx, cy, cz = verts[c]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        for idx in (a, b, c):
            n = normals[idx]
            n[0] += nx
            n[1] += ny
            n[2] += nz
    return normals


def _displaced(point, normal, offset):
    """顶点沿单位法线外移 ``offset``；退化法线则不位移。"""
    x, y, z = point
    length = math.sqrt(normal[0] * normal[0] + normal[1] * normal[1] + normal[2] * normal[2])
    if length == 0.0:
        return (float(x), float(y), float(z))
    scale = offset / length
    return (
        float(x) + normal[0] * scale,
        float(y) + normal[1] * scale,
        float(z) + normal[2] * scale,
    )


class Wireframe:
    def __init__(self, offset):
        """构造。

        :param offset: 沿顶点法线的外移量，必须为有限非负数。
        :raises OffsetError: 偏移量非法。
        """
        self._offset = _as_offset(offset)

    def offset(self):
        """返回外移量。"""
        return self._offset

    def edges(self, faces):
        """返回去重后的边列表，每个元素为 ``(i, j)`` 且 ``i < j``。"""
        tris = _as_tris(faces)
        return _unique_edges(tris)

    def lines(self, verts, faces):
        """返回线段顶点列表，每条边对应两个已偏移的顶点。

        顶点沿面积加权的顶点法线外移 ``offset``，位移量与世界尺度
        成线性关系（对网格整体缩放 ``k`` 倍，位移同样缩放 ``k`` 倍）。
        """
        if verts is None:
            raise MeshError("verts must not be None")
        try:
            raw_verts = list(verts)
        except TypeError:
            raise MeshError("verts must be an iterable of 3D points") from None
        if not raw_verts:
            raise MeshError("verts must not be empty")

        points = []
        for v in raw_verts:
            try:
                p = tuple(v)
            except TypeError:
                raise MeshError("each vertex must be a sequence of 3 numbers") from None
            if len(p) != 3:
                raise MeshError("each vertex must have exactly 3 coordinates, got %d" % len(p))
            coords = []
            for c in p:
                if isinstance(c, bool) or not isinstance(c, (int, float)):
                    raise MeshError("vertex coordinates must be numbers, got %r" % (c,))
                cf = float(c)
                if not math.isfinite(cf):
                    raise MeshError("vertex coordinates must be finite, got %r" % (c,))
                coords.append(cf)
            points.append(tuple(coords))

        tris = _as_tris(faces, vert_count=len(points))
        normals = _vertex_normals(points, tris)
        displaced = [_displaced(points[i], normals[i], self._offset) for i in range(len(points))]

        out = []
        for i, j in _unique_edges(tris):
            out.append(displaced[i])
            out.append(displaced[j])
        return out
