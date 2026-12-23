# RDD2022 数据划分说明（成员2 · 数据预处理）

> 状态：**已冻结（2026-12-08，`splits.json` 为 `status=frozen`/`frozen=true`，`data.yaml` 为正式版）**，已提交 `feature/data`。
> 本文件只描述 `output/processed/` 的生成过程与使用方法；原始数据始终只读、未修改、未删除。

## 1. 数据来源与许可

- 数据集：RDD2022（Road Damage Detection 2022），官方仓库 <https://github.com/sekilab/RoadDamageDetector>，论文 arXiv:2209.08538。
- 本项目使用的镜像来源：<https://github.com/dronefreak/RDD2022>（非官方镜像，不得声称自行完成 XML→YOLO 转换）。
- 许可：CC BY-SA 4.0。
- 保留国家：Japan、India、United_States、China_Drone、China_MotorBike。
- 类别（YOLO 索引）：`0=D00 纵向裂缝`、`1=D10 横向裂缝`、`2=D20 龟裂/块状裂缝`、`3=D40 坑槽`。

## 2. 处理原则

1. 原始数据位于 `dataset/public/RDD2022/data/{images,labels}`，**全程只读**；所有产物写入 `output/`。
2. 相似图片只分组、不删除；MD5 完全重复且标签冲突的 2 张暂不纳入训练，原始文件保留。
3. 划分以“图片组”为最小单位，同一组的图片必须落在同一个 split，不跨 train/val/test。
4. 旧的随机 8:1:1 划分已整体备份到 `output/processed_random_811_backup/`，不再用于正式实验。
5. 本次未训练任何模型；`splits.json` 与 `data.yaml` 已于 2026-12-08 冻结。

## 3. 查重与分组规则

### 3.1 MD5 完全相同

- 图片 MD5 相同即视为同一图片，用并查集合并。
- 若同时标签规范化哈希不一致（标注框差异或类别冲突），该组**整体排除**，列入异常清单，不自动选择、不取平均、不覆盖原始标签。
- 本次仅 1 组 2 张：`United_States_001623.jpg` 与 `United_States_003917.jpg`（MD5 `23703dadedec2953afe73a27266e5639`），两张均为 D00×3 + D10×1，仅第 3/4 框边界有细微差异，无法客观判定优劣，已排除。详见 `docs/label_conflict_report.md`。

### 3.2 pHash 近似分组

- 采用感知哈希汉明距离 **≤6**，且**仅在同一国家内**合并（不跨国）。
- 距离 4～6 的图片经抽样人工看图，确认为同地点连续帧/重复帧；跨国的普通道路纹理误连不合并。
- 相邻帧序号差（≤3）经统计与视觉相似度无关（中位数距离约 30），**不采用序号规则**。

### 3.3 人工确认的额外合并（pHash=8）

对 9 个 ≥10 张大组在 val/test 中的弱相似候选（距离 8）逐张看图，确认 5 张为同路段/同场景连续或重复帧，通过 `output/dedup/manual_merge.csv` 显式记录并合并；其余 d=10/12 候选为斑马线特写、跨国道路或俯视路面，判定不合并。

| 候选文件（原始相对路径） | 合并到 | 距离 | 原新集合 | 判定 |
|---|---|---:|---|---|
| `test/shard_000/China_MotorBike_001527.jpg` | `train/shard_000/China_MotorBike_000598.jpg`（group379） | 8 | test | 同一路段裂缝/标线/远景一致 |
| `train/shard_002/India_006369.jpg` | `train/shard_001/India_000131.jpg`（group793） | 8 | val | 同一道路树列/广告牌/车辆一致 |
| `train/shard_003/India_009283.jpg` | `train/shard_001/India_000131.jpg`（group793） | 8 | val | 同上 |
| `train/shard_001/India_001593.jpg` | `train/shard_002/India_007064.jpg`（group1420） | 8 | test | 同一工地道路/围挡/高楼一致 |
| `train/shard_000/China_MotorBike_000027.jpg` | `train/shard_000/China_MotorBike_000743.jpg`（group5656） | 8 | test | 同一斑马线特写 |

> 说明：表中“原新集合”指人工合并前由自动划分得到的 split；合并后这些图片随整组进入 train。

### 3.4 超大组

- 最大组为 group379（China_MotorBike，**74 张 / 264 个标注框**，序号范围 32–1949）。图片为同一条林荫道路的行驶序列，但文件编号不连续，无法证明是同一次连续视频；按组长意见**整体保留在 train，不拆分**。
- 共 9 个 ≥10 张的大组，全部位于 train，详见 `output/processed/large_groups.csv` 与 `docs/group_split_report.md`。

