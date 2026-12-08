"""
Smoke test: 在一个极小数据子集上跑 2 epoch，验证训练脚本无误。
用法：python scripts/smoke_test.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path


def main() -> int:
    data_root = Path(r"D:/人工智能/processed/processed")
    if not data_root.is_dir():
        print(f"[ERROR] 数据目录不存在: {data_root}", file=sys.stderr)
        return 1

    # 临时 data.yaml，把路径指到原目录（实际训练读原始 processed）
    data_yaml = data_root / "data.yaml"
    if not data_yaml.is_file():
        print(f"[ERROR] 缺少 data.yaml: {data_yaml}", file=sys.stderr)
        return 2

    # 导入训练脚本的 main
    from scripts.train_yolov8 import main as train_main

    sys.argv = [
        "train_yolov8.py",
        "--data", str(data_yaml),
        "--epochs", "2",
        "--batch", "4",
        "--imgsz", "320",
        "--device", "cpu",
        "--patience", "2",
        "--workers", "0",
        "--name", "smoke_test",
        "--optimizer", "SGD",
        "--lr0", "0.01",
    ]
    return train_main()


if __name__ == "__main__":
    sys.exit(main())
