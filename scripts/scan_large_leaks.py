# -*- coding: utf-8 -*-
"""扫描所有大组(size>=10)在 val/test 中 pHash<=8 的弱相似候选（同国家）。只读。"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"D:\study\AI\RoadDamageProject")
DEDUP = ROOT / "output/dedup"
PROC = ROOT / "output/processed"

recs = [json.loads(l) for l in (DEDUP / "records.jsonl").read_text(encoding="utf-8").splitlines()]
hashes = np.load(DEDUP / "phash.npy")
sj = json.loads((PROC / "splits.json").read_text(encoding="utf-8"))
sample_group = {rel: int(g) for rel, g in sj["sample_group"].items()}
rel_split = {rel: s for s, rels in sj["splits"].items() for rel in rels}

# 001527 当前组
for rel, gid in sample_group.items():
    if "China_MotorBike_001527" in rel:
        g = sj["groups"][str(gid)]
        print("001527:", rel, "gid", gid, "split", g["split"], "size", g["size"],
              "country", g["country"], "boxes", g["n_boxes"])

rows = []
for gid_s, g in sj["groups"].items():
    gid = int(gid_s)
    if g["size"] < 10:
        continue
    members = [r for r in recs if sample_group.get(r["rel"]) == gid]
    idx = [r["idx"] for r in members]
    H = hashes[idx].astype(np.uint64)
    best_d = np.full(len(recs), 999, dtype=np.int32)
    best_j = np.full(len(recs), -1, dtype=np.int64)
    for a in range(0, len(idx), 16):
        block = H[a:a + 16]
        d = np.bitwise_count(block[:, None] ^ hashes[None, :]).astype(np.int32)
        lm, la = d.min(0), d.argmin(0)
        upd = lm < best_d
        best_d[upd] = lm[upd]
        bj = np.asarray(idx[a:a + 16])
        best_j[upd] = bj[la[upd]]
    member_set = set(idx)
    for j, r in enumerate(recs):
        if j in member_set:
            continue
        if best_d[j] > 8:
            continue
        s = rel_split.get(r["rel"], "excluded")
        if s not in ("val", "test"):
            continue
        if r["country"] != g["country"]:
            continue
        rows.append({
            "group_id": gid, "group_split": g["split"], "group_size": g["size"],
            "candidate_rel": r["rel"], "candidate_split": s, "distance": int(best_d[j]),
            "nearest_rel": recs[int(best_j[j])]["rel"],
        })

rows.sort(key=lambda x: (x["distance"], x["group_id"]))
out = DEDUP / "large_group_leaks_d8.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else
                       ["group_id", "group_split", "group_size", "candidate_rel",
                        "candidate_split", "distance", "nearest_rel"])
    w.writeheader()
    w.writerows(rows)

print(f"\n大组在 val/test 的 <=8 候选共 {len(rows)} 条 -> {out}")
for r in rows:
    print(f"  g{r['group_id']}(size{r['group_size']},{r['group_split']}) "
          f"d{r['distance']} [{r['candidate_split']}] {r['candidate_rel']} ~ {r['nearest_rel']}")
