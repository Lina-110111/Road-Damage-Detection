"""接口自动化测试。

覆盖健康检查、上传校验、查询参数、记录不存在与模型未就绪等场景。
权重到位后，模型相关的正向用例需另行补充（见 docs/api.md 的 B 组）。
"""
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import app


@pytest.fixture(scope="module")
def client():
    # with 语句会触发 lifespan：建表、准备目录、尝试加载模型
    with TestClient(app) as test_client:
        yield test_client


def _jpeg_bytes() -> bytes:
    image = Image.new("RGB", (320, 240), (120, 120, 120))
    ImageDraw.Draw(image).line((20, 20, 280, 200), fill=(20, 20, 20), width=6)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=88)
    return buffer.getvalue()


def _bmp_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (90, 90, 90)).save(buffer, "BMP")
    return buffer.getvalue()


def _assert_error(response, status: int, code: str) -> None:
    assert response.status_code == status, response.text
    body = response.json()
    assert body["code"] == code, body
    assert set(body) == {"code", "message", "timestamp"}, body


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert "model_loaded" in body


def test_missing_file(client):
    _assert_error(client.post("/api/detect/image"), 422, "VALIDATION_ERROR")


def test_fake_image_content(client):
    response = client.post(
        "/api/detect/image",
        files={"file": ("fake.jpg", "这不是图片".encode("utf-8"), "image/jpeg")},
    )
    _assert_error(response, 400, "INVALID_IMAGE")


def test_bmp_renamed_as_jpg(client):
    response = client.post(
        "/api/detect/image",
        files={"file": ("bmp_named_jpg.jpg", _bmp_bytes(), "image/jpeg")},
    )
    _assert_error(response, 400, "INVALID_FILE_FORMAT")


def test_oversized_upload(client):
    response = client.post(
        "/api/detect/image",
        files={"file": ("big.jpg", b"\x00" * (10 * 1024 * 1024 + 1), "image/jpeg")},
    )
    _assert_error(response, 413, "FILE_TOO_LARGE")


def test_empty_file(client):
    response = client.post(
        "/api/detect/image", files={"file": ("empty.jpg", b"", "image/jpeg")}
    )
    _assert_error(response, 400, "EMPTY_FILE")


def test_invalid_page(client):
    _assert_error(client.get("/api/history", params={"page": 0}), 400, "INVALID_QUERY_PARAM")


def test_invalid_page_size(client):
    _assert_error(
        client.get("/api/history", params={"page_size": 101}), 400, "INVALID_QUERY_PARAM"
    )


def test_invalid_class_code(client):
    _assert_error(
        client.get("/api/history", params={"class_code": "D99"}), 400, "INVALID_QUERY_PARAM"
    )


def test_invalid_date_format(client):
    _assert_error(
        client.get("/api/history", params={"start_date": "2026/12/01"}),
        400,
        "INVALID_QUERY_PARAM",
    )


def test_reversed_date_range(client):
    _assert_error(
        client.get(
            "/api/history", params={"start_date": "2026-12-09", "end_date": "2026-12-01"}
        ),
        400,
        "INVALID_DATE_RANGE",
    )


def test_history_not_found(client):
    _assert_error(client.get("/api/history/not-exist-id"), 404, "RECORD_NOT_FOUND")


def test_report_not_found(client):
    _assert_error(client.get("/api/report/not-exist-id"), 404, "RECORD_NOT_FOUND")


def test_stats_empty_database(client):
    response = client.get("/api/stats/summary")
    assert response.status_code == 200
    body = response.json()
    assert set(body["class_counts"]) == {"D00", "D10", "D20", "D40"}
    assert {"total_records", "total_detections", "daily"} <= set(body)


def test_detect_without_weights(client):
    """权重未交付时返回 503，且不返回任何模拟检测结果。"""
    response = client.post(
        "/api/detect/image", files={"file": ("valid.jpg", _jpeg_bytes(), "image/jpeg")}
    )
    _assert_error(response, 503, "MODEL_NOT_READY")
