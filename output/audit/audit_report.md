# RDD2022 第一阶段数据复核报告

- 生成时间：2026-12-07 22:44:48
- 数据目录：`C:\Users\19081\Desktop\RDD2022`

## 1. 压缩包 SHA256 校验

- 未找到压缩包（`--zip` 不存在），跳过哈希校验；本次仅为解压目录，SHA256 无法复核。

## 2. 目录结构检查

- 文件总数：54889（预期 54809）
- 图片（JPG/PNG）：27397（预期 27395）
- 标签（TXT）：27395（预期 27395）
- 其他文件：97（预期 19）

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
- 缺失标签（有图无 TXT）：2（其中数据集样本 0 个；横幅/海报展示图 2 个，非样本）
- 孤儿标签（有 TXT 无图）：0

- metadata.jsonl 条目总数：38385（README 参考 38,385）
- metadata 中磁盘上存在对应图片：27395
- metadata 有记录但磁盘缺图：10990（README 全量 38,385；缺图主要为 Norway、Czech Republic）

**缺失标签示例（最多列 20 个）：**
- demo_banner_poster
- rdd2022_banner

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
| 合计 | — | 46851（任务说明预期 46851；README 参考 59167） |

### 按子集统计（对照 README 参考值）

| 子集 | 图片数 | 标签数 | 标注框 | 空标注 | README 图片 | README 框 |
|---|---|---|---|---|---|---|
| train | 19199 | 19199 | 32944 | 4007 | 26869 | 41667 |
| valid | 4071 | 4071 | 6942 | 893 | 5758 | 8776 |
| test | 4125 | 4125 | 6965 | 911 | 5758 | 8724 |

## 6. 各国家/地区图片与类别分布

| 国家/地区 | 图片数 | 空标注 | D00 | D10 | D20 | D40 |
|---|---|---|---|---|---|---|
| China | 4378 | 0 | 4104 | 2359 | 934 | 1049 |
| India | 7706 | 4598 | 1555 | 68 | 2021 | 1372 |
| Japan | 10506 | 1085 | 4049 | 3979 | 6198 | 8284 |
| United States | 4805 | 0 | 6750 | 3295 | 834 | 0 |

## 7. 随机抽样 300 张分辨率分布

- 抽样数量：300；成功读取分辨率：300

| 分辨率 (宽×高) | 数量 |
|---|---|
| 600×600 | 116 |
| 720×720 | 73 |
| 640×640 | 60 |
| 512×512 | 48 |
| 540×540 | 3 |

## 8. README、来源与许可信息

### 已确认信息（摘自 README.md）

- 社区镜像：Hugging Face `dronefreak/RDD2022`（4-Class YOLO Export，非官方发布）
- 官方仓库：https://github.com/sekilab/RoadDamageDetector
- 论文：arXiv:2209.08538（Arya, Maeda, Ghosh, Toshniwal, Sekimoto, 2022）
- 许可：CC BY-SA 4.0（署名-相同方式共享，商用/非商用均可，衍生作品须同许可）
- 竞赛：CRDDC'2022（Crowdsensing-based Road Damage Detection Challenge）
- 覆盖国家/地区：Japan、India、Czech Republic、Norway、United States、China（含 Drone / MotorBike 两子集）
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

共 97 个（任务说明预期 19；差异主要来自 `.cache` 下载缓存）。

### 9.1 静态文件（README / 配置 / 横幅 / 元数据树）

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

### 9.3 `.cache` Hugging Face 下载缓存（80 个，可清理，不属样本）

- 类型汇总：.metadata 61 个，.incomplete 8 个，.lock 8 个，(无扩展名) 1 个，.TAG 1 个，.json 1 个
- 含 `.metadata`（下载元信息）、`.lock`（下载锁）、`.incomplete`（未完成下载，0 字节）、CACHEDIR.TAG、trees 树缓存 json 等。

| 项目 | 实际 | 预期/参考 | 是否一致 |
|---|---|---|---|
| 文件总数（任务说明） | 54889 | 54809 | ❌ 不一致 |
| 图片数（任务说明，含 2 张展示横幅） | 27397 | 27395 | ❌ 不一致 |
| 标签数（任务说明） | 27395 | 27395 | ✅ 一致 |
| 其他文件数（任务说明，含 .cache 缓存） | 97 | 19 | ❌ 不一致 |
| 标注框总数（任务说明预期） | 46851 | 46851 | ✅ 一致 |
| 空标注图片（任务说明预期） | 5811 | 5811 | ✅ 一致 |
| 图片数（README 参考 38,385） | 27397 | 38385 | ❌ 不一致 |
| 标注框总数（README 参考 59,167） | 46851 | 59167 | ❌ 不一致 |
| 缺失标签数（数据集样本） | 0 | 0 | ✅ 一致 |
| 孤儿标签数 | 0 | 0 | ✅ 一致 |
| 合法性错误文件数 | 0 | 0 | ✅ 一致 |
| metadata 有记录但磁盘缺图 | 10990 | 0 | ❌ 不一致 |

### 子集对照 README

| 子集 | 实际图片 | README 图片 | 实际框 | README 框 |
|---|---|---|---|---|
| train | 19199 | 26869 | 32944 | 41667 |
| valid | 4071 | 5758 | 6942 | 8776 |
| test | 4125 | 5758 | 6965 | 8724 |

## 11. 最终结论与问题

**硬不一致 3 项：**

1. 未提供压缩包，SHA256 无法校验
2. 缺失标签 2 个
3. metadata 有记录但磁盘缺图：实际 10990，预期 0

**有解释、待人工确认的差异 6 项：**

1. 2 个无标签图片为仓库横幅/海报展示图（rdd2022_banner、demo_banner_poster），非数据集样本，样本缺失标签为 0
2. 文件总数（任务说明）：实际 54889，预期 54809
3. 图片数（任务说明，含 2 张展示横幅）：实际 27397，预期 27395
4. 其他文件数（任务说明，含 .cache 缓存）：实际 97，预期 19
5. 图片数（README 参考 38,385）：实际 27397，README参考 38385
6. 标注框总数（README 参考 59,167）：实际 46851，README参考 59167

### 复核判定

- **样本标签质量合格**：27,395 个标签全部通过合法性校验，无孤儿标签；四类标注框 46,851、空标注 5,811，与任务说明预期完全一致。
- **数据不完整（需重点确认）**：磁盘实有图片 27,395 张，而 metadata.jsonl 记录 38,385 条，缺图 10,990 张；缺图集中在 Norway（8,161）与 Czech Republic（2,829），磁盘上无任何对应文件。按子集看，train/valid/test 图片与框数均少于 README 参考值。
- **`.cache` 为下载缓存**：80 个缓存文件（含 8 个 0 字节 `.incomplete` 未完成下载）解释了文件总数/其他文件数与预期 19 的差异；按任务说明本阶段不删除，留待确认后清理。
- **SHA256 无法校验**：未提供 `RDD2022.zip` 压缩包，仅有解压目录。

> 按任务要求：任何不一致都必须如实记录并停止，不得自行修改原始数据或调整统计结果。需负责人确认：缺图是否为下载不完整、是否需要重新拉取；确认前不进入第二阶段划分/清洗。
