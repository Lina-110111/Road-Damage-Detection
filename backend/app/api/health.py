"""系统状态接口。"""
from fastapi import APIRouter

from ..core import config
from ..core.errors import AppError
from ..db.database import check_database
from ..schemas.detection import HealthResponse
from ..services.detector import detector

router = APIRouter(prefix="/api", tags=["系统"])


@router.get("/health", response_model=HealthResponse, summary="健康检查")
def health() -> HealthResponse:
    if not check_database():
        raise AppError(500, "DATABASE_ERROR", "数据库不可用")
    return HealthResponse(
        status="ok",
        model_loaded=detector.is_loaded,
        model_version=detector.model_version,
        database="ok",
        mock_mode=config.MOCK_DETECT and not detector.is_loaded,
    )
