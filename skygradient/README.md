# skygradient

## 题面（可直接粘贴）

天空梯度与太阳光晕。约束：天顶/地平颜色插值参数为视线仰角余弦，与解析式 ≤1e-9；太阳光晕用相位函数的幂次衰减且归一（峰值 ≤1，≤1e-12）；颜色须在线性空间混合后再回转，往返 ≤1e-6；地平线处无接缝跳变（相邻采样差有上界）；10 万次求值不超过 200 ms；非法参数可区分报错。 工作目录为仓库内的 skygradient/。 验收：cd skygradient && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd skygradient && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
