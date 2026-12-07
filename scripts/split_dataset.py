# -*- coding: utf-8 -*-
"""
第二阶段：数据集划分脚本（成员2）—— 复核通过并经负责人确认后运行。
======================================================================
职责：在已复核通过的数据集基础上，按比例划分 train / val / test，
      生成 YOLO 目录结构与 data.yaml，并输出划分统计与清单。

对齐《道路病害智能检测项目_分工与技术路线》：
  - 类别编号固定：0=D00 纵向裂缝，1=D10 横向裂缝，2=D20 龟裂，3=D40 坑槽
  - 交付成员3：训练/验证/测试数据、data.yaml、统计表、划分说明、转换脚本、抽查结果
  - 输出目录不携带 metadata.jsonl；横幅/海报等非样本图片不进入划分
  - 防泄漏：按样本整体随机划分，同一图片的图片与标签必须落在同一子集

目录结构（输出）：
  processed/
  ├── images/
  │   ├── train/  val/  test/
  ├── labels/
  │   ├── train/  val/  test/
  ├── splits/            各子集文件清单
  └── data.yaml

用法（确认后）：
  python split_dataset.py --src D:/.../RDD2022 ^
      --out D:/.../output/processed ^
      --ratio 0.8 0.1 0.1 --seed 20261207 --copy
"""

import argparse
import csv
import os
import random
from collections import Counter, defaultdict

# 类别编号与代码/中文名称（与 data.yaml、后端 class_id/class_code/class_name 一致）
CLASS_INFO = [
    (0, "D00", "纵向裂缝"),
    (1, "D10", "横向裂缝"),
    (2, "D20", "龟裂"),
    (3, "D40", "坑槽"),
]
CLASS_CODES = [c[1] for c in CLASS_INFO]
IMG_EXTS = {".jpg", ".jpeg", ".png"}

# 仓库横幅/海报等非样本展示图，不进入训练划分
SHOWCASE_STEMS = {"rdd2022_banner", "demo_banner_poster"}


def collect_pairs(src_dir):
    """收集 图片-标签 成对样本，返回 [(img_path, txt_path), ...]；剔除横幅与无标签图。"""
    txt_map = {}
    for root, _, files in os.walk(src_dir):
        for name in files:
            if os.path.splitext(name)[1].lower() == ".txt":
                stem = os.path.splitext(name)[0]
                txt_map[stem] = os.path.join(root, name)

    pairs = []
    for root, _, files in os.walk(src_dir):
        for name in files:
            if os.path.splitext(name)[1].lower() not in IMG_EXTS:
                continue
            stem = os.path.splitext(name)[0]
            if stem in SHOWCASE_STEMS:
                continue  # 非样本展示图
            if stem in txt_map:
                pairs.append((os.path.join(root, name), txt_map[stem]))
    return pairs


