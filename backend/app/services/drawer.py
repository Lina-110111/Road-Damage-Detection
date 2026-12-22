"""使用 OpenCV 在原图上绘制检测框并保存结果图。

标签只使用 ASCII（类别代码 + 置信度），避免 cv2.putText 无法渲染中文。
路径经 numpy 读写，避免 Windows 中文路径下 cv2.imread/imwrite 失败。
"""
from pathlib import Path

import cv2
import numpy as np

from ..core.errors import AppError

_COLORS = {
    0: (0, 0, 255),
    1: (0, 140, 255),
    2: (255, 0, 255),
    3: (0, 200, 0),
}


def draw_detections(image_path: Path, detections: list[dict], output_path: Path) -> None:
    image = _imread(image_path)
    if image is None:
        raise AppError(500, "IMAGE_DECODE_FAILED", "结果图生成失败：无法读取原图")

    for detection in detections:
        x1, y1, x2, y2 = detection["bbox"]
        color = _COLORS.get(detection["class_id"], (255, 255, 255))
        cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)

        label = f"{detection['class_code']} {detection['confidence']:.2f}"
        (text_width, text_height), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
        )
        top = max(y1 - text_height - baseline, 0)
        cv2.rectangle(image, (x1, top), (x1 + text_width, top + text_height + baseline), color, -1)
        cv2.putText(
            image,
            label,
            (x1, top + text_height),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 0),
            1,
            cv2.LINE_AA,
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not _imwrite(output_path, image):
        raise AppError(500, "RESULT_SAVE_FAILED", "结果图保存失败")


def _imread(path: Path):
    data = np.fromfile(str(path), dtype=np.uint8)
    if data.size == 0:
        return None
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def _imwrite(path: Path, image) -> bool:
    success, buffer = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not success:
        return False
    Path(path).write_bytes(buffer.tobytes())
    return True
