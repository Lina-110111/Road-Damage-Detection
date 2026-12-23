"""模拟检测与验收清单测试。

模拟接口仅用于权重交付前的联调，返回 model_version="mock" 的示例结果。
同时覆盖文档验收清单中的多类别展示、空结果、连续检测、历史详情与 PDF 导出。
"""
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.core import config
from app.main import app
from app.services import mock


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def enable_mock(monkeypatch):
    monkeypatch.setattr(config, "MOCK_DETECT", True)


def _jpeg_bytes(width: int = 640, height: int = 480) -> bytes:
    image = Image.new("RGB", (width, height), (110, 110, 110))
    draw = ImageDraw.Draw(image)
    draw.line((40, 20, 60, height - 30), fill=(25, 25, 25), width=5)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def _detect(client, name: str = "road.jpg"):
    return client.post(
        "/api/detect/image",
        files={"file": (name, _jpeg_bytes(), "image/jpeg")},
    )


def test_mock_detect_returns_complete_fields(client):
    response = _detect(client)
    assert response.status_code == 200, response.text
    body = response.json()

    for field in (
        "record_id",
        "original_image_url",
        "result_image_url",
        "detections",
        "counts",
        "inference_time_ms",
        "created_at",
        "model_version",
    ):
        assert field in body, field

    # 模拟数据必须明确标注，不能冒充真实模型输出
    assert body["model_version"] == "mock"
    assert isinstance(body["inference_time_ms"], (int, float))
    assert body["original_image_url"].startswith("/static/uploads/")
    assert body["result_image_url"].startswith("/static/results/")


def test_mock_detect_multi_class_and_bbox(client):
    body = _detect(client).json()
    detections = body["detections"]
    assert len(detections) == 3
    # 同一张图包含多类别病害
    assert {item["class_code"] for item in detections} == {"D00", "D20", "D40"}
    for item in detections:
        assert set(item) == {"class_id", "class_code", "class_name", "confidence", "bbox"}
        assert 0 <= item["class_id"] <= 3
        assert 0 < item["confidence"] <= 1
        x1, y1, x2, y2 = item["bbox"]
        assert 0 <= x1 < x2 <= 640
        assert 0 <= y1 < y2 <= 480
    # counts 与 detections 一致
    assert body["counts"]["D00"] == 1
    assert body["counts"]["D20"] == 1
    assert body["counts"]["D40"] == 1
    assert body["counts"]["D10"] == 0


def test_mock_images_and_history_detail(client):
    body = _detect(client, "detail.jpg").json()

    original = client.get(body["original_image_url"])
    result = client.get(body["result_image_url"])
    assert original.status_code == 200
    assert result.status_code == 200
    assert len(result.content) > 0

    detail = client.get(f"/api/history/{body['record_id']}")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["record_id"] == body["record_id"]
    assert detail_body["detections"] == body["detections"]
    assert detail_body["inference_time_ms"] == body["inference_time_ms"]

    history = client.get("/api/history", params={"class_code": "D40"})
    assert history.status_code == 200
    assert any(item["record_id"] == body["record_id"] for item in history.json()["items"])


def test_mock_consecutive_detections_are_stable(client):
    responses = [_detect(client, f"batch-{index}.jpg") for index in range(5)]
    assert all(response.status_code == 200 for response in responses)
    bodies = [response.json() for response in responses]
    # 每条记录与图片文件都必须唯一，不能互相覆盖
    assert len({body["record_id"] for body in bodies}) == 5
    assert len({body["original_image_url"] for body in bodies}) == 5
    assert len({body["result_image_url"] for body in bodies}) == 5


def test_mock_stats_and_pdf_report(client):
    stats = client.get("/api/stats/summary")
    assert stats.status_code == 200
    stats_body = stats.json()
    assert stats_body["total_records"] >= 1
    assert stats_body["class_counts"]["D00"] >= 1

    record_id = _detect(client, "report.jpg").json()["record_id"]
    report = client.get(f"/api/report/{record_id}")
    assert report.status_code == 200
    assert report.headers["content-type"].startswith("application/pdf")
    assert report.content.startswith(b"%PDF")
    assert len(report.content) > 1000


def test_mock_empty_detection_result(client, monkeypatch):
    # 无病害图片：返回空结果而不是报错
    monkeypatch.setattr(mock, "predict", lambda path: ([], 1.0))
    response = _detect(client, "clean.jpg")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["detections"] == []
    assert body["counts"] == {"D00": 0, "D10": 0, "D20": 0, "D40": 0}
    # 结果图仍然存在，前端可以正常展示
    assert client.get(body["result_image_url"]).status_code == 200


def test_health_reports_mock_mode(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["mock_mode"] is True
    assert body["model_loaded"] is False
