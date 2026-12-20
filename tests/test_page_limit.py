import json
from unittest.mock import MagicMock, Mock

import pytest
import pypdfium2 as pdfium

from persian_pdf_ocr import cli, ocr


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_invalid_limit_before_client_creation(monkeypatch, limit):
    client = Mock()
    monkeypatch.setattr(ocr, "Anthropic", client)
    with pytest.raises(ValueError, match="positive integer"):
        ocr.extract_pdf("unused.pdf", page_limit=limit)
    client.assert_not_called()


@pytest.mark.parametrize("limit", ["0", "-2"])
def test_cli_rejects_non_positive_pages(limit, capsys):
    with pytest.raises(SystemExit) as err:
        cli.main(["unused.pdf", "--pages", limit])
    assert err.value.code == 2
    assert "--pages must be a positive integer" in capsys.readouterr().err


@pytest.mark.parametrize("limit, count", [(1, 1), (2, 2), (8, 3), (None, 3)])
def test_only_requested_pages_are_rendered_and_sent(tmp_path, monkeypatch, limit, count):
    source = tmp_path / "sample.pdf"
    source.touch()
    document = MagicMock()
    document.__len__.return_value = 3
    pages = [Mock() for _ in range(3)]
    document.__getitem__.side_effect = pages.__getitem__
    monkeypatch.setattr(ocr.pdfium, "PdfDocument", Mock(return_value=document))
    monkeypatch.setattr(ocr, "Anthropic", Mock())
    send = Mock(return_value=("sample", None))
    monkeypatch.setattr(ocr, "_ocr_image_with_claude", send)

    result = ocr.extract_pdf(source, page_limit=limit)
    assert [p.page_number for p in result.pages] == list(range(1, count + 1))
    assert send.call_count == count
    for index, page in enumerate(pages):
        assert page.render.call_count == int(index < count)
        assert page.close.call_count == int(index < count)
    document.close.assert_called_once()

def test_cli_limits_real_pdf_and_preserves_persian_json(tmp_path, monkeypatch):
    """Use real PDF rendering and JSON output with a stubbed API client."""
    source = tmp_path / "invoice.pdf"
    pdf = pdfium.PdfDocument.new()
    try:
        for width in (80, 100):
            pdf.new_page(width, 60).close()
        pdf.save(str(source))
    finally:
        pdf.close()
    schema = tmp_path / "schema.json"
    schema.write_text('{"invoice_number":"string"}', encoding="utf-8")
    output = tmp_path / "result.json"
    client = Mock()
    client.messages.create.return_value.content = [
        Mock(type="text", text='{"invoice_number":"۱۲۳"}')
    ]
    monkeypatch.setattr(ocr, "Anthropic", Mock(return_value=client))

    code = cli.main([
        str(source), "--pages", "1", "--format", "json",
        "--schema", str(schema), "-o", str(output),
    ])

    assert code == 0
    client.messages.create.assert_called_once()
    assert json.loads(output.read_text(encoding="utf-8"))["pages"] == [
        {"page_number": 1, "text": "", "structured": {"invoice_number": "۱۲۳"}}
    ]
