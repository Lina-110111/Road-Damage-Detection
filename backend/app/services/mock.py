"""模拟检测：仅用于模型权重交付前的前后端联调。

通过 RD_MOCK_DETECT=true 开启，返回结构与真实接口完全一致的示例结果，
model_version 固定为 "mock"，便于前端和报告区分模拟数据与真实推理结果。
"""
import time
from pathlib import Path

from PIL import Image

from ..core import config

# 类别、置信度为固定示例值，边界框按图片尺寸等比生成
_MOCK_TEMPLATE = [
    (0, 0.8765, (0.18, 0.10, 0.30, 0.86)),   # D00 纵向裂缝
    (2, 0.7432, (0.46, 0.22, 0.72, 0.60)),   # D20 龟裂
    (3, 0.6891, (0.62, 0.66, 0.88, 0.92)),   # D40 坑槽
]


def predict(image_path: Path) -> tuple[list[dict], float]:
    """返回 (检测列表, 耗时毫秒)，签名与真实推理保持一致。"""
    started = time.perf_counter()
    with Image.open(image_path) as image:
        width, height = image.size

    detections = [
        {
            "class_id": class_id,
            "class_code": config.CLASS_CODES[class_id],
            "class_name": config.CLASS_NAMES[class_id],
            "confidence": confidence,
            "bbox": [
                int(x1 * width),
                int(y1 * height),
                int(x2 * width),
                int(y2 * height),
            ],
        }
        for class_id, confidence, (x1, y1, x2, y2) in _MOCK_TEMPLATE
    ]
    elapsed_ms = (time.perf_counter() - started) * 1000
    return detections, round(elapsed_ms, 1)