## 4. 划分规则

- 比例 **train:val:test = 8:1:1**，固定随机种子 **20261207**。
- 先完成全部相似分组（MD5 + 同国家 pHash≤6 + 人工合并边），再以“组”为单位分配。
- 每个国家内部按“图片数 + 四类框数”的相对缺口率贪心分配，大组优先、同规模随机 tie-break，兼顾国家与类别分布。
- 组级类别平衡局部搜索（整组移动、大组锁定、val/test 每类≥100 硬约束）已实现并试验；其结果会使图片比例与 D40 占比同时变差（图片偏差 2.13%→2.30%、类别偏差 5.90%→6.98%），按“不强行追求比例、不拆组”原则**未采纳**，保留贪心结果。
- 最终 val/test 每类标注框均远超 100 的下限。

## 5. 最终统计（排除 2 张冲突图后，共 27393 张）

| 集合 | 图片 | 标注框 | 空标注 | D00 | D10 | D20 | D40 |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 21330 | 36086 | 4645 | 12251 | 8079 | 7824 | 7932 |
| val | 3036 | 5386 | 584 | 2100 | 814 | 1078 | 1394 |
| test | 3027 | 5371 | 582 | 2101 | 806 | 1085 | 1379 |
| 合计 | 27393 | 46843 | 5811 | 16452 | 9699 | 9987 | 10705 |

国家分布（图片数）：

| 国家 | train | val | test | 合计 |
|---|---:|---:|---:|---:|
| China_Drone | 1853 | 276 | 272 | 2401 |
| China_MotorBike | 1504 | 234 | 239 | 1977 |
| India | 6036 | 838 | 832 | 7706 |
| Japan | 8288 | 1109 | 1109 | 10506 |
| United_States | 3649 | 579 | 575 | 4803 |

分组统计：共 **26115** 个组；多成员组 **696** 个、覆盖 **1974** 张；最大组 74 张。

## 6. 目录与产物

```
output/processed/
├── images/{train,val,test}/shard_*/   # 复制后的图片（不提交 Git）
├── labels/{train,val,test}/shard_*/  # 复制后的标签（不提交 Git）
├── splits/{train,val,test}.txt       # 每集合文件相对路径清单
├── splits.json                       # 完整分组/统计/校验/异常（已冻结）
├── data.yaml                         # YOLO 配置（正式版）
├── split_stats.csv                   # 集合×类别统计
├── country_distribution.csv         # 国家×集合统计
├── large_groups.csv                  # 大组清单
└── final_audit.json                  # 11 项终检结果
output/dedup/                         # 查重中间产物（phash、MD5、并查集、人工合并等）
docs/
├── dedup_report.md                   # 查重报告
├── group_split_report.md             # 按组划分报告
├── label_conflict_report.md          # 冲突标签异常报告
├── final_audit_report.md             # 11 项终检报告
└── stats/group_split/                # 统计 CSV 归档
```

## 7. 复现与运行方法

在项目根目录 `D:\study\AI\RoadDamageProject` 下按顺序运行以下命令（Python 3.13，依赖 numpy、Pillow）：

```powershell
# 1) （可选，耗时较长）重新计算 MD5/pHash/相邻帧与抽样
python scripts/dedup_analysis.py

# 2) 按组构建划分（读取 output/dedup 与原始标签，生成 group_split_result.json）
python scripts/group_split.py build

# 3) 复制图片/标签到 output/processed，并生成 splits.json/data.yaml/CSV
python scripts/group_split.py copy

# 4) 独立校验（组不跨集、门槛、图签匹配等）
python scripts/verify_split.py

# 5) 11 项最终审计，生成 final_audit.json 与 docs/final_audit_report.md
python scripts/final_audit.py
```

> 重新 `copy` 会清空并重建 `output/processed/{images,labels,splits}`，不影响原始数据。

## 8. 冻结与提交约定

- 2026-12-08 组长确认后已冻结：`splits.json` 为 `status=frozen`、`frozen=true`，`data.yaml` 去除草稿注释；复现冻结产物用 `python scripts/group_split.py copy --freeze`。
- 提交时仅纳入 `data.yaml`、`splits.json`、脚本、报告与统计 CSV；**原始图片与 `output/processed/` 下的图片/标签不提交 Git**（已由 `.gitignore` 忽略）；`splits.json`、`data.yaml` 等被忽略的清单文件使用 `git add -f` 入库。
- 冻结后未训练模型；如后续调整阈值、人工合并或类别权重，改脚本后重跑 `build` 与 `copy --freeze`，并重新执行终检与审核。
