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

## 换到 GPU 电脑怎么跑

### 第一步：把这台机器上的东西拷过去

需要拷两样，总共约 2.1 GB：

| 内容 | 本机路径 | 说明 |
|---|---|---|
| 代码 | `D:\人工智能\Road-Damage-Detection` | 整个文件夹，含 `.git` 和 `scripts/` |
| 数据 | `D:\人工智能\processed` | 整个文件夹，1.91 GB |

用 U 盘或网盘直接复制即可（推荐打包成 zip 传输，避免小文件逐个拷贝变慢）：

```powershell
Compress-Archive -Path "D:\人工智能\processed" -DestinationPath "D:\rdd_data.zip"
Compress-Archive -Path "D:\人工智能\Road-Damage-Detection" -DestinationPath "D:\rdd_code.zip"
```

### 第二步：在 GPU 电脑上一键装环境

```powershell
cd <代码所在目录>\Road-Damage-Detection

# 默认走 pytorch 官方源；国内太慢就加 -UseMirror 走 SJTU 镜像
powershell -ExecutionPolicy Bypass -File scripts\setup_gpu.ps1
powershell -ExecutionPolicy Bypass -File scripts\setup_gpu.ps1 -UseMirror
```

脚本会自动做 5 件事：查 Python → 查 nvidia-smi → 装 CUDA 版 torch → 装 ultralytics → 跑 `check_env.py` 自检。CUDA 12.1 环境固定为 `torch 2.5.1+cu121`、`torchvision 0.20.1+cu121` 和 `torchaudio 2.5.1+cu121`，避免双索引误装 CPU 版。

### 第三步：自检

```powershell
python scripts\check_env.py --data <数据目录>\processed\data.yaml
```

输出里会告诉你：显卡型号、显存大小、**推荐的 batch 值**、数据集图片/标签数量是否匹配。全部 OK 再开训，避免白跑一晚。

### 第四步：训练

```powershell
# 先冒烟测试（2 epoch，确认流程通）
python scripts\smoke_test.py --data <数据目录>\processed\data.yaml

# 正式训练，--device 0 表示第一块 GPU
python scripts\train_yolov8.py --data <数据目录>\processed\data.yaml --epochs 100 --batch 16 --imgsz 640 --device 0 --patience 20 --name yolov8n_rdd2022_gpu
```

> `--batch` 按 `check_env.py` 的建议填：显存 <6GB 用 8，6~10GB 用 16，≥10GB 用 32。
> 训练产物在 `runs/train/<run_name>/`，**把整个目录拷回本机**即可（不要提交 Git）。

### 参考：不同显卡的耗时（yolov8n @640，21330 张训练图）

| 硬件 | 单 epoch | 100 epoch |
|---|---|---|
| i5-13500H（纯 CPU） | 约 30 分钟 | 约 50 小时 |
| GTX 1650 4GB | 约 4 分钟 | 约 7 小时 |
| RTX 3060 笔记本 6GB | 约 2 分钟 | 约 3.5 小时 |
| RTX 4060 笔记本 8GB | 约 1.5 分钟 | 约 2.5 小时 |
| RTX 4090 | 约 45 秒 | 约 1.2 小时 |

## 基线模型与实验口径

YOLOv8n 是单阶段目标检测模型，将病害定位与分类合并为一次前向推理。主干网络通过跨阶段部分连接和 C2f 模块提取多尺度特征，SPPF 扩大感受野，颈部特征融合兼顾裂缝细节与较大病害区域，检测头在三个尺度上输出边界框和四类概率。模型采用无锚框预测，训练损失由边界框回归、分类和 Distribution Focal Loss 组成。

本基线使用 COCO 预训练的 `yolov8n.pt` 迁移到 RDD2022 四类病害，只训练成员2冻结的数据划分，不引入成员1负责的优化实验。默认输入为 640、随机种子为 42，正式实验使用 SGD、初始学习率 0.01、余弦退火、最后 10 轮关闭 mosaic，并记录每轮验证结果。Precision、Recall、mAP50 和 mAP50-95 均由同一 `best.pt` 在固定测试集上计算；检测样例与错误分析不得改用其他权重或数据划分。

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

## 独立评估与错误分析

训练完成后可直接评估保存的 `best.pt`，无需重新训练。以下命令会在该次运行的 `test/` 子目录保存测试指标、混淆矩阵、PR 曲线、检测效果图及漏检/误检案例：

```powershell
python scripts/evaluate_yolov8.py --weights runs/train/yolov8n_rdd2022/weights/best.pt --data D:/人工智能/processed/processed/data.yaml --split test --imgsz 640 --batch 16 --device 0 --output runs/train/yolov8n_rdd2022/test
```

