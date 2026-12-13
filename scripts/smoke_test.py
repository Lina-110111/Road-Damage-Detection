"""
冒烟测试：自动抽取极小子集（120/40/40 张），跑 2 epoch，几分钟内验证训练流程无误。
用法：
    python scripts/smoke_test.py                                  # CPU 默认
    python scripts/smoke_test.py --data D:/data/processed/data.yaml
    python scripts/smoke_test.py --device 0                       # 在 GPU 机器上验证 GPU 链路
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

LIMITS = {"train": 120, "val": 40, "test": 40}


def link_or_copy(src: Path, dst: Path) -> None:
    """优先硬链接（同盘瞬间完成），跨盘则退化为复制。"""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def detect_root(data_yaml: Path) -> Path | None:
    """复用训练脚本的路径修正逻辑。"""
    import yaml

    raw = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    declared = Path(raw.get("path", "."))
    parent = data_yaml.parent
    if declared.is_dir() and all((declared / f"images/{s}").is_dir() for s in LIMITS):
        return declared
    if all((parent / f"images/{s}").is_dir() for s in LIMITS):
        return parent
    return None


def build_subset(src_root: Path, dst_root: Path) -> None:
    for split, limit in LIMITS.items():
        img_dir = src_root / "images" / split
        lab_dir = src_root / "labels" / split
        images = sorted(img_dir.rglob("*.jpg"))[:limit]
        if not images:
            raise RuntimeError(f"{split} 集中找不到任何 jpg 图片")

        (dst_root / "images" / split).mkdir(parents=True, exist_ok=True)
        (dst_root / "labels" / split).mkdir(parents=True, exist_ok=True)

        for img in images:
            rel = img.relative_to(img_dir)
            label = (lab_dir / rel).with_suffix(".txt")
            link_or_copy(img, dst_root / "images" / split / img.name)
            # 空标签文件同样要复制（表示该图无病害）
            if label.is_file():
                link_or_copy(label, dst_root / "labels" / split / label.name)

        print(f"  {split}: 抽取 {len(images)} 张")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=str,
                        default=r"D:/人工智能/processed/processed/data.yaml")
    parser.add_argument("--device", type=str, default="cpu")
    parser.add_argument("--eval-test", action="store_true",
                        help="冒烟结束后额外在 40 张 test 子集上评估；默认关闭，仅用于流程验证")
    args = parser.parse_args()

    data_yaml = Path(args.data)
    if not data_yaml.is_file():
        print(f"[ERROR] data.yaml 不存在: {data_yaml}", file=sys.stderr)
        return 1

    src_root = detect_root(data_yaml)
    if src_root is None:
        print(f"[ERROR] 无法从 {data_yaml} 定位 images/train 等目录", file=sys.stderr)
        return 2

    print(f"[INFO] 数据根目录: {src_root}")
    print("[INFO] 冒烟测试只验证训练链路，不代表模型效果；默认不做 test 集评估")
    tmp_dir = Path(tempfile.mkdtemp(prefix="rdd_smoke_"))
    print(f"[INFO] 构建子集 -> {tmp_dir}")
    build_subset(src_root, tmp_dir)

    subset_yaml = tmp_dir / "data.yaml"
    subset_yaml.write_text(
        "path: " + str(tmp_dir).replace("\\", "/") + "\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "nc: 4\n"
        "names:\n  0: D00\n  1: D10\n  2: D20\n  3: D40\n",
        encoding="utf-8",
    )

    from scripts.train_yolov8 import main as train_main

    sys.argv = [
        "train_yolov8.py",
        "--data", str(subset_yaml),
        "--epochs", "2",
        "--batch", "8",
        "--imgsz", "320",
        "--device", args.device,
        "--patience", "2",
        "--workers", "0",
        "--name", "smoke_test",
        "--optimizer", "SGD",
        "--lr0", "0.01",
        "--project", str(REPO_ROOT / "runs" / "smoke"),
    ]
    if args.eval_test:
        sys.argv.append("--eval-test")
    code = train_main()

    if code == 0:
        print("\n[OK] 冒烟测试通过，可以把 --epochs/--batch/--imgsz 放大做正式训练了")
    else:
        print(f"\n[FAIL] 冒烟测试失败，退出码 {code}")

    shutil.rmtree(tmp_dir, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
