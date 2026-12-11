"""Synthetic documents covering difficult text-extraction scenarios."""

from __future__ import annotations

EXTRACTION_CASES = [
    {
        "id": "scan_clean_001",
        "filename": "scan_clean_001.pdf",
        "format": "pdf",
        "representation": "image-only",
        "difficulty": "easy",
        "challenges": ["scanned page", "no text layer"],
    },
    {
        "id": "scan_low_quality_001",
        "filename": "scan_low_quality_001.pdf",
        "format": "pdf",
        "representation": "image-only",
        "difficulty": "hard",
        "challenges": ["low resolution", "skew", "low contrast", "scan noise"],
    },
    {
        "id": "handwriting_legible_001",
        "filename": "handwriting_legible_001.pdf",
        "format": "pdf",
        "representation": "image-only",
        "difficulty": "medium",
        "challenges": ["synthetic handwriting", "no text layer"],
    },
    {
        "id": "handwriting_medium_001",
        "filename": "handwriting_medium_001.pdf",
        "format": "pdf",
        "representation": "image-only",
        "difficulty": "hard",
        "challenges": ["synthetic handwriting", "uneven baseline", "blur", "scan noise"],
    },
    {
        "id": "handwriting_poor_001",
        "filename": "handwriting_poor_001.pdf",
        "format": "pdf",
        "representation": "image-only",
        "difficulty": "very-hard",
        "challenges": [
            "synthetic handwriting",
            "low resolution",
            "low contrast",
            "blur",
            "skew",
        ],
    },
    {
        "id": "mixed_text_image_001",
        "filename": "mixed_text_image_001.pdf",
        "format": "pdf",
        "representation": "text-and-image",
        "difficulty": "medium",
        "challenges": ["text before image", "embedded image", "text after image"],
    },
    {
        "id": "complex_layout_001",
        "filename": "complex_layout_001.pdf",
        "format": "pdf",
        "representation": "text-and-image",
        "difficulty": "hard",
        "challenges": [
            "two columns",
            "small print",
            "table",
            "rotated footer",
            "embedded chart",
        ],
    },
    {
        "id": "spreadsheet_lists_001",
        "filename": "spreadsheet_lists_001.xlsx",
        "format": "xlsx",
        "representation": "workbook",
        "difficulty": "hard",
        "challenges": [
            "multiple sheets",
            "merged title cells",
            "wrapped cells",
            "hidden column",
            "formula cells",
            "filtered table",
        ],
    },
]
