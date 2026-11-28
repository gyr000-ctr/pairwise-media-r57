"""skygradient 核心 API：解析天空梯度与太阳光晕（仅标准库）。

模型
----
* 天空颜色：``color`` 以视线方向的仰角余弦 ``t = y / |d|`` 为插值参数，在
  **线性光空间**中于地平色与天顶色之间做线性插值，再转回 sRGB。
  ``t`` 被钳制到 ``[0, 1]``，因此地平线以下取地平色、天顶方向取天顶色，
  函数处处连续（地平线处无接缝跳变）。
* 太阳光晕：``sun_glow`` 使用相位函数的幂次衰减
  ``max(dot(d, s), 0) ** power``；其峰值在太阳方向取到 1（归一化），
  且永远不超过 1。

所有非法输入都会抛出 :class:`ValueError` 的子类，便于区分：
:class:`InvalidColorError`、:class:`InvalidDirectionError`、
:class:`InvalidParameterError`。
"""

import math

__all__ = [
    "SkyGradient",
    "SkyGradientError",
    "InvalidColorError",
    "InvalidDirectionError",
    "InvalidParameterError",
    "srgb_to_linear",
    "linear_to_srgb",
]

# sRGB 传递函数常数（IEC 61966-2-1）。
_SRGB_TO_LINEAR_THRESHOLD = 0.04045
_LINEAR_TO_SRGB_THRESHOLD = 0.0031308
_SRGB_TO_LINEAR_SCALE = 12.92
_SRGB_LINEAR_SCALE = 1.055
_SRGB_LINEAR_OFFSET = 0.055
_SRGB_GAMMA = 2.4
_SRGB_INV_GAMMA = 1.0 / 2.4

_isfinite = math.isfinite
_sqrt = math.sqrt


class SkyGradientError(ValueError):
    """skygradient 所有非法输入错误的基类（继承 ``ValueError``）。"""


class InvalidColorError(SkyGradientError):
    """颜色非法：必须是 3 个有限分量且均位于 ``[0, 1]``。"""


class InvalidDirectionError(SkyGradientError):
    """方向非法：必须是 3 个有限分量且长度非零。"""


class InvalidParameterError(SkyGradientError):
    """标量参数非法（例如光晕幂次必须为有限正数）。"""


def _to_linear(c):
    """sRGB 分量 -> 线性光分量（不做校验，热路径内部使用）。"""
    if c <= _SRGB_TO_LINEAR_THRESHOLD:
        return c / _SRGB_TO_LINEAR_SCALE
    return ((c + _SRGB_LINEAR_OFFSET) / _SRGB_LINEAR_SCALE) ** _SRGB_GAMMA


def _to_srgb(c):
    """线性光分量 -> sRGB 分量（不做校验，热路径内部使用）。"""
    if c <= _LINEAR_TO_SRGB_THRESHOLD:
        return _SRGB_TO_LINEAR_SCALE * c
    return _SRGB_LINEAR_SCALE * (c ** _SRGB_INV_GAMMA) - _SRGB_LINEAR_OFFSET


def srgb_to_linear(c):
    """把 ``[0, 1]`` 内的 sRGB 分量转换为线性光分量。"""
    try:
        value = float(c)
    except (TypeError, ValueError):
        raise InvalidColorError("sRGB component must be a real number") from None
    if not _isfinite(value) or value < 0.0 or value > 1.0:
        raise InvalidColorError(
            "sRGB component must be finite and within [0, 1]"
        )
    return _to_linear(value)


def linear_to_srgb(c):
    """把 ``[0, 1]`` 内的线性光分量转换为 sRGB 分量。"""
    try:
        value = float(c)
    except (TypeError, ValueError):
        raise InvalidColorError("linear component must be a real number") from None
    if not _isfinite(value) or value < 0.0 or value > 1.0:
        raise InvalidColorError(
            "linear component must be finite and within [0, 1]"
        )
    return _to_srgb(value)


def _parse_color(name, rgb):
    """校验并规范化颜色为 3 元 float 元组。"""
    if type(rgb) is tuple and len(rgb) == 3:
        r, g, b = rgb
    else:
        try:
            r, g, b = rgb
        except TypeError:
            raise InvalidColorError(f"{name} must be a 3-component colour") from None
        except ValueError:
            raise InvalidColorError(f"{name} must be a 3-component colour") from None
    out = []
    for component in (r, g, b):
        try:
            value = float(component)
        except (TypeError, ValueError, OverflowError):
            raise InvalidColorError(
                f"{name} components must be real numbers"
            ) from None
        if not _isfinite(value):
            raise InvalidColorError(f"{name} components must be finite")
        if value < 0.0 or value > 1.0:
            raise InvalidColorError(
                f"{name} components must lie within [0, 1]"
            )
        out.append(value)
    return (out[0], out[1], out[2])


