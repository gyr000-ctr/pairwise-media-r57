"""triplanar 核心 API（仅使用 Python 标准库）。

三平面映射（triplanar mapping）
===============================

对位置 ``p`` 与法线 ``n``，三个轴对齐的平面各取两个坐标作为纹理空间
坐标（切空间中的正交投影）：

==========  ======================  ======================
平面         纹理坐标 (u, v)         投影 Jacobian J_k (3x2)
==========  ======================  ======================
X (n_x)      (p_y, p_z)              列向量 e_y, e_z
Y (n_y)      (p_x, p_z)              列向量 e_x, e_z
Z (n_z)      (p_x, p_y)              列向量 e_x, e_y
==========  ======================  ======================

权重按法线的幂次分配并归一化::

    w_k(n) = |n_k|^s / (|n_x|^s + |n_y|^s + |n_z|^s)

因此 ``sum(w) == 1``（浮点误差量级 1e-16），轴对齐法线精确退化为单平面
（权重恰为 ``(1.0, 0.0, 0.0)``），并且对锐度 ``s`` 的增大，集中度
（最大权重）单调不减。

采样结果::

    f(p, n) = Σ_k w_k(n) · T( Π_k(p) )

梯度（切空间 Jacobian 修正）
----------------------------

纹理坐标由 3D 到 2D 的线性投影 ``J_k`` 给出。对位置求导时，把每个平面在
切空间中的纹理梯度 ``(∂T/∂u, ∂T/∂v)`` 经 ``J_k^T`` 拉回世界空间并加权::

    ∇_p f = Σ_k w_k · J_k^T ∇T( Π_k(p) )

逐分量即::

    ∂f/∂x = w_y · T_u(Y) + w_z · T_u(Z)
    ∂f/∂y = w_x · T_u(X) + w_z · T_v(Z)
    ∂f/∂z = w_x · T_v(X) + w_y · T_v(Y)

由于双线性插值在纹素内部是仿射的，该解析梯度与 ``sample`` 的中心差分在
纹素内部一致（误差 ≤1e-9）。权重 ``|n|^s`` 在 ``s >= 1`` 时对法线连续可微，
因此接缝（``n_k = 0``）两侧的权重及其梯度连续，采样梯度也连续。

纹理格式
--------

``tex`` 支持两种形式：

* 二维非空矩形数值表 ``tex[row][col]``（周期/重复采样，双线性插值），
  例如 ``[[0.2, 0.4], [0.6, 0.8]]``；
* 可调用对象 ``tex(u, v) -> number``，``(u, v)`` 为平面坐标。

只允许标准库。
"""

import math


class ZeroNormalError(ValueError):
    """法线为零向量。作为 :class:`ValueError` 的子类，可与其他参数错误区分。"""


class InvalidNormalError(ValueError):
    """法线含 NaN/Inf，或不是 3 个分量。"""


def _as_finite_triple(value, name, error=ValueError):
    """把长度为 3 的序列转换为三个有限浮点数，失败抛 ``error``。"""
    try:
        size = len(value)
    except TypeError:
        try:
            value = tuple(value)
        except TypeError:
            raise error(f"{name} 必须是长度为 3 的序列") from None
        size = len(value)
    if size != 3:
        raise error(f"{name} 必须恰好包含 3 个分量")
    try:
        x = float(value[0])
        y = float(value[1])
        z = float(value[2])
    except (TypeError, ValueError):
        raise error(f"{name} 的分量必须是实数") from None
    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
        raise error(f"{name} 的分量必须是有限数（不允许 NaN/Inf）")
    return x, y, z


