# -*- coding: utf-8 -*-
"""放大比对 MD5 相同但标签不一致的 United_States_001623 / 003917。只读，不修改原始文件。"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"D:\study\AI\RoadDamageProject")
IMG_DIR = ROOT / "dataset/public/RDD2022/data/images/train/shard_008"
LBL_DIR = ROOT / "dataset/public/RDD2022/data/labels/train/shard_008"
OUT = ROOT / "output/dedup/md5_conflict_viz"
OUT.mkdir(parents=True, exist_ok=True)

NAMES = ["United_States_001623", "United_States_003917"]
COLORS = [(255, 0, 0), (0, 110, 255)]


def read_boxes(stem):
    boxes = []
    for line in (LBL_DIR / f"{stem}.txt").read_text(encoding="utf-8").splitlines():
        p = line.split()
        if len(p) == 5:
            boxes.append((int(p[0]), *map(float, p[1:])))
    return boxes


def crop_region(stem, cx, cy, half_w, half_h, scale=4):
    im = Image.open(IMG_DIR / f"{stem}.jpg").convert("RGB")
    w, h = im.size
    box = (max(0, int((cx - half_w) * w)), max(0, int((cy - half_h) * h)),
           min(w, int((cx + half_w) * w)), min(h, int((cy + half_h) * h)))
    crop = im.crop(box)
    dr = ImageDraw.Draw(crop)
    for c, x, y, bw, bh in read_boxes(stem):
        x1 = (x - bw / 2) * w - box[0]
        y1 = (y - bh / 2) * h - box[1]
        x2 = (x + bw / 2) * w - box[0]
        y2 = (y + bh / 2) * h - box[1]
        dr.rectangle([x1, y1, x2, y2], outline=COLORS[k], width=4)
        dr.text((x1, max(0, y1 - 16)), f"c{c}", fill=COLORS[k])
    return crop.resize((crop.width * scale, crop.height * scale))


regions = [
    ("box3_d10", 0.66, 0.725, 0.34, 0.05),
    ("box4_d00", 0.715, 0.795, 0.12, 0.10),
]
for tag, cx, cy, hw, hh in regions:
    panels = []
    for k, stem in enumerate(NAMES):
        panels.append((crop_region(stem, cx, cy, hw, hh), stem))
    gap, bar = 20, 34
    canvas = Image.new("RGB",
                       (sum(p.width for p, _ in panels) + gap * 2,
                        max(p.height for p, _ in panels) + bar + gap),
                       "white")
    dr = ImageDraw.Draw(canvas)
    x = gap
    for k, (p, stem) in enumerate(panels):
        canvas.paste(p, (x, bar))
        dr.text((x, 8), stem, fill=COLORS[k])
        x += p.width + gap
    out = OUT / f"zoom_{tag}.jpg"
    canvas.save(out, quality=92)
    print("saved", out)
