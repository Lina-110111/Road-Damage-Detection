"""上传图片的校验与落盘。

格式校验基于文件真实内容（PIL 解析），不信任扩展名和 Content-Type。
"""
import io
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from ..core import config
from ..core.errors import AppError

logger = logging.getLogger(__name__)

_CHUNK_SIZE = 1024 * 1024


@dataclass
class SavedUpload:
    path: Path
    url: str
    original_filename: str
    width: int
    height: int


async def save_upload(file: UploadFile) -> SavedUpload:
    """校验并保存上传图片，文件名使用 UUID 保证唯一。"""
    content_type = (file.content_type or "").lower()
    if content_type and content_type not in config.ALLOWED_CONTENT_TYPES:
        raise AppError(400, "INVALID_FILE_FORMAT", "仅支持 JPG/JPEG/PNG 格式的图片")

    # 分块读取，超过上限立即拒绝，避免把超大文件整体载入内存
    buffer = bytearray()
    while True:
        chunk = await file.read(_CHUNK_SIZE)
        if not chunk:
            break
        buffer.extend(chunk)
        if len(buffer) > config.MAX_UPLOAD_SIZE:
            raise AppError(413, "FILE_TOO_LARGE", "图片大小不能超过 10MB")

    if not buffer:
        raise AppError(400, "EMPTY_FILE", "上传文件为空")

    image_format, width, height = _inspect_image(bytes(buffer))

    suffix = config.ALLOWED_IMAGE_FORMATS[image_format]
    filename = f"{uuid.uuid4().hex}{suffix}"
    path = config.UPLOAD_DIR / filename
    path.write_bytes(buffer)

    logger.info("已保存上传图片 %s（%sx%s，%s）", filename, width, height, image_format)
    return SavedUpload(
        path=path,
        url=f"{config.UPLOAD_URL_PREFIX}/{filename}",
        original_filename=file.filename or filename,
        width=width,
        height=height,
    )


def _inspect_image(data: bytes) -> tuple[str, int, int]:
    """解析并校验真实图片内容，返回 (格式, 宽, 高)。"""
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            image_format = (image.format or "").upper()
            width, height = image.size
            image.load()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise AppError(400, "INVALID_IMAGE", "文件内容不是有效的图片，或图片已损坏") from exc

    if image_format not in config.ALLOWED_IMAGE_FORMATS:
        raise AppError(
            400,
            "INVALID_FILE_FORMAT",
            f"仅支持 JPG/JPEG/PNG 格式，当前文件实际格式为 {image_format or '未知'}",
        )
    if width <= 0 or height <= 0:
        raise AppError(400, "INVALID_IMAGE", "图片尺寸不合法")
    return image_format, width, height
