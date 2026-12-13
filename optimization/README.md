# 模型优化工程

组长（成员1）负责的 YOLOv8n 优化实验工作区。基线代码与结果由成员3 交付，本目录只放优化实验的配置、脚本和轻量结果。

## 目录

| 目录 | 用途 |
|---|---|
| `configs/` | `dataset.yaml` 数据配置副本、`baseline.yaml` 基线参数快照、各优化实验配置 |
| `scripts/` | 优化实验脚本与环境自检脚本 |
| `models/` | 自定义模型结构（本阶段为空，后续需要时再加） |
| `results/` | 指标 JSON/CSV、对比表等轻量产物，不放大图和大日志 |

## 基线

- 权重：`weights/baseline_best.pt`（来自成员3，SHA256 记录见交付报告）
- 基线指标：test mAP50 0.6846、mAP50-95 0.3828
- 参数快照：`configs/baseline.yaml`

## 环境

```powershell
.\.venv\Scripts\Activate.ps1
python optimization\scripts\check_gpu.py
```

## 约束

- 不修改成员3 的原始权重和成员2 的原始数据
- 优化实验只改一个变量，其余参数、数据划分、随机种子与基线一致
- 每个实验的配置和指标都要落盘，禁止手工填写结果
