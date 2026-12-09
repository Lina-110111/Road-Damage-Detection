"""YOLO 模型加载与推理。

权重由成员1交付到 backend/weights/best.pt（不入库）。
权重未就绪时服务仍可正常启动，但检测接口返回 503，不使用模拟结果代替真实推理。
"""
import logging
import time
from pathlib import Path

from ..core import config
from ..core.errors import AppError

logger = logging.getLogger(__name__)


class Detector:
    """进程内单例，模型在应用启动时加载一次。"""

    def __init__(self) -> None:
        self._model = None
        self._model_version: str | None = None
        self._load_error: str | None = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def model_version(self) -> str | None:
        return self._model_version

    def load(self) -> None:
        weights = config.WEIGHTS_PATH
        if not weights.exists():
            self._load_error = f"未找到模型权重 {weights}"
            logger.warning("%s，检测接口将返回 503", self._load_error)
            return
        try:
            # 延迟导入：让未安装训练依赖的环境也能启动服务
            from ultralytics import YOLO
        except ImportError as exc:
            self._load_error = "运行环境缺少 ultralytics 依赖"
            logger.error("无法导入 ultralytics：%s", exc)
            return
        try:
            self._model = YOLO(str(weights))
            self._model_version = config.MODEL_VERSION
            self._load_error = None
            logger.info("模型加载完成：%s", weights)
        except Exception:
            self._load_error = "模型加载失败"
            logger.exception("模型加载失败：%s", weights)

    def predict(self, image_path: Path) -> tuple[list[dict], float]:
        """返回 (检测列表, 推理耗时毫秒)。"""
        if self._model is None:
            raise AppError(
                503,
                "MODEL_NOT_READY",
                f"模型尚未就绪（{self._load_error or '未知原因'}），请等待模型权重交付",
            )

        started = time.perf_counter()
        try:
            results = self._model.predict(
                source=str(image_path),
                imgsz=config.MODEL_IMGSZ,
                conf=config.CONF_THRESHOLD,
                iou=config.IOU_THRESHOLD,
                verbose=False,
            )
        except Exception as exc:
            logger.exception("模型推理失败")
            raise AppError(500, "INFERENCE_FAILED", "模型推理失败") from exc
        elapsed_ms = (time.perf_counter() - started) * 1000

        return self._to_detections(results[0] if results else None), round(elapsed_ms, 1)

    @staticmethod
    def _to_detections(result) -> list[dict]:
        if result is None or result.boxes is None:
            return []
        detections: list[dict] = []
        for box in result.boxes:
            class_id = int(box.cls.item())
            detections.append(
                {
                    "class_id": class_id,
                    "class_code": config.CLASS_CODES.get(class_id, f"UNKNOWN_{class_id}"),
                    "class_name": config.CLASS_NAMES.get(class_id, "未知类别"),
                    "confidence": round(float(box.conf.item()), 4),
                    # xyxy 为原图像素坐标
                    "bbox": [int(value) for value in box.xyxy[0].tolist()],
                }
            )
        return detections


detector = Detector()
