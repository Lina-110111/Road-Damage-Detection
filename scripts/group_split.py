# -*- coding: utf-8 -*-
"""成员2 第二阶段：同国家约束的近似分组 + 按组 8:1:1 分层划分。

规则（2026-12-08 组长确认）：
- pHash 汉明距离 <=6 且同国家才合并；MD5 完全相同也合并（标签冲突组除外，整体排除）。
- 相似图只分组、不删除；划分时整组进同一 split，不跨 train/val/test。
- 国家内按“图片数 + 四类框数”贪心平衡，大组优先；固定随机种子，可复现。
- 标签冲突且无法判定优劣的图片暂不纳入正式训练（excluded），原始数据不动。
- 产物全部写入 output/processed；splits.json/data.yaml 为草稿，审核通过后再冻结。

用法：
  python scripts/group_split.py build     # 只建组、统计，不复制文件
  python scripts/group_split.py copy      # 复制图片/标签到 processed（在 build 之后）
  python scripts/group_split.py all       # build + copy
"""
import csv
import json
import random
import shutil
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"D:\study\AI\RoadDamageProject")
DATA_ROOT = ROOT / "dataset/public/RDD2022/data"
IMG_ROOT = DATA_ROOT / "images"
LBL_ROOT = DATA_ROOT / "labels"
DEDUP = ROOT / "output/dedup"
PROC = ROOT / "output/processed"
SPLIT_DIR = PROC / "splits"

SEED = 20261207
RATIO = {"train": 0.8, "val": 0.1, "test": 0.1}
PHASH_T = 6
CLASS_NAMES = {0: "D00", 1: "D10", 2: "D20", 3: "D40"}
LARGE_GROUP = 10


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


def load_records():
    recs = []
    with open(DEDUP / "records.jsonl", encoding="utf-8") as f:
        for line in f:
            recs.append(json.loads(line))
    return recs


def class_counts_of(rel):
    """读取标签，返回四类框数与总框数。rel 相对 images 根（含 train/valid/test 层）。"""
    lp = LBL_ROOT / Path(rel).with_suffix(".txt")
    cc = [0, 0, 0, 0]
    if lp.exists():
        for line in lp.read_text(encoding="utf-8", errors="replace").splitlines():
            p = line.split()
            if len(p) == 5:
                try:
                    c = int(p[0])
                except ValueError:
                    continue
                if 0 <= c <= 3:
                    cc[c] += 1
    return cc, sum(cc)


def country_cost(cur_img, cur_cc, total_img, total_cc):
    """国家内图片数+四类框数相对 8:1:1 目标的平方误差（越小越均衡）。"""
    cost = 0.0
    for s in RATIO:
        ti = total_img * RATIO[s]
        cost += ((cur_img[s] - ti) / (ti + 1.0)) ** 2
        for c in range(4):
            tc = total_cc[c] * RATIO[s]
            cost += ((cur_cc[s][c] - tc) / (tc + 1.0)) ** 2
    return cost


