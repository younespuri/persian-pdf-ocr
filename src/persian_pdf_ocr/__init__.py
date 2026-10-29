"""OCR Persian/Arabic PDFs using Claude Vision."""

from .ocr import extract_pdf, extract_image, ExtractResult, Page

__version__ = "0.1.0"
__all__ = ["extract_pdf", "extract_image", "ExtractResult", "Page"]
