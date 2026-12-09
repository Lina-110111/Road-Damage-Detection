"""检测历史接口。"""
from fastapi import APIRouter

from ..core import config
from ..core.errors import AppError
from ..core.validators import parse_date_range, validate_pagination
from ..db import repository
from ..schemas.detection import DetectResponse, HistoryResponse

router = APIRouter(prefix="/api", tags=["历史"])


@router.get("/history", response_model=HistoryResponse, summary="分页查询检测历史")
def list_history(
    page: int = 1,
    page_size: int = config.PAGE_SIZE_DEFAULT,
    class_code: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> HistoryResponse:
    validate_pagination(page, page_size)
    if class_code and class_code not in config.CLASS_CODES.values():
        raise AppError(400, "INVALID_QUERY_PARAM", "class_code 仅支持 D00/D10/D20/D40")
    start, end = parse_date_range(start_date, end_date)

    total, items = repository.list_records(
        page=page, page_size=page_size, class_code=class_code, start=start, end=end
    )
    return HistoryResponse(total=total, page=page, page_size=page_size, items=items)


@router.get("/history/{record_id}", response_model=DetectResponse, summary="查询单次检测详情")
def get_history_detail(record_id: str) -> DetectResponse:
    record = repository.get_record(record_id)
    if record is None:
        raise AppError(404, "RECORD_NOT_FOUND", "检测记录不存在")
    return DetectResponse(**record)
