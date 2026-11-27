"""terrainlod 核心 API（初始未实现，仅标准库）。"""


class TerrainLod:
    def __init__(self, size, max_level, tolerance):
        """构造"""
        raise NotImplementedError

    def level(self, dist):
        """目标级"""
        raise NotImplementedError

    def stitch(self, a, b):
        """缝合适配"""
        raise NotImplementedError

    def triangles(self, level):
        """三角形数"""
        raise NotImplementedError
