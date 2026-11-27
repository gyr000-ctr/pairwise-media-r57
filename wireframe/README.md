# wireframe

## 题面（可直接粘贴）

线框生成与深度偏移。约束：每个三角形生成 3 条边且共享边去重（去重后边数 = 3F - E_shared）；线框顶点沿法线外移以避免 z-fighting，外移量与世界尺度线性（≤1e-9）；边列表索引有效且无重复；1 万三角形不超过 400 ms；非法偏移与非法网格可区分报错。 工作目录为仓库内的 wireframe/。 验收：cd wireframe && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd wireframe && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