def local_optimize(groups, split_of_group, max_moves_per_country=40):
    """在不拆组、不移动大组(>=10)、不破坏 val/test 每类>=100 的前提下，
    对每个国家做“最优单组移动”的局部搜索：每轮选使国家相对误差下降最多的
    一个移动，每个组至多移动一次（避免来回震荡），每国最多 max_moves_per_country 次。
    若没有任何严格下降的移动，则保留贪心结果。"""
    by_country = defaultdict(list)
    for gid, g in groups.items():
        by_country[g["country"]].append(gid)

    g_img = {s: 0 for s in RATIO}
    g_cc = {s: [0, 0, 0, 0] for s in RATIO}
    for gid, g in groups.items():
        s = split_of_group[gid]
        g_img[s] += g["size"]
        for c in range(4):
            g_cc[s][c] += g["class_counts"][c]

    def threshold_ok():
        return all(g_cc[s][c] >= 100 for s in ("val", "test") for c in range(4))

    def global_snapshot():
        return {s: {"images": g_img[s], "classes": list(g_cc[s])} for s in RATIO}

    before_global = global_snapshot()
    moves = []
    per_country = {}
    total_before = 0.0
    total_after = 0.0

    for country, gids in by_country.items():
        total_img = sum(groups[g]["size"] for g in gids)
        total_cc = [sum(groups[g]["class_counts"][c] for g in gids) for c in range(4)]
        cur_img = {s: 0 for s in RATIO}
        cur_cc = {s: [0, 0, 0, 0] for s in RATIO}
        for gid in gids:
            s = split_of_group[gid]
            cur_img[s] += groups[gid]["size"]
            for c in range(4):
                cur_cc[s][c] += groups[gid]["class_counts"][c]

        before = country_cost(cur_img, cur_cc, total_img, total_cc)
        total_before += before
        cur_cost = before
        moved_once = set()
        n_moves = 0

        for _ in range(max_moves_per_country):
            best = None  # (delta, gid, new_split)
            for gid in gids:
                g = groups[gid]
                if g["size"] >= LARGE_GROUP or gid in moved_once:
                    continue
                old = split_of_group[gid]
                for new in ("train", "val", "test"):
                    if new == old:
                        continue
                    for c in range(4):
                        cur_cc[old][c] -= g["class_counts"][c]
                        cur_cc[new][c] += g["class_counts"][c]
                        g_cc[old][c] -= g["class_counts"][c]
                        g_cc[new][c] += g["class_counts"][c]
                    cur_img[old] -= g["size"]
                    cur_img[new] += g["size"]
                    g_img[old] -= g["size"]
                    g_img[new] += g["size"]

                    ok = threshold_ok()
                    cand = country_cost(cur_img, cur_cc, total_img, total_cc)
                    if ok and cand < cur_cost - 1e-12:
                        delta = cand - cur_cost
                        if best is None or delta < best[0]:
                            best = (delta, gid, new, cand)

                    # 回滚模拟
                    for c in range(4):
                        cur_cc[old][c] += g["class_counts"][c]
                        cur_cc[new][c] -= g["class_counts"][c]
                        g_cc[old][c] += g["class_counts"][c]
                        g_cc[new][c] -= g["class_counts"][c]
                    cur_img[old] += g["size"]
                    cur_img[new] -= g["size"]
                    g_img[old] += g["size"]
                    g_img[new] -= g["size"]

            if best is None:
                break
            delta, gid, new, cand = best
            g = groups[gid]
            old = split_of_group[gid]
            # 正式应用
            for c in range(4):
                cur_cc[old][c] -= g["class_counts"][c]
                cur_cc[new][c] += g["class_counts"][c]
                g_cc[old][c] -= g["class_counts"][c]
                g_cc[new][c] += g["class_counts"][c]
            cur_img[old] -= g["size"]
            cur_img[new] += g["size"]
            g_img[old] -= g["size"]
            g_img[new] += g["size"]
            split_of_group[gid] = new
            moved_once.add(gid)
            n_moves += 1
            cur_cost = cand
            moves.append({
                "group_id": gid, "country": country, "size": g["size"],
                "boxes": g["n_boxes"], "from": old, "to": new,
                "class_counts": g["class_counts"],
            })

        after = country_cost(cur_img, cur_cc, total_img, total_cc)
        total_after += after
        per_country[country] = {
            "cost_before": round(before, 6),
            "cost_after": round(after, 6),
            "moves": n_moves,
        }

    after_global = global_snapshot()
    return {
        "applied": total_after < total_before - 1e-9,
        "cost_before": round(total_before, 6),
        "cost_after": round(total_after, 6),
        "moved_groups": len(moves),
        "moved_images": sum(m["size"] for m in moves),
        "locked_large_groups": sum(1 for g in groups.values() if g["size"] >= LARGE_GROUP),
        "max_moves_per_country": max_moves_per_country,
        "before_global": before_global,
        "after_global": after_global,
        "per_country": per_country,
        "moves": moves,
    }


