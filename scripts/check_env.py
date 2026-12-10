"""
环境自检：在换机/开训前跑一遍，确认 GPU、依赖和数据集都就绪。
用法：
    python scripts/check_env.py
    python scripts/check_env.py --data D:/data/processed/data.yaml
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def line(char: str = "-", n: int = 62) -> None:
    print(char * n)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=str, default=r"D:/人工智能/processed/processed/data.yaml")
    args = p.parse_args()

    problems: list[str] = []
    warnings: list[str] = []

    print("=" * 62)
    print(" 环境自检 · RDD2022 YOLOv8 Baseline")
    print("=" * 62)

    # 1. Python
    print("\n[1] Python")
    print(f"    版本: {sys.version.split()[0]}")
    print(f"    解释器: {sys.executable}")
    if sys.version_info < (3, 9):
        problems.append("Python 版本低于 3.9")

    # 2. torch / CUDA
    print("\n[2] PyTorch / GPU")
    try:
        import torch
        print(f"    torch: {torch.__version__}")
        cuda_ok = torch.cuda.is_available()
        print(f"    CUDA 可用: {cuda_ok}")
        if cuda_ok:
            n = torch.cuda.device_count()
            for i in range(n):
                prop = torch.cuda.get_device_properties(i)
                vram = prop.total_memory / 1024 ** 3
                print(f"    GPU{i}: {prop.name} | 显存 {vram:.1f} GB | 算力 {prop.major}.{prop.minor}")
                if vram < 4:
                    warnings.append(f"GPU{i} 显存仅 {vram:.1f} GB，建议 batch 降到 4~8")
            print(f"    建议参数: --device 0 --batch {'32' if vram >= 10 else ('16' if vram >= 6 else '8')}")
        else:
            warnings.append("CUDA 不可用，只能用 CPU 训练（会慢 15~25 倍）")
    except ImportError:
        problems.append("torch 未安装")

    # 3. ultralytics
    print("\n[3] Ultralytics")
    try:
        import ultralytics
        print(f"    版本: {ultralytics.__version__}")
    except ImportError:
        problems.append("ultralytics 未安装")

    # 4. 依赖
    print("\n[4] 其他依赖")
    for mod in ("yaml", "PIL", "numpy"):
        try:
            __import__(mod)
            print(f"    {mod}: OK")
        except ImportError:
            problems.append(f"{mod} 未安装")

    # 5. 数据集
    print("\n[5] 数据集")
    data_yaml = Path(args.data)
    root = None
    if not data_yaml.is_file():
        problems.append(f"data.yaml 不存在: {data_yaml}")
    else:
        try:
            import yaml
            raw = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
            declared = Path(raw.get("path", "."))
            parent = data_yaml.parent
            if declared.is_dir() and all((declared / f"images/{s}").is_dir() for s in ("train", "val", "test")):
                root = declared
                print(f"    data.yaml: {data_yaml}")
                print(f"    数据根目录(声明): {root}")
            elif all((parent / f"images/{s}").is_dir() for s in ("train", "val", "test")):
                root = parent
                print(f"    data.yaml: {data_yaml}")
                print(f"    数据根目录(自动修正): {root}")
                warnings.append("data.yaml 中 path 无效，训练脚本会自动改用它所在目录")
            else:
                problems.append(f"找不到 images/train 等子目录（声明 {declared}，候选 {parent}）")
            print(f"    类别数: {raw.get('nc')} | 类别: {raw.get('names')}")
        except Exception as e:
            problems.append(f"读取 data.yaml 失败: {e}")

    if root:
        total_img = 0
        total_lab = 0
        for split in ("train", "val", "test"):
            img_dir = root / "images" / split
            lab_dir = root / "labels" / split
            imgs = list(img_dir.rglob("*.jpg")) + list(img_dir.rglob("*.png")) if img_dir.is_dir() else []
            labs = list(lab_dir.rglob("*.txt")) if lab_dir.is_dir() else []
            total_img += len(imgs)
            total_lab += len(labs)
            missing = len(imgs) - len(labs)
            flag = "OK" if missing == 0 else f"缺 {missing} 个标签"
            print(f"    {split:5s}: 图片 {len(imgs):6d} | 标签 {len(labs):6d} | {flag}")
            if missing > 0:
                warnings.append(f"{split} 有 {missing} 张图缺标签（空标注是允许的，但比例过高需检查）")
        print(f"    合计: 图片 {total_img} | 标签 {total_lab}")
        if total_img == 0:
            problems.append("数据集为空")

    # 汇总
    print("\n" + "=" * 62)
    if problems:
        print("结论：环境未就绪，共 %d 个问题" % len(problems))
        for x in problems:
            print(f"  [FAIL] {x}")
    elif warnings:
        print("结论：可以开始训练，但有 %d 条提醒" % len(warnings))
        for x in warnings:
            print(f"  [WARN] {x}")
    else:
        print("结论：环境完全就绪，可以开始训练")

    if warnings:
        print("\n提醒：")
        for x in warnings:
            print(f"  - {x}")
    print("=" * 62)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
