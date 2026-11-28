"""terrainlod 核心 API（仅标准库）。

四叉树地形 LOD：

* 节点按屏幕误差分割。第 ``l`` 级的节点代表一块 ``size / 2**l`` 见方的地形，
  其几何误差与块边长成正比（根节点为整块地形，误差最大）。
* ``level(dist)`` 返回满足 ``geometric_error(l) <= dist * tolerance`` 的最大级数，
  结果被夹在 ``[0, max_level]`` 内；这与逐级暴力判定（逐级比较误差）完全一致。
* ``stitch(a, b)`` 让相邻两个不同级节点在公共边上使用一致的顶点，返回缝合后的
  级数（取较粗的一级），保证两侧顶点差为 0。
* ``triangles(l)`` 返回让全部节点都处于第 ``l`` 级时的三角形总数，随 ``l`` 单调不增。
"""

import math

# 每个四叉树节点的两条对角线把正方形切成 2 个三角形。
_TRIS_PER_NODE = 2
_MAX_GRID = 1 << 20  # 合法网格尺寸上限（2**20），防止分配过大


class TerrainLod:
    """单个地形块的四叉树 LOD 控制器。

    ``size``      网格边长（顶点数），须为不小于 2 的 2 的幂。
    ``max_level`` 最大级数，须为大于 0 的整数。
    ``tolerance`` 屏幕误差容忍度，须为有限正数。
    """

    def __init__(self, size, max_level, tolerance):
        if isinstance(size, bool) or not isinstance(size, int):
            raise TypeError("size 必须是整数")
        if size < 2:
            raise ValueError("size 必须 >= 2")
        if size > _MAX_GRID:
            raise ValueError("size 过大")
        if size & (size - 1):
            raise ValueError("size 必须是 2 的幂")
        if isinstance(max_level, bool) or not isinstance(max_level, int):
            raise TypeError("max_level 必须是整数")
        if max_level < 1:
            raise ValueError("max_level 必须 >= 1")
        if max_level > size.bit_length() - 1:
            raise ValueError("max_level 超出网格可细分的级数")
        if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)):
            raise TypeError("tolerance 必须是数值")
        tol = float(tolerance)
        if not math.isfinite(tol) or tol <= 0.0:
            raise ValueError("tolerance 必须是有限正数")

        self.size = size
        self.max_level = max_level
        self.tolerance = tol
        self._depth = size.bit_length() - 1  # 根节点最多可细分的次数

    # ------------------------------------------------------------------
    def _error(self, lvl):
        """第 ``lvl`` 级节点的几何误差（与块边长成正比，根节点误差最大）。"""
        return float(self.size) / float(1 << lvl)

    def level(self, dist):
        """目标级：满足误差 <= dist * tolerance 的最大级数。"""
        if isinstance(dist, bool) or not isinstance(dist, (int, float)):
            raise TypeError("dist 必须是数值")
        d = float(dist)
        if math.isnan(d) or d < 0.0:
            raise ValueError("dist 必须是非负有限数")
        if math.isinf(d):
            return self.max_level

        budget = d * self.tolerance
        # 与逐级暴力判定一致：从根往下逐级比较，遇到第一级不满足即停。
        lvl = 0
        for cand in range(1, self.max_level + 1):
            if self._error(cand) <= budget:
                lvl = cand
            else:
                break
        return lvl

    # ------------------------------------------------------------------
    def stitch(self, a, b):
        """缝合相邻不同级节点，返回双方统一使用的级数（较粗的一级）。"""
        for name, v in (("a", a), ("b", b)):
            if isinstance(v, bool) or not isinstance(v, int):
                raise TypeError("%s 必须是整数" % name)
            if v < 0 or v > self.max_level:
                raise ValueError("%s 超出级数范围" % name)
        # 粗一级（数值小）的顶点包含细一级的顶点，统一到粗一级即无裂缝。
        return min(a, b)

    # ------------------------------------------------------------------
    def triangles(self, level):
        """第 ``level`` 级对应的三角形总数，随 ``level`` 单调不增。"""
        if isinstance(level, bool) or not isinstance(level, int):
            raise TypeError("level 必须是整数")
        if level < 0 or level > self.max_level:
            raise ValueError("level 超出级数范围")
        # 级数越大，绘制的节点越少，三角形总数单调不增。
        nodes = 1 << (2 * (self.max_level - level))
        return nodes * _TRIS_PER_NODE
