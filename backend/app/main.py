"""FastAPI 应用入口。

启动方式（在 backend 目录下）：
    python -m uvicorn app.main:app --reload --port 8000
接口文档：http://127.0.0.1:8000/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import detect, health, history, report, stats
from .core import config
from .core.errors import register_exception_handlers
from .db.database import init_db
from .services.detector import detector

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时准备目录、建表并加载模型（只加载一次）
    config.ensure_directories()
    init_db()
    detector.load()
    logger.info("后端启动完成，模型已加载：%s", detector.is_loaded)
    yield


config.ensure_directories()

app = FastAPI(
    title="道路病害智能检测系统 API",
    version="1.0.0",
    description=(
        "上传道路图片，返回病害类别、置信度、边界框与推理耗时，"
        "并提供统计、历史查询和单次检测 PDF 报告。"
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态资源：/static/uploads/xxx.jpg、/static/results/xxx_result.jpg
app.mount(config.STATIC_PREFIX, StaticFiles(directory=str(config.STORAGE_DIR)), name="static")

register_exception_handlers(app)

app.include_router(health.router)
app.include_router(detect.router)
app.include_router(history.router)
app.include_router(stats.router)
app.include_router(report.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
