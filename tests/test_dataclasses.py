"""Test data classes without API calls."""
from __future__ import annotations

from persian_pdf_ocr.ocr import ExtractResult, Page


def test_page_defaults() -> None:
    p = Page(page_number=1, text="سلام")
    assert p.page_number == 1
    assert p.text == "سلام"
    assert p.structured is None


def test_extract_result_text_joins() -> None:
    r = ExtractResult(pages=[
        Page(page_number=1, text="صفحه یک"),
        Page(page_number=2, text="صفحه دو"),
    ])
    assert "صفحه یک" in r.text
    assert "صفحه دو" in r.text
    assert "\f" in r.text


def test_extract_result_structured() -> None:
    r = ExtractResult(pages=[
        Page(page_number=1, text="x", structured={"invoice": "001"}),
        Page(page_number=2, text="y"),
    ])
    assert r.structured == [{"invoice": "001"}, None]


def test_empty_result() -> None:
    r = ExtractResult()
    assert r.pages == []
    assert r.text == ""
    assert r.structured == []
