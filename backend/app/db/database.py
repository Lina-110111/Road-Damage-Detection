"""SQLite 连接与建表。"""
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from ..core import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS detection_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id TEXT NOT NULL UNIQUE,
    original_filename TEXT NOT NULL,
    original_image_url TEXT NOT NULL,
    result_image_url TEXT NOT NULL,
    detections TEXT NOT NULL,
    counts TEXT NOT NULL,
    class_codes TEXT NOT NULL,
    detection_total INTEGER NOT NULL,
    inference_time_ms REAL NOT NULL,
    model_version TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_records_created_at ON detection_records(created_at);
CREATE INDEX IF NOT EXISTS idx_records_class_codes ON detection_records(class_codes);
"""


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(str(config.DB_PATH), timeout=15)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def session() -> Iterator[sqlite3.Connection]:
    """自动提交/回滚并关闭连接的会话。"""
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    config.ensure_directories()
    with session() as connection:
        connection.executescript(SCHEMA)


def check_database() -> bool:
    try:
        with session() as connection:
            connection.execute("SELECT 1 FROM detection_records LIMIT 1")
        return True
    except sqlite3.Error:
        return False
