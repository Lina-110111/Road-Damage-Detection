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

## 6. 第二阶段划分记录（按组划分·已冻结 2026-12-08）

> 2026-12-08 按组长确认方案执行：先查重分组（pHash≤6 且同国家、MD5 相同），冲突标签暂排除，再**以组为单位** 8:1:1 划分；最终检查阶段又对 ≥10 人大组做 d=8 弱相似复核，人工看图合并 5 张。**已于 2026-12-08 经组长确认冻结**（`splits.json` 的 `status=frozen`、`frozen=true`，`data.yaml` 定稿），11 项终检全部 PASS。详见 `docs/group_split_report.md`、`docs/label_conflict_report.md`、`docs/dedup_report.md`、`docs/final_audit_report.md`、`docs/data_README.md`。

- 随机种子：20261207；目标 train:val:test = 8:1:1；组内图片与标签同子集。
- 原始 27,395 张全部保留；2 张 MD5 相同但标签不一致的图片（United_States_001623/003917）经组长确认**维持排除**，实际参与 **27,393** 张。
- 分组：26,115 组，其中多成员组 696 个、涉及 1,974 张，最大组 74（China_MotorBike group379，整体在 train，不拆分）；**跨集合组 0**。
- 人工合并：5 张 d=8 弱相似图（`output/dedup/manual_merge.csv`）经看图确认同路段/同场景后并入对应大组，合并后整组在 train。
- 类别优化：组级局部搜索已试验，因图片与类别偏差均恶化而**未采纳**，保留贪心结果（详见 group_split_report 第 4 节）。

| 子集 | 图片数 | 占比 | 标注框 | 空标注 | 空标注比例 | D00 | D10 | D20 | D40 |
|---|---|---|---|---|---|---|---|---|---|
| train | 21,330 | 77.87% | 36,086 | 4,645 | 21.78% | 12,251 | 8,079 | 7,824 | 7,932 |
| val | 3,036 | 11.08% | 5,386 | 584 | 19.24% | 2,100 | 814 | 1,078 | 1,394 |
| test | 3,027 | 11.05% | 5,371 | 582 | 19.23% | 2,101 | 806 | 1,085 | 1,379 |
| 合计 | 27,393 | 100% | 46,843 | 5,811 | 21.21% | 16,452 | 9,699 | 9,987 | 10,705 |

- 校验：三集合均含 4 类；val/test 每类框数均 ≥100（最低 val D10=814、test D10=806）；图签配对 0 缺失、标签非法行 0；MD5/pHash/人工合并均无跨集合；splits.json 与磁盘双向一致。`scripts/final_audit.py` 11 项终检全部 PASS（见 `docs/final_audit_report.md`）。
- 国家分布（参与划分，图片数）：China_Drone 1,853/276/272；China_MotorBike 1,504/234/239；India 6,036/838/832；Japan 8,288/1,109/1,109；United_States 3,649/579/575。
- 输出目录 `output/processed/`：`images/{train,val,test}`、`labels/{train,val,test}`、`splits/*.txt`、`splits.json`（已冻结）、`data.yaml`（正式）、`split_stats.csv`、`country_distribution.csv`、`large_groups.csv`、`final_audit.json`；不含 metadata.jsonl。
- 旧的随机 8:1:1 划分（21,916/2,739/2,740）已备份到 `output/processed_random_811_backup/`，不再作为训练依据。
- 查重记录：MD5 完全相同 1 组（标签冲突，已确认排除）；pHash≤6 同国家候选 1,831 对；序号差≤3 与视觉相似度无关（距离中位数 30），未采用为分组规则。原始数据未删除任何图片。

## 7. 成员2 交付物清单（对齐分工表）
- [x] 复核脚本 `scripts/audit_stage1.py` 与复核报告 `dataset/public/RDD2022/audit_report.md`
- [x] 查重脚本 `scripts/dedup_analysis.py`、冲突放大 `scripts/conflict_zoom.py`
- [x] 按组划分脚本 `scripts/group_split.py`、独立校验 `scripts/verify_split.py`、11 项终检 `scripts/final_audit.py`
- [x] 分组报告 `docs/group_split_report.md`、异常标签报告 `docs/label_conflict_report.md`、查重报告 `docs/dedup_report.md`、终检报告 `docs/final_audit_report.md`、划分说明 `docs/data_README.md`
- [x] 人工合并清单 `output/dedup/manual_merge.csv`（5 条 d=8 看图确认边）
- [x] 已冻结 `splits.json`（`frozen=true`）与正式 `data.yaml`（`output/processed/`，2026-12-08）
- [x] 统计表 `split_stats.csv`、`country_distribution.csv`、`large_groups.csv`（归档 `docs/stats/group_split/`）
- [x] 标注抽查可视化图 `output/stats/preview/`（30 张，旧随机划分）与查重抽样图 `output/dedup/samples/`
- [x] 已冻结 splits.json/data.yaml（`status=frozen`、`frozen=true`、去草稿注释）
- [x] 已提交 data.yaml、splits.json、脚本与报告到 feature/data；原始图片与 processed 图片/标签不入库
- [ ] 可选：后续按最终分组重出抽查图

## 8. 交接
成员2 → 成员3：可训练数据集、data.yaml、统计表、划分说明、转换脚本、抽查结果。
