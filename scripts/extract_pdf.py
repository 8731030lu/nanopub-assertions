#!/usr/bin/env python3
"""Extract per-page text (and paragraph structure) from a paper PDF.

Usage:
  python extract_pdf.py <paper.pdf> --out paper_text.json

Output JSON:
  {"pages": [{"page": 1, "text": "...", "paragraphs": [{"paragraph": 1, "text": "..."}]}],
   "errors": [], "ocr": false}

Falls back gracefully: if no PDF text layer is found, flags it (the caller
should then use an OCR tool). Uses pypdf or pdfplumber when available.
"""
import argparse
import json
import sys


def _split_paragraphs(text):
    """Split page text into paragraphs on blank lines or double newlines."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not parts:
        parts = [ln.strip() for ln in text.split("\n") if ln.strip()]
    return [{"paragraph": i + 1, "text": p} for i, p in enumerate(parts)]


def extract_with_pypdf(path):
    from pypdf import PdfReader  # type: ignore
    reader = PdfReader(path)
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append({"page": i, "text": text, "paragraphs": _split_paragraphs(text)})
    return pages, []


def extract_with_pdfplumber(path):
    import pdfplumber  # type: ignore
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            pages.append({"page": i, "text": text, "paragraphs": _split_paragraphs(text)})
    return pages, []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", help="path to the paper PDF")
    ap.add_argument("--out", required=True, help="output JSON path")
    args = ap.parse_args()

    pages = []
    errors = []
    ocr = False

    try:
        try:
            pages, errors = extract_with_pypdf(args.pdf)
        except ImportError:
            pages, errors = extract_with_pdfplumber(args.pdf)
    except ImportError:
        errors.append("no PDF text library available (pypdf/pdfplumber); use pdf-text-tool")
    except Exception as e:  # noqa: BLE001
        errors.append(f"extraction failed: {type(e).__name__}: {e}")

    total_chars = sum(len(p["text"]) for p in pages)
    if not errors and total_chars == 0:
        ocr = True
        errors.append("no text layer (scanned PDF); OCR required")

    out = {"pages": pages, "errors": errors, "ocr": ocr, "total_chars": total_chars}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"pages": len(pages), "total_chars": total_chars, "errors": errors, "ocr": ocr}))
    sys.exit(0)


if __name__ == "__main__":
    main()
