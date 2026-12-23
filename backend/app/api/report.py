"""PDF 报告下载接口。"""
import logging

from fastapi import APIRouter
from fastapi.responses import FileResponse

from ..core.errors import AppError
from ..db import repository
from ..services.report import build_report

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["报告"])


@router.get("/report/{record_id}", summary="下载单次检测 PDF 报告")
def download_report(record_id: str) -> FileResponse:
    record = repository.get_record(record_id)
    if record is None:
        raise AppError(404, "RECORD_NOT_FOUND", "检测记录不存在")

    try:
        pdf_path = build_report(record)
    except AppError:
        raise
    except Exception as exc:
        logger.exception("PDF 报告生成失败")
        raise AppError(500, "REPORT_FAILED", "PDF 报告生成失败") from exc

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"road_damage_report_{record_id}.pdf",
    )
