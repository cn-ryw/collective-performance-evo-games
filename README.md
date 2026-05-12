# 群体决策与演化博弈 —— 论文复现框架

[![Python](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![NumPy](https://img.shields.io/badge/numpy-2.4-013243.svg)](https://numpy.org/)
[![SciPy](https://img.shields.io/badge/scipy-latest-8CAAE6.svg)](https://scipy.org/)
[![NetworkX](https://img.shields.io/badge/networkx-latest-2C3E50.svg)](https://networkx.org/)
[![Tests](https://img.shields.io/badge/tests-19%20passed-success.svg)](tests/)
[![Status](https://img.shields.io/badge/reproduction-S1%20stage-yellow.svg)](docs/assessment.md)

> [English version](README_EN.md)

复现论文 *"Collective Performance Induced by Social and Individual Learning in Any Population Structure: An Evolutionary Game Approach"*（IEEETAI 2026）的实验框架。

---

## 概览

本项目研究**社会学习**（模仿邻居）与**个体学习**（自主评估）之间的平衡如何塑造网络化群体中的集体决策。核心问题是：*群体在什么条件下能收敛到更优选项？*

采用两种互补方法：

| 方法 | 技术路线 | 产出 |
|------|---------|------|
| **解析理论** | 弱选择凝聚时间展开（τ₂, τ₃ 矩） | Figures 2–4 理论曲线 |
| **蒙特卡洛模拟** | Moran 过程 + 批次累积 | Figures 2, 4, 5 模拟曲线 |

研究三种网络拓扑：**规则环（regular ring）**、**Newman-Watts 小世界网络**、**Barabasi-Albert 无标度网络**。

## 快速开始

### 环境要求

- Python 3.12+，依赖 `numpy`, `scipy`, `networkx`, `matplotlib`
- 依赖库已内置在 `.venv_lib/` 中，无需 `pip install`

### 环境配置

```powershell
# Windows PowerShell
$env:PYTHONPATH = "E:\阮景\科研\群体决策与博弈\.venv_lib;E:\阮景\科研\群体决策与博弈\src"
$pythonExe = "C:\Users\26410\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
```

### 冒烟测试（30 秒）

```powershell
& $pythonExe scripts/run_smoke.py
```

### 运行全部测试

```powershell
& $pythonExe -m pytest tests -q
```

## 使用指南

### 1. 生成理论曲线

```powershell
& $pythonExe scripts/run_static_theory_paper.py
```

输出 `results/figure*_*_theory.csv`（Figures 2–4）。

### 2. 积累模拟批次

```powershell
# 单批次：规则网络，Figure 2，每 η 值 200 次运行
& $pythonExe scripts/run_static_simulation_batches.py `
    --network regular --figure figure2 --batch-runs 200 --batches 1

# 目标驱动：推至每 η 值 10,000 次运行
& $pythonExe scripts/run_static_until_runs.py `
    --network regular --figure figure2 --target-runs 10000
```

### 3. 重建汇总与图表

```powershell
& $pythonExe scripts/build_static_simulation_summary.py --network all --figure all
& $pythonExe scripts/render_static_paper_figures.py --network all
```

### 4. 查看进度

```powershell
& $pythonExe scripts/report_static_progress.py
```

## 项目结构

```
├── src/paper_repro/           # 核心库
│   ├── theory.py              # 弱选择凝聚理论
│   ├── dynamics.py            # 蒙特卡洛模拟引擎
│   ├── networks.py            # 网络拓扑生成
│   ├── config.py              # 参数配置（ReproParams 数据类）
│   ├── plotting.py            # 论文风格图表渲染
│   └── io_utils.py            # CSV 读写 + 缓存键
├── scripts/                   # CLI 入口脚本
│   ├── run_static_theory_paper.py
│   ├── run_static_simulation_batches.py
│   ├── run_static_until_runs.py
│   ├── build_static_simulation_summary.py
│   ├── render_static_paper_figures.py
│   └── report_static_progress.py
├── tests/                     # pytest（19 个测试）
├── results/                   # 理论 + 模拟汇总 CSV
├── figures/                   # SVG + PNG 图表
└── docs/
    ├── reproduction.md        # 详细操作指南
    └── assessment.md          # 复现评估报告
```

## 关键参数

| 参数 | 值 | 说明 |
|------|-----|------|
| `n` | 100 | 群体规模 |
| `β` | 0.001 | 选择强度 |
| `δ_A` | 11.0 | 选项 A 的收益 |
| `δ_B` | 1.0 | 选项 B 的收益 |
| `η` | 0.0–1.0 | 社会学习偏好（0=纯个体，1=纯社会） |
| 论文目标运行量/η | 1,000,000 | 达到发表质量所需样本量 |

## 复现状态

| 模块 | 状态 | 进度 |
|------|------|------|
| 理论（Figs 2–4） | :white_check_mark: 已完成 | 100% |
| 模拟（Fig 2） | :hourglass: 积累中 | ~0.3% |
| 模拟（Fig 4） | :hourglass: 积累中 | ~0.1% |
| 模拟（Fig 5） | :x: 尚未开始 | 0% |

> **当前结论**：框架算法正确，但模拟数据远未达到论文规模（需约 6600 万次运行）。详见 [`docs/assessment.md`](docs/assessment.md)。

## 技术亮点

- **对称性加速**：对规则环利用平移对称性，将 τ₃ 状态空间从 O(N³) 降至 O(N²)，使 N=100 解析可解
- **断点续跑**：批次结果以 CSV 行追加持久化，中断后可从断点恢复，无数据丢失
- **MC 误差线**：标准误差经 Delta 方法传播至 f_A 估计量，图表中以半透明带可视化
- **不可变设计**：所有参数和网络数据使用 frozen dataclass，保证线程安全

## 参考文献

Sun S, Wang X, Sanalitro D, et al. *Agile and Cooperative Aerial Manipulation of a Cable-Suspended Load*. Science Robotics, 2025.