def build_groups():
    recs = load_records()
    n = len(recs)
    print(f"记录 {n} 条，开始统计类别框 ...")
    for i, r in enumerate(recs):
        cc, nb = class_counts_of(r["rel"])
        r["classes"] = cc
        r["n_box"] = nb
        if (i + 1) % 4000 == 0:
            print(f"  标签 {i+1}/{n}", flush=True)

    dsu = DSU(n)

    # MD5 完全相同：同图合并；标签规范化不一致的组标记为冲突
    by_md5 = defaultdict(list)
    for r in recs:
        by_md5[r["img_md5"]].append(r["idx"])
    conflict_roots = set()
    md5_dup_groups = []
    for md5, idxs in by_md5.items():
        if len(idxs) < 2:
            continue
        canon = {recs[i]["label_md5_canon"] for i in idxs}
        conflict = len(canon) > 1
        for i in idxs[1:]:
            dsu.union(idxs[0], i)
        if conflict:
            root = dsu.find(idxs[0])
            conflict_roots.add(root)
            md5_dup_groups.append({
                "md5": md5, "size": len(idxs),
                "members": [recs[i]["rel"] for i in idxs],
                "reason": "图片MD5相同但标签规范化哈希不一致",
            })

    # pHash <=6 且同国家才合并（不跨国）
    phash_pairs = []
    with open(DEDUP / "phash_pairs.csv", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if int(row["distance"]) <= PHASH_T and row["same_country"] == "1":
                i, j = int(row["i"]), int(row["j"])
                dsu.union(i, j)
                phash_pairs.append((i, j, int(row["distance"])))

    # 人工确认的额外合并边（pHash=8 但看图确认为同路段/同场景；见 manual_merge.csv）
    rel_to_idx = {r["rel"]: r["idx"] for r in recs}
    manual_merges = []
    mm_path = DEDUP / "manual_merge.csv"
    if mm_path.exists():
        with open(mm_path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                a = rel_to_idx.get(row["candidate_rel"])
                b = rel_to_idx.get(row["anchor_rel"])
                if a is None or b is None:
                    raise RuntimeError(f"manual_merge 引用了不存在的文件: {row}")
                dsu.union(a, b)
                manual_merges.append({
                    "candidate": row["candidate_rel"],
                    "anchor": row["anchor_rel"],
                    "distance": int(row["distance"]),
                    "country": row["country"],
                    "assigned_split": row.get("assigned_split", ""),
                    "reason": row["reason"],
                    "confirmed_by": row.get("confirmed_by", ""),
                    "date": row.get("date", ""),
                })

    # 排除标签冲突组（暂不纳入正式训练）
    excluded = []
    excluded_idx = set()
    for r in recs:
        if dsu.find(r["idx"]) in conflict_roots:
            excluded_idx.add(r["idx"])
            excluded.append({
                "rel": r["rel"], "country": r["country"], "seq": r["seq"],
                "img_md5": r["img_md5"], "n_box": r["n_box"],
                "reason": "MD5完全相同但标签不一致，无法自动判定优劣，暂不纳入正式训练，原始文件保留",
            })

    # 汇总组（仅 included）
    root_members = defaultdict(list)
    for i in range(n):
        if i not in excluded_idx:
            root_members[dsu.find(i)].append(i)

    groups = {}
    gid_of_idx = {}
    for gid, (root, idxs) in enumerate(
            sorted(root_members.items(), key=lambda kv: min(kv[1])), start=1):
        countries = {recs[i]["country"] for i in idxs}
        assert len(countries) == 1, f"组{gid}跨国: {countries}"
        cc = [0, 0, 0, 0]
        for i in idxs:
            for c in range(4):
                cc[c] += recs[i]["classes"][c]
        g = {
            "group_id": gid,
            "country": next(iter(countries)),
            "size": len(idxs),
            "n_boxes": sum(cc),
            "class_counts": cc,
            "empty": sum(1 for i in idxs if recs[i]["n_box"] == 0),
            "members": [recs[i]["rel"] for i in idxs],
            "min_seq": min(recs[i]["seq"] for i in idxs),
            "max_seq": max(recs[i]["seq"] for i in idxs),
        }
        groups[gid] = g
        for i in idxs:
            gid_of_idx[i] = gid

    # 国家内贪心分配
    rng = random.Random(SEED)
    by_country = defaultdict(list)
    for gid, g in groups.items():
        by_country[g["country"]].append(gid)

    split_of_group = {}
    split_stats = {s: {"images": 0, "boxes": 0, "classes": [0, 0, 0, 0], "empty": 0}
                   for s in RATIO}

    for country, gids in by_country.items():
        total_img = sum(groups[g]["size"] for g in gids)
        total_cc = [sum(groups[g]["class_counts"][c] for g in gids) for c in range(4)]
        target_img = {s: total_img * RATIO[s] for s in RATIO}
        target_cc = {s: [total_cc[c] * RATIO[s] for c in range(4)] for s in RATIO}

        # 大组优先；同规模随机 tie-break
        ordered = sorted(gids, key=lambda gid: (-groups[gid]["n_boxes"],
                                                -groups[gid]["size"],
                                                rng.random()))
        cur_img = {s: 0 for s in RATIO}
        cur_cc = {s: [0, 0, 0, 0] for s in RATIO}

        for gid in ordered:
            g = groups[gid]
            best_s, best_score = None, None
            for s in ("train", "val", "test"):
                ni = cur_img[s] + g["size"]
                ncc = [cur_cc[s][c] + g["class_counts"][c] for c in range(4)]
                # 放入后的相对缺口率：越接近目标、越不超配，分数越高
                img_gap = (target_img[s] - ni) / (target_img[s] + 1.0)
                cls_gaps = []
                for c in range(4):
                    if target_cc[s][c] > 0:
                        cls_gaps.append((target_cc[s][c] - ncc[c]) / (target_cc[s][c] + 1.0))
                cls_gap = sum(cls_gaps) / len(cls_gaps) if cls_gaps else 0.0
                score = img_gap + cls_gap
                if best_score is None or score > best_score + 1e-9:
                    best_score, best_s = score, s
                elif abs(score - best_score) <= 1e-9 and rng.random() < 0.5:
                    best_s = s
            split_of_group[gid] = best_s
            cur_img[best_s] += g["size"]
            for c in range(4):
                cur_cc[best_s][c] += g["class_counts"][c]

    # 组级类别平衡局部优化（整组移动；不拆组、不移动大组、不破坏门槛）。
    # 仅当“图片数偏离8:1:1不恶化 且 四类占比偏差下降”时才采纳，否则保留贪心结果。
    def share_deviation(glob):
        ti = sum(glob[s]["images"] for s in RATIO)
        img_dev = max(abs(glob[s]["images"] / ti - RATIO[s]) for s in RATIO)
        tc = [sum(glob[s]["classes"][c] for s in RATIO) for c in range(4)]
        cls_dev = 0.0
        for s in RATIO:
            for c in range(4):
                cls_dev = max(cls_dev, abs(glob[s]["classes"][c] / tc[c] - RATIO[s]))
        return img_dev, cls_dev

    greedy_split = dict(split_of_group)
    candidate_split = dict(split_of_group)
    optimization = local_optimize(groups, candidate_split)
    img_b, cls_b = share_deviation(optimization["before_global"])
    img_a, cls_a = share_deviation(optimization["after_global"])
    adopt = (img_a <= img_b + 1e-9) and (cls_a < cls_b - 1e-9)
    optimization["adopted"] = adopt
    optimization["image_deviation_before"] = round(img_b, 6)
    optimization["image_deviation_after"] = round(img_a, 6)
    optimization["class_deviation_before"] = round(cls_b, 6)
    optimization["class_deviation_after"] = round(cls_a, 6)
    if adopt:
        split_of_group = candidate_split
        print(f"类别优化已采纳: cost {optimization['cost_before']}->{optimization['cost_after']}, "
              f"移动 {optimization['moved_groups']} 组")
    else:
        split_of_group = greedy_split
        optimization["reject_reason"] = (
            "局部搜索未同时改善图片比例与类别比例（图片偏差 "
            f"{img_b:.4f}->{img_a:.4f}，类别偏差 {cls_b:.4f}->{cls_a:.4f}），"
            "按“不强行追求比例、不拆组”原则保留贪心划分")
        print(f"类别优化未采纳，保留贪心: img_dev {img_b:.4f}->{img_a:.4f}, "
              f"cls_dev {cls_b:.4f}->{cls_a:.4f}")

    # 汇总每个 split
    sample_split = {}
    for gid, g in groups.items():
        s = split_of_group[gid]
        g["split"] = s
        st = split_stats[s]
        st["images"] += g["size"]
        st["boxes"] += g["n_boxes"]
        st["empty"] += g["empty"]
        for c in range(4):
            st["classes"][c] += g["class_counts"][c]
        for rel in g["members"]:
            sample_split[rel] = s

    # 国家 x split
    country_split = defaultdict(lambda: Counter())
    for g in groups.values():
        country_split[g["country"]][g["split"]] += g["size"]

    # 大组
    large = sorted(
        [{"group_id": g["group_id"], "country": g["country"], "size": g["size"],
          "n_boxes": g["n_boxes"], "split": g["split"],
          "seq_range": [g["min_seq"], g["max_seq"]],
          "sample": g["members"][:6]}
         for g in groups.values() if g["size"] >= LARGE_GROUP],
        key=lambda x: -x["size"])

    # 校验
    checks = {}
    checks["all_groups_single_split"] = all(
        len({sample_split[m] for m in g["members"]}) == 1 for g in groups.values())
    checks["total_used"] = sum(g["size"] for g in groups.values())
    checks["excluded"] = len(excluded)
    for s in ("train", "val", "test"):
        checks[f"{s}_has_all_4_classes"] = all(v > 0 for v in split_stats[s]["classes"])
    checks["val_each_class_ge100"] = all(v >= 100 for v in split_stats["val"]["classes"])
    checks["test_each_class_ge100"] = all(v >= 100 for v in split_stats["test"]["classes"])
    # 组不跨集合（再次按成员核对）
    cross = []
    for g in groups.values():
        ss = {sample_split[m] for m in g["members"]}
        if len(ss) > 1:
            cross.append(g["group_id"])
    checks["cross_split_groups"] = cross

    result = {
        "status": "draft_pending_review",
        "frozen": False,
        "seed": SEED,
        "ratio": RATIO,
        "phash_threshold": PHASH_T,
        "same_country_only": True,
        "total_records": n,
        "total_used": checks["total_used"],
        "excluded_count": len(excluded),
        "excluded": excluded,
        "md5_conflict_groups": md5_dup_groups,
        "phash_pairs_used": len(phash_pairs),
        "manual_merges": manual_merges,
        "manual_merge_count": len(manual_merges),
        "optimization": optimization,
        "n_groups": len(groups),
        "multi_member_groups": sum(1 for g in groups.values() if g["size"] > 1),
        "images_in_multi_groups": sum(g["size"] for g in groups.values() if g["size"] > 1),
        "max_group_size": max(g["size"] for g in groups.values()),
        "split_stats": split_stats,
        "country_split": {k: dict(v) for k, v in country_split.items()},
        "large_groups": large,
        "checks": checks,
        "groups": {str(gid): {
            "country": g["country"], "size": g["size"], "n_boxes": g["n_boxes"],
            "class_counts": g["class_counts"], "empty": g["empty"],
            "split": g["split"], "seq_range": [g["min_seq"], g["max_seq"]],
        } for gid, g in groups.items()},
        "sample_group": {rel: gid for gid, g in groups.items() for rel in g["members"]},
        "splits": {s: [rel for g in groups.values() if g["split"] == s for rel in g["members"]]
                   for s in ("train", "val", "test")},
    }

    DEDUP.mkdir(parents=True, exist_ok=True)
    (DEDUP / "group_split_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # 给复制阶段用的精简成员清单
    (DEDUP / "group_members.json").write_text(json.dumps(
        {str(gid): g["members"] for gid, g in groups.items()}, ensure_ascii=False),
        encoding="utf-8")

    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("excluded", "md5_conflict_groups", "large_groups",
                                   "groups", "sample_group", "splits")},
                     ensure_ascii=False, indent=2))
    print("大组(>=10):", [(x["group_id"], x["country"], x["size"], x["split"]) for x in large])
    return result


