# RDD2022 第一阶段数据复核报告

- 生成时间：2026-12-07 23:57:49
- 数据目录：`D:\study\AI\RoadDamageProject\dataset\public\RDD2022`
- 复核阶段：第一阶段（仅复核，不划分、不去重、不改标签）

## 1. 压缩包 SHA256 校验

- 本次收到的是解压后的目录，不是 `.zip` 压缩包；**经负责人确认：SHA256 不影响数据，忽略此项。**

## 2. 目录结构检查

- 文件总数：54809（预期 54809）
- 样本图片（JPG/PNG，剔除横幅/海报）：27395（预期 27395）
- 标签（TXT）：27395（预期 27395）
- 其他文件：17（预期 19）
- 另有仓库横幅/海报展示图 2 张，非数据集样本，不计入样本口径。

### data.yaml 内容

```yaml
path: .
train: images/train
val: images/valid
test: images/test
nc: 4
names:
  0: longitudinal_crack
  1: transverse_crack
  2: alligator_crack
  3: pothole
```

## 3. 图片与标签逐文件匹配

- 匹配成功：27395
- 缺失标签（有图无 TXT）：0（其中数据集样本 0 个；横幅/海报展示图 0 个，非样本）
- 孤儿标签（有 TXT 无图）：0

- metadata.jsonl 条目总数：38385（镜像导出时全量记录，删国家后未同步更新）
- metadata 中磁盘上存在对应图片：27395
- metadata 有记录但磁盘无图：10990（即已按计划删除的 Norway 8,161 + Czech Republic 2,829；**经确认非数据丢失，完整性以磁盘实际文件为准**）

## 4. 标签合法性检查

- 参与校验标签：27395
- 存在合法性错误的标签文件：0
- 空标注图片：5811（预期 5811）

## 5. 四类标注框统计

| 类别 ID | 类别名称 | 框数量 |
|---|---|---|
| 0 | D00 纵向裂缝 | 16458 |
| 1 | D10 横向裂缝 | 9701 |
| 2 | D20 龟裂 | 9987 |
| 3 | D40 坑槽 | 10705 |
| 合计 | — | 46851（复核预期 46851） |

### 现有子集分布（供参考；第二阶段将全部重划，不沿用现有 train/valid/test 与 README 旧值）

| 子集 | 图片数 | 标签数 | 标注框 | 空标注 |
|---|---|---|---|---|
| train | 19199 | 19199 | 32944 | 4007 |
| valid | 4071 | 4071 | 6942 | 893 |
| test | 4125 | 4125 | 6965 | 911 |

## 6. 各国家/地区图片与类别分布（磁盘实际保留子集）

保留子集（经复核确认）：Japan, India, United States, China_Drone, China_MotorBike；Norway、Czech Republic 已按计划删除。

| 国家/地区 | 图片数 | 空标注 | D00 | D10 | D20 | D40 |
|---|---|---|---|---|---|---|
| Japan | 10506 | 1085 | 4049 | 3979 | 6198 | 8284 |
| India | 7706 | 4598 | 1555 | 68 | 2021 | 1372 |
| United States | 4805 | 24 | 6750 | 3295 | 834 | 0 |
| China_Drone | 2401 | 43 | 1426 | 1263 | 293 | 772 |
| China_MotorBike | 1977 | 61 | 2678 | 1096 | 641 | 277 |

## 7. 随机抽样 300 张分辨率分布

- 抽样数量：300；成功读取分辨率：300

| 分辨率 (宽×高) | 数量 |
|---|---|
| 600×600 | 107 |
| 720×720 | 91 |
| 640×640 | 53 |
| 512×512 | 47 |
| 1024×1024 | 1 |
| 540×540 | 1 |

## 8. README、来源与许可信息

### 已确认信息（摘自 README.md）

