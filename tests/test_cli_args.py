"""Test CLI argument parsing without hitting the API."""
from __future__ import annotations

from pathlib import Path

import pytest

from persian_pdf_ocr.cli import main


def test_help_exits_cleanly(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0


def test_missing_input_file_errors(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["/nonexistent/file.pdf"])
    assert code == 1
    err = capsys.readouterr().err
    assert "not found" in err.lower()


def test_missing_schema_file_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = tmp_path / "dummy.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%EOF")
    code = main([str(pdf), "--schema", "/does/not/exist.json"])
    assert code == 1
    err = capsys.readouterr().err
    assert "schema" in err.lower()


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
