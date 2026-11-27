# triplanar

## 题面（可直接粘贴）

三平面映射（含切空间修正）。约束：三轴权重和为 1（≤1e-12）且按法线幂次分配，轴对齐法线退化为单平面（≤1e-12）；必须在切空间对三个平面采样做 Jacobian 修正，修正后与解析导数 ≤1e-9；接缝处采样梯度连续（相邻差有上界）；锐度单调影响集中度；10 万次不超过 300 ms；零法线可区分报错。 工作目录为仓库内的 triplanar/。 验收：cd triplanar && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd triplanar && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
