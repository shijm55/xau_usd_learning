# 项目说明

这是一个**学习型项目**：用户从零学习黄金现货交易（XAU/USD），同时用 Python 实现每个概念。学习路线见 `ROADMAP.md`。

## 协作方式
- 使用中文交流；先讲清概念，再写代码，代码中关键步骤加中文注释。
- 循序渐进：按 `ROADMAP.md` 阶段推进，不要跳到用户还没学到的内容。
- 每完成一个任务，在 `ROADMAP.md` 勾选对应项，并在"学习进度记录"表追加一行。
- 概念笔记写在 `notes/`，探索性分析放 `notebooks/`，稳定可复用代码沉淀到 `src/xau/`，并在 `tests/` 写测试。

## 目录结构
- `src/xau/` — 可复用模块（calc, data, indicators, risk, backtest, strategies/）
- `notebooks/` — 按阶段编号命名，如 `02_data_stats.ipynb`
- `notes/` — 每阶段的概念笔记
- `data/` — 本地数据缓存（不提交 git）
- `tests/` — pytest 测试

## 环境
- Windows，Python 3.14，虚拟环境 `.venv`
- 注意：部分库（如 MetaTrader5、TA-Lib）可能尚无 3.14 的 wheel，需要时再评估。