def _parse_direction(name, dirn):
    """校验方向并返回 ``(x, y, z, length)``，长度为欧氏范数。"""
    if type(dirn) is tuple and len(dirn) == 3:
        x, y, z = dirn
    else:
        try:
            x, y, z = dirn
        except TypeError:
            raise InvalidDirectionError(
                f"{name} must be a 3-component direction"
            ) from None
        except ValueError:
            raise InvalidDirectionError(
                f"{name} must be a 3-component direction"
            ) from None
    values = []
    for component in (x, y, z):
        try:
            value = float(component)
        except (TypeError, ValueError, OverflowError):
            raise InvalidDirectionError(
                f"{name} components must be real numbers"
            ) from None
        if not _isfinite(value):
            raise InvalidDirectionError(f"{name} components must be finite")
        values.append(value)
    x, y, z = values
    length = _sqrt(x * x + y * y + z * z)
    if not _isfinite(length):
        raise InvalidDirectionError(f"{name} magnitude must be finite")
    if length == 0.0:
        raise InvalidDirectionError(f"{name} must be non-zero")
    return x, y, z, length


def _parse_power(power):
    """校验光晕幂次：有限正数。"""
    try:
        value = float(power)
    except (TypeError, ValueError, OverflowError):
        raise InvalidParameterError("power must be a real number") from None
    if not _isfinite(value):
        raise InvalidParameterError("power must be finite")
    if value <= 0.0:
        raise InvalidParameterError("power must be strictly positive")
    return value


class SkyGradient:
    """解析天空梯度 + 太阳光晕。

    Parameters
    ----------
    zenith, horizon:
        天顶与地平线的 sRGB 颜色，各为 3 个位于 ``[0, 1]`` 的分量。
    sun_dir:
        太阳方向（无需归一化，但不能为零向量）。
    power:
        光晕相位函数的幂次，必须为有限正数。
    """

    __slots__ = (
        "_zenith",
        "_horizon",
        "_zenith_linear",
        "_horizon_linear",
        "_sun",
        "_power",
    )

    def __init__(self, zenith, horizon, sun_dir, power):
        z_rgb = _parse_color("zenith", zenith)
        h_rgb = _parse_color("horizon", horizon)
        sx, sy, sz, s_len = _parse_direction("sun_dir", sun_dir)
        exponent = _parse_power(power)

        self._zenith = z_rgb
        self._horizon = h_rgb
        self._zenith_linear = (
            _to_linear(z_rgb[0]),
            _to_linear(z_rgb[1]),
            _to_linear(z_rgb[2]),
        )
        self._horizon_linear = (
            _to_linear(h_rgb[0]),
            _to_linear(h_rgb[1]),
            _to_linear(h_rgb[2]),
        )
        self._sun = (sx / s_len, sy / s_len, sz / s_len)
        self._power = exponent

    # ---------------------------------------------------------------- 只读属性
    @property
    def zenith(self):
        return self._zenith

    @property
    def horizon(self):
        return self._horizon

    @property
    def sun_dir(self):
        return self._sun

    @property
    def power(self):
        return self._power

    # ------------------------------------------------------------------- 求值
    def color(self, dirn):
        """返回视线方向 ``dirn`` 处的天空颜色（sRGB 3 元组）。

        插值参数为仰角余弦 ``t = y / |d|``，在 ``[0, 1]`` 上钳制；
        线性光空间插值后再转回 sRGB。
        """
        x, y, z, length = _parse_direction("dirn", dirn)
        t = y / length
        if t >= 1.0:
            return self._zenith
        if t <= 0.0:
            return self._horizon
        hl = self._horizon_linear
        zl = self._zenith_linear
        return (
            _to_srgb(hl[0] + (zl[0] - hl[0]) * t),
            _to_srgb(hl[1] + (zl[1] - hl[1]) * t),
            _to_srgb(hl[2] + (zl[2] - hl[2]) * t),
        )

    def sun_glow(self, dirn):
        """返回视线方向 ``dirn`` 处的太阳光晕强度，位于 ``[0, 1]``。

        采用相位函数 ``max(cos(theta), 0) ** power``，峰值在太阳方向为 1。
        """
        x, y, z, length = _parse_direction("dirn", dirn)
        sx, sy, sz = self._sun
        cosine = (x * sx + y * sy + z * sz) / length
        if cosine <= 0.0:
            return 0.0
        if cosine >= 1.0:
            return 1.0
        return cosine ** self._power

    def __repr__(self):
        return (
            "SkyGradient(zenith={!r}, horizon={!r}, sun_dir={!r}, power={!r})"
            .format(self._zenith, self._horizon, self._sun, self._power)
        )
