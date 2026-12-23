# -*- coding: utf-8 -*-
"""
第二阶段：类别统计与标注可视化抽查（成员2）—— 框架，复核通过后运行。
=====================================================================
功能：
  1. 统计 train/val/test 各子集类别框数量，输出 CSV 统计表；
  2. 随机抽取若干张图片，在图上绘制 YOLO 框，保存到 output/stats/preview。

⚠️ 不修改原始标签；仅读取并可视化。依赖 Pillow（绘图）。
"""

import argparse
import csv
import os
import random
from collections import Counter

from PIL import Image, ImageDraw

IMG_EXTS = {".jpg", ".jpeg", ".png"}
CLASS_NAMES = {0: "D00", 1: "D10", 2: "D20", 3: "D40"}
COLORS = {0: "red", 1: "blue", 2: "orange", 3: "green"}


def load_label(label_path):
    boxes = []
    if not os.path.exists(label_path):
        return boxes
    with open(label_path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            parts = raw.strip().split()
            if len(parts) != 5:
                continue
            cls = int(parts[0])
            cx, cy, w, h = map(float, parts[1:])
            boxes.append((cls, cx, cy, w, h))
    return boxes


def stats_split(images_dir, labels_dir, out_csv):
    counter = Counter()
    rows = []
    for name in sorted(os.listdir(images_dir)):
        if os.path.splitext(name)[1].lower() not in IMG_EXTS:
            continue
        stem = os.path.splitext(name)[0]
        lbl = os.path.join(labels_dir, stem + ".txt")
        for cls, *_ in load_label(lbl):
            counter[cls] += 1
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["类别ID", "类别名称", "框数量"])
        for cls in sorted(CLASS_NAMES):
            w.writerow([cls, CLASS_NAMES[cls], counter.get(cls, 0)])
    return counter


def preview(images_dir, labels_dir, out_dir, n=20, seed=20261207):
    os.makedirs(out_dir, exist_ok=True)
    imgs = [x for x in os.listdir(images_dir)
            if os.path.splitext(x)[1].lower() in IMG_EXTS]
    random.Random(seed).shuffle(imgs)
    for name in imgs[:n]:
        stem = os.path.splitext(name)[0]
        img_path = os.path.join(images_dir, name)
        lbl_path = os.path.join(labels_dir, stem + ".txt")
        with Image.open(img_path) as im:
            im = im.convert("RGB")
            W, H = im.size
            draw = ImageDraw.Draw(im)
            for cls, cx, cy, w, h in load_label(lbl_path):
                x1 = (cx - w / 2) * W
                y1 = (cy - h / 2) * H
                x2 = (cx + w / 2) * W
                y2 = (cy + h / 2) * H
                draw.rectangle([x1, y1, x2, y2], outline=COLORS.get(cls, "white"), width=2)
                draw.text((x1, max(0, y1 - 12)), CLASS_NAMES.get(cls, str(cls)),
                          fill=COLORS.get(cls, "white"))
            im.save(os.path.join(out_dir, name))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--preview-dir", required=True)
    ap.add_argument("--preview-n", type=int, default=20)
    args = ap.parse_args()
    stats_split(args.images, args.labels, args.out_csv)
    preview(args.images, args.labels, args.preview_dir, args.preview_n)
