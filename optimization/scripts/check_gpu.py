"""GPU 与环境自检（优化工程专用）。

用法：
    .venv\Scripts\python.exe optimization/scripts/check_gpu.py
    .venv\Scripts\python.exe optimization/scripts/check_gpu.py --data optimization/configs/dataset.yaml
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="optimization/configs/dataset.yaml")
    args = p.parse_args()
    problems: list[str] = []

    print("=" * 60)
    print(f"Python: {sys.version.split()[0]}  ({sys.executable})")

    try:
        import torch
    except ImportError:
        print("[FAIL] torch 未安装")
        return 1

    print(f"torch: {torch.__version__}  cuda_build: {torch.version.cuda}")
    print(f"cuda_available: {torch.cuda.is_available()}  device_count: {torch.cuda.device_count()}")

    if not torch.cuda.is_available():
        problems.append("CUDA 不可用：请确认安装的是 cu121 wheel 且 NVIDIA 驱动正常")
    else:
        for i in range(torch.cuda.device_count()):
            prop = torch.cuda.get_device_properties(i)
            print(f"GPU{i}: {prop.name} | {prop.total_memory / 1024 ** 3:.1f} GB | sm_{prop.major}{prop.minor}")
        a = torch.randn(1024, 1024, device="cuda")
        b = a @ a
        torch.cuda.synchronize()
        print(f"CUDA 计算测试: OK  (sum={b.sum().item():.2f})")

    try:
        import ultralytics
        print(f"ultralytics: {ultralytics.__version__}")
    except ImportError:
        problems.append("ultralytics 未安装")

    data = Path(args.data)
    if not data.is_file():
        problems.append(f"数据集配置不存在: {data}")
    else:
        raw = yaml.safe_load(data.read_text(encoding="utf-8"))
        root = Path(raw["path"])
        print(f"data.yaml: {data}  root: {root}")
        for split in ("train", "val", "test"):
            img_dir = root / "images" / split
            lab_dir = root / "labels" / split
            n_img = len(list(img_dir.rglob("*.jpg"))) if img_dir.is_dir() else 0
            n_lab = len(list(lab_dir.rglob("*.txt"))) if lab_dir.is_dir() else 0
            print(f"  {split:5s}: images={n_img:6d} labels={n_lab:6d}")
            if n_img == 0 or n_img != n_lab:
                problems.append(f"{split} 图片/标签数量异常")
        print(f"  names: {raw.get('names')}")

    print("=" * 60)
    if problems:
        for x in problems:
            print(f"[FAIL] {x}")
        return 1
    print("[OK] 环境与数据就绪")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
