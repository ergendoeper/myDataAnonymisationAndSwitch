"""Tests for synthetic documents that challenge text extraction."""

from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader

from quality.fixtures import EXTRACTION_CASES

FIXTURE_DIR = Path(__file__).parent.parent / "quality" / "fixtures" / "generated_extraction_cases"


def test_extraction_fixture_files_exist_and_are_nonempty():
    assert len(EXTRACTION_CASES) >= 8
    for case in EXTRACTION_CASES:
        fixture_path = FIXTURE_DIR / case["filename"]
        assert fixture_path.is_file(), f"Missing generated fixture: {fixture_path}"
        assert fixture_path.stat().st_size > 0


def test_scans_and_handwriting_have_no_selectable_text_layer():
    image_only_cases = [
        case for case in EXTRACTION_CASES if case["representation"] == "image-only"
    ]
    assert len(image_only_cases) == 5
    for case in image_only_cases:
        page = PdfReader(str(FIXTURE_DIR / case["filename"])).pages[0]
        assert not (page.extract_text() or "").strip(), case["id"]


def test_mixed_and_complex_pdfs_contain_extractable_text():
    mixed_case = next(
        case for case in EXTRACTION_CASES if case["id"] == "mixed_text_image_001"
    )
    mixed_page = PdfReader(str(FIXTURE_DIR / mixed_case["filename"])).pages[0]
    mixed_text = mixed_page.extract_text()
    assert mixed_text.index("Gesuch von Nina Beispiel") < mixed_text.index(
        "AHV-Nr."
    ) < mixed_text.index("Bitte pruefen") < mixed_text.index("nina.beispiel@example.ch")

    complex_case = next(
        case for case in EXTRACTION_CASES if case["id"] == "complex_layout_001"
    )
    complex_page = PdfReader(str(FIXTURE_DIR / complex_case["filename"])).pages[0]
    assert "Nina Beispiel" in complex_page.extract_text()
    for page in (mixed_page, complex_page):
        xobjects = page["/Resources"]["/XObject"].get_object().values()
        assert any(
            image.get_object().get("/Subtype") == "/Image"
            for image in xobjects
        )


def test_spreadsheet_has_multiple_complex_sheets():
    case = next(case for case in EXTRACTION_CASES if case["format"] == "xlsx")
    workbook = load_workbook(FIXTURE_DIR / case["filename"], data_only=False)
    assert workbook.sheetnames == ["Personen", "Auszahlungen"]
    people = workbook["Personen"]
    assert "A1:F1" in {str(cell_range) for cell_range in people.merged_cells.ranges}
    assert people.column_dimensions["E"].hidden
    assert people["F3"].alignment.wrap_text
    assert people.auto_filter.ref == "A2:F4"
    assert people["A3"].value == "Nina Beispiel"
    assert workbook["Auszahlungen"]["E2"].value == "=C2-D2"
