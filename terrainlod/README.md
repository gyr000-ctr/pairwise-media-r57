# terrainlod

## 题面（可直接粘贴）

地形 LOD（四叉树与裂缝缝合）。约束：四叉树节点按屏幕误差分割，与逐级暴力判定一致（≤1e-12）；相邻不同级节点的接缝必须缝合（缝合后顶点差 ≤1e-9）；总三角形数随距离单调不增；最大级数可配且不越界；10 万次查询不超过 500 ms；非法网格尺寸可区分报错。 工作目录为仓库内的 terrainlod/。 验收：cd terrainlod && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd terrainlod && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
