"""wireframe 核心 API（初始未实现，仅标准库）。"""


class Wireframe:
    def __init__(self, offset):
        """构造"""
        raise NotImplementedError

    def edges(self, faces):
        """去重边"""
        raise NotImplementedError

    def lines(self, verts, faces):
        """线段顶点"""
        raise NotImplementedError
