# cloudnoise

## 题面（可直接粘贴）

分形噪声云（value noise + fBm）。约束：噪声值域 [0,1] 且格点插值连续（相邻差有上界）；fBm 各倍频幅度按解析衰减（≤1e-12），总幅度和与解析式 ≤1e-9；同种子可复现、不同种子不同；阈值化后的覆盖率与阈值近似线性（偏差 ≤10%）；10 万次采样不超过 400 ms；非法倍频数可区分报错。 工作目录为仓库内的 cloudnoise/。 验收：cd cloudnoise && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd cloudnoise && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
