# -*- coding: utf-8 -*-
"""RDD2022 成员2 查重分析（只读，不修改/删除原始数据）。

阶段：
  md5       扫描全部图片，计算图片MD5、标签原始/规范化哈希、国家、序号、旧子集
  phash     全量计算64位pHash并缓存，分块LSH检索汉明距离<=--max-dist的候选对
  samples   对距离4/6/7/8分层抽样，生成左右对比图
  adjacent  分析同国家序号连续性与序号差<=3候选，抽样对比
  union     并查集合并：MD5相同(标签一致/冲突) + pHash<=阈值 (+可选相邻帧)
  all       顺序执行 md5 -> phash -> samples -> adjacent -> union

输出目录 output/dedup/。
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"D:\study\AI\RoadDamageProject")
DATA_ROOT = ROOT / "dataset" / "public" / "RDD2022" / "data"
IMG_ROOT = DATA_ROOT / "images"
LBL_ROOT = DATA_ROOT / "labels"
OUT = ROOT / "output" / "dedup"
SAMPLE_DIR = OUT / "samples"
ADJ_DIR = OUT / "samples_adj"
RECORDS = OUT / "records.jsonl"
PHASH_NPY = OUT / "phash.npy"

SEQ_RE = re.compile(r"^(.+)_(\d{6})$")
IMG_EXTS = {".jpg", ".jpeg", ".png"}


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_label(path: Path):
    """返回(规范化标签文本, 框数, 是否存在)。规范化：解析为(类别,x,y,w,h)排序后重排。"""
    if not path.exists():
        return None, 0, False
    rows = []
    n_box = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.split()
            if len(parts) != 5:
                continue
            try:
                c = int(parts[0])
                x, y, w, h = (round(float(v), 6) for v in parts[1:])
            except ValueError:
                continue
            rows.append((c, x, y, w, h))
            n_box += 1
    rows.sort()
    text = "\n".join(f"{c} {x:.6f} {y:.6f} {w:.6f} {h:.6f}" for c, x, y, w, h in rows)
    return text, n_box, True


def label_md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest() if text is not None else ""


def iter_images():
    for p in sorted(IMG_ROOT.rglob("*")):
        if p.is_file() and p.suffix.lower() in IMG_EXTS:
            yield p


def stage_md5():
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    n = 0
    for img in iter_images():
        n += 1
        rel = img.relative_to(IMG_ROOT)
        old_split = rel.parts[0]
        m = SEQ_RE.match(img.stem)
        country, seq = (m.group(1), int(m.group(2))) if m else (img.stem, -1)
        # images/<split>/shard_x/xx.jpg -> labels/<split>/shard_x/xx.txt
        parts = list(img.parts)
        ii = parts.index("images")
        parts[ii] = "labels"
        lbl = Path(*parts).with_suffix(".txt")
        canon, n_box, lbl_exists = canonical_label(lbl)
        rec = {
            "idx": n - 1,
            "rel": str(rel).replace("\\", "/"),
            "country": country,
            "seq": seq,
            "old_split": old_split,
            "img_md5": md5_file(img),
            "label_exists": lbl_exists,
            "label_md5_raw": md5_file(lbl) if lbl_exists else "",
            "label_md5_canon": label_md5(canon),
            "n_box": n_box,
        }
        records.append(rec)
        if n % 2000 == 0:
            print(f"  扫描 {n} ...", flush=True)
    with open(RECORDS, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"共 {len(records)} 张，记录已写 {RECORDS}")

    by_img = defaultdict(list)
    for r in records:
        by_img[r["img_md5"]].append(r)

    dup_groups, conflicts = [], []
    for g in by_img.values():
        if len(g) < 2:
            continue
        canon_set = {x["label_md5_canon"] for x in g}
        raw_set = {x["label_md5_raw"] for x in g}
        consistent = len(canon_set) == 1
        raw_consistent = len(raw_set) == 1
        gid = len(dup_groups) + 1
        dup_groups.append({
            "group_id": gid,
            "size": len(g),
            "img_md5": g[0]["img_md5"],
            "label_canon_consistent": consistent,
            "label_raw_consistent": raw_consistent,
            "n_box_values": ";".join(str(x["n_box"]) for x in g),
            "members": "|".join(x["rel"] for x in g),
        })
        if not consistent:
            conflicts.append({
                "group_id": gid,
                "size": len(g),
                "img_md5": g[0]["img_md5"],
                "members": "|".join(x["rel"] for x in g),
                "n_box_values": ";".join(str(x["n_box"]) for x in g),
                "label_canon_hashes": ";".join(sorted(canon_set)),
            })

    with open(OUT / "md5_duplicate_groups.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(dup_groups[0].keys()) if dup_groups else
                           ["group_id", "size", "img_md5", "label_canon_consistent",
                            "label_raw_consistent", "n_box_values", "members"])
        w.writeheader()
        w.writerows(dup_groups)
    with open(OUT / "md5_label_conflicts.csv", "w", newline="", encoding="utf-8-sig") as f:
        fields = ["group_id", "size", "img_md5", "members", "n_box_values", "label_canon_hashes"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(conflicts)

    n_dup_imgs = sum(g["size"] for g in dup_groups)
    n_extra = n_dup_imgs - len(dup_groups)
    summary = {
        "total_images": len(records),
        "md5_duplicate_groups": len(dup_groups),
        "images_in_md5_groups": n_dup_imgs,
        "extra_copies_if_keep_one": n_extra,
        "label_conflict_groups": len(conflicts),
        "label_conflict_images": sum(c["size"] for c in conflicts),
        "label_raw_diff_but_canon_same_groups": sum(
            1 for g in dup_groups if not g["label_raw_consistent"] and g["label_canon_consistent"]),
    }
    (OUT / "md5_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def load_records():
    recs = []
    with open(RECORDS, "r", encoding="utf-8") as f:
        for line in f:
            recs.append(json.loads(line))
    return recs


def phash_image(path: Path) -> int:
    img = Image.open(path).convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    a = np.asarray(img, dtype=np.float64)
    n = 32
    k = np.arange(n)
    dct_mat = np.cos(np.pi * (2 * k[None, :] + 1) * k[:, None] / (2 * n))
    dct_mat[0, :] *= 1 / np.sqrt(n)
    dct_mat[1:, :] *= np.sqrt(2 / n)
    d = dct_mat @ a @ dct_mat.T
    low = d[:8, :8]
    med = np.median(low)
    bits = (low > med).flatten()
    h = 0
    for b in bits:
        h = (h << 1) | int(b)
    return h


def stage_phash():
    recs = load_records()
    hashes = np.zeros(len(recs), dtype=np.uint64)
    for i, r in enumerate(recs):
        img_path = IMG_ROOT / r["rel"]
        hashes[i] = phash_image(img_path)
        if (i + 1) % 2000 == 0:
            print(f"  pHash {i+1}/{len(recs)}", flush=True)
    np.save(PHASH_NPY, hashes)
    print(f"pHash 完成并缓存 {PHASH_NPY}")


def stage_neighbors(max_dist: int):
    recs = load_records()
    hashes = np.load(PHASH_NPY)
    n = len(recs)
    # 64位分7块（10,9,9,9,9,9,9），距离<=6则至少一块完全相同
    widths = [10, 9, 9, 9, 9, 9, 9]
    shifts = []
    s = 0
    for w in widths:
        shifts.append(s)
        s += w
    masks = [(1 << w) - 1 for w in widths]

    pair_set = set()
    bucket_warn = []
    for bi, (w, sh, mask) in enumerate(zip(widths, shifts, masks)):
        buckets = defaultdict(list)
        for i, h in enumerate(hashes):
            buckets[(int(h) >> sh) & mask].append(i)
        for key, idxs in buckets.items():
            if len(idxs) > 5000:
                bucket_warn.append({"block": bi, "key": key, "size": len(idxs)})
            for a in range(len(idxs)):
                ia = idxs[a]
                ha = int(hashes[ia])
                for b in range(a + 1, len(idxs)):
                    ib = idxs[b]
                    dist = (ha ^ int(hashes[ib])).bit_count()
                    if dist <= max_dist:
                        if ia > ib:
                            ia, ib = ib, ia
                        pair_set.add(ia * n + ib)
        print(f"  块{bi+1}/7 完成，累计候选对 {len(pair_set)}", flush=True)

    pairs = []
    hist = Counter()
    for code in pair_set:
        i, j = divmod(code, n)
        d = (int(hashes[i]) ^ int(hashes[j])).bit_count()
        hist[d] += 1
        pairs.append((i, j, d))
    pairs.sort(key=lambda x: (x[2], x[0], x[1]))

    with open(OUT / "phash_pairs.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["i", "j", "distance", "country_i", "country_j",
                    "seq_i", "seq_j", "old_split_i", "old_split_j",
                    "same_country", "same_old_split", "same_img_md5"])
        for i, j, d in pairs:
            ri, rj = recs[i], recs[j]
            w.writerow([i, j, d, ri["country"], rj["country"], ri["seq"], rj["seq"],
                        ri["old_split"], rj["old_split"],
                        int(ri["country"] == rj["country"]),
                        int(ri["old_split"] == rj["old_split"]),
                        int(ri["img_md5"] == rj["img_md5"])])

    hist_out = {str(k): hist[k] for k in sorted(hist)}
    summary = {
        "max_dist": max_dist,
        "candidate_pairs": len(pairs),
        "distance_histogram": hist_out,
        "oversized_buckets": bucket_warn[:20],
        "oversized_bucket_count": len(bucket_warn),
    }
    (OUT / "phash_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def make_pair_image(recs, i, j, dist, out_path: Path, title: str):
    pi = IMG_ROOT / recs[i]["rel"]
    pj = IMG_ROOT / recs[j]["rel"]
    im1 = Image.open(pi).convert("RGB")
    im2 = Image.open(pj).convert("RGB")
    h = 320
    def rs(im):
        w = int(im.width * h / im.height)
        return im.resize((w, h), Image.Resampling.LANCZOS)
    im1, im2 = rs(im1), rs(im2)
    pad, bar = 12, 46
    W = im1.width + im2.width + pad * 3
    H = h + bar + pad * 2
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    canvas.paste(im1, (pad, bar))
    canvas.paste(im2, (pad * 2 + im1.width, bar))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 6), f"{title}  d={dist}", fill=(200, 0, 0))
    dr.text((pad, 24), recs[i]["rel"], fill=(0, 0, 0))
    dr.text((pad * 2 + im1.width, 24), recs[j]["rel"], fill=(0, 0, 0))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def stage_samples(per_dist: int):
    recs = load_records()
    pairs = []
    with open(OUT / "phash_pairs.csv", "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            pairs.append(row)
    by_d = defaultdict(list)
    for row in pairs:
        by_d[int(row["distance"])].append(row)

    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for d in (4, 6, 7, 8):
        rows = by_d.get(d, [])
        # 优先同国家、不同MD5的“真近似”，每档均匀抽样
        rows_sorted = sorted(rows, key=lambda r: (r["same_img_md5"] == "1",
                                                 r["same_country"] != "1"))
        picked = rows_sorted[:per_dist]
        for k, r in enumerate(picked):
            i, j = int(r["i"]), int(r["j"])
            fn = f"d{d}_{k+1:02d}_{Path(recs[i]['rel']).stem}__{Path(recs[j]['rel']).stem}.jpg"
            make_pair_image(recs, i, j, d, SAMPLE_DIR / f"d{d}" / fn,
                           f"pHash distance {d}")
            manifest.append({"distance": d, "file": f"d{d}/{fn}",
                             "left": recs[i]["rel"], "right": recs[j]["rel"],
                             "same_country": r["same_country"],
                             "same_old_split": r["same_old_split"],
                             "same_img_md5": r["same_img_md5"]})
    with open(SAMPLE_DIR / "sample_manifest.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0].keys()) if manifest else
                           ["distance", "file", "left", "right", "same_country",
                            "same_old_split", "same_img_md5"])
        w.writeheader()
        w.writerows(manifest)
    print(f"抽样对比图 {len(manifest)} 张 -> {SAMPLE_DIR}")


def stage_adjacent(gap: int, per_gap: int):
    recs = load_records()
    by_country = defaultdict(list)
    for r in recs:
        if r["seq"] >= 0:
            by_country[r["country"]].append(r)

    adj_pairs = []
    continuity = {}
    for country, rs in by_country.items():
        rs.sort(key=lambda x: x["seq"])
        seqs = [x["seq"] for x in rs]
        gaps = Counter(b - a for a, b in zip(seqs, seqs[1:]))
        missing = 0
        for a, b in zip(seqs, seqs[1:]):
            if b - a > 1:
                missing += b - a - 1
        continuity[country] = {
            "count": len(rs), "min_seq": seqs[0], "max_seq": seqs[-1],
            "span": seqs[-1] - seqs[0] + 1, "missing_in_span": missing,
            "gap_distribution_top": dict(sorted(gaps.items())[:10]),
        }
        for a, b in zip(rs, rs[1:]):
            diff = b["seq"] - a["seq"]
            if 1 <= diff <= gap:
                adj_pairs.append((a, b, diff))

    with open(OUT / "adjacent_candidates.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["seq_gap", "i", "j", "country", "left", "right",
                   "same_old_split", "same_img_md5"])
        for a, b, diff in adj_pairs:
            w.writerow([diff, a["idx"], b["idx"], a["country"], a["rel"], b["rel"],
                        int(a["old_split"] == b["old_split"]),
                        int(a["img_md5"] == b["img_md5"])])

    ADJ_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    for g in range(1, gap + 1):
        cand = [p for p in adj_pairs if p[2] == g and p[0]["img_md5"] != p[1]["img_md5"]]
        for k, (a, b, diff) in enumerate(cand[:per_gap]):
            fn = f"gap{g}_{k+1:02d}_{Path(a['rel']).stem}__{Path(b['rel']).stem}.jpg"
            make_pair_image(recs, a["idx"], b["idx"], diff,
                            ADJ_DIR / f"gap{g}" / fn, f"seq gap {g}")
            manifest.append({"seq_gap": g, "file": f"gap{g}/{fn}",
                             "left": a["rel"], "right": b["rel"]})
    with open(ADJ_DIR / "adjacent_manifest.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["seq_gap", "file", "left", "right"])
        w.writeheader()
        w.writerows(manifest)

    summary = {
        "gap_threshold": gap,
        "adjacent_candidate_pairs": len(adj_pairs),
        "by_gap": dict(Counter(p[2] for p in adj_pairs)),
        "countries": continuity,
        "note": "序号差<=3仅为候选；需人工确认编号是否对应采集时间序列后再并入并查集。",
    }
    (OUT / "adjacent_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "countries"}, ensure_ascii=False, indent=2))


def stage_seq_distance():
    """同国家序号差1..3的对，统计pHash距离分布，验证编号是否对应视觉相邻帧。"""
    recs = load_records()
    hashes = np.load(PHASH_NPY)
    by_country = defaultdict(list)
    for r in recs:
        if r["seq"] >= 0:
            by_country[r["country"]].append(r)
    rows = []
    for country, rs in by_country.items():
        rs.sort(key=lambda x: x["seq"])
        for a, b in zip(rs, rs[1:]):
            gap = b["seq"] - a["seq"]
            if 1 <= gap <= 3:
                d = (int(hashes[a["idx"]]) ^ int(hashes[b["idx"]])).bit_count()
                rows.append((country, gap, d, a["rel"], b["rel"]))
    stats = {}
    for gap in (1, 2, 3):
        ds = np.array([r[2] for r in rows if r[1] == gap])
        if len(ds):
            stats[str(gap)] = {
                "pairs": int(len(ds)),
                "mean": round(float(ds.mean()), 2),
                "median": int(np.median(ds)),
                "p10": int(np.percentile(ds, 10)),
                "p90": int(np.percentile(ds, 90)),
                "le6": int((ds <= 6).sum()),
                "le8": int((ds <= 8).sum()),
                "le6_pct": round(float((ds <= 6).mean() * 100), 2),
                "le8_pct": round(float((ds <= 8).mean() * 100), 2),
            }
    with open(OUT / "seq_phash_distance.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["country", "seq_gap", "phash_dist", "left", "right"])
        w.writerows(rows)
    (OUT / "seq_phash_distance_summary.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


def stage_conflict_viz():
    """MD5相同但标签不一致的组：同一图左右分别叠加两套框，便于人工核对。"""
    cf = OUT / "md5_label_conflicts.csv"
    if not cf.exists():
        print("无标签冲突文件")
        return
    outdir = OUT / "md5_conflict_viz"
    outdir.mkdir(parents=True, exist_ok=True)
    with open(cf, encoding="utf-8-sig") as f:
        groups = list(csv.DictReader(f))
    colors = [(255, 0, 0), (0, 110, 255)]
    for g in groups:
        members = g["members"].split("|")
        if len(members) < 2:
            continue
        base = Image.open(IMG_ROOT / members[0]).convert("RGB")
        W, H = base.size
        panels = []
        for k, rel in enumerate(members[:2]):
            canvas = base.copy()
            dr = ImageDraw.Draw(canvas)
            lp = DATA_ROOT / "labels" / Path(rel).with_suffix(".txt")
            if lp.exists():
                for line in lp.read_text(encoding="utf-8", errors="replace").splitlines():
                    p = line.split()
                    if len(p) == 5:
                        c = int(p[0])
                        x, y, w, h = map(float, p[1:])
                        x1, y1 = (x - w / 2) * W, (y - h / 2) * H
                        x2, y2 = (x + w / 2) * W, (y + h / 2) * H
                        dr.rectangle([x1, y1, x2, y2], outline=colors[k],
                                     width=max(2, W // 400))
                        dr.text((x1, max(0, y1 - 14)), f"c{c}", fill=colors[k])
            panels.append((canvas, rel))
        h = 420
        def rs(im):
            w = int(im.width * h / im.height)
            return im.resize((w, h), Image.Resampling.LANCZOS)
        p0, p1 = rs(panels[0][0]), rs(panels[1][0])
        bar, pad = 44, 10
        canvas = Image.new("RGB", (p0.width + p1.width + pad * 3, h + bar + pad * 2), "white")
        canvas.paste(p0, (pad, bar))
        canvas.paste(p1, (pad * 2 + p0.width, bar))
        d = ImageDraw.Draw(canvas)
        d.text((pad, 8), panels[0][1], fill=(200, 0, 0))
        d.text((pad * 2 + p0.width, 8), panels[1][1], fill=(0, 80, 200))
        fn = f"conflict_g{g['group_id']}_{Path(members[0]).stem}.jpg"
        canvas.save(outdir / fn)
        print("saved", fn)


def stage_groupviz(threshold: int, top_groups: int, per_group: int):
    csv_path = OUT / f"uf_groups_t{threshold}.csv"
    if not csv_path.exists():
        csv_path = OUT / "uf_groups.csv"
    with open(csv_path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: -int(r["size"]))
    outdir = OUT / f"groupviz_t{threshold}"
    outdir.mkdir(parents=True, exist_ok=True)
    for gi, row in enumerate(rows[:top_groups]):
        members = row["members"].split("|")
        if len(members) <= per_group:
            picked = members
        else:
            idx = np.linspace(0, len(members) - 1, per_group).astype(int)
            picked = [members[i] for i in sorted(set(idx))]
        thumbs = []
        for rel in picked:
            im = Image.open(IMG_ROOT / rel).convert("RGB")
            im.thumbnail((240, 240))
            thumbs.append((im, Path(rel).stem))
        cols = 4
        rn = (len(thumbs) + cols - 1) // cols
        cw, ch = 252, 272
        canvas = Image.new("RGB", (cols * cw, rn * ch), "white")
        dr = ImageDraw.Draw(canvas)
        for k, (im, name) in enumerate(thumbs):
            x, y = (k % cols) * cw, (k // cols) * ch
            canvas.paste(im, (x + 5, y + 24))
            dr.text((x + 5, y + 6), name[:36], fill=(200, 0, 0))
        fn = f"group{gi+1}_size{row['size']}.jpg"
        canvas.save(outdir / fn, quality=85)
        print("saved", fn)


def stage_crossviz(threshold: int):
    csv_path = OUT / f"uf_groups_t{threshold}.csv"
    if not csv_path.exists():
        csv_path = OUT / "uf_groups.csv"
    with open(csv_path, encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if "|" in r["country_set"]]
    outdir = OUT / f"crossviz_t{threshold}"
    outdir.mkdir(parents=True, exist_ok=True)
    rows = rows[:12]
    rowh, W = 340, 660
    canvas = Image.new("RGB", (W, rowh * max(1, len(rows))), "white")
    dr = ImageDraw.Draw(canvas)
    for k, r in enumerate(rows):
        y = k * rowh
        dr.text((5, y + 4),
                f"size={r['size']} countries={r['country_set']} splits={r['old_split_set']}",
                fill=(200, 0, 0))
        for j, rel in enumerate(r["members"].split("|")[:2]):
            im = Image.open(IMG_ROOT / rel).convert("RGB")
            im.thumbnail((310, 280))
            canvas.paste(im, (5 + j * 325, y + 24))
            dr.text((5 + j * 325, y + 308), Path(rel).stem[:42], fill=(0, 0, 0))
    canvas.save(outdir / "cross_groups.jpg", quality=85)
    print("cross groups:", len(rows), "->", outdir / "cross_groups.jpg")


class DSU:
    def __init__(self, n):
        self.p = list(range(n))
        self.sz = [1] * n

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.sz[ra] < self.sz[rb]:
            ra, rb = rb, ra
        self.p[rb] = ra
        self.sz[ra] += self.sz[rb]


def stage_union(phash_threshold: int, use_adjacent: bool, adj_gap: int):
    recs = load_records()
    n = len(recs)
    dsu = DSU(n)
    reason = defaultdict(set)

    # 1) MD5 完全相同：标签一致与冲突都连（防泄漏），冲突单独标记
    by_img = defaultdict(list)
    for r in recs:
        by_img[r["img_md5"]].append(r["idx"])
    md5_conflict_roots = set()
    for md5, idxs in by_img.items():
        if len(idxs) < 2:
            continue
        canon = {recs[i]["label_md5_canon"] for i in idxs}
        conflict = len(canon) > 1
        for i in idxs[1:]:
            dsu.union(idxs[0], i)
            reason[idxs[0]].add("md5")
        if conflict:
            md5_conflict_roots.add(dsu.find(idxs[0]))

    # 2) pHash 近似
    phash_pairs = []
    with open(OUT / "phash_pairs.csv", "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if int(row["distance"]) <= phash_threshold:
                phash_pairs.append((int(row["i"]), int(row["j"]), int(row["distance"])))
    for i, j, d in phash_pairs:
        dsu.union(i, j)

    # 3) 相邻帧（可选，默认关闭，待确认编号规律）
    if use_adjacent:
        with open(OUT / "adjacent_candidates.csv", "r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if int(row["seq_gap"]) <= adj_gap:
                    dsu.union(int(row["i"]), int(row["j"]))

    groups = defaultdict(list)
    for i in range(n):
        groups[dsu.find(i)].append(i)

    size_dist = Counter(len(v) for v in groups.values())
    multi = [v for v in groups.values() if len(v) >= 2]
    involved = sum(len(v) for v in multi)
    max_size = max((len(v) for v in groups.values()), default=1)

    cross_split = 0
    cross_country = 0
    conflict_groups = 0
    for members in multi:
        splits = {recs[i]["old_split"] for i in members}
        countries = {recs[i]["country"] for i in members}
        if len(splits) > 1:
            cross_split += 1
        if len(countries) > 1:
            cross_country += 1
        root = dsu.find(members[0])
        if root in md5_conflict_roots:
            conflict_groups += 1

    # 大组明细（>=5）
    big = sorted(multi, key=len, reverse=True)[:30]
    with open(OUT / "uf_groups.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["group_id", "size", "country_set", "old_split_set",
                   "cross_old_split", "md5_label_conflict", "members"])
        for gid, members in enumerate(sorted(groups.values(), key=lambda v: (-len(v), v[0])), 1):
            if len(members) < 2:
                continue
            countries = sorted({recs[i]["country"] for i in members})
            splits = sorted({recs[i]["old_split"] for i in members})
            root = dsu.find(members[0])
            w.writerow([gid, len(members), "|".join(countries), "|".join(splits),
                        int(len(splits) > 1), int(root in md5_conflict_roots),
                        "|".join(recs[i]["rel"] for i in members)])

    summary = {
        "phash_threshold": phash_threshold,
        "use_adjacent": use_adjacent,
        "adj_gap": adj_gap if use_adjacent else None,
        "total_images": n,
        "total_groups": len(groups),
        "multi_member_groups": len(multi),
        "images_in_multi_groups": involved,
        "extra_images_if_one_per_group": involved - len(multi),
        "max_group_size": max_size,
        "size_distribution": {str(k): size_dist[k] for k in sorted(size_dist)},
        "groups_cross_old_split": cross_split,
        "groups_cross_country": cross_country,
        "md5_label_conflict_groups": conflict_groups,
        "largest_groups": [
            {"size": len(m), "countries": sorted({recs[i]["country"] for i in m}),
             "splits": sorted({recs[i]["old_split"] for i in m}),
             "sample": [recs[i]["rel"] for i in m[:8]]}
            for m in big
        ],
    }
    (OUT / "uf_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "largest_groups"},
                     ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["md5", "phash", "neighbors", "samples",
                                       "adjacent", "seqdist", "conflictviz",
                                       "groupviz", "crossviz", "union", "all"])
    ap.add_argument("--max-dist", type=int, default=8)
    ap.add_argument("--phash-threshold", type=int, default=6)
    ap.add_argument("--sample-per-distance", type=int, default=8)
    ap.add_argument("--adjacent-gap", type=int, default=3)
    ap.add_argument("--adjacent-per-gap", type=int, default=8)
    ap.add_argument("--use-adjacent", action="store_true")
    ap.add_argument("--top-groups", type=int, default=3)
    ap.add_argument("--per-group", type=int, default=16)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    if args.stage in ("md5", "all"):
        stage_md5()
    if args.stage in ("phash", "all"):
        stage_phash()
    if args.stage in ("neighbors", "all"):
        stage_neighbors(args.max_dist)
    if args.stage in ("samples", "all"):
        stage_samples(args.sample_per_distance)
    if args.stage in ("adjacent", "all"):
        stage_adjacent(args.adjacent_gap, args.adjacent_per_gap)
    if args.stage in ("seqdist", "all"):
        stage_seq_distance()
    if args.stage in ("conflictviz", "all"):
        stage_conflict_viz()
    if args.stage == "groupviz":
        stage_groupviz(args.phash_threshold, args.top_groups, args.per_group)
    if args.stage == "crossviz":
        stage_crossviz(args.phash_threshold)
    if args.stage in ("union", "all"):
        stage_union(args.phash_threshold, args.use_adjacent, args.adjacent_gap)


if __name__ == "__main__":
    main()
