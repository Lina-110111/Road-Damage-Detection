"""图片检测接口。"""
import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, File, UploadFile

from ..core import config
from ..core.errors import AppError
from ..db import repository
from ..schemas.detection import DetectResponse
from ..services import drawer, image_service, mock
from ..services.detector import detector

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["检测"])


@router.post("/detect/image", response_model=DetectResponse, summary="上传图片并检测")
async def detect_image(file: UploadFile = File(...)) -> DetectResponse:
    saved = await image_service.save_upload(file)
    try:
        use_mock = not detector.is_loaded and config.MOCK_DETECT
        if use_mock:
            detections, inference_time_ms = mock.predict(saved.path)
        else:
            detections, inference_time_ms = detector.predict(saved.path)
        detections = [
            {**detection, "bbox": _clamp_bbox(detection["bbox"], saved.width, saved.height)}
            for detection in detections
        ]

        counts = {code: 0 for code in config.CLASS_CODES.values()}
        for detection in detections:
            if detection["class_code"] in counts:
                counts[detection["class_code"]] += 1

        result_url = f"{config.RESULT_URL_PREFIX}/{saved.path.stem}_result.jpg"
        drawer.draw_detections(
            saved.path, detections, config.RESULT_DIR / f"{saved.path.stem}_result.jpg"
        )

        record = repository.save_record(
            record_id=uuid.uuid4().hex,
            original_filename=saved.original_filename,
            original_image_url=saved.url,
            result_image_url=result_url,
            detections=detections,
            counts=counts,
            inference_time_ms=inference_time_ms,
            model_version=(
                config.MOCK_MODEL_VERSION
                if use_mock
                else detector.model_version or config.MODEL_VERSION
            ),
            created_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )
        return DetectResponse(**record)
    except AppError:
        # 检测失败时不保留无对应记录的图片
        saved.path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        saved.path.unlink(missing_ok=True)
        logger.exception("检测流程异常")
        raise AppError(500, "INFERENCE_FAILED", "检测失败，请稍后重试") from exc


def _clamp_bbox(bbox: list[int], width: int, height: int) -> list[int]:
    """把边界框裁剪到图片范围内。"""
    x1, y1, x2, y2 = bbox
    x1 = max(0, min(x1, width - 1))
    y1 = max(0, min(y1, height - 1))
    x2 = max(x1, min(x2, width - 1))
    y2 = max(y1, min(y2, height - 1))
    return [x1, y1, x2, y2]
