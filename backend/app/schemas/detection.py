"""接口请求/响应模型。字段名与前端约定保持一致。"""
from pydantic import BaseModel, Field


class DetectionItem(BaseModel):
    class_id: int = Field(description="YOLO 类别编号，0-3")
    class_code: str = Field(description="原始类别代码：D00/D10/D20/D40")
    class_name: str = Field(description="中文类别名称")
    confidence: float = Field(description="置信度，0-1")
    bbox: list[int] = Field(description="原图像素坐标 [x1, y1, x2, y2]")


class DetectResponse(BaseModel):
    record_id: str = Field(description="检测记录唯一编号")
    original_image_url: str = Field(description="原图相对访问路径，如 /static/uploads/xxx.jpg")
    result_image_url: str = Field(description="结果图相对访问路径，如 /static/results/xxx_result.jpg")
    detections: list[DetectionItem] = Field(description="检测结果列表，无病害时为空数组")
    counts: dict[str, int] = Field(description="四类病害数量统计，始终包含 D00/D10/D20/D40")
    inference_time_ms: float = Field(description="推理耗时，单位毫秒（仅模型推理，不含绘图）")
    created_at: str = Field(description="检测时间，ISO 8601 带时区")
    model_version: str = Field(description="模型版本标识")


class HistoryItem(BaseModel):
    record_id: str
    original_image_url: str
    result_image_url: str
    counts: dict[str, int]
    detection_total: int = Field(description="该次检测的目标总数")
    inference_time_ms: float
    model_version: str
    created_at: str


class HistoryResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[HistoryItem]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: str | None
    database: str
    mock_mode: bool = False


class DailyStat(BaseModel):
    date: str
    records: int
    detections: int


class StatsResponse(BaseModel):
    total_records: int
    total_detections: int
    class_counts: dict[str, int]
    daily: list[DailyStat]
