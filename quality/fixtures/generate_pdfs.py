"""Generate printable PDFs from the multilingual test document fixtures."""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

from . import DOCS_BY_LANGUAGE

LANGUAGES = ("de", "fr", "it", "en")
FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


def _register_unicode_font() -> str:
    for font_path in FONT_PATHS:
        if Path(font_path).is_file():
            pdfmetrics.registerFont(TTFont("FixtureUnicode", font_path))
            return "FixtureUnicode"
    raise RuntimeError(
        "No supported Unicode font was found. Install DejaVu Sans, FreeSans, or Arial."
    )


def _document_story(doc: dict, body_style: ParagraphStyle, heading_style: ParagraphStyle) -> list:
    story = [
        Paragraph(escape(doc["title"]), heading_style),
        Paragraph(
            f"Test fixture &middot; {doc['language'].upper()} &middot; "
            f"{escape(doc['classification'])}",
            body_style,
        ),
        Spacer(1, 6 * mm),
    ]

    for line in doc["text"].splitlines():
        if line:
            story.append(Paragraph(escape(line), body_style))
        else:
            story.append(Spacer(1, 3 * mm))
    return story


def generate_pdfs(output_dir: Path) -> int:
    font_name = _register_unicode_font()
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "FixtureBody",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=9,
        leading=13,
        alignment=TA_LEFT,
        textColor=colors.black,
        spaceAfter=1,
    )
    heading_style = ParagraphStyle(
        "FixtureHeading",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=3 * mm,
    )

    generated = 0
    for language in LANGUAGES:
        language_dir = output_dir / language
        language_dir.mkdir(parents=True, exist_ok=True)
        for doc in DOCS_BY_LANGUAGE[language]:
            output_path = language_dir / f"{doc['id']}.pdf"
            pdf = SimpleDocTemplate(
                str(output_path),
                pagesize=A4,
                rightMargin=20 * mm,
                leftMargin=20 * mm,
                topMargin=20 * mm,
                bottomMargin=20 * mm,
                title=doc["title"],
                subject=f"Fictional {language.upper()} test fixture",
            )
            pdf.build(_document_story(doc, body_style, heading_style))
            generated += 1
    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).parent / "generated_pdfs",
        help="Directory for generated language folders and PDF files",
    )
    args = parser.parse_args()
    count = generate_pdfs(args.output_dir)
    print(f"Generated {count} PDFs in {args.output_dir}")


if __name__ == "__main__":
    main()
