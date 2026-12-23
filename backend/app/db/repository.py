"""检测记录的数据访问层。"""
import json
import logging
import sqlite3
from datetime import date

from ..core import config
from ..core.errors import AppError
from .database import session

logger = logging.getLogger(__name__)

INSERT_SQL = """
INSERT INTO detection_records (
    record_id, original_filename, original_image_url, result_image_url,
    detections, counts, class_codes, detection_total,
    inference_time_ms, model_version, created_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def save_record(
    *,
    record_id: str,
    original_filename: str,
    original_image_url: str,
    result_image_url: str,
    detections: list[dict],
    counts: dict[str, int],
    inference_time_ms: float,
    model_version: str,
    created_at: str,
) -> dict:
    # 只记录本次实际出现的类别，供按类别筛选使用
    present_codes = [code for code, number in counts.items() if number > 0]
    class_codes = f",{','.join(present_codes)}," if present_codes else ""
    try:
        with session() as connection:
            connection.execute(
                INSERT_SQL,
                (
                    record_id,
                    original_filename,
                    original_image_url,
                    result_image_url,
                    json.dumps(detections, ensure_ascii=False),
                    json.dumps(counts, ensure_ascii=False),
                    class_codes,
                    len(detections),
                    inference_time_ms,
                    model_version,
                    created_at,
                ),
            )
    except sqlite3.Error as exc:
        logger.exception("写入检测记录失败")
        raise AppError(500, "DATABASE_ERROR", "保存检测记录失败") from exc

    return {
        "record_id": record_id,
        "original_image_url": original_image_url,
        "result_image_url": result_image_url,
        "detections": detections,
        "counts": counts,
        "inference_time_ms": inference_time_ms,
        "created_at": created_at,
        "model_version": model_version,
    }


def list_records(
    *,
    page: int,
    page_size: int,
    class_code: str | None,
    start: date | None,
    end: date | None,
) -> tuple[int, list[dict]]:
    where, params = _build_where(class_code, start, end)
    try:
        with session() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM detection_records {where}", params
            ).fetchone()[0]
            rows = connection.execute(
                f"SELECT * FROM detection_records {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                (*params, page_size, (page - 1) * page_size),
            ).fetchall()
    except sqlite3.Error as exc:
        logger.exception("查询检测历史失败")
        raise AppError(500, "DATABASE_ERROR", "查询检测历史失败") from exc

    return total, [_row_to_summary(row) for row in rows]


def get_record(record_id: str) -> dict | None:
    try:
        with session() as connection:
            row = connection.execute(
                "SELECT * FROM detection_records WHERE record_id = ?", (record_id,)
            ).fetchone()
    except sqlite3.Error as exc:
        logger.exception("查询检测记录失败")
        raise AppError(500, "DATABASE_ERROR", "查询检测记录失败") from exc

    if row is None:
        return None
    return {
        "record_id": row["record_id"],
        "original_image_url": row["original_image_url"],
        "result_image_url": row["result_image_url"],
        "detections": json.loads(row["detections"]),
        "counts": json.loads(row["counts"]),
        "inference_time_ms": row["inference_time_ms"],
        "created_at": row["created_at"],
        "model_version": row["model_version"],
        "original_filename": row["original_filename"],
    }


def stats_summary(start: date | None, end: date | None) -> dict:
    where, params = _build_where(None, start, end)
    try:
        with session() as connection:
            totals = connection.execute(
                f"SELECT COUNT(*) AS total_records, "
                f"COALESCE(SUM(detection_total), 0) AS total_detections "
                f"FROM detection_records {where}",
                params,
            ).fetchone()
            count_rows = connection.execute(
                f"SELECT counts FROM detection_records {where}", params
            ).fetchall()
            daily_rows = connection.execute(
                f"SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS records, "
                f"COALESCE(SUM(detection_total), 0) AS detections "
                f"FROM detection_records {where} GROUP BY day ORDER BY day",
                params,
            ).fetchall()
    except sqlite3.Error as exc:
        logger.exception("统计检测数据失败")
        raise AppError(500, "DATABASE_ERROR", "统计检测数据失败") from exc

    class_counts = {code: 0 for code in config.CLASS_CODES.values()}
    for row in count_rows:
        for code, value in json.loads(row["counts"]).items():
            if code in class_counts:
                class_counts[code] += int(value)

    return {
        "total_records": totals["total_records"],
        "total_detections": totals["total_detections"],
        "class_counts": class_counts,
        "daily": [
            {
                "date": row["day"],
                "records": row["records"],
                "detections": row["detections"],
            }
            for row in daily_rows
        ],
    }


def _row_to_summary(row: sqlite3.Row) -> dict:
    return {
        "record_id": row["record_id"],
        "original_image_url": row["original_image_url"],
        "result_image_url": row["result_image_url"],
        "counts": json.loads(row["counts"]),
        "detection_total": row["detection_total"],
        "inference_time_ms": row["inference_time_ms"],
        "model_version": row["model_version"],
        "created_at": row["created_at"],
    }


def _build_where(class_code: str | None, start: date | None, end: date | None) -> tuple[str, list]:
    clauses: list[str] = []
    params: list = []
    if class_code:
        clauses.append("class_codes LIKE ?")
        params.append(f"%,{class_code},%")
    if start:
        clauses.append("substr(created_at, 1, 10) >= ?")
        params.append(start.isoformat())
    if end:
        clauses.append("substr(created_at, 1, 10) <= ?")
        params.append(end.isoformat())
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where, params
