"""Command-line entry point."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .ocr import DEFAULT_MODEL, extract_image, extract_pdf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="persian-ocr",
        description="OCR Persian/Arabic PDFs and images with Claude Vision.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("input", help="Path to a PDF or image file")
    parser.add_argument("--out", "-o", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["text", "json"], default="text",
                        help="Output format (default: text)")
    parser.add_argument("--schema", help="Path to a JSON file describing fields to extract")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Claude model to use (default: {DEFAULT_MODEL})")
    parser.add_argument("--dpi", type=int, default=200, help="PDF render DPI (default: 200)")
    parser.add_argument("--pages", type=int, help="Only process the first N pages")
    args = parser.parse_args(argv)

    if args.pages is not None and args.pages < 1:
        parser.error("--pages must be a positive integer")

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"error: file not found: {input_path}", file=sys.stderr)
        return 1

    schema = None
    if args.schema:
        schema_path = Path(args.schema)
        if not schema_path.exists():
            print(f"error: schema file not found: {schema_path}", file=sys.stderr)
            return 1
        schema = json.loads(schema_path.read_text(encoding="utf-8"))

    is_pdf = input_path.suffix.lower() == ".pdf"

    try:
        if is_pdf:
            result = extract_pdf(input_path, model=args.model, schema=schema, dpi=args.dpi, page_limit=args.pages)
            pages = result.pages
        else:
            page = extract_image(input_path, model=args.model, schema=schema)
            pages = [page]
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    if args.format == "json":
        output = json.dumps(
            {
                "pages": [
                    {"page_number": p.page_number, "text": p.text, "structured": p.structured}
                    for p in pages
                ]
            },
            ensure_ascii=False,
            indent=2,
        )
    else:
        output = "\f\n".join(p.text for p in pages)

    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"wrote {args.out} ({len(pages)} page(s))", file=sys.stderr)
    else:
        print(output)

    return 0


if __name__ == "__main__":
    sys.exit(main())