- 社区镜像：Hugging Face `dronefreak/RDD2022`（4-Class YOLO Export，非官方发布）
- 官方仓库：https://github.com/sekilab/RoadDamageDetector
- 论文：arXiv:2209.08538（Arya, Maeda, Ghosh, Toshniwal, Sekimoto, 2022）
- 许可：CC BY-SA 4.0（署名-相同方式共享，商用/非商用均可，衍生作品须同许可）
- 竞赛：CRDDC'2022（Crowdsensing-based Road Damage Detection Challenge）
- README 原始覆盖六国（含 Czech Republic、Norway）；本数据集已按计划删除这两国，仅保留 Japan、India、United States、China_Drone、China_MotorBike
- 版本 / 可确认下载日期：README 未标注 commit 与下载日期，需人工记录本地获取日期（2026-12-07）

### README 摘录

```
---
language:
- en
license: cc-by-sa-4.0
pretty_name: RDD2022 Multi-National Road Damage Detection Dataset (4-Class YOLO Export)
task_categories:
- object-detection
tags:
- object-detection
- road-damage
- pavement-distress
- infrastructure
- autonomous-driving
- crowdsensing
- computer-vision
- ultralytics
- yolo
size_categories:
- 10K<n<100K
configs:
- config_name: default
  data_files:
  - split: train
    path:
    - data/images/train/shard_000/*.jpg
    - data/images/train/shard_001/*.jpg
    - data/images/train/shard_002/*.jpg
    - data/images/train/shard_003/*.jpg
    - data/images/train/shard_004/*.jpg
    - data/images/train/shard_005/*.jpg
    - data/images/train/shard_006/*.jpg
    - data/images/train/shard_007/*.jpg
    - data/images/train/shard_008/*.jpg
    - data/images/train/shard_000/metadata.jsonl
    - data/images/train/shard_001/metadata.jsonl
    - data/images/train/shard_002/metadata.jsonl
    - data/images/train/shard_003/metadata.jsonl
    - data/images/train/shard_004/metadata.jsonl
    - data/images/train/shard_005/metadata.jsonl
    - data/images/train/shard_006/metadata.jsonl
    - data/images/train/shard_007/metadata.jsonl
    - data/images/train/shard_008/metadata.jsonl
  - split: validation
    path:
    - data/images/valid/shard_000/*.jpg
    - data/images/valid/shard_001/*.jpg
    - data/images/valid/shard_000/metadata.jsonl
    - data/images/valid/shard_001/metadata.jsonl
  - split: test
    path:
    - data/images/test/shard_000/*.jpg
    - data/images/test/shard_001/*.jpg
    - data/images/test/shard_000/metadata.jsonl
    - data/images/test/shard_001/metadata.jsonl
---

<h1 align="center">RDD2022: Multi-National Road Damage Detection Dataset (4-Class YOLO Export)</h1>

<p align="center"><video controls autoplay loop muted playsinline width="900" poster="https://huggingface.co/datasets/dronefreak/RDD2022/resolve/main/assets/demo_banner_poster.jpg" src="https://huggingface.co/datasets/dronefreak/RDD2022/resolve/main/assets/demo_banner.mp4"><img src="https://huggingface.co/datasets/dronefreak/RDD2022/resolve/main/assets/demo_banner_poster.jpg" alt="RDD2022 object detection ground truth: images with and without their boxes" width="900"></video></p>

![Task](https://img.shields.io/badge/Task-Object%20Detection-blue?style=flat-square)
![Dataset](https://img.shields.io/badge/Dataset-RDD2022-0aa1a7?style=flat-square)
![Format](https://img.shields.io/badge/Format-YOLO%20Compatible-orange?style=flat-square)
![Classes](https://img.shields.io/badge/Classes-4-success?style=flat-square)
![Splits](https://img.shields.io/badge/Splits-Train%20%7C%20Val%20%7C%20Test-blueviolet?style=flat-square)
![License](https://img.shields.io/badge/License-CC%20BY--SA%204.0-lightgrey?style=flat-square)

> **Unofficial redistribution of the RDD2022 multi-national road-damage dataset, reduced to the 4-class CRDDC2022 taxonomy and reformatted into a standardized YOLO-compatible directory layout, under the original CC BY-SA 4.0 license.**

## Dataset Description

- **Homepage:** https://github.com/sekilab/RoadDamageDetector
- **Repository:** https://github.com/sekilab/RoadDamageDetector
- **Paper:** https://arxiv.org/abs/2209.08538
- **Leaderboard:** https://crddc2022.sekilab.global/leaderboard/

## Disclaimer

This repository is **not** an official release of the RDD2022 dataset.

RDD2022 was created by Deeksha Arya, Hiroya Maeda, Sanjay Kumar Ghosh, Durga Toshniwal, and Yoshihide Sekimoto (University of Tokyo and collaborators), and released as part of the **Crowdsensing-based Road Damage Detection Challenge (CRDDC'2022)**. The original authors and contributing institutions retain all copyright and intellectual property rights. This repository does **not** claim ownership of any images, annotations, or metadata.

This repository exists for two purposes:

1. To reorganize the dataset into a standardized YOLO/Ultralytics-compatible directory structure, with the six national subsets merged into a single train/val/test split.

```

