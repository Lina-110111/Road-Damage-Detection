# AI Baseline · 成员3

基于 YOLOv8 的 RDD2022 道路病害检测基线。

## 数据

由成员2 已冻结，位于 `D:/人工智能/processed/processed/`，`data.yaml` 是正式版配置，4 类：

| idx | 简称 | 含义 |
|---|---|---|
| 0 | D00 | 纵向裂缝 |
| 1 | D10 | 横向裂缝 |
| 2 | D20 | 龟裂 / 块状裂缝 |
| 3 | D40 | 坑槽 |

划分（8:1:1，种子 20261207）：train 21330 / val 3036 / test 3027，已通过 11 项终检。

## 环境

国内网络建议全程用阿里云镜像（pytorch 官方源直连速度可能只有几 kB/s）：

```powershell
# 无 GPU 机器（Windows 上 PyPI 的 torch 本身就是 CPU 版，无需绕去 download.pytorch.org）
pip install torch torchvision torchaudio -i https://mirrors.aliyun.com/pypi/simple/ --default-timeout 600
pip install ultralytics -i https://mirrors.aliyun.com/pypi/simple/

# 其余依赖
pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
```

有 NVIDIA GPU 的机器才需要 `download.pytorch.org/whl/cu121` 等 CUDA 专用源。

## 训练

```powershell
# 冒烟测试（2 epoch，320 分辨率，几分钟跑完，验证流程）
python scripts/smoke_test.py

# 正式训练示例
python scripts/train_yolov8.py --data D:/人工智能/processed/processed/data.yaml --epochs 100 --batch 32 --imgsz 640 --device cpu --patience 20 --name yolov8n_rdd2022_cpu

# 有 GPU 时
python scripts/train_yolov8.py --data D:/人工智能/processed/processed/data.yaml --epochs 100 --batch 32 --imgsz 640 --device 0 --patience 20 --optimizer SGD --name yolov8n_rdd2022

# 断点续训
python scripts/train_yolov8.py --data D:/人工智能/processed/processed/data.yaml --name yolov8n_rdd2022 --resume
```

关键参数：`--model yolov8n.pt / yolov8s.pt / yolov8m.pt` 切换模型规模；`--device cpu / 0`；`--epochs / --batch / --imgsz / --patience / --optimizer / --lr0`。

## 产物

训练输出落在 `runs/train/<run_name>/`，包含：

- `weights/best.pt`、`weights/last.pt`
- `results.csv`（每 epoch 指标）与自动曲线图（`results.png` / `loss_curve.png` 等）
- `val_batch*_pred.jpg`（验证集预测可视化）
- `train_config.json`（本次运行的完整配置快照）
- `test_metrics.json`（训练结束后在 test 集上跑 best.pt 的结果：精确率 / 召回率 / mAP50 / mAP50-95 及 per-class AP）

## 提交约定

- 本分支 `feature/ai-baseline` 只放基线训练脚本与说明；**不提交任何权重、runs 目录**（已由 `.gitignore` 忽略）。
- `requirements.txt`、`scripts/train_yolov8.py`、`scripts/smoke_test.py`、`baseline.md` 入库。
- 数据目录（`processed/processed/{images,labels}`）始终只读，不在本分支镜像。
