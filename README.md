<h1 align="center">Persian PDF OCR · Python tools for Persian and Arabic documents</h1>

<p align="center">
  <b>Extract text from scanned PDFs and images with Claude Vision.</b><br>
  Use the Python API or CLI to transcribe Persian (Farsi) and Arabic text or extract invoice fields as JSON.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/languages-fa%20%7C%20ar-FF6F00?style=flat-square" alt="fa | ar">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-yellow?style=flat-square" alt="MIT">
</p>

---

## What happens to a page?

The tool renders PDF pages locally and sends each selected image to Anthropic for transcription. Use a fictional invoice for your first run. Review dates, amounts and right-to-left text against the original before importing results into another system.

[Install from source](#install) · [Try the CLI](#cli) · [Python API](#python-api) · [View the invoice schema](examples/invoice-schema.json)

## Install

Use Python 3.10 or newer and Git. Install from the source repository in a fresh virtual environment.

```sh
git clone https://github.com/younespuri/persian-pdf-ocr.git
cd persian-pdf-ocr
python -m venv .venv
```

If your system uses `python3`, run `python3 -m venv .venv` instead.

Activate the environment in your current terminal.

- Windows PowerShell — `.\.venv\Scripts\Activate.ps1`
- Windows Command Prompt — `.venv\Scripts\activate.bat`
- macOS or Linux — `source .venv/bin/activate`

From the directory containing `pyproject.toml`, install the package and check the CLI.

```sh
python -m pip install .
persian-ocr --version
persian-ocr --help
```

The version and help commands work without an API key. If PowerShell blocks activation, run `.\.venv\Scripts\python.exe -m pip install .` and `.\.venv\Scripts\persian-ocr.exe --version` directly.

## Before processing a document

Set `ANTHROPIC_API_KEY` in your environment before running OCR. The tool sends page images to Anthropic for processing and API charges may apply. Keep your key out of source files and commits.

## CLI

To try invoice extraction with a fictional PDF, run this command from the project directory. Only the first page is rendered and sent to Anthropic. The output file contains a `pages` array with the requested fields under `structured`.

```bash
persian-ocr invoice.pdf --pages 1 --schema examples/invoice-schema.json --format json -o invoice.json
```

### More examples

```bash
# OCR a PDF to text
persian-ocr invoice.pdf

# Save to file
persian-ocr invoice.pdf -o invoice.txt

# JSON output with per-page metadata
persian-ocr invoice.pdf --format json -o invoice.json

# Image files work too
persian-ocr receipt.jpg -o receipt.txt

# Limit pages (useful for testing on long PDFs)
persian-ocr big-document.pdf --pages 3
```

## Python API

```python
from persian_pdf_ocr import extract_pdf, extract_image

# PDF
result = extract_pdf("document.pdf", page_limit=1)
for page in result.pages:
    print(f"=== Page {page.page_number} ===")
    print(page.text)

# Image
page = extract_image("photo.jpg")
print(page.text)
```

## Structured extraction

Give each field a short description. This example uses a smaller field list than the bundled invoice example.

```python
from persian_pdf_ocr import extract_pdf

schema = {
    "invoice_number": "string",
    "date": "YYYY-MM-DD string, use source numerals",
    "total_amount": "number (no currency symbol)",
    "currency": "string, 3-letter code if clear",
    "items": [
        {"description": "string", "quantity": "number", "unit_price": "number"}
    ],
}

result = extract_pdf("invoice.pdf", schema=schema, page_limit=1)
print(result.pages[0].structured)
# {'invoice_number': '۱۴۰۴/۱۲۳', 'date': '۱۴۰۴-۰۸-۰۸', ...}
```

The schema guides the model. Validate the returned fields in your application. If JSON parsing fails, the page retains the raw response in `text` and sets `structured` to `None`. With a valid structured response, `text` may be empty.

## Controlling scope and cost

- Start with `--pages 1` on a PDF or `page_limit=1` in Python. Both accept positive integers only. The limit applies before rendering and API calls. Omitting it processes the entire PDF.
- The default render resolution is 200 DPI. Compare a small sample at different resolutions before processing a batch.
- Run `persian-ocr --help` to see the configured model. Use `--model` to select a vision model available to your account. Estimate costs from actual usage before scaling up.

## What to check manually

Check Persian and Arabic digits, decimal separators, table columns, faint scans and handwritten notes. For a small benchmark, prepare a few fictional pages, record the expected fields, and count exact matches and missing values separately.

## Development

```bash
git clone https://github.com/younespuri/persian-pdf-ocr.git
cd persian-pdf-ocr
pip install -e ".[dev]"
pytest
```

## Contributing

Issues and PRs welcome. Especially:
- Fictional documents that reproduce a transcription error
- Trained-data refinements for specific document classes
- Benchmark data vs Tesseract

## License

[MIT](LICENSE)

---

<p align="center"><sub>Built by <a href="https://github.com/younespuri">@younespuri</a>. If this saved you from hand-typing invoices, a ⭐ helps other people find it.</sub></p>