## 9. 非图片非标签文件清单

共 17 个（任务说明预期 19；差额 2 个为计入图片的横幅/海报展示图）。

### 9.1 静态文件（README / 配置 / 演示资源）

| # | 相对路径 | 大小(字节) | 说明 |
|---|---|---|---|
| 1 | .gitattributes | 2504 | Git LFS 属性配置 |
| 2 | README.md | 12356 | 数据集说明、来源、许可、论文引用 |
| 3 | assets\demo_banner.mp4 | 1060377 | 演示视频（非样本，位于 assets） |
| 4 | data\data.yaml | 157 | Ultralytics 数据集配置（4 类） |

### 9.2 metadata.jsonl（13 个，按 shard 一份）

| # | 相对路径 |
|---|---|
| 1 | data\images\test\shard_000\metadata.jsonl |
| 2 | data\images\test\shard_001\metadata.jsonl |
| 3 | data\images\train\shard_000\metadata.jsonl |
| 4 | data\images\train\shard_001\metadata.jsonl |
| 5 | data\images\train\shard_002\metadata.jsonl |
| 6 | data\images\train\shard_003\metadata.jsonl |
| 7 | data\images\train\shard_004\metadata.jsonl |
| 8 | data\images\train\shard_005\metadata.jsonl |
| 9 | data\images\train\shard_006\metadata.jsonl |
| 10 | data\images\train\shard_007\metadata.jsonl |
| 11 | data\images\train\shard_008\metadata.jsonl |
| 12 | data\images\valid\shard_000\metadata.jsonl |
| 13 | data\images\valid\shard_001\metadata.jsonl |

### 9.3 `.cache` Hugging Face 下载缓存（0 个，经确认已清理，不属样本）

- 本次复核时 `.cache` 已按确认删除，无残留缓存文件。
- 说明：任务说明预期「删除 `.cache` 后其他文件 19 个」；缓存清理后，样本口径文件总数 = 27,395 图 + 27,395 标签 + 其他文件。

### 9.4 非图片非标签文件（17 个，对应任务说明预期 19 个；其中 13 个 metadata.jsonl 在第二阶段 processed 目录不再携带）

| # | 相对路径 | 大小(字节) | 说明 |
|---|---|---|---|
| 1 | .gitattributes | 2504 | Git LFS 属性配置 |
| 2 | README.md | 12356 | 数据集说明、来源、许可、论文引用 |
| 3 | assets\demo_banner.mp4 | 1060377 | 演示视频（非样本，位于 assets） |
| 4 | data\data.yaml | 157 | Ultralytics 数据集配置（4 类） |
| 5 | data\images\test\shard_000\metadata.jsonl | 525424 | metadata 描述文件 |
| 6 | data\images\test\shard_001\metadata.jsonl | 570481 | metadata 描述文件 |
| 7 | data\images\train\shard_000\metadata.jsonl | 650501 | metadata 描述文件 |
| 8 | data\images\train\shard_001\metadata.jsonl | 444913 | metadata 描述文件 |
| 9 | data\images\train\shard_002\metadata.jsonl | 430916 | metadata 描述文件 |
| 10 | data\images\train\shard_003\metadata.jsonl | 533162 | metadata 描述文件 |
| 11 | data\images\train\shard_004\metadata.jsonl | 623243 | metadata 描述文件 |
| 12 | data\images\train\shard_005\metadata.jsonl | 619184 | metadata 描述文件 |
| 13 | data\images\train\shard_006\metadata.jsonl | 556148 | metadata 描述文件 |
| 14 | data\images\train\shard_007\metadata.jsonl | 586860 | metadata 描述文件 |
| 15 | data\images\train\shard_008\metadata.jsonl | 708278 | metadata 描述文件 |
| 16 | data\images\valid\shard_000\metadata.jsonl | 525935 | metadata 描述文件 |
| 17 | data\images\valid\shard_001\metadata.jsonl | 571467 | metadata 描述文件 |

