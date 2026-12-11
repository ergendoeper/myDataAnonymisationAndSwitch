"""Generate synthetic PDFs and spreadsheets for text-extraction testing."""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from .extraction_cases import EXTRACTION_CASES

PAGE_WIDTH, PAGE_HEIGHT = A4
IMAGE_WIDTH, IMAGE_HEIGHT = 1240, 1754
OUTPUT_DIR = Path(__file__).parent / "generated_extraction_cases"
FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
)
HANDWRITING_FONT_PATHS = (
    "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    "/Library/Fonts/Bradley Hand.ttf",
    "C:/Windows/Fonts/segoepr.ttf",
)
DOCUMENT_LINES = (
    "Antrag auf Arbeitslosenentschaedigung",
    "Name: Nina Beispiel",
    "Geburtsdatum: 14.06.1988",
    "AHV-Nr.: 756.1234.5678.90",
    "Adresse: Musterweg 12, 8000 Zuerich",
    "Telefon: 079 000 00 01",
    "E-Mail: nina.beispiel@example.ch",
    "IBAN: CH93 0076 2011 6238 5295 7",
    "Eingereicht am: 12.03.2025",
)


def _font(paths: tuple[str, ...], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in paths:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _render_scan(
    *,
    handwritten: bool = False,
    scale: float = 1.0,
    contrast: float = 1.0,
    blur: float = 0.0,
    noise: float = 0.0,
    skew: float = 0.0,
    uneven_baseline: bool = False,
    seed: int = 0,
) -> Image.Image:
    image = Image.new("RGB", (IMAGE_WIDTH, IMAGE_HEIGHT), "white")
    draw = ImageDraw.Draw(image)
    rng = random.Random(seed)
    font_paths = HANDWRITING_FONT_PATHS if handwritten else FONT_PATHS
    title_font = _font(font_paths, 42 if handwritten else 34)
    body_font = _font(font_paths, 31 if handwritten else 28)
    y = 160
    line_height = 130 if handwritten else 100

    for index, line in enumerate(DOCUMENT_LINES):
        x = 130 + (rng.randint(-12, 12) if handwritten else 0)
        line_y = y + (rng.randint(-14, 14) if handwritten and uneven_baseline else 0)
        font = title_font if index == 0 else body_font
        draw.text((x, line_y), line, fill="#192d47" if index == 0 else "#222222", font=font)
        y += line_height

    if scale < 1:
        small_size = (max(1, round(IMAGE_WIDTH * scale)), max(1, round(IMAGE_HEIGHT * scale)))
        image = image.resize(small_size, Image.Resampling.BILINEAR)
        image = image.resize((IMAGE_WIDTH, IMAGE_HEIGHT), Image.Resampling.BICUBIC)
    if contrast != 1:
        image = ImageEnhance.Contrast(image).enhance(contrast)
    if noise:
        grain = Image.effect_noise(image.size, 24).convert("RGB")
        image = Image.blend(image, grain, min(noise, 0.35))
    if blur:
        image = image.filter(ImageFilter.GaussianBlur(blur))
    if skew:
        image = image.rotate(
            skew,
            resample=Image.Resampling.BICUBIC,
            expand=False,
            fillcolor="white",
        )
    return image


def _image_pdf(image: Image.Image, output_path: Path) -> None:
    image_path = output_path.with_suffix(".jpg")
    image.save(image_path, format="JPEG", quality=82, optimize=True)
    pdf = canvas.Canvas(str(output_path), pagesize=A4, pageCompression=1)
    pdf.drawImage(str(image_path), 0, 0, width=PAGE_WIDTH, height=PAGE_HEIGHT)
    pdf.save()
    image_path.unlink()


def _generate_scanned_pdfs(output_dir: Path) -> int:
    cases = (
        ("scan_clean_001.pdf", _render_scan(seed=1)),
        (
            "scan_low_quality_001.pdf",
            _render_scan(
                scale=0.35,
                contrast=0.62,
                blur=0.7,
                noise=0.14,
                skew=-2.2,
                seed=2,
            ),
        ),
        ("handwriting_legible_001.pdf", _render_scan(handwritten=True, seed=3)),
        (
            "handwriting_medium_001.pdf",
            _render_scan(
                handwritten=True,
                scale=0.65,
                contrast=0.76,
                blur=0.55,
                noise=0.08,
                uneven_baseline=True,
                seed=4,
            ),
        ),
        (
            "handwriting_poor_001.pdf",
            _render_scan(
                handwritten=True,
                scale=0.42,
                contrast=0.53,
                blur=1.1,
                noise=0.13,
                skew=1.8,
                uneven_baseline=True,
                seed=5,
            ),
        ),
    )
    for filename, image in cases:
        _image_pdf(image, output_dir / filename)
    return len(cases)


def _draw_embedded_image(path: Path) -> None:
    image = Image.new("RGB", (620, 250), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((8, 8, 612, 242), outline="#54708d", width=4)
    draw.ellipse((70, 65, 200, 195), fill="#6b9f78")
    draw.rectangle((290, 70, 520, 185), fill="#c6d6e5")
    image.save(path, format="PNG")


def _generate_mixed_layout_pdfs(output_dir: Path) -> int:
    image_path = output_dir / "embedded_graph.png"
    _draw_embedded_image(image_path)

    mixed_pdf = canvas.Canvas(str(output_dir / "mixed_text_image_001.pdf"), pagesize=A4)
    mixed_pdf.setFont("Helvetica-Bold", 16)
    mixed_pdf.drawString(20 * mm, 270 * mm, "Gesuch von Nina Beispiel")
    mixed_pdf.setFont("Helvetica", 10)
    mixed_pdf.drawString(20 * mm, 255 * mm, "AHV-Nr.: 756.1234.5678.90")
    mixed_pdf.drawImage(str(image_path), 28 * mm, 145 * mm, width=150 * mm, height=60 * mm)
    mixed_pdf.drawString(20 * mm, 130 * mm, "Bitte pruefen Sie die beiliegende Grafik.")
    mixed_pdf.drawString(20 * mm, 115 * mm, "Kontakt: nina.beispiel@example.ch")
    mixed_pdf.save()

    layout_pdf = canvas.Canvas(str(output_dir / "complex_layout_001.pdf"), pagesize=A4)
    layout_pdf.setFont("Helvetica-Bold", 14)
    layout_pdf.drawString(18 * mm, 277 * mm, "Abrechnung - Nina Beispiel")
    layout_pdf.setFont("Helvetica", 8)
    layout_pdf.drawString(18 * mm, 267 * mm, "Referenz: ALK-2025-0091 | Telefon: 079 000 00 01")
    layout_pdf.drawImage(str(image_path), 137 * mm, 218 * mm, width=50 * mm, height=20 * mm)

    layout_pdf.setFont("Helvetica-Bold", 10)
    layout_pdf.drawString(18 * mm, 245 * mm, "Personendaten")
    layout_pdf.drawString(108 * mm, 245 * mm, "Zahlungsdaten")
    layout_pdf.setFont("Helvetica", 8)
    left_lines = ("Name: Nina Beispiel", "Adresse: Musterweg 12", "PLZ/Ort: 8000 Zuerich")
    right_lines = ("IBAN: CH93 0076 2011 6238 5295 7", "Monat: Maerz 2025", "Betrag: CHF 2'450.00")
    for index, line in enumerate(left_lines):
        layout_pdf.drawString(18 * mm, (235 - index * 8) * mm, line)
    for index, line in enumerate(right_lines):
        layout_pdf.drawString(108 * mm, (235 - index * 8) * mm, line)

    layout_pdf.setFont("Helvetica-Bold", 8)
    layout_pdf.drawString(18 * mm, 196 * mm, "Position")
    layout_pdf.drawString(105 * mm, 196 * mm, "Betrag")
    layout_pdf.setFont("Helvetica", 7)
    for index, row in enumerate((("Taggeld", "CHF 2'700.00"), ("Abzug", "CHF 250.00"))):
        y = (187 - index * 8) * mm
        layout_pdf.drawString(18 * mm, y, row[0])
        layout_pdf.drawString(105 * mm, y, row[1])
        layout_pdf.setStrokeColor(colors.lightgrey)
        layout_pdf.line(18 * mm, y - 2 * mm, 130 * mm, y - 2 * mm)

    layout_pdf.saveState()
    layout_pdf.translate(195 * mm, 18 * mm)
    layout_pdf.rotate(90)
    layout_pdf.setFont("Helvetica", 6)
    layout_pdf.drawString(0, 0, "Vertraulich - Seite 1 - nina.beispiel@example.ch")
    layout_pdf.restoreState()
    layout_pdf.save()
    image_path.unlink()
    return 2


def _generate_spreadsheet(output_dir: Path) -> int:
    workbook = Workbook()
    people = workbook.active
    people.title = "Personen"
    people.merge_cells("A1:F1")
    people["A1"] = "Fiktive ALK-Fallliste"
    people["A1"].font = Font(bold=True, color="FFFFFF", size=14)
    people["A1"].fill = PatternFill("solid", fgColor="17365D")
    people["A1"].alignment = Alignment(horizontal="center")
    people.append(["Name", "AHV-Nummer", "E-Mail", "Telefon", "Adresse", "Notiz"])
    people.append(
        [
            "Nina Beispiel",
            "756.1234.5678.90",
            "nina.beispiel@example.ch",
            "079 000 00 01",
            "Musterweg 12, 8000 Zuerich",
            "Rueckruf erwuenscht\nvormittags",
        ]
    )
    people.append(
        [
            "Leo Muster",
            "756.2345.6789.01",
            "leo.muster@example.ch",
            "079 000 00 02",
            "Beispielgasse 4, 3000 Bern",
            "Unterlagen fehlen",
        ]
    )
    people.freeze_panes = "A3"
    people.auto_filter.ref = "A2:F4"
    people.column_dimensions["F"].width = 28
    people.column_dimensions["E"].hidden = True
    people["F3"].alignment = Alignment(wrap_text=True, vertical="top")
    table = Table(displayName="Fallliste", ref="A2:F4")
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    people.add_table(table)

    payments = workbook.create_sheet("Auszahlungen")
    payments.append(["Person", "Periode", "Taggelder", "Abzug", "Netto"])
    payments.append(["Nina Beispiel", "03/2025", 2700, 250, "=C2-D2"])
    payments.append(["Leo Muster", "03/2025", 2150, 150, "=C3-D3"])
    payments.freeze_panes = "A2"

    workbook.save(output_dir / "spreadsheet_lists_001.xlsx")
    return 1


def generate_extraction_fixtures(output_dir: Path = OUTPUT_DIR) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    return (
        _generate_scanned_pdfs(output_dir)
        + _generate_mixed_layout_pdfs(output_dir)
        + _generate_spreadsheet(output_dir)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Directory for generated PDF and XLSX extraction cases",
    )
    args = parser.parse_args()
    count = generate_extraction_fixtures(args.output_dir)
    print(f"Generated {count} extraction fixtures in {args.output_dir}")


if __name__ == "__main__":
    main()
