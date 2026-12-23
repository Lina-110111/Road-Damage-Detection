# 道路病害检测系统 · 后端接口文档

> 维护：成员4（`feature/backend`）　对接：成员5（`feature/frontend`）
> 本文档与代码为唯一事实来源，字段名以本文档为准。

## 1. 本地运行

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

- Base URL：`http://127.0.0.1:8000`
- 在线接口文档（Swagger）：`http://127.0.0.1:8000/docs`
- OpenAPI 描述：`http://127.0.0.1:8000/openapi.json`

模型权重放在 `backend/weights/best.pt`（不提交 Git）。权重未交付时服务正常启动，
`GET /api/health` 返回 `model_loaded=false`。

### 模拟检测模式（权重交付前的联调用）

按项目分工文档要求，权重就绪前提供结构与真实接口一致的模拟检测响应。

```bash
# PowerShell
$env:RD_MOCK_DETECT = "true"
python -m uvicorn app.main:app --port 8000
```

- 默认**关闭**。开启且真实模型未加载时，`POST /api/detect/image` 返回示例检测结果
- 模拟结果的 `model_version` 固定为 `"mock"`，`/api/health` 增加 `mock_mode=true`，便于识别
- 示例结果包含 D00、D20、D40 三个类别，边界框按上传图片尺寸等比生成，
  用于验证多类别展示、历史、统计与 PDF 全流程
- 模拟数据只用于联调，**不代表真实模型输出，不得写入实验指标**
- 未开启模拟模式且权重缺失时，检测接口返回 **503 MODEL_NOT_READY**
- 真实权重加载成功后始终走真实推理，模拟模式自动失效

## 2. 静态资源

| 资源 | 存储目录 | 访问路径 |
| --- | --- | --- |
| 用户上传原图 | `backend/storage/uploads/` | `/static/uploads/{文件名}` |
| 检测结果图 | `backend/storage/results/` | `/static/results/{文件名}` |

接口返回的是**相对路径**，前端需拼接后端地址：

```js
const BASE_URL = 'http://127.0.0.1:8000'
const fullUrl = BASE_URL + data.original_image_url
```

文件名由后端使用 UUID 生成，原图与结果图一一对应（`{uuid}.jpg` / `{uuid}_result.jpg`），不会互相覆盖。

## 3. 类别映射

| class_id | class_code | class_name |
| --- | --- | --- |
| 0 | D00 | 纵向裂缝 |
| 1 | D10 | 横向裂缝 |
| 2 | D20 | 龟裂 |
| 3 | D40 | 坑槽 |

`counts` 始终包含四个键，未检测到的类别为 0。

## 4. 统一错误格式

所有非 2xx 响应：

```json
{
  "code": "FILE_TOO_LARGE",
  "message": "图片大小不能超过 10MB",
  "timestamp": "2026-12-08T10:31:45+08:00"
}
```

| HTTP | code | 说明 |
| --- | --- | --- |
| 400 | `INVALID_FILE_FORMAT` | 格式不是 JPG/PNG（按文件真实内容判断） |
| 400 | `INVALID_IMAGE` | 文件内容不是有效图片或已损坏 |
| 400 | `EMPTY_FILE` | 上传文件为空 |
| 400 | `INVALID_QUERY_PARAM` | 分页/类别/日期参数非法 |
| 400 | `INVALID_DATE_RANGE` | `start_date` 晚于 `end_date` |
| 404 | `RECORD_NOT_FOUND` | 检测记录不存在 |
| 413 | `FILE_TOO_LARGE` | 超过 10 MiB |
| 422 | `VALIDATION_ERROR` | 缺少 `file` 等必填参数 |
| 500 | `INFERENCE_FAILED` | 推理失败 |
| 500 | `DATABASE_ERROR` | 数据库异常 |
| 500 | `REPORT_FAILED` | PDF 生成失败 |
| 500 | `REPORT_FONT_MISSING` | 未找到中文字体 |
| 503 | `MODEL_NOT_READY` | 模型权重未交付或加载失败 |

## 5. 接口

