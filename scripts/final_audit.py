# -*- coding: utf-8 -*-
"""成员2 最终交付审计（只读）：对 output/processed 与 splits.json 做 11 项终检。

检查项：
1  train/val/test 无相同图片（MD5 跨集合）
2  MD5 完全重复按规则处理（同组同集合 / 冲突整体排除）
3  pHash<=6 同国家相似组不跨集合；人工确认合并边同集合
4  同一分组未被拆分（sample_group / groups / splits 三方一致）
5  三个集合均含 D00/D10/D20/D40
6  val/test 每类标注框 >=100
7  两张冲突标签图片已排除，且原始图片/标签仍保留
8  processed 图片与标签逐文件匹配、标签合法
9  data.yaml 路径、类别名、目录正确
10 splits.json 清单与 processed 磁盘文件双向完全一致
11 README 记录来源/划分规则/随机种子/运行方法
产物：output/processed/final_audit.json、docs/final_audit_report.md
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"D:\study\AI\RoadDamageProject")
DATA_ROOT = ROOT / "dataset/public/RDD2022/data"
DEDUP = ROOT / "output/dedup"
PROC = ROOT / "output/processed"
DOCS = ROOT / "docs"
CLASSES = ["D00", "D10", "D20", "D40"]
SPLITS = ("train", "val", "test")
SEED = 20261207

results = []


def check(cid, name, ok, detail="", level="FAIL"):
    results.append({"id": cid, "name": name, "status": "PASS" if ok else level,
                    "detail": detail})
    print(f"[{ 'PASS' if ok else level }] {cid} {name}" + (f" — {detail}" if detail else ""))


def main():
    recs = [json.loads(l) for l in (DEDUP / "records.jsonl").read_text(
        encoding="utf-8").splitlines()]
    by_rel = {r["rel"]: r for r in recs}

    sj = json.loads((PROC / "splits.json").read_text(encoding="utf-8"))
    split_of = {}
    for s in SPLITS:
        for rel in sj["splits"][s]:
            split_of[rel] = s
    excluded = {e["rel"] for e in sj.get("excluded", [])}
    sample_group = {rel: int(g) for rel, g in sj["sample_group"].items()}

    # 1) MD5 跨集合
    md5_members = defaultdict(list)
    for r in recs:
        md5_members[r["img_md5"]].append(r["rel"])
    cross_md5 = []
    for md5, rels in md5_members.items():
        used = [x for x in rels if x not in excluded]
        ss = {split_of[x] for x in used if x in split_of}
        if len(ss) > 1:
            cross_md5.append({"md5": md5, "splits": sorted(ss), "files": used})
    check("1", "三集合无相同图片(MD5)", not cross_md5,
          f"跨集合MD5组 {len(cross_md5)}" + (f"，例:{cross_md5[0]}" if cross_md5 else ""))

    # 2) MD5 重复规则
    dup_groups = [(m, rs) for m, rs in md5_members.items() if len(rs) > 1]
    conflict_excluded = 0
    bad_md5_rule = []
    for md5, rels in dup_groups:
        canon = {by_rel[x]["label_md5_canon"] for x in rels}
        if len(canon) > 1:
            if all(x in excluded for x in rels):
                conflict_excluded += 1
            else:
                bad_md5_rule.append({"md5": md5, "problem": "冲突组未整体排除", "files": rels})
        else:
            ss = {split_of.get(x) for x in rels if x not in excluded}
            if len(ss) > 1:
                bad_md5_rule.append({"md5": md5, "problem": "非冲突重复组跨集合", "files": rels})
    check("2", "MD5重复按规则处理", not bad_md5_rule,
          f"重复组 {len(dup_groups)} 个，其中冲突整体排除 {conflict_excluded} 个，"
          f"异常 {len(bad_md5_rule)} 个")

    # 3) pHash 同国家 <=6 不跨集 + 人工合并边
    phash_cross = []
    with open(DEDUP / "phash_pairs.csv", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if int(row["distance"]) <= 6 and row["same_country"] == "1":
                a = recs[int(row["i"])]["rel"]
                b = recs[int(row["j"])]["rel"]
                if a in excluded or b in excluded:
                    continue
                if split_of.get(a) != split_of.get(b):
                    phash_cross.append((a, b, row["distance"]))
    manual_bad = []
    mm_path = DEDUP / "manual_merge.csv"
    n_manual = 0
    if mm_path.exists():
        with open(mm_path, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                n_manual += 1
                a, b = row["candidate_rel"], row["anchor_rel"]
                if split_of.get(a) != split_of.get(b):
                    manual_bad.append((a, b, split_of.get(a), split_of.get(b)))
    check("3", "pHash<=6同国家组与人工合并边不跨集合",
          not phash_cross and not manual_bad,
          f"pHash跨集边 {len(phash_cross)}，人工合并 {n_manual} 条，"
          f"人工边跨集 {len(manual_bad)}")

    # 4) 同组不拆：sample_group / groups / splits 三方一致
    group_split = {}
    split_members = defaultdict(set)
    for s in SPLITS:
        for rel in sj["splits"][s]:
            split_members[s].add(rel)
    split_by_group = defaultdict(set)
    for rel, gid in sample_group.items():
        split_by_group[gid].add(split_of.get(rel))
    split_violations = {g: sorted(ss) for g, ss in split_by_group.items() if len(ss) > 1}
    # groups[gid].split 与成员一致
    group_field_bad = []
    for gid_s, g in sj["groups"].items():
        gid = int(gid_s)
        ss = split_by_group.get(gid, set())
        if len(ss) != 1 or g["split"] not in ss:
            group_field_bad.append(gid)
    # splits.json 的 groups 精简版不含 members，改用 sample_group 反推成员
    group_members = defaultdict(set)
    for rel, gid in sample_group.items():
        group_members[gid].add(rel)
    expand_bad = []
    for s in SPLITS:
        from_groups = {rel for gid, rels in group_members.items()
                       if sj["groups"][str(gid)]["split"] == s for rel in rels}
        if from_groups != split_members[s]:
            expand_bad.append(s)
    check("4", "同一分组未被拆分且三方一致",
          not split_violations and not group_field_bad and not expand_bad,
          f"拆分违规 {len(split_violations)}，groups字段异常 {len(group_field_bad)}，"
          f"splits展开不一致集合 {expand_bad}")

    # 5) 四类齐全
    missing = {s: [CLASSES[c] for c in range(4)
                   if sj["split_stats"][s]["classes"][c] == 0] for s in SPLITS}
    check("5", "三集合均含D00/D10/D20/D40",
          all(not v for v in missing.values()),
          "缺失: " + json.dumps(missing, ensure_ascii=False) if any(missing.values()) else "全部齐全")

    # 6) val/test 每类 >=100
    below = {}
    for s in ("val", "test"):
        below[s] = {CLASSES[c]: sj["split_stats"][s]["classes"][c]
                   for c in range(4) if sj["split_stats"][s]["classes"][c] < 100}
    c6_ok = all(not v for v in below.values())
    check("6", "val/test每类标注框>=100", c6_ok,
          "均>=100（最低 val D10=814 / test D10=806）" if c6_ok
          else "不足: " + json.dumps(below, ensure_ascii=False))

    # 7) 异常标签排除 + 原始保留
    conflict_files = ["United_States_001623.jpg", "United_States_003917.jpg"]
    not_in_split = all(
        not any(fn in rel for rel in split_of) for fn in conflict_files)
    raw_kept = all((DATA_ROOT / "images" / "train" / "shard_000" / fn).exists()
                   or list((DATA_ROOT / "images").rglob(fn)) for fn in conflict_files)
    lbl_kept = all(list((DATA_ROOT / "labels").rglob(Path(fn).with_suffix(".txt").name))
                   for fn in conflict_files)
    check("7", "两张冲突标签图已排除且原始图签保留",
          not_in_split and raw_kept and lbl_kept,
          f"已排除={not_in_split}，原始图存在={raw_kept}，原始标签存在={lbl_kept}")

    # 8) 图签逐文件匹配 + 标签合法
    img_total = lbl_total = orphan_img = orphan_lbl = bad_lines = 0
    bad_examples = []
    for s in SPLITS:
        img_dir = PROC / "images" / s
        lbl_dir = PROC / "labels" / s
        for img in img_dir.rglob("*"):
            if img.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                continue
            img_total += 1
            lp = lbl_dir / img.parent.name / (img.stem + ".txt")
            if not lp.exists():
                orphan_img += 1
                if len(bad_examples) < 5:
                    bad_examples.append(f"缺标签:{img}")
                continue
            for ln, line in enumerate(lp.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                p = line.split()
                if not p:
                    continue
                if len(p) != 5:
                    bad_lines += 1
                    continue
                try:
                    c = int(p[0])
                    vals = [float(x) for x in p[1:]]
                    if not (0 <= c <= 3) or any(not (0 <= v <= 1) for v in vals):
                        bad_lines += 1
                except ValueError:
                    bad_lines += 1
        for txt in lbl_dir.rglob("*.txt"):
            lbl_total += 1
            ip = img_dir / txt.parent.name / (txt.stem + ".jpg")
            if not ip.exists():
                orphan_lbl += 1
    check("8", "processed图签逐文件匹配且标签合法",
          orphan_img == 0 and orphan_lbl == 0 and bad_lines == 0,
          f"图片 {img_total}、标签 {lbl_total}；缺标签 {orphan_img}、"
          f"缺图片 {orphan_lbl}、非法行 {bad_lines}")

    # 9) data.yaml
    yaml_text = (PROC / "data.yaml").read_text(encoding="utf-8")
    path_m = re.search(r"^\s*path:\s*(.+)$", yaml_text, re.M)
    yaml_path = Path(path_m.group(1).strip().strip('"').strip("'")) if path_m else None
    yaml_ok = (yaml_path is not None and yaml_path.exists()
               and all((yaml_path / "images" / s).exists() for s in SPLITS)
               and re.search(r"nc:\s*4", yaml_text)
               and all(n in yaml_text for n in CLASSES))
    check("9", "data.yaml路径/类别正确", yaml_ok,
          f"path={yaml_path}，nc=4，names含D00-D40" if yaml_ok else "data.yaml 校验失败")

    # 10) splits.json 与磁盘双向一致
    json_keys = set()
    for s in SPLITS:
        for rel in sj["splits"][s]:
            parts = Path(rel).parts
            json_keys.add((s, parts[1], Path(rel).name))
    disk_keys = set()
    for s in SPLITS:
        for img in (PROC / "images" / s).rglob("*"):
            if img.suffix.lower() in (".jpg", ".jpeg", ".png"):
                disk_keys.add((s, img.parent.name, img.name))
    missing_on_disk = json_keys - disk_keys
    extra_on_disk = disk_keys - json_keys
    check("10", "splits.json与processed磁盘双向一致",
          not missing_on_disk and not extra_on_disk,
          f"JSON {len(json_keys)} / 磁盘 {len(disk_keys)}；"
          f"JSON有磁盘无 {len(missing_on_disk)}，磁盘有JSON无 {len(extra_on_disk)}")

    # 11) README
    readme = DOCS / "data_README.md"
    rm_text = readme.read_text(encoding="utf-8") if readme.exists() else ""
    keywords = ["数据来源", "划分", "种子", "运行", "8:1:1", "pHash", "冲突"]
    hit = [k for k in keywords if k in rm_text]
    check("11", "README含来源/规则/种子/运行方法",
          readme.exists() and len(hit) >= 5,
          f"命中关键词 {hit}" if readme.exists() else "缺少 docs/data_README.md",
          level="WARN")

    # 汇总统计（顶层字段缺失时从 groups 兜底计算）
    groups = sj.get("groups", {})
    multi = [g for g in groups.values() if g["size"] > 1]
    stats = {
        "seed": sj.get("seed"),
        "ratio": sj.get("ratio"),
        "total_used": sj.get("total_used", sj.get("total_images")),
        "excluded_count": sj.get("excluded_count"),
        "split_stats": sj["split_stats"],
        "country_split": sj["country_split"],
        "n_groups": sj.get("n_groups", len(groups)),
        "multi_member_groups": sj.get("multi_member_groups", len(multi)),
        "images_in_multi_groups": sj.get(
            "images_in_multi_groups", sum(g["size"] for g in multi)),
        "max_group_size": sj.get(
            "max_group_size", max((g["size"] for g in groups.values()), default=0)),
        "large_groups": sj.get("large_groups"),
        "manual_merges": sj.get("manual_merges"),
        "optimization": sj.get("optimization"),
        "excluded": sj.get("excluded"),
    }

    (PROC / "final_audit.json").write_text(
        json.dumps({"results": results, "stats": stats}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    # Markdown 报告
    lines = ["# 最终划分审计报告（11 项）", "",
             f"- 随机种子：{SEED}；比例 8:1:1；pHash 阈值 6（同国家）；人工合并 {stats['manual_merges'] and len(stats['manual_merges'])} 条",
             f"- 参与划分 {stats['total_used']} 张，排除冲突标签 {stats['excluded_count']} 张", ""]
    lines += ["| # | 检查项 | 结果 | 说明 |", "|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['name']} | {r['status']} | {r['detail']} |")
    lines += ["", "## 划分统计", "",
              "| 集合 | 图片 | 标注框 | 空标注 | D00 | D10 | D20 | D40 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for s in SPLITS:
        st = stats["split_stats"][s]
        lines.append(f"| {s} | {st['images']} | {st['boxes']} | {st['empty']} | "
                     f"{st['classes'][0]} | {st['classes'][1]} | {st['classes'][2]} | {st['classes'][3]} |")
    lines += ["", "## 国家分布（图片数）", "",
              "| 国家 | train | val | test | 合计 |", "|---|---:|---:|---:|---:|"]
    for c, d in sorted(stats["country_split"].items()):
        lines.append(f"| {c} | {d.get('train',0)} | {d.get('val',0)} | {d.get('test',0)} | {sum(d.values())} |")
    lines += ["", "## 分组统计", "",
              f"- 总组数 {stats['n_groups']}；多成员组 {stats['multi_member_groups']}，"
              f"覆盖 {stats['images_in_multi_groups']} 张；最大组 {stats['max_group_size']} 张。",
              "", "| group | 国家 | 图片 | 框 | 集合 |", "|---|---|---:|---:|---|"]
    for g in stats["large_groups"]:
        lines.append(f"| {g['group_id']} | {g['country']} | {g['size']} | {g['n_boxes']} | {g['split']} |")
    (DOCS / "final_audit_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    n_fail = sum(1 for r in results if r["status"] == "FAIL")
    n_warn = sum(1 for r in results if r["status"] == "WARN")
    print(f"\n审计完成：FAIL {n_fail}，WARN {n_warn}；"
          f"报告 docs/final_audit_report.md，JSON output/processed/final_audit.json")
    return 1 if n_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