def _grid_shape(tex):
    """校验二维矩形纹理表的形状，返回 ``(rows, height, width)``。"""
    if not isinstance(tex, (list, tuple)) or len(tex) == 0:
        raise ValueError("纹理必须是非空的二维数值表或可调用对象")
    rows = tex
    height = len(rows)
    first = rows[0]
    if not isinstance(first, (list, tuple)) or len(first) == 0:
        raise ValueError("纹理的行必须是非空的数值序列")
    width = len(first)
    for i in range(1, height):
        row = rows[i]
        if not isinstance(row, (list, tuple)) or len(row) != width:
            raise ValueError("纹理必须是矩形二维表")
    return rows, height, width


def _grid_rows(tex):
    """返回已校验的网格 ``(rows, height, width)``。

    结构完整校验一次；元素数值在采样时惰性读取（见 :func:`_bilinear`），
    因此就地修改纹理内容后下一次调用即可看到，而热路径无需逐元素扫描。
    """
    rows, height, width = _grid_shape(tex)
    return rows, height, width


def _bilinear(rows, height, width, u, v):
    """周期二维表的双线性采样（纹素中心隐含在单元内）。

    纹理内容按调用时的实际数据读取（不会缓存数值快照），因此调用方就地
    修改纹理后，下一次调用即可看到新值。非浮点元素会惰性转换；非实数或
    非有限元素抛 ``ValueError``。
    """
    x = u * width
    y = v * height
    x0 = math.floor(x)
    y0 = math.floor(y)
    fx = x - x0
    fy = y - y0
    xi = int(x0) % width
    yi = int(y0) % height
    xi1 = (xi + 1) % width
    yi1 = (yi + 1) % height
    try:
        r0 = rows[yi]
        r1 = rows[yi1]
        t00 = r0[xi]
        t10 = r0[xi1]
        t01 = r1[xi]
        t11 = r1[xi1]
        if type(t00) is not float:
            t00 = float(t00)
        if type(t10) is not float:
            t10 = float(t10)
        if type(t01) is not float:
            t01 = float(t01)
        if type(t11) is not float:
            t11 = float(t11)
    except (TypeError, ValueError):
        raise ValueError("纹理元素必须是实数") from None
    except IndexError:
        raise ValueError("纹理必须是矩形二维表") from None
    if not (math.isfinite(t00) and math.isfinite(t10)
            and math.isfinite(t01) and math.isfinite(t11)):
        raise ValueError("纹理元素必须是有限数")
    # 预先展开的双线性插值：先沿 u 插值，再沿 v 插值。
    a = t00 + fx * (t10 - t00)
    b = t01 + fx * (t11 - t01)
    return a + fy * (b - a)


def _bilinear_grad(rows, height, width, u, v):
    """周期二维表的双线性采样对 ``(u, v)`` 的解析偏导数。"""
    x = u * width
    y = v * height
    x0 = math.floor(x)
    y0 = math.floor(y)
    fx = x - x0
    fy = y - y0
    xi = int(x0) % width
    yi = int(y0) % height
    xi1 = (xi + 1) % width
    yi1 = (yi + 1) % height
    try:
        r0 = rows[yi]
        r1 = rows[yi1]
        t00 = r0[xi]
        t10 = r0[xi1]
        t01 = r1[xi]
        t11 = r1[xi1]
        if type(t00) is not float:
            t00 = float(t00)
        if type(t10) is not float:
            t10 = float(t10)
        if type(t01) is not float:
            t01 = float(t01)
        if type(t11) is not float:
            t11 = float(t11)
    except (TypeError, ValueError):
        raise ValueError("纹理元素必须是实数") from None
    except IndexError:
        raise ValueError("纹理必须是矩形二维表") from None
    if not (math.isfinite(t00) and math.isfinite(t10)
            and math.isfinite(t01) and math.isfinite(t11)):
        raise ValueError("纹理元素必须是有限数")
    du = width * ((t10 - t00) + fy * ((t11 - t01) - (t10 - t00)))
    dv = height * ((t01 - t00) + fx * ((t11 - t10) - (t01 - t00)))
    return du, dv


