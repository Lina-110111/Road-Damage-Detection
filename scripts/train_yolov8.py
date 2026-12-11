"""
YOLOv8 基线训练脚本（成员3 · feature/ai-baseline）
数据：RDD2022 道路病害（4 类：D00 纵向裂缝 / D10 横向裂缝 / D20 龟裂 / D40 坑槽）
数据路径：成员2 已冻结的 processed 目录（外部，通过 --data 传入）

用法：
    python scripts/train_yolov8.py --data D:/人工智能/processed/processed/data.yaml --epochs 30 --batch 16 --imgsz 640
    python scripts/train_yolov8.py --data D:/人工智能/processed/processed/data.yaml --epochs 100 --batch 32 --imgsz 640 --patience 20 --device 0 --name yolov8n_rdd2022

默认使用 yolov8n（nano），最快的基线；要更强的模型可改 --model 为 yolov8s / yolov8m。

默认训练结束后不做 test 集评估，只使用验证集结果做模型选择；
只有在最终确认模型后，才显式传入 --eval-test 在测试集上评估一次。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import yaml


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="YOLOv8 baseline training on RDD2022")
    p.add_argument("--data", type=str, required=True,
                   help="data.yaml 路径（成员2 产出的正式版）")
    p.add_argument("--model", type=str, default="yolov8n.pt",
                   help="预训练权重 / 模型名：yolov8n.pt / yolov8s.pt / yolov8m.pt")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--device", type=str, default="cpu",
                   help="cpu / 0 / 0,1 等")
    p.add_argument("--patience", type=int, default=10,
                   help="早停耐心轮数")
    p.add_argument("--project", type=str, default="runs/train",
                   help="runs 根目录")
    p.add_argument("--name", type=str, default=None,
                   help="本次运行名；默认按时间戳生成")
    p.add_argument("--workers", type=int, default=0,
                   help="Windows 上建议 0 避免多进程问题")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--resume", action="store_true",
                   help="从 last.pt 断点续训（需 --name 正确）")
    p.add_argument("--eval-test", action="store_true",
                   help="训练结束后在 test 集评估 best.pt；默认关闭，仅在最终确认模型后使用")
    p.add_argument("--cls", type=float, default=0.5,
                   help="分类损失权重，默认 0.5（与 Ultralytics 默认一致，保持不变则不改变基线行为）")
    p.add_argument("--mosaic", type=float, default=1.0,
                   help="Mosaic 增强概率，默认 1.0（与 Ultralytics 默认及基线一致）")
    p.add_argument("--optimizer", type=str, default="SGD",
                   help="SGD / Adam / AdamW")
    p.add_argument("--lr0", type=float, default=0.01,
                   help="初始学习率")
    return p.parse_args()


def resolve_data_yaml_path(data_yaml: Path) -> tuple[Path, Path]:
    """
    读取 data.yaml，如果里面 path 字段指向的目录不存在（跨机器路径硬编码），
    但 data.yaml 所在目录本身已包含 images/train、images/val、images/test，
    就生成一个临时 data.yaml，把 path 改为 data.yaml 的父目录。

    返回 (实际使用的 yaml 路径, 实际使用的根目录)
    """
    raw = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    declared_root = Path(raw.get("path", ".")).expanduser()
    yaml_parent = data_yaml.parent

    # 1) 如果声明的 path 存在且齐全，直接用
    if declared_root.is_dir() and all(
        (declared_root / f"images/{sp}").is_dir() for sp in ("train", "val", "test")
    ):
        print(f"[INFO] data.yaml path 有效: {declared_root}")
        return data_yaml, declared_root

    # 2) 否则检查 data.yaml 父目录是否就是正确的 processed 根目录
    if all((yaml_parent / f"images/{sp}").is_dir() for sp in ("train", "val", "test")):
        print(f"[INFO] data.yaml 中 path={declared_root} 不存在，改用 yaml 所在目录 {yaml_parent}")
        raw["path"] = str(yaml_parent)
        tmp = Path(tempfile.gettempdir()) / f"rdd_data_{os.getpid()}.yaml"
        tmp.write_text(yaml.safe_dump(raw, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return tmp, yaml_parent

    print(
        f"[WARN] 未找到有效数据根目录：声明 {declared_root}，候选 {yaml_parent} 都不齐全。"
        f" 请检查 processed/images/{{train,val,test}} 是否存在。",
        file=sys.stderr,
    )
    return data_yaml, declared_root


def main() -> int:
    args = parse_args()

    # 校验 data.yaml
    data_path = Path(args.data).resolve()
    if not data_path.is_file():
        print(f"[ERROR] data.yaml 不存在: {data_path}", file=sys.stderr)
        return 2

    # 自动修正 path
    data_path, data_root = resolve_data_yaml_path(data_path)
    print(f"[INFO] 最终 data.yaml: {data_path}")
    print(f"[INFO] 最终数据根目录: {data_root}")

    # 自动生成 run 名
    run_name = args.name or f"yolov8n_rdd2022_{datetime.now():%Y%m%d_%H%M%S}"
    project_path = Path(args.project).resolve()
    (project_path / run_name).mkdir(parents=True, exist_ok=True)

    # 导入 ultralytics（延迟导入，方便 --help 快速返回）
    try:
        import ultralytics
        from ultralytics import YOLO
    except ImportError:
        print("[ERROR] 未安装 ultralytics，请先 `pip install ultralytics`", file=sys.stderr)
        return 3

    import torch

    # 设备信息
    if args.device == "cpu":
        device_count = 0
        gpu_names = []
        device_info = "CPU"
    else:
        device_count = torch.cuda.device_count()
        gpu_names = [torch.cuda.get_device_name(i) for i in range(device_count)]
        device_info = f"CUDA x{device_count} ({', '.join(gpu_names)})" if device_count else "CUDA 请求但无可用卡"
    print(f"[INFO] torch={torch.__version__}  device={args.device} ({device_info})")

    # 打印训练配置并落盘
    cfg = vars(args) | {
        "data_yaml": str(data_path),
        "data_root": str(data_root),
        "run_name": run_name,
        "project_path": str(project_path),
        "torch_version": torch.__version__,
        "ultralytics_version": ultralytics.__version__,
        "cuda_version": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(),
        "gpu_names": gpu_names,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    print("[CONFIG]")
    for k, v in cfg.items():
        print(f"  {k}: {v}")
    config_name = "resume_config.json" if args.resume else "train_config.json"
    (project_path / run_name / config_name).write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 加载模型
    resume_checkpoint = None
    if args.resume:
        last_pt = project_path / run_name / "weights" / "last.pt"
        if last_pt.is_file():
            print(f"[INFO] 断点续训: {last_pt}")
            resume_checkpoint = last_pt
            model = YOLO(str(last_pt))
        else:
            print(f"[WARN] --resume 但找不到 {last_pt}，将从头训练")
            model = YOLO(args.model)
    else:
        print(f"[INFO] 加载预训练权重: {args.model}")
        model = YOLO(args.model)

    # 训练；续训时恢复 checkpoint 中的优化器、epoch 和原始参数
    if resume_checkpoint is not None:
        model.train(resume=True)
    else:
        model.train(
            data=str(data_path),
            imgsz=args.imgsz,
            epochs=args.epochs,
            batch=args.batch,
            device=args.device,
            patience=args.patience,
            project=str(project_path),
            name=run_name,
            workers=args.workers,
            seed=args.seed,
            optimizer=args.optimizer,
            lr0=args.lr0,
            cls=args.cls,
            mosaic=args.mosaic,
            # 其他常用默认项显式列出便于查阅
            close_mosaic=10,       # 最后 10 epoch 关闭 mosaic
            cos_lr=True,           # 余弦退火
            augment=True,          # 训练时增强
            val=True,              # 每 epoch 验证
            save=True,             # 保存 checkpoint
            plots=True,            # 自动绘制曲线
            exist_ok=True,         # 配置与权重必须落在同一个 run 目录
        )

    # test 集评估：默认关闭，避免调参阶段反复使用测试集
    if not args.eval_test:
        print("\n[INFO] 训练完成；未指定 --eval-test，跳过 test 集评估")
        print("[INFO] 模型选择请使用验证集结果：runs/train/<name>/results.csv")
        print(f"\n[DONE] 产物目录: {project_path / run_name}")
        return 0

    print("\n[INFO] --eval-test 已启用，在 test 集上评估 best.pt ...")
    best_pt = project_path / run_name / "weights" / "best.pt"
    if best_pt.is_file():
        best_model = YOLO(str(best_pt))
        test_output = project_path / run_name / "test"
        test_metrics = best_model.val(
            data=str(data_path), split="test", device=args.device,
            imgsz=args.imgsz, batch=args.batch, plots=True,
            project=str(project_path / run_name), name="test", exist_ok=True,
        )
        # 落盘 test 指标
        summary = {
            "run_name": run_name,
            "test_metrics": {
                "metrics/precision(B)": float(test_metrics.box.mp),
                "metrics/recall(B)": float(test_metrics.box.mr),
                "metrics/mAP50(B)": float(test_metrics.box.map50),
                "metrics/mAP50-95(B)": float(test_metrics.box.map),
                "per_class": [
                    {
                        "class_id": int(class_id),
                        "class": test_metrics.names[int(class_id)],
                        "ap50": float(ap50),
                        "ap": float(ap),
                    }
                    for class_id, ap50, ap in zip(
                        test_metrics.box.ap_class_index,
                        test_metrics.box.ap50,
                        test_metrics.box.ap,
                    )
                ],
            },
        }
        (test_output / "test_metrics.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"[WARN] 未找到 {best_pt}，跳过 test 评估")

    print(f"\n[DONE] 产物目录: {project_path / run_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
