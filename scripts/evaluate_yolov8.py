"""评估 YOLO 基线并导出测试指标、检测样例及漏检/误检案例。"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import cv2
import torch
import yaml
from ultralytics import YOLO


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Evaluate a YOLO baseline and export error cases")
    p.add_argument("--weights", type=str, required=True, help="best.pt 路径")
    p.add_argument("--data", type=str, required=True, help="data.yaml 路径")
    p.add_argument("--split", choices=("val", "test"), default="test")
    p.add_argument("--output", type=str, default=None, help="产物目录；默认带时间戳")
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--device", type=str, default="cpu")
    p.add_argument("--conf", type=float, default=0.25, help="案例分析的预测置信度阈值")
    p.add_argument("--iou", type=float, default=0.5, help="预测与真实框的匹配 IoU 阈值")
    p.add_argument("--samples", type=int, default=12, help="保存的检测效果图数量")
    p.add_argument("--errors", type=int, default=12, help="保存的漏检/误检效果图数量")
    return p.parse_args()


def resolve_data(data_yaml: Path) -> tuple[Path, Path]:
    """复用训练脚本的跨机器 data.yaml 路径修正规则。"""
    try:
        from .train_yolov8 import resolve_data_yaml_path
    except ImportError:
        from train_yolov8 import resolve_data_yaml_path
    return resolve_data_yaml_path(data_yaml)


def class_names(names: dict[int, str] | list[str]) -> dict[int, str]:
    if isinstance(names, dict):
        return {int(k): str(v) for k, v in names.items()}
    return dict(enumerate(names))


def load_ground_truth(image_path: Path, data_root: Path, split: str) -> list[dict]:
    """读取与图片对应的 YOLO 标签，并转换为原图像素坐标。"""
    from PIL import Image

    rel = image_path.relative_to(data_root / "images" / split)
    label_path = data_root / "labels" / split / rel.with_suffix(".txt")
    if not label_path.is_file():
        raise FileNotFoundError(f"缺少标签文件: {label_path}")

    with Image.open(image_path) as image:
        width, height = image.size
    boxes = []
    for line_no, line in enumerate(label_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 5:
            raise ValueError(f"{label_path}:{line_no} 不是合法的 YOLO 标签")
        class_id = int(parts[0])
        x, y, w, h = (float(v) for v in parts[1:])
        boxes.append({
            "class_id": class_id,
            "bbox": [
                (x - w / 2) * width,
                (y - h / 2) * height,
                (x + w / 2) * width,
                (y + h / 2) * height,
            ],
        })
    return boxes


def extract_predictions(result) -> list[dict]:
    if result.boxes is None:
        return []
    xyxy = result.boxes.xyxy.detach().cpu().numpy()
    classes = result.boxes.cls.detach().cpu().numpy().astype(int)
    confidences = result.boxes.conf.detach().cpu().numpy()
    return [
        {"class_id": int(cls), "confidence": float(conf), "bbox": box.tolist()}
        for cls, conf, box in zip(classes, confidences, xyxy)
    ]


def box_iou(a: list[float], b: list[float]) -> float:
    intersection = max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(
        0.0, min(a[3], b[3]) - max(a[1], b[1])
    )
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - intersection
    return intersection / union if union > 0 else 0.0


def match_boxes(
    ground_truth: list[dict], predictions: list[dict], iou_threshold: float
) -> tuple[list[int], list[int]]:
    """同类框按 IoU 建边并做最大基数一对一匹配，返回漏检和误检索引。"""
    adjacency: dict[int, list[int]] = {i: [] for i in range(len(ground_truth))}
    for gt_idx, gt in enumerate(ground_truth):
        candidates = []
        for pred_idx, pred in enumerate(predictions):
            if gt["class_id"] == pred["class_id"]:
                iou = box_iou(gt["bbox"], pred["bbox"])
                if iou >= iou_threshold:
                    candidates.append((iou, pred_idx))
        adjacency[gt_idx] = [
            pred_idx for _, pred_idx in sorted(candidates, reverse=True)
        ]

    pred_to_gt: dict[int, int] = {}

    def assign(gt_idx: int, seen: set[int]) -> bool:
        for pred_idx in adjacency[gt_idx]:
            if pred_idx in seen:
                continue
            seen.add(pred_idx)
            if pred_idx not in pred_to_gt or assign(pred_to_gt[pred_idx], seen):
                pred_to_gt[pred_idx] = gt_idx
                return True
        return False

    for gt_idx in range(len(ground_truth)):
        assign(gt_idx, set())

    matched_gt = set(pred_to_gt.values())
    matched_pred = set(pred_to_gt)
    missed = [i for i in range(len(ground_truth)) if i not in matched_gt]
    false_positive = [i for i in range(len(predictions)) if i not in matched_pred]
    return missed, false_positive


def display_box(box: dict, names: dict[int, str], prediction: bool = False) -> dict:
    result = {
        "class_id": box["class_id"],
        "class_code": names[box["class_id"]],
        "bbox": [round(v, 2) for v in box["bbox"]],
    }
    if prediction:
        result["confidence"] = round(box["confidence"], 4)
    return result


def save_annotated(result, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image = result.plot()
    ok, encoded = cv2.imencode(".jpg", image)
    if not ok:
        raise RuntimeError(f"无法编码检测图: {result.path}")
    encoded.tofile(str(output_path))


def save_error_annotated(result, case: dict, output_path: Path) -> None:
    image = result.plot()
    for box, color, prefix in (
        (case["missed"], (0, 220, 0), "MISSED GT"),
        (case["false_positive"], (0, 0, 255), "FALSE PRED"),
    ):
        for item in box:
            x1, y1, x2, y2 = (int(round(v)) for v in item["bbox"])
            label = f"{prefix} {item['class_code']}"
            if "confidence" in item:
                label += f" {item['confidence']:.2f}"
            cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                image, label, (x1, max(16, y1 - 5)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA,
            )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".jpg", image)
    if not ok:
        raise RuntimeError(f"无法编码错误案例图: {result.path}")
    encoded.tofile(str(output_path))


def evaluate(args: argparse.Namespace) -> Path:
    weights = Path(args.weights).resolve()
    data_yaml = Path(args.data).resolve()
    if not weights.is_file():
        raise FileNotFoundError(f"权重不存在: {weights}")
    if not data_yaml.is_file():
        raise FileNotFoundError(f"data.yaml 不存在: {data_yaml}")
    if not 0 < args.conf < 1 or not 0 < args.iou < 1:
        raise ValueError("--conf 和 --iou 必须在 0 到 1 之间")

    data_yaml, data_root = resolve_data(data_yaml)
    output = (Path(args.output) if args.output else Path(
        "runs/evaluation"
    ) / f"{weights.parent.parent.name}_{args.split}_{datetime.now():%Y%m%d_%H%M%S}").resolve()
    output.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(weights))
    metrics = model.val(
        data=str(data_yaml), split=args.split, imgsz=args.imgsz,
        batch=args.batch, device=args.device, conf=0.001, iou=0.7,
        plots=True, project=str(output.parent), name=output.name, exist_ok=True,
    )
    names = class_names(metrics.names)
    speed = {key: float(value) for key, value in metrics.speed.items()}
    summary = {
        "weights": str(weights),
        "data_yaml": str(data_yaml),
        "data_root": str(data_root),
        "split": args.split,
        "imgsz": args.imgsz,
        "map_confidence_threshold": 0.001,
        "map_nms_iou_threshold": 0.7,
        "device": args.device,
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0) if args.device != "cpu" and torch.cuda.is_available() else None,
        "metrics": {
            "precision": float(metrics.box.mp),
            "recall": float(metrics.box.mr),
            "mAP50": float(metrics.box.map50),
            "mAP50-95": float(metrics.box.map),
        },
        "per_class": [
            {
                "class_id": int(class_id),
                "class_code": names[int(class_id)],
                "AP50": float(ap50),
                "AP50-95": float(ap),
            }
            for class_id, ap50, ap in zip(
                metrics.box.ap_class_index, metrics.box.ap50, metrics.box.ap
            )
        ],
        "speed_ms_per_image": speed,
        "inference_fps": 1000.0 / speed["inference"] if speed.get("inference", 0) > 0 else None,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    (output / "test_metrics.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    image_dir = data_root / "images" / args.split
    if not image_dir.is_dir():
        raise FileNotFoundError(f"评估图片目录不存在: {image_dir}")
    prediction_candidates = []
    error_cases = []
    per_class_missed: Counter[int] = Counter()
    per_class_false: Counter[int] = Counter()

    results = model.predict(
        # 显式递归 glob：既可读取 shard 子目录，又由 Ultralytics 按 batch 流式加载
        source=str(image_dir / "**" / "*.*"), stream=True,
        imgsz=args.imgsz, batch=args.batch, conf=args.conf,
        device=args.device, verbose=False,
    )
    for result in results:
        image_path = Path(result.path).resolve()
        predictions = extract_predictions(result)
        if predictions:
            prediction_candidates.append((image_path, predictions))
        ground_truth = load_ground_truth(image_path, data_root, args.split)
        missed, false_positive = match_boxes(ground_truth, predictions, args.iou)
        if not missed and not false_positive:
            continue
        rel = image_path.relative_to(image_dir)
        case = {
            "image": rel.as_posix(),
            "missed": [display_box(ground_truth[i], names) for i in missed],
            "false_positive": [display_box(predictions[i], names, True) for i in false_positive],
        }
        error_cases.append(case)
        per_class_missed.update(ground_truth[i]["class_id"] for i in missed)
        per_class_false.update(predictions[i]["class_id"] for i in false_positive)

    prediction_candidates.sort(
        key=lambda item: (len({p["class_id"] for p in item[1]}), len(item[1]), str(item[0])),
        reverse=True,
    )
    for index, (image_path, _) in enumerate(prediction_candidates[:args.samples], 1):
        result = model.predict(
            source=str(image_path), imgsz=args.imgsz, conf=args.conf,
            device=args.device, verbose=False,
        )[0]
        save_annotated(result, output / "prediction_samples" / f"{index:02d}_{image_path.stem}.jpg")

    error_cases.sort(
        key=lambda case: (len(case["missed"]) + len(case["false_positive"]), case["image"]),
        reverse=True,
    )
    for index, case in enumerate(error_cases[:args.errors], 1):
        image_path = image_dir / case["image"]
        result = model.predict(
            source=str(image_path), imgsz=args.imgsz, conf=args.conf,
            device=args.device, verbose=False,
        )[0]
        image_name = f"{index:02d}_{image_path.stem}.jpg"
        save_error_annotated(result, case, output / "error_cases" / image_name)
        case["visualization"] = f"error_cases/{image_name}"

    error_summary = {
        "method": "同一类别预测框与真实框按 IoU 阈值建边，并进行最大基数一对一匹配",
        "confidence_threshold": args.conf,
        "iou_threshold": args.iou,
        "note": "该逐图分析使用固定置信度阈值，不等同于 mAP 的全阈值计算；误检包含类别不匹配及无匹配真实框的预测。",
        "images_with_errors": len(error_cases),
        "missed_total": sum(per_class_missed.values()),
        "false_positive_total": sum(per_class_false.values()),
        "per_class": [
            {
                "class_id": class_id,
                "class_code": names[class_id],
                "missed": per_class_missed[class_id],
                "false_positive": per_class_false[class_id],
            }
            for class_id in sorted(names)
        ],
        "cases": error_cases,
    }
    (output / "error_analysis.json").write_text(
        json.dumps(error_summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n[DONE] 评估产物: {output.resolve()}")
    print(json.dumps(summary["metrics"], ensure_ascii=False, indent=2))
    return output


def main() -> int:
    evaluate(parse_args())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