mAP 使用 0.001 置信度和 0.7 NMS IoU；逐图错误分析默认使用 0.25 置信度，并以 0.5 IoU 对同类别的预测框和真实框进行最大基数一对一匹配。可通过 `--conf`、`--iou`、`--samples` 和 `--errors` 调整案例分析。`error_analysis.json` 记录所有案例，图片仅保存错误数量最多的前 N 个案例。

## 实验结果（YOLOv8n 正式基线）

### 运行环境与配置

| 项目 | 值 |
|---|---|
| GPU | NVIDIA GeForce RTX 4060 Laptop GPU，8 GB |
| 环境 | torch 2.5.1+cu121 / ultralytics 8.4.230 / Python 3.11 |
| 训练集 / 验证集 / 测试集 | 21330 / 3036 / 3027 |
| 轮数 | 100（未触发早停） |
| 输入尺寸 / batch | 640 / 16 |
| 优化器 / 初始学习率 | SGD / 0.01，余弦退火 |
| 随机种子 | 42 |
| 总训练时长 | 3.83 小时（约 2.3 分钟/轮） |

最佳权重出现在第 99 轮（验证集 mAP50-95 = 0.3832），以下测试指标均由该 `best.pt` 在固定测试集上计算。

### 测试集总体指标

| Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|
| 0.6966 | 0.6368 | 0.6846 | 0.3828 |

测试集 mAP50-95（0.3828）与最佳验证轮（0.3832）基本一致，说明在该数据划分上未见明显过拟合。

### 分类别 AP

| 类别 | 含义 | AP50 | AP50-95 |
|---|---|---|---|
| D00 | 纵向裂缝 | 0.7092 | 0.4185 |
| D10 | 横向裂缝 | 0.6447 | 0.3341 |
| D20 | 龟裂 / 块状裂缝 | 0.6210 | 0.3209 |
| D40 | 坑槽 | 0.7637 | 0.4577 |

D40 坑槽的定位与分类表现最好，D20 龟裂最弱；裂缝类（D00/D10/D20）的 AP50-95 普遍低于坑槽，说明细长、边界模糊的目标在高 IoU 阈值下定位精度不足。

### 漏检与误检分析

统计口径：测试集 3027 张，置信度阈值 0.25，IoU 0.5，同类别最大基数一对一匹配。

| 项目 | 数值 |
|---|---|
| 存在错误的图片 | 1638 / 3027（54.1%） |
| 漏检总数 | 1909 |
| 误检总数 | 1462 |

| 类别 | 漏检 | 误检 |
|---|---|---|
| D00 纵向裂缝 | 727 | 578 |
| D10 横向裂缝 | 314 | 271 |
| D20 龟裂 | 483 | 250 |
| D40 坑槽 | 385 | 363 |

D00 漏检最多，D40 误检最多。主要原因是裂缝目标细长、在 640 输入下有效像素少且与路面纹理、阴影、修补痕迹相似，低置信度时容易漏检；坑槽区域纹理复杂，容易与其他病害或路面缺陷混淆而产生误检。

回归到的改进方向属于成员1的优化实验范围，本基线不做额外调优，以保证与其他成员结果的对比口径一致。

## 产物

训练输出落在 `runs/train/<run_name>/`，包含：

- `weights/best.pt`、`weights/last.pt`
- `results.csv`（每 epoch 指标）与自动曲线图（`results.png` / `loss_curve.png` 等）
- `val_batch*_pred.jpg`（验证集预测可视化）
- `train_config.json`（本次运行的完整配置快照）
- `test/test_metrics.json`（test 集精确率 / 召回率 / mAP50 / mAP50-95、per-class AP、推理耗时及环境信息）
- `test/confusion_matrix.png`、`test/BoxPR_curve.png` 等测试集图表（与训练时的验证集图表分开）
- `test/prediction_samples/`（多类别、多目标检测效果图）
- `test/error_analysis.json` 与 `test/error_cases/`（漏检 / 误检记录和可视化，绿色为漏检真实框，红色为误检预测框）

## 提交约定

- 本分支 `feature/ai-baseline` 只放基线训练脚本与说明；**不提交任何权重、runs 目录**（已由 `.gitignore` 忽略）。
- `requirements.txt`、`scripts/train_yolov8.py`、`scripts/smoke_test.py`、`scripts/evaluate_yolov8.py`、`baseline.md` 入库。
- 数据目录（`processed/processed/{images,labels}`）始终只读，不在本分支镜像。