class Triplanar:
    """三平面映射采样器。"""

    __slots__ = ("sharpness", "_p", "_tex_shape")

    def __init__(self, sharpness):
        """构造；``sharpness`` 必须是有限正数（法线幂次）。"""
        try:
            p = float(sharpness)
        except (TypeError, ValueError):
            raise ValueError("sharpness 必须是有限正数") from None
        if not math.isfinite(p) or p <= 0.0:
            raise ValueError("sharpness 必须是有限正数")
        self.sharpness = p
        self._p = p
        self._tex_shape = {}

    def _shape(self, tex):
        """返回 ``(rows, height, width)``；按对象身份缓存结构校验结果。

        首次见到某个网格时做完整结构校验；之后的同对象调用直接命中缓存，
        避免每次采样都重新走一遍行/列结构检查。数值仍按调用时的实际数据
        读取（见 :func:`_bilinear`），因此就地修改纹素内容不会被陈旧副本
        掩盖。

        缓存只保留最近 4 个网格；超过时整体清空。缓存键是 ``id`` 但每次
        命中都做身份比对，因此对象被回收、``id`` 被复用也不会取到陈旧项。
        """
        key = id(tex)
        entry = self._tex_shape.get(key)
        if entry is not None and entry[0] is tex:
            return entry[1], entry[2], entry[3]
        rows, height, width = _grid_rows(tex)
        if len(self._tex_shape) >= 4:
            self._tex_shape.clear()
        self._tex_shape[key] = (tex, rows, height, width)
        return rows, height, width

    # ------------------------------------------------------------------
    # 权重
    # ------------------------------------------------------------------
    def weights(self, normal):
        """返回三个轴的混合权重 ``(wx, wy, wz)``。

        按 ``|n_k|^sharpness`` 归一化分配；权重之和为 1，轴对齐法线精
        确退化为对应的单平面。零法线抛 :class:`ZeroNormalError`（可与其他
        参数错误区分）；NaN/Inf 抛 :class:`InvalidNormalError`。
        """
        nx, ny, nz = _as_finite_triple(normal, "normal", InvalidNormalError)
        ax = abs(nx)
        ay = abs(ny)
        az = abs(nz)
        # 用最大分量做尺度归一化：归一化是齐次的，除以最大分量不改变最终的
        # 权重，却能把各分量限制在 [0, 1]，避免极大/极小法线在乘幂时上溢
        # 或下溢。
        scale = ax if ax > ay else ay
        if az > scale:
            scale = az
        if scale == 0.0:
            raise ZeroNormalError("零法线无法计算三平面权重")
        ax /= scale
        ay /= scale
        az /= scale
        # 分量均 <= 1，正幂不会上溢；零分量幂恰为 0，保证轴对齐精确退化。
        p = self._p
        wx = ax ** p
        wy = ay ** p
        wz = az ** p
        total = wx + wy + wz
        # 三个非负幂之和严格为正：轴对齐时至少有一个分量为 1。
        return (wx / total, wy / total, wz / total)

    def concentration(self, normal):
        """返回最大权重（集中度），随 ``sharpness`` 单调不减。"""
        return max(self.weights(normal))

    # ------------------------------------------------------------------
    # 采样
    # ------------------------------------------------------------------
    def sample(self, pos, normal, tex):
        """按三平面混合采样纹理，返回 ``float``。

        权重为 0 的平面不会被调用/读取，因此轴对齐法线的结果与单平面采样
        逐位一致。
        """
        px, py, pz = _as_finite_triple(pos, "pos")
        w0, w1, w2 = self.weights(normal)
        if callable(tex):
            value = 0.0
            if w0:
                value += w0 * float(tex(py, pz))
            if w1:
                value += w1 * float(tex(px, pz))
            if w2:
                value += w2 * float(tex(px, py))
            return value

        rows, height, width = self._shape(tex)
        value = 0.0
        if w0:
            value += w0 * _bilinear(rows, height, width, py, pz)
        if w1:
            value += w1 * _bilinear(rows, height, width, px, pz)
        if w2:
            value += w2 * _bilinear(rows, height, width, px, py)
        return value

    def sample_planes(self, pos, normal, tex):
        """返回每个平面单独的采样值 ``(v_x, v_y, v_z)``（不做加权）。"""
        px, py, pz = _as_finite_triple(pos, "pos")
        # 仍然校验法线，保持错误语义与 sample 一致。
        self.weights(normal)
        if callable(tex):
            return (float(tex(py, pz)),
                    float(tex(px, pz)),
                    float(tex(px, py)))
        rows, height, width = self._shape(tex)
        return (_bilinear(rows, height, width, py, pz),
                _bilinear(rows, height, width, px, pz),
                _bilinear(rows, height, width, px, py))

    # ------------------------------------------------------------------
    # 切空间 Jacobian 修正后的解析梯度
    # ------------------------------------------------------------------
    def gradient(self, pos, normal, tex):
        """返回采样结果对位置 ``pos`` 的解析梯度 ``(df/dx, df/dy, df/dz)``。

        每个平面先在切空间中得到纹理梯度 ``(∂T/∂u, ∂T/∂v)``，再用该平面
        投影 Jacobian 的转置 ``J_k^T`` 拉回世界空间，最后按权重相加。
        对双线性纹素内部与 :meth:`sample` 的中心差分一致（≤1e-9）。
        """
        px, py, pz = _as_finite_triple(pos, "pos")
        w0, w1, w2 = self.weights(normal)
        gx = gy = gz = 0.0

        if callable(tex):
            call = tex
            if w0:
                du, dv = _callable_grad(call, py, pz)
                gy += w0 * du
                gz += w0 * dv
            if w1:
                du, dv = _callable_grad(call, px, pz)
                gx += w1 * du
                gz += w1 * dv
            if w2:
                du, dv = _callable_grad(call, px, py)
                gx += w2 * du
                gy += w2 * dv
            return (gx, gy, gz)

        rows, height, width = self._shape(tex)
        if w0:
            du, dv = _bilinear_grad(rows, height, width, py, pz)
            gy += w0 * du
            gz += w0 * dv
        if w1:
            du, dv = _bilinear_grad(rows, height, width, px, pz)
            gx += w1 * du
            gz += w1 * dv
        if w2:
            du, dv = _bilinear_grad(rows, height, width, px, py)
            gx += w2 * du
            gy += w2 * dv
        return (gx, gy, gz)

    # 兼容常见命名
    grad = gradient
    sample_gradient = gradient

    def jacobian(self, pos, normal, tex):
        """返回三个平面投影 Jacobian 乘以权重的 3x2 矩阵列表。

        每个矩阵把切空间纹理梯度 ``(∂T/∂u, ∂T/∂v)`` 拉回世界空间；
        三项之和即 :meth:`gradient` 使用的总 Jacobian。
        """
        _as_finite_triple(pos, "pos")
        w0, w1, w2 = self.weights(normal)
        # J_x = [e_y, e_z], J_y = [e_x, e_z], J_z = [e_x, e_y]
        m_x = ((0.0, 0.0), (w0, 0.0), (0.0, w0))
        m_y = ((w1, 0.0), (0.0, 0.0), (0.0, w1))
        m_z = ((w2, 0.0), (0.0, w2), (0.0, 0.0))
        return (m_x, m_y, m_z)


def _callable_grad(call, u, v):
    """可调用纹理的数值偏导（中心差分）。

    步长取 ``1e-5``：对典型光滑纹理，截断误差约 ``h^2``、舍入误差约
    ``eps/h``，两者在此步长下均远小于 ``1e-9``。
    """
    h = 1e-5
    du = (float(call(u + h, v)) - float(call(u - h, v))) / (2.0 * h)
    dv = (float(call(u, v + h)) - float(call(u, v - h))) / (2.0 * h)
    return du, dv


__all__ = ["Triplanar", "ZeroNormalError", "InvalidNormalError"]
