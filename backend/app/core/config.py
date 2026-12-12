"""后端统一配置：路径、上传限制、类别映射与推理参数。

所有可变项集中在此文件，业务代码不得硬编码绝对路径。
可通过环境变量覆盖模型路径、数据库路径、推理阈值等。
"""
import os
from pathlib import Path

# backend/ 目录
BACKEND_DIR = Path(__file__).resolve().parents[2]

STORAGE_DIR = BACKEND_DIR / "storage"
UPLOAD_DIR = STORAGE_DIR / "uploads"
RESULT_DIR = STORAGE_DIR / "results"
REPORT_DIR = STORAGE_DIR / "reports"
WEIGHTS_DIR = BACKEND_DIR / "weights"
ASSETS_DIR = BACKEND_DIR / "assets"

# 模型权重由成员1交付，权重文件不进入 Git 仓库
WEIGHTS_PATH = Path(os.getenv("RD_WEIGHTS_PATH", str(WEIGHTS_DIR / "best.pt")))
DB_PATH = Path(os.getenv("RD_DB_PATH", str(STORAGE_DIR / "records.db")))

# 静态资源访问前缀
STATIC_PREFIX = "/static"
UPLOAD_URL_PREFIX = f"{STATIC_PREFIX}/uploads"
RESULT_URL_PREFIX = f"{STATIC_PREFIX}/results"

# 单文件大小上限：10 MiB
MAX_UPLOAD_SIZE = 10 * 1024 * 1024
# PIL 识别出的真实格式 -> 落盘扩展名
ALLOWED_IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png"}

# 类别映射必须与 data.yaml 的 names 顺序一致
CLASS_CODES = {0: "D00", 1: "D10", 2: "D20", 3: "D40"}
CLASS_NAMES = {0: "纵向裂缝", 1: "横向裂缝", 2: "龟裂", 3: "坑槽"}

# 推理参数
MODEL_VERSION = os.getenv("RD_MODEL_VERSION", "best.pt")
MODEL_IMGSZ = int(os.getenv("RD_MODEL_IMGSZ", "640"))
CONF_THRESHOLD = float(os.getenv("RD_CONF_THRESHOLD", "0.25"))
IOU_THRESHOLD = float(os.getenv("RD_IOU_THRESHOLD", "0.45"))

# 模拟检测开关：仅用于权重交付前的前后端联调，默认关闭。
# 开启后返回结构一致、明确标注 model_version="mock" 的示例结果，不代表真实模型输出。
MOCK_DETECT = os.getenv("RD_MOCK_DETECT", "false").strip().lower() in {"1", "true", "yes", "on"}
MOCK_MODEL_VERSION = "mock"

# 分页
PAGE_SIZE_DEFAULT = 20
PAGE_SIZE_MAX = 100

# 前端开发地址（Vite 默认 5173）
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "RD_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

# PDF 中文字体：优先项目内打包字体，其次系统字体
CHINESE_FONT_CANDIDATES = [
    (ASSETS_DIR / "fonts" / "simhei.ttf", None),
    (ASSETS_DIR / "fonts" / "msyh.ttc", 0),
    (Path("C:/Windows/Fonts/simhei.ttf"), None),
    (Path("C:/Windows/Fonts/msyh.ttc"), 0),
    (Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"), 0),
]


def ensure_directories() -> None:
    """确保运行时目录存在。"""
    for directory in (UPLOAD_DIR, RESULT_DIR, REPORT_DIR, WEIGHTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