## 10. 对账表（以磁盘实际文件为准；README 旧值仅作历史参考，不参与判定）

| 项目 | 实际 | 预期 | 是否一致 |
|---|---|---|---|
| 样本图片数 | 27395 | 27395 | ✅ 一致 |
| 标签数 | 27395 | 27395 | ✅ 一致 |
| 标注框总数 | 46851 | 46851 | ✅ 一致 |
| 空标注图片 | 5811 | 5811 | ✅ 一致 |
| 数据集样本缺失标签 | 0 | 0 | ✅ 一致 |
| 孤儿标签数 | 0 | 0 | ✅ 一致 |
| 合法性错误文件数 | 0 | 0 | ✅ 一致 |
| 其他文件数（剔除 .cache 与报告自身） | 17 | 19 | ❌ 不一致 |
| 数据集文件总数（样本口径，含 2 张横幅） | 54809 | 54809 | ✅ 一致 |

### 历史参考（删国家 / 旧划分前的 README 数值，不参与对账）

| 项目 | 磁盘实际 | README 旧值 | 说明 |
|---|---|---|---|
| 图片总数 | 27395 | 38385 | 旧值含已删除的 Norway/Czech |
| 标注框总数 | 46851 | 59167 | 旧值为删国家前统计 |

## 11. 最终结论与问题

**已解释 / 口径说明 4 项：**

1. 2 张横幅/海报展示图（rdd2022_banner.jpg、demo_banner_poster.jpg）非数据集样本，无对应标签；样本缺失标签为 0
2. metadata 记录 38385 条为删国家前全量元数据，删图后不同步更新，不能作为完整性依据；磁盘无图 10990 张 = Norway 8,161 + Czech Republic 2,829，系主动删除
3. 其他文件数（剔除 .cache 与报告自身）：实际 17，预期 19
4. 其他文件 17 个 vs 预期 19：README、data.yaml、.gitattributes、demo_banner.mp4 + 13 个 metadata.jsonl；口径差异为 2 张横幅/海报图片（已计入图片），metadata.jsonl 在第二阶段 processed 目录不再携带

### 复核判定

- ✅ **复核通过**：样本标签质量合格，27,395 个标签全部通过合法性校验，无孤儿标签、无缺失样本标签；四类标注框 46,851、空标注 5,811，与预期完全一致。
- **关于 10,990 张「缺图」**：经负责人确认为交接前按计划主动删除的 Norway 8,161 + Czech Republic 2,829，8,161 + 2,829 = 10,990，数字吻合，其余 27,395 张一张未少，**不是下载缺失，无需重新下载**。
- **metadata.jsonl** 是镜像导出时的全量记录，删国家后不会同步更新，不能作为完整性依据；完整性以磁盘实际文件为准。第二阶段 `processed` 目录不要带 `metadata.jsonl`。
- **现有 train/valid/test 数量不沿用、不与 README 旧值对比**，第二阶段将按 27,395 张全部重划。
- **`.cache` 为 Hugging Face 下载缓存**，经确认已删除；清理后文件总数 54,809（27,397 图含 2 张横幅 + 27,395 标签 + 17 其他）。
- **SHA256**：收到的是解压目录而非 zip，经确认不影响数据，忽略此项。

> 复核结论：数据没有缺失。确认无误后进入第二阶段：重新划分 train/val/test（train+val+test=27,395），国家、四类框数、空标注比例按新划分重新统计，不再引用删国家前的旧数字。
