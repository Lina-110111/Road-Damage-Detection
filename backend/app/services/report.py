"""生成单次检测的 PDF 报告（ReportLab）。

中文字体优先使用 backend/assets/fonts 下随项目打包的字体，
找不到时回退到系统字体（Windows 微软雅黑 / 黑体）。
"""
import logging
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as ReportImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ..core import config
from ..core.errors import AppError

logger = logging.getLogger(__name__)

_FONT_NAME = "CJKFont"
_font_registered = False


def build_report(record: dict) -> Path:
    """生成 PDF 并返回文件路径。"""
    font = _register_font()
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = config.REPORT_DIR / f"{record['record_id']}.pdf"

    base = ParagraphStyle("base", fontName=font, fontSize=10, leading=15)
    title = ParagraphStyle(
        "title", parent=base, fontSize=18, leading=26, alignment=1, spaceAfter=6 * mm
    )
    heading = ParagraphStyle(
        "heading", parent=base, fontSize=12, leading=18, spaceBefore=5 * mm, spaceAfter=2 * mm
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="道路病害智能检测报告",
        author="Road-Damage-Detection",
    )

    story = [
        Paragraph("道路病害智能检测报告", title),
        _table(
            [
                ["记录编号", record["record_id"]],
                ["原始文件名", record.get("original_filename", "-")],
                ["检测时间", record["created_at"]],
                ["模型版本", record["model_version"]],
                ["推理耗时", f"{record['inference_time_ms']:.1f} ms"],
            ],
            font,
            [30 * mm, 135 * mm],
        ),
        Paragraph("检测图片", heading),
    ]

    original = _url_to_path(record["original_image_url"], config.UPLOAD_URL_PREFIX, config.UPLOAD_DIR)
    result = _url_to_path(record["result_image_url"], config.RESULT_URL_PREFIX, config.RESULT_DIR)
    story.append(
        _table(
            [
                ["原图", "检测结果图"],
                [_scaled_image(original, 80 * mm, 60 * mm, base), _scaled_image(result, 80 * mm, 60 * mm, base)],
            ],
            font,
            [85 * mm, 80 * mm],
            centered=True,
        )
    )

    story.append(Paragraph("病害数量统计", heading))
    counts = record["counts"]
    count_rows = [["类别代码", "类别名称", "数量"]]
    total = 0
    for class_id, code in config.CLASS_CODES.items():
        number = int(counts.get(code, 0))
        total += number
        count_rows.append([code, config.CLASS_NAMES[class_id], str(number)])
    count_rows.append(["合计", "", str(total)])
    story.append(_table(count_rows, font, [35 * mm, 60 * mm, 35 * mm], header=True))

    story.append(Paragraph("检测明细", heading))
    detections = record["detections"]
    if detections:
        detail_rows = [["序号", "类别", "置信度", "边界框 (x1, y1, x2, y2)"]]
        for index, detection in enumerate(detections, start=1):
            detail_rows.append(
                [
                    str(index),
                    f"{detection['class_code']} {detection['class_name']}",
                    f"{detection['confidence']:.2%}",
                    ", ".join(str(value) for value in detection["bbox"]),
                ]
            )
        story.append(_table(detail_rows, font, [15 * mm, 60 * mm, 25 * mm, 60 * mm], header=True))
    else:
        story.append(Paragraph("本次检测未发现四类道路病害。", base))

    story.append(Spacer(1, 8 * mm))
    story.append(
        Paragraph(
            "说明：本报告由道路病害智能检测系统自动生成，检测结果供辅助分析使用，"
            "不作为道路维修决策的直接依据。",
            ParagraphStyle("note", parent=base, fontSize=8, textColor=colors.HexColor("#666666")),
        )
    )

    try:
        doc.build(story)
    except Exception as exc:
        logger.exception("PDF 报告生成失败")
        raise AppError(500, "REPORT_FAILED", "PDF 报告生成失败") from exc
    return output_path


def _register_font() -> str:
    """注册中文字体，只执行一次。"""
    global _font_registered
    if _font_registered:
        return _FONT_NAME

    for path, subfont_index in config.CHINESE_FONT_CANDIDATES:
        if not path.exists():
            continue
        try:
            kwargs = {"subfontIndex": subfont_index} if subfont_index is not None else {}
            pdfmetrics.registerFont(TTFont(_FONT_NAME, str(path), **kwargs))
            _font_registered = True
            logger.info("PDF 中文字体：%s", path)
            return _FONT_NAME
        except Exception:
            logger.warning("字体注册失败：%s", path, exc_info=True)

    raise AppError(
        500,
        "REPORT_FONT_MISSING",
        "未找到可用的中文字体，请将 simhei.ttf 放入 backend/assets/fonts 目录",
    )


def _url_to_path(url: str, prefix: str, directory: Path) -> Path:
    filename = url[len(prefix) + 1 :] if url.startswith(f"{prefix}/") else Path(url).name
    return directory / filename


def _scaled_image(path: Path, max_width: float, max_height: float, style: ParagraphStyle):
    if not path.exists():
        return Paragraph("图片缺失", style)
    with PILImage.open(path) as image:
        width, height = image.size
    scale = min(max_width / width, max_height / height, 1.0)
    return ReportImage(str(path), width=width * scale, height=height * scale)


def _table(data, font: str, widths: list[float], header: bool = False, centered: bool = False):
    table = Table(data, colWidths=widths, hAlign="CENTER" if centered else "LEFT")
    style = [
        ("FONTNAME", (0, 0), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b7c4d6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef7")),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ]
    table.setStyle(TableStyle(style))
    return table
