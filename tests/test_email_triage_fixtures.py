import csv
from email import policy
from email.parser import BytesParser
from pathlib import Path
import re

import pytest

FIXTURE_DIR = Path(__file__).parents[1] / "quality" / "fixtures" / "email_triage"
EXTENDED_LANGUAGES = (
    "es", "pt", "nl", "sv", "no", "da", "fi", "pl", "cs", "sk", "sl", "hr",
    "sr", "bs", "bg", "ro", "hu", "el", "tr", "ru", "uk", "ar", "he", "fa",
    "ur", "hi", "bn", "ta", "te", "th", "vi", "id", "ja", "zh", "ko",
)


@pytest.mark.parametrize("language", ["de", "fr", "it", "en"])
def test_email_triage_fixture_corpus(language):
    files = sorted((FIXTURE_DIR / language).glob("*.eml"))

    assert len(files) > 25

    messages = [
        BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        for path in files
    ]
    assert len({message["Message-ID"] for message in messages}) == len(files)
    assert len({str(message["Subject"]) for message in messages}) == len(files)
    assert all(message["From"] and message["To"] for message in messages)
    assert all(
        message.get_body(preferencelist=("plain",)).get_content().strip()
        for message in messages
    )


def test_extended_email_triage_corpus_has_coded_names_and_manifest():
    manifest_path = FIXTURE_DIR / "manifest.csv"
    with manifest_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))

    assert len(rows) == len(EXTENDED_LANGUAGES) * 26
    assert {row["language_code"] for row in rows} == set(EXTENDED_LANGUAGES)
    assert {row["classification_code"] for row in rows} == {
        "C0", "C1", "C2", "C3"
    }

    for language in EXTENDED_LANGUAGES:
        files = sorted((FIXTURE_DIR / language).glob("*.eml"))
        assert len(files) == 26
        assert all(
            re.fullmatch(r"mail_T\d{2}_C[0-3]_[0-9a-f]{6}\.eml", file.name)
            for file in files
        )
        messages = [
            BytesParser(policy=policy.default).parsebytes(file.read_bytes())
            for file in files
        ]
        assert len({str(message["Subject"]) for message in messages}) == 26
        assert all(message["X-Triage-Topic-Code"] for message in messages)
        assert all(message["X-Triage-Classification-Code"] for message in messages)

    for language in ("ar", "zh", "ja", "hi", "th"):
        sample = next((FIXTURE_DIR / language).glob("*.eml"))
        message = BytesParser(policy=policy.default).parsebytes(sample.read_bytes())
        assert not str(message["Subject"]).isascii()