### 5.1 健康检查 `GET /api/health`

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_version": "best.pt",
  "database": "ok"
}
```

### 5.2 图片检测 `POST /api/detect/image`

`multipart/form-data`，字段名 `file`，必填。

- 允许格式：JPG / JPEG / PNG（校验真实内容，不仅看扩展名）
- 单文件上限：10 MiB（10 × 1024 × 1024 字节），超出返回 413
- 响应：

```json
{
  "record_id": "8f1c2d3a4b5c6d7e8f9012345678abcd",
  "original_image_url": "/static/uploads/8f1c2d3a.jpg",
  "result_image_url": "/static/results/8f1c2d3a_result.jpg",
  "detections": [
    {
      "class_id": 0,
      "class_code": "D00",
      "class_name": "纵向裂缝",
      "confidence": 0.9123,
      "bbox": [120, 340, 480, 760]
    }
  ],
  "counts": { "D00": 1, "D10": 0, "D20": 0, "D40": 0 },
  "inference_time_ms": 35.6,
  "created_at": "2026-12-08T10:31:45+08:00",
  "model_version": "best.pt"
}
```

- `bbox` 为**原图像素坐标** `[x1, y1, x2, y2]`，可直接按原图尺寸叠加绘制
- `inference_time_ms` 单位为**毫秒**，只统计模型推理，不含图片校验与绘图
- 无病害图片返回 `detections: []`，`counts` 全为 0，属正常结果（HTTP 200）

### 5.3 检测历史 `GET /api/history`

| 参数 | 位置 | 说明 |
| --- | --- | --- |
| `page` | query | 默认 1，≥1 |
| `page_size` | query | 默认 20，范围 1–100 |
| `class_code` | query | 可选，`D00`/`D10`/`D20`/`D40`，仅返回包含该类别的记录 |
| `start_date` | query | 可选，`YYYY-MM-DD`，含当天 |
| `end_date` | query | 可选，`YYYY-MM-DD`，含当天 |

```json
{
  "total": 12,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "record_id": "8f1c2d3a4b5c6d7e8f9012345678abcd",
      "original_image_url": "/static/uploads/8f1c2d3a.jpg",
      "result_image_url": "/static/results/8f1c2d3a_result.jpg",
      "counts": { "D00": 1, "D10": 0, "D20": 0, "D40": 0 },
      "detection_total": 1,
      "inference_time_ms": 35.6,
      "model_version": "best.pt",
      "created_at": "2026-12-08T10:31:45+08:00"
    }
  ]
}
```

### 5.4 检测详情 `GET /api/history/{record_id}`

返回结构与 5.2 的检测响应完全一致（含完整 `detections`）。记录不存在返回 404 `RECORD_NOT_FOUND`。

### 5.5 统计 `GET /api/stats/summary`

支持可选 `start_date`、`end_date`（同 5.3）。

```json
{
  "total_records": 12,
  "total_detections": 27,
  "class_counts": { "D00": 9, "D10": 6, "D20": 4, "D40": 8 },
  "daily": [
    { "date": "2026-12-08", "records": 5, "detections": 11 }
  ]
}
```

ECharts 饼图用 `class_counts`，趋势图用 `daily`。

### 5.6 PDF 报告 `GET /api/report/{record_id}`

返回 `application/pdf` 文件流，中文、原图、结果图、分类统计和检测明细均包含在内。
前端建议用 Blob 下载：

```js
const res = await axios.get(`${BASE_URL}/api/report/${recordId}`, { responseType: 'blob' })
const url = URL.createObjectURL(res.data)
```

记录不存在返回 404，生成失败返回 500 `REPORT_FAILED`。

## 6. 前端对接注意事项

1. 所有图片路径都是相对路径，必须拼接 `BASE_URL` 后再赋值给 `img src`。
2. 前端先做 10MB 预校验并提示“图片不能超过 10MB”，后端仍会二次校验并返回 413。
3. `model_loaded=false` 且 `mock_mode=false` 时禁用“开始检测”按钮，并提示模型尚未就绪；`mock_mode=true` 时可正常联调，但页面需标注“模拟数据”。
4. 历史详情与检测接口字段同名同结构，可复用同一个结果展示组件。
5. 正式字段规范（组长已确认，后续不得自行修改）：
   `original_image_url`、`result_image_url`、`inference_time_ms`。
   旧字段 `image_url` / `result_url` / `inference_ms` 以及过渡期的 `inference_time` 均已废弃。

## 7. 已自测覆盖（Apifox 用例可复用）

- 正常图片检测、无病害空结果、模型未就绪 503
- 非图片内容伪装 `.jpg`、BMP 伪装 `.jpg`、超过 10MiB、缺少 `file` 参数
- 历史分页、类别筛选、日期筛选、非法分页/日期/类别参数
- 记录不存在 404、PDF 下载与中文渲染
- `/static` 原图与结果图可直接访问