def read_boxes(label_path):
    """读取标签框，返回 [(cls, cx, cy, w, h), ...]；空标注返回空列表。"""
    boxes = []
    if not os.path.exists(label_path):
        return boxes
    with open(label_path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            parts = raw.strip().split()
            if len(parts) != 5:
                continue
            try:
                cls = int(parts[0])
                cx, cy, w, h = map(float, parts[1:])
                boxes.append((cls, cx, cy, w, h))
            except ValueError:
                continue
    return boxes


def country_of(stem):
    """按文件名前缀提取国家/子集（metadata 不作依据）。"""
    if stem.startswith("United_States"):
        return "United States"
    if stem.startswith("China_MotorBike"):
        return "China_MotorBike"
    if stem.startswith("China_Drone"):
        return "China_Drone"
    first = stem.split("_")[0]
    return first if first in {"Japan", "India"} else "Unknown"


def main():
    parser = argparse.ArgumentParser(description="RDD2022 数据集 train/val/test 划分")
    parser.add_argument("--src", default=r"D:\study\AI\RoadDamageProject\dataset\public\RDD2022")
    parser.add_argument("--out", default=r"D:\study\AI\RoadDamageProject\output\processed")
    parser.add_argument("--ratio", nargs=3, type=float, default=[0.8, 0.1, 0.1])
    parser.add_argument("--seed", type=int, default=20261207)
    parser.add_argument("--copy", action="store_true",
                        help="复制图片与标签到输出目录；缺省只生成清单、统计与 data.yaml")
    args = parser.parse_args()

    assert abs(sum(args.ratio) - 1.0) < 1e-6, "划分比例之和必须为 1"

    pairs = collect_pairs(args.src)
    n_total = len(pairs)
    rng = random.Random(args.seed)
    rng.shuffle(pairs)

    n_train = int(n_total * args.ratio[0])
    n_val = int(n_total * args.ratio[1])
    splits = {
        "train": pairs[:n_train],
        "val": pairs[n_train:n_train + n_val],
        "test": pairs[n_train + n_val:],
    }

    import shutil
    stats = {}
    for split, items in splits.items():
        img_dir = os.path.join(args.out, "images", split)
        lbl_dir = os.path.join(args.out, "labels", split)
        list_dir = os.path.join(args.out, "splits")
        os.makedirs(img_dir, exist_ok=True)
        os.makedirs(lbl_dir, exist_ok=True)
        os.makedirs(list_dir, exist_ok=True)

        box_counter = Counter()
        country_counter = Counter()
        empty = 0
        with open(os.path.join(list_dir, f"{split}.txt"), "w", encoding="utf-8") as lf:
            for img, lbl in items:
                stem = os.path.splitext(os.path.basename(img))[0]
                lf.write(os.path.basename(img) + "\n")
                country_counter[country_of(stem)] += 1
                boxes = read_boxes(lbl)
                if not boxes:
                    empty += 1
                for cls, *_ in boxes:
                    box_counter[cls] += 1
                if args.copy:
                    shutil.copy2(img, os.path.join(img_dir, os.path.basename(img)))
                    shutil.copy2(lbl, os.path.join(lbl_dir, os.path.basename(lbl)))

        stats[split] = {
            "images": len(items),
            "boxes": sum(box_counter.values()),
            "empty": empty,
            "by_class": {c: box_counter.get(c, 0) for c, _, _ in CLASS_INFO},
            "by_country": dict(country_counter),
        }

    # 划分统计表（CSV，交付成员3）
    stats_csv = os.path.join(args.out, "split_stats.csv")
    with open(stats_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["子集", "图片数", "标注框数", "空标注数"] + CLASS_CODES)
        for split in ("train", "val", "test"):
            s = stats[split]
            w.writerow([split, s["images"], s["boxes"], s["empty"]] +
                       [s["by_class"][c] for c, _, _ in CLASS_INFO])
        total = {
            "images": sum(s["images"] for s in stats.values()),
            "boxes": sum(s["boxes"] for s in stats.values()),
            "empty": sum(s["empty"] for s in stats.values()),
            "by_class": {c: sum(s["by_class"][c] for s in stats.values())
                         for c, _, _ in CLASS_INFO},
        }
        w.writerow(["合计", total["images"], total["boxes"], total["empty"]] +
                   [total["by_class"][c] for c, _, _ in CLASS_INFO])

    # 生成 data.yaml（names 顺序与类别编号固定一致）
    yaml_path = os.path.join(args.out, "data.yaml")
    with open(yaml_path, "w", encoding="utf-8") as f:
        f.write(f"path: {args.out.replace(os.sep, '/')}\n")
        f.write("train: images/train\n")
        f.write("val: images/val\n")
        f.write("test: images/test\n")
        f.write(f"nc: {len(CLASS_INFO)}\n")
        f.write("names:\n")
        for cls, code, _ in CLASS_INFO:
            f.write(f"  {cls}: {code}\n")

    # 校验约束：train + val + test == 样本总数
    assert sum(s["images"] for s in stats.values()) == n_total, "划分总数与样本数不一致"

    print("划分完成：", {k: v["images"] for k, v in stats.items()})
    print(f"样本总数：{n_total}；train+val+test={sum(s['images'] for s in stats.values())}")
    print("统计表：", stats_csv)
    print("data.yaml：", yaml_path)


if __name__ == "__main__":
    main()
