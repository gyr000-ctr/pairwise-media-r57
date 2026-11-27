"""triplanar 核心 API（初始未实现，仅标准库）。"""


class Triplanar:
    def __init__(self, sharpness):
        """构造"""
        raise NotImplementedError

    def weights(self, normal):
        """三轴权重"""
        raise NotImplementedError

    def sample(self, pos, normal, tex):
        """混合采样"""
        raise NotImplementedError
