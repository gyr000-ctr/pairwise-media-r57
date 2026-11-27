"""cloudnoise 核心 API（初始未实现，仅标准库）。"""


class CloudNoise:
    def __init__(self, octaves, lacunarity, gain, seed):
        """构造"""
        raise NotImplementedError

    def fbm(self, x, y):
        """分形噪声"""
        raise NotImplementedError

    def coverage(self, threshold):
        """覆盖率"""
        raise NotImplementedError