def copy_files(freeze=False):
    result = json.loads((DEDUP / "group_split_result.json").read_text(encoding="utf-8"))
    if PROC.exists():
        for sub in ("images", "labels", "splits"):
            p = PROC / sub
            if p.exists():
                shutil.rmtree(p)
    for sub in ("images", "labels", "splits"):
        (PROC / sub).mkdir(parents=True, exist_ok=True)

    tasks = []
    for s in ("train", "val", "test"):
        for rel in result["splits"][s]:
            parts = list(Path(rel).parts)
            shard = parts[1]
            img_src = IMG_ROOT / rel
            lbl_src = LBL_ROOT / Path(rel).with_suffix(".txt")
            img_dst = PROC / "images" / s / shard / Path(rel).name
            lbl_dst = PROC / "labels" / s / shard / Path(rel).with_suffix(".txt").name
            tasks.append((img_src, img_dst, lbl_src, lbl_dst))

    def one(t):
        img_src, img_dst, lbl_src, lbl_dst = t
        img_dst.parent.mkdir(parents=True, exist_ok=True)
        lbl_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(img_src, img_dst)
        if lbl_src.exists():
            shutil.copy2(lbl_src, lbl_dst)
        return True

    with ThreadPoolExecutor(max_workers=8) as ex:
        done = 0
        for _ in ex.map(one, tasks):
            done += 1
            if done % 4000 == 0:
                print(f"  复制 {done}/{len(tasks)}", flush=True)
    print(f"复制完成 {len(tasks)} 个样本（图+标签）")

    # splits 清单 txt
    for s in ("train", "val", "test"):
        with open(SPLIT_DIR / f"{s}.txt", "w", encoding="utf-8") as f:
            for rel in result["splits"][s]:
                f.write(rel + "\n")

    # data.yaml：freeze=True 时为正式版（无草稿注释）
    yaml_header = "" if freeze else "# DRAFT 草稿，尚未冻结；审核通过后再改为正式 data.yaml\n"
    yaml_text = yaml_header + (
        f"path: {PROC.as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "nc: 4\n"
        "names:\n"
        "  0: D00\n"
        "  1: D10\n"
        "  2: D20\n"
        "  3: D40\n"
    )
    (PROC / "data.yaml").write_text(yaml_text, encoding="utf-8")

    # split_stats.csv
    with open(PROC / "split_stats.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["split", "images", "boxes", "empty", "D00", "D10", "D20", "D40"])
        for s in ("train", "val", "test"):
            st = result["split_stats"][s]
            w.writerow([s, st["images"], st["boxes"], st["empty"], *st["classes"]])
        tot = [sum(result["split_stats"][s][k] for s in ("train", "val", "test"))
               for k in ("images", "boxes", "empty")]
        cc = [sum(result["split_stats"][s]["classes"][c] for s in ("train", "val", "test"))
              for c in range(4)]
        w.writerow(["total", *tot, *cc])

    # 国家分布
    with open(PROC / "country_distribution.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["country", "train", "val", "test", "total"])
        for country, d in sorted(result["country_split"].items()):
            w.writerow([country, d.get("train", 0), d.get("val", 0), d.get("test", 0),
                        sum(d.values())])

    # 大组
    with open(PROC / "large_groups.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["group_id", "country", "size", "boxes", "split", "seq_min", "seq_max"])
        for g in result["large_groups"]:
            w.writerow([g["group_id"], g["country"], g["size"], g["n_boxes"],
                        g["split"], g["seq_range"][0], g["seq_range"][1]])

    # splits.json：freeze=True 时冻结（status=frozen, frozen=true）
    splits_json = {
        "status": "frozen" if freeze else result["status"],
        "frozen": freeze,
        "seed": result["seed"],
        "ratio": result["ratio"],
        "phash_threshold": result["phash_threshold"],
        "same_country_only": True,
        "manual_merges": result["manual_merges"],
        "optimization": {k: v for k, v in result["optimization"].items() if k != "moves"},
        "root": PROC.as_posix(),
        "total_images": result["total_used"],
        "total_used": result["total_used"],
        "excluded_count": result["excluded_count"],
        "excluded": result["excluded"],
        "n_groups": result["n_groups"],
        "multi_member_groups": result["multi_member_groups"],
        "images_in_multi_groups": result["images_in_multi_groups"],
        "max_group_size": result["max_group_size"],
        "phash_pairs_used": result["phash_pairs_used"],
        "manual_merge_count": result["manual_merge_count"],
        "splits": result["splits"],
        "sample_group": result["sample_group"],
        "groups": result["groups"],
        "split_stats": result["split_stats"],
        "country_split": result["country_split"],
        "large_groups": result["large_groups"],
        "checks": result["checks"],
    }
    (PROC / "splits.json").write_text(
        json.dumps(splits_json, ensure_ascii=False, indent=2), encoding="utf-8")
    print("splits.json / data.yaml / 统计 CSV 已写入", PROC)


if __name__ == "__main__":
    args = sys.argv[1:]
    freeze = "--freeze" in args
    stage = next((a for a in args if not a.startswith("--")), "all")
    if stage in ("build", "all"):
        build_groups()
    if stage in ("copy", "all"):
        copy_files(freeze=freeze)
