"""skygradient 核心 API（初始未实现，仅标准库）。"""


class SkyGradient:
    def __init__(self, zenith, horizon, sun_dir, power):
        """构造"""
        raise NotImplementedError

    def color(self, dirn):
        """天空颜色"""
        raise NotImplementedError

    def sun_glow(self, dirn):
        """太阳光晕"""
        raise NotImplementedError
