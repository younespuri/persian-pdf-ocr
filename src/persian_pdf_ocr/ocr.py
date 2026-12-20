"""Core OCR logic. Takes a PDF or image, returns clean text and optional structured JSON.

Design:
    - PDF → pages (via pypdfium2) → each page rendered to PNG → sent to Claude Vision
    - Claude is prompted to return clean plain text in reading order
    - Optional 'schema' arg asks Claude to also extract structured fields

"""
from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Any

try:
    import pypdfium2 as pdfium
except ImportError as e:
    raise ImportError(
        "persian-pdf-ocr requires pypdfium2. Install with: pip install persian-pdf-ocr"
    ) from e

try:
    from anthropic import Anthropic
except ImportError as e:
    raise ImportError(
        "persian-pdf-ocr requires anthropic. Install with: pip install persian-pdf-ocr"
    ) from e


DEFAULT_MODEL = "claude-haiku-5-5"
RENDER_DPI = 200  # higher = better OCR, more tokens


OCR_SYSTEM = """You are a precise OCR engine for Persian and Arabic documents.

Rules:
- Output the text exactly as it appears, in reading order (right-to-left, top to bottom).
- Preserve line breaks for structural separation (headings, list items, table rows), not for every visual line.
- Use the numeral system the document uses — do not convert Persian/Arabic-Indic numerals to ASCII.
- Do not translate, paraphrase, or correct spelling.
- If text is unclear, use [...] in place of the unclear span. Do not guess.
- Return plain text only, no commentary."""


EXTRACT_SYSTEM_TEMPLATE = """You are a precise OCR + extraction engine for Persian and Arabic documents.

First, OCR the document.
Then, extract fields according to this JSON schema:

{schema}

Rules:
- Preserve the numeral system of the source. Do not convert.
- Use null for fields that are not present. Do not guess.
- Return valid JSON matching the schema exactly, nothing else."""


@dataclass
class Page:
    """A single OCR'd page."""

    page_number: int
    text: str
    structured: dict[str, Any] | None = None


@dataclass
class ExtractResult:
    """Full result of an OCR pass."""

    pages: list[Page] = field(default_factory=list)

    @property
    def text(self) -> str:
        """All pages concatenated, separated by form feed."""
        return "\f".join(p.text for p in self.pages)

    @property
    def structured(self) -> list[dict[str, Any] | None]:
        """List of structured outputs, one per page."""
        return [p.structured for p in self.pages]


def _image_to_base64(img) -> tuple[str, str]:
    buf = BytesIO()
    img.save(buf, format="PNG")
    return "image/png", base64.standard_b64encode(buf.getvalue()).decode("ascii")


def _pdf_to_images(pdf_path: Path, dpi: int = RENDER_DPI, page_limit: int | None = None) -> list:
    pdf = pdfium.PdfDocument(str(pdf_path))
    images = []
    try:
        scale = dpi / 72.0
        count = len(pdf) if page_limit is None else min(page_limit, len(pdf))
        for index in range(count):
            page = pdf[index]
            try:
                pil_image = page.render(scale=scale).to_pil()
                images.append(pil_image)
            finally:
                page.close()
    finally:
        pdf.close()
    return images


def _ocr_image_with_claude(
    client: Anthropic,
    image,
    *,
    model: str,
    schema: dict[str, Any] | None,
) -> tuple[str, dict[str, Any] | None]:
    media_type, b64 = _image_to_base64(image)
    system = EXTRACT_SYSTEM_TEMPLATE.format(schema=json.dumps(schema, indent=2, ensure_ascii=False)) if schema else OCR_SYSTEM

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=system,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": b64},
                    },
                    {
                        "type": "text",
                        "text": "OCR this page." if not schema else "OCR this page and extract the fields.",
                    },
                ],
            }
        ],
    )

    text = "".join(block.text for block in response.content if block.type == "text")

    if schema:
        try:
            structured = json.loads(text)
            # Try to find the OCR text if the model also returned it
            ocr_text = structured.pop("_text", "") if isinstance(structured, dict) else ""
            return ocr_text, structured
        except json.JSONDecodeError:
            # Model didn't return clean JSON; keep the raw text, no structured
            return text, None

    return text, None


def extract_image(
    image_path: str | Path,
    *,
    api_key: str | None = None,
    model: str = DEFAULT_MODEL,
    schema: dict[str, Any] | None = None,
) -> Page:
    """OCR a single image file."""
    from PIL import Image

    client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
    with Image.open(image_path) as img:
        text, structured = _ocr_image_with_claude(client, img, model=model, schema=schema)
    return Page(page_number=1, text=text, structured=structured)


def extract_pdf(
    pdf_path: str | Path,
    *,
    api_key: str | None = None,
    model: str = DEFAULT_MODEL,
    schema: dict[str, Any] | None = None,
    dpi: int = RENDER_DPI,
    page_limit: int | None = None,
) -> ExtractResult:
    """OCR all pages or the first page_limit pages of a PDF."""
    if page_limit is not None and (type(page_limit) is not int or page_limit < 1):
        raise ValueError("page_limit must be a positive integer")
    client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)

    images = _pdf_to_images(pdf_path, dpi=dpi, page_limit=page_limit)

    pages: list[Page] = []
    for i, image in enumerate(images, start=1):
        text, structured = _ocr_image_with_claude(client, image, model=model, schema=schema)
        pages.append(Page(page_number=i, text=text, structured=structured))
    return ExtractResult(pages=pages)
