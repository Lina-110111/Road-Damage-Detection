"""统计接口。"""
from fastapi import APIRouter

from ..core.validators import parse_date_range
from ..db import repository
from ..schemas.detection import StatsResponse

router = APIRouter(prefix="/api", tags=["统计"])


@router.get("/stats/summary", response_model=StatsResponse, summary="四类病害统计")
def stats_summary(start_date: str | None = None, end_date: str | None = None) -> StatsResponse:
    start, end = parse_date_range(start_date, end_date)
    return StatsResponse(**repository.stats_summary(start, end))
