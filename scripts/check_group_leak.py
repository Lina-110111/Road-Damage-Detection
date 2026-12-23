# -*- coding: utf-8 -*-
"""核查指定大组是否有弱相似图（pHash 距离 >6 但 <=--max-dist）落入 val/test。

只读：不修改分组与原始数据。输出候选 CSV 与左右对比图供人工确认。
用法：python scripts/check_group_leak.py --group 379 --max-dist 12
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"D:\study\AI\RoadDamageProject")
IMG_ROOT = ROOT / "dataset/public/RDD2022/data/images"
DEDUP = ROOT / "output/dedup"
PROC = ROOT / "output/processed"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", type=int, required=True)
    ap.add_argument("--max-dist", type=int, default=12)
    ap.add_argument("--top", type=int, default=24)
    args = ap.parse_args()

    recs = [json.loads(l) for l in (DEDUP / "records.jsonl").read_text(encoding="utf-8").splitlines()]
    hashes = np.load(DEDUP / "phash.npy")
    split_json = json.loads((PROC / "splits.json").read_text(encoding="utf-8"))
    sample_group = {rel: int(g) for rel, g in split_json["sample_group"].items()}
    rel_split = {rel: s for s, rels in split_json["splits"].items() for rel in rels}

    members = [r for r in recs if sample_group.get(r["rel"]) == args.group]
    if not members:
        print("未找到组", args.group)
        return
    idx = [r["idx"] for r in members]
    print(f"组 {args.group} 共 {len(members)} 张，国家 {members[0]['country']}")

    H = hashes[idx].astype(np.uint64)
    # 每个目标图对全量的最小汉明距离（分批）
    best_d = np.full(len(recs), 999, dtype=np.int32)
    best_j = np.full(len(recs), -1, dtype=np.int64)
    for a in range(0, len(idx), 16):
        block = H[a:a + 16]
        xor = block[:, None] ^ hashes[None, :]
        d = np.bitwise_count(xor).astype(np.int32)
        local_min = d.min(axis=0)
        local_arg = d.argmin(axis=0)
        upd = local_min < best_d
        best_d[upd] = local_min[upd]
        block_idx = np.asarray(idx[a:a + 16])
        best_j[upd] = block_idx[local_arg[upd]]

    rows = []
    for j, r in enumerate(recs):
        if j in set(idx):
            continue
        if best_d[j] > args.max_dist:
            continue
        s = rel_split.get(r["rel"], "excluded")
        if s not in ("val", "test"):
            continue
        rows.append({
            "rel": r["rel"], "split": s, "country": r["country"], "seq": r["seq"],
            "min_dist": int(best_d[j]), "nearest_member": recs[int(best_j[j])]["rel"],
            "nearest_seq": recs[int(best_j[j])]["seq"],
            "same_country": int(r["country"] == members[0]["country"]),
        })
    rows.sort(key=lambda x: (x["min_dist"], x["split"]))

    out_csv = DEDUP / f"leak_g{args.group}_d{args.max_dist}.csv"
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else
                           ["rel", "split", "country", "seq", "min_dist",
                            "nearest_member", "nearest_seq", "same_country"])
        w.writeheader()
        w.writerows(rows)

    print(f"val/test 中距离<={args.max_dist} 的候选: {len(rows)}")
    for d in (6, 8, 10, 12):
        print(f"  <= {d}: {sum(r['min_dist'] <= d for r in rows)}")
    for r in rows[:15]:
        print(" ", r["split"], r["min_dist"], r["rel"], "~", r["nearest_member"])

    # 对比图：距离最近的 top N
    outdir = DEDUP / f"leak_g{args.group}_viz"
    outdir.mkdir(parents=True, exist_ok=True)
    for k, r in enumerate(rows[:args.top]):
        im1 = Image.open(IMG_ROOT / r["nearest_member"]).convert("RGB")
        im2 = Image.open(IMG_ROOT / r["rel"]).convert("RGB")
        h = 300
        def rs(im):
            return im.resize((int(im.width * h / im.height), h), Image.Resampling.LANCZOS)
        im1, im2 = rs(im1), rs(im2)
        pad, bar = 10, 44
        canvas = Image.new("RGB", (im1.width + im2.width + pad * 3, h + bar + pad * 2), "white")
        canvas.paste(im1, (pad, bar))
        canvas.paste(im2, (pad * 2 + im1.width, bar))
        dr = ImageDraw.Draw(canvas)
        dr.text((pad, 6), f"group{args.group} d={r['min_dist']}", fill=(200, 0, 0))
        dr.text((pad, 24), r["nearest_member"], fill=(0, 0, 0))
        dr.text((pad * 2 + im1.width, 24), f"[{r['split']}] {r['rel']}", fill=(0, 80, 200))
        canvas.save(outdir / f"{k+1:02d}_d{r['min_dist']}.jpg", quality=85)
    print("对比图 ->", outdir)


if __name__ == "__main__":
    main()
