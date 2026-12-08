# -*- coding: utf-8 -*-
"""独立校验 output/processed：文件数、splits.json、组不跨集合、标签配对。只读。"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

PROC = Path(r"D:\study\AI\RoadDamageProject\output\processed")
data = json.loads((PROC / "splits.json").read_text(encoding="utf-8"))

print("status:", data["status"], "frozen:", data["frozen"], "seed:", data["seed"])
print("total:", data["total_images"], "excluded:", data["excluded_count"])

# 1) 磁盘文件数
for s in ("train", "val", "test"):
    imgs = list((PROC / "images" / s).rglob("*.jpg"))
    lbls = list((PROC / "labels" / s).rglob("*.txt"))
    print(f"{s}: 磁盘图片 {len(imgs)} / 标签 {len(lbls)} / json {len(data['splits'][s])}")

# 2) 每个样本图签配对
missing = 0
for s in ("train", "val", "test"):
    for rel in data["splits"][s]:
        stem = Path(rel).stem
        shard = Path(rel).parts[1]
        if not (PROC / "images" / s / shard / f"{stem}.jpg").exists():
            missing += 1
        if not (PROC / "labels" / s / shard / f"{stem}.txt").exists():
            missing += 1
print("缺失图/签:", missing)

# 3) 组不跨集合（groups 为精简结构，用 sample_group 反查）
rel_split = {}
for s, rels in data["splits"].items():
    for rel in rels:
        rel_split[rel] = s
cross = []
for gid, g in data["groups"].items():
    ss = {rel_split[rel] for rel, gg in data["sample_group"].items() if gg == int(gid)}
    if len(ss) > 1:
        cross.append((gid, g["country"], g["size"], sorted(ss)))
print("跨集合组:", len(cross), cross[:5])

# 4) 大组归属
print("大组(>=10):")
for g in data["large_groups"]:
    print(" ", g["group_id"], g["country"], g["size"], "boxes", g["n_boxes"],
          "->", g["split"], "seq", g["seq_range"])

# 5) 类别门槛
for s in ("train", "val", "test"):
    st = data["split_stats"][s]
    print(s, "img", st["images"], "box", st["boxes"], "empty", st["empty"],
          "classes", st["classes"])
print("val每类>=100:", all(v >= 100 for v in data["split_stats"]["val"]["classes"]))
print("test每类>=100:", all(v >= 100 for v in data["split_stats"]["test"]["classes"]))
print("checks:", json.dumps(data["checks"], ensure_ascii=False))
