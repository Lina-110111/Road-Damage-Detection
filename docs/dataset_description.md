# RDD2022 道路病害四分类数据集说明（成员2 交付物）

> 对齐《道路病害智能检测项目_分工与技术路线》。第一阶段复核已通过；第二阶段划分完成后补全统计数值。

## 1. 数据集用途
训练 YOLO 目标检测模型，识别道路四类病害。类别编号全组统一，不得改名或调换顺序：

| class_id | class_code | 中文名称 | 英文名 |
|---|---|---|---|
| 0 | D00 | 纵向裂缝 | longitudinal_crack |
| 1 | D10 | 横向裂缝 | transverse_crack |
| 2 | D20 | 龟裂 | alligator_crack |
| 3 | D40 | 坑槽 | pothole |

后端与日志同时保留 class_id、class_code、class_name，防止类别映射错误。

## 2. 数据来源（复核已确认）
- **社区镜像（YOLO 转换版，非官方发布）**：Hugging Face `dronefreak/RDD2022`（4-Class YOLO Export）
- **官方原始数据集**：RDD2022（CRDDC'2022）
  - 官方仓库：https://github.com/sekilab/RoadDamageDetector
  - 论文：arXiv:2209.08538（Arya, Maeda, Ghosh, Toshniwal, Sekimoto, 2022）
- **许可**：CC BY-SA 4.0（署名-相同方式共享，商用/非商用均可，衍生作品须同许可）
- **本地获取日期**：2026-12-07；镜像 commit 未标注，待补
- 说明：本项目使用社区已转换的 YOLO 版本，**未自行完成 XML→YOLO 转换**；报告须区分社区镜像与官方来源。

## 3. 实际保留子集（复核确认）
保留：Japan、India、United States、China_Drone、China_MotorBike。
已按计划删除：Norway、Czech Republic（交接前主动删除，非下载缺失）。

## 4. 标签格式
YOLO 归一化格式，每行一个框：`class cx cy w h`
- `class`：0~3；`cx, cy`：中心坐标 0~1；`w, h`：宽高 0~1 且 > 0。

## 5. 第一阶段复核结论（磁盘口径）
- 样本图片：27,395；标签：27,395；标注框：46,851；空标注：5,811
- 标签合法性错误：0；孤儿标签：0；样本缺失标签：0
- 详见 `dataset/public/RDD2022/audit_report.md`

## 6. 第二阶段划分记录（已完成）
- 划分比例：train/val/test = 8:1:1；随机种子：20261207；按样本整体随机划分，图片与标签同子集（防泄漏）
- 样本总数 27,395，train+val+test = 21,916 + 2,739 + 2,740 = 27,395 ✅
- 各子集统计（详见 `output/processed/split_stats.csv`）：

| 子集 | 图片数 | 标注框 | 空标注 | D00 | D10 | D20 | D40 |
|---|---|---|---|---|---|---|---|
| train | 21,916 | 37,390 | 4,684 | 13,208 | 7,759 | 7,920 | 8,503 |
| val | 2,739 | 4,700 | 556 | 1,605 | 966 | 1,048 | 1,081 |
| test | 2,740 | 4,761 | 571 | 1,645 | 976 | 1,019 | 1,121 |
| 合计 | 27,395 | 46,851 | 5,811 | 16,458 | 9,701 | 9,987 | 10,705 |

- 空标注比例：train 21.37%、val 20.30%、test 20.84%（整体 21.21%），划分后分布基本一致。
- 输出目录 `output/processed/`：`images/{train,val,test}`、`labels/{train,val,test}`、`splits/*.txt` 清单、`data.yaml`、`split_stats.csv`；**不含 metadata.jsonl**。
- 标注抽查图：`output/stats/preview/{train,val,test}` 各 10 张，共 30 张。
- 去重记录：本阶段未做重复图检测/删除（第一阶段禁止 pHash）；如后续去重，需另行写明删除张数与剩余总数。
- 国家分布（按文件名前缀，划分前）：Japan 10,506、India 7,706、United States 4,805、China_Drone 2,401、China_MotorBike 1,977；各子集国家分布可由 `splits/*.txt` 复算。

## 7. 成员2 交付物清单（对齐分工表）
- [x] 复核脚本 `scripts/audit_stage1.py`
- [x] 复核报告 `dataset/public/RDD2022/audit_report.md`
- [x] 划分脚本 `scripts/split_dataset.py`
- [x] 正式 `data.yaml`（`output/processed/data.yaml`）
- [x] 统计表 `output/processed/split_stats.csv` 与 `output/stats/*_class_stats.csv`
- [x] 划分说明（本文件第 6 节）
- [x] 标注抽查可视化图 `output/stats/preview/`（30 张）
- [x] 类别/国家/空标注统计（国家分布见第 6 节，可由 splits 清单复算）

## 8. 交接
成员2 → 成员3：可训练数据集、data.yaml、统计表、划分说明、转换脚本、抽查结果。
