"""pytest 公共配置：隔离测试数据库与模型路径。"""
import os
import tempfile
from pathlib import Path

_TEST_DIR = Path(tempfile.mkdtemp(prefix="rd-tests-"))

# 必须在导入 app 之前设置，config 在导入时读取环境变量
os.environ.setdefault("RD_DB_PATH", str(_TEST_DIR / "test.db"))
os.environ.setdefault("RD_WEIGHTS_PATH", str(_TEST_DIR / "no-best.pt"))
