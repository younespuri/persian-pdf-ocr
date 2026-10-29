<h1 align="center">Persian PDF OCR</h1>

<p align="center">
  <b>OCR Persian and Arabic PDFs with Claude Vision.</b><br>
  Clean text out, structured JSON if you want it. No Tesseract wrestling.
</p>

<p align="center">
  <a href="https://pypi.org/project/persian-pdf-ocr/"><img src="https://img.shields.io/pypi/v/persian-pdf-ocr.svg?style=flat-square" alt="PyPI"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/languages-fa%20%7C%20ar-FF6F00?style=flat-square" alt="fa | ar">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-yellow?style=flat-square" alt="MIT">
</p>

---

## Why this exists

Tesseract on Persian and Arabic still has **30-60% character error rate** on real-world documents — ligatures, diacritics, mixed Persian/Arabic numerals, two-column layouts, poor-quality scans. People give up and type invoices by hand.

Claude Vision reads these documents like a human does. This library wraps it so you can do:

```python
from persian_pdf_ocr import extract_pdf

result = extract_pdf("invoice.pdf")
print(result.text)
```

That's it. Right-to-left reading order, numerals preserved, line structure intact.

## Install

```bash
pip install persian-pdf-ocr
```

Needs an Anthropic API key:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## CLI

```bash
# OCR a PDF to text
persian-ocr invoice.pdf

# Save to file
persian-ocr invoice.pdf -o invoice.txt

# JSON output with per-page metadata
persian-ocr invoice.pdf --format json -o invoice.json

# Extract structured fields using a schema
persian-ocr invoice.pdf --schema invoice-schema.json --format json

# Image files work too
persian-ocr receipt.jpg -o receipt.txt

# Limit pages (useful for testing on long PDFs)
persian-ocr big-document.pdf --pages 3
```

## Python API

```python
from persian_pdf_ocr import extract_pdf, extract_image

# PDF
result = extract_pdf("document.pdf")
for page in result.pages:
    print(f"=== Page {page.page_number} ===")
    print(page.text)

# Image
page = extract_image("photo.jpg")
print(page.text)
```

## Structured extraction

Pass a JSON schema and get fields back as structured data:

```python
schema = {
    "invoice_number": "string",
    "date": "YYYY-MM-DD string, use source numerals",
    "total_amount": "number (no currency symbol)",
    "currency": "string, 3-letter code if clear",
    "items": [
        {"description": "string", "quantity": "number", "unit_price": "number"}
    ],
}

result = extract_pdf("invoice.pdf", schema=schema)
print(result.pages[0].structured)
# {'invoice_number': '۱۴۰۴/۱۲۳', 'date': '۱۴۰۴-۰۸-۰۸', ...}
```

The schema is prompt-level — not JSON Schema spec — so plain English type hints work and are often clearer to Claude.

## Design decisions

- **Claude Haiku 5.5 by default.** Cheapest Vision-capable Claude, good enough for 95% of documents. Pass `model="claude-sonnet-5-5"` for harder ones.
- **200 DPI render default.** Higher is sharper but costs more tokens. Lower for simple docs.
- **Preserve the source numeral system.** Persian ۱۲۳ stays ۱۲۳. If you need ASCII, convert yourself with a dedicated step.
- **No corrections.** If the source says a thing, the OCR says the same thing — even if it's misspelled.
- **Reading order right-to-left.** Line breaks only for structural separation (headings, list items), not every visual line.

## Cost per page (approximate)

- 1 page @ 200 DPI → ~1500 input tokens + ~800 output tokens
- Haiku 5.5: ~**$0.005 per page**
- Sonnet 5.5: ~**$0.03 per page**

A 100-page invoice batch costs under 50 cents on Haiku.

## Limitations

- **Handwritten documents:** Claude handles print well. Handwriting is hit-or-miss.
- **Tables with no gridlines:** May need manual review to get columns right.
- **Multi-language documents:** Mixing Persian + English works. Mixing with CJK is less tested.
- **Scanned pages at low DPI (< 150):** Expect degraded accuracy. Re-scan if possible.

## Alternatives

- [Tesseract](https://github.com/tesseract-ocr/tesseract) with `fas` and `ara` trained-data — free, but much lower accuracy on these scripts.
- [Mindee](https://mindee.com) / [Nanonets](https://nanonets.com) — SaaS, English-focused, less accurate on Persian/Arabic in our tests.
- Google Document AI — accurate but expensive and complex to set up.

## Development

```bash
git clone https://github.com/younespuri/persian-pdf-ocr.git
cd persian-pdf-ocr
pip install -e ".[dev]"
pytest
```

## Contributing

Issues and PRs welcome. Especially:
- Sample documents (anonymized) that fail — these drive improvements
- Trained-data refinements for specific document classes
- Benchmark data vs Tesseract

## License

[MIT](LICENSE)

---

<p align="center"><sub>Built by <a href="https://github.com/younespuri">@younespuri</a>. If this saved you from hand-typing invoices, a ⭐ helps other people find it.</sub></p>
