"""查询参数校验。"""
from datetime import date

from . import config
from .errors import AppError


def parse_date_range(start_date: str | None, end_date: str | None) -> tuple[date | None, date | None]:
    """校验 YYYY-MM-DD 日期，返回闭区间日期对象。"""
    start = _parse_date(start_date, "start_date")
    end = _parse_date(end_date, "end_date")
    if start and end and start > end:
        raise AppError(400, "INVALID_DATE_RANGE", "start_date 不能晚于 end_date")
    return start, end


def _parse_date(value: str | None, field: str) -> date | None:
    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise AppError(400, "INVALID_QUERY_PARAM", f"{field} 必须是 YYYY-MM-DD 格式") from exc


def validate_pagination(page: int, page_size: int) -> None:
    if page < 1:
        raise AppError(400, "INVALID_QUERY_PARAM", "page 必须大于等于 1")
    if page_size < 1 or page_size > config.PAGE_SIZE_MAX:
        raise AppError(
            400, "INVALID_QUERY_PARAM", f"page_size 取值范围为 1-{config.PAGE_SIZE_MAX}"
        )
