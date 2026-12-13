"""Print the text of a saved PDF, for the harvest agent (IN-1.23).

WebFetch hands a PDF back as raw bytes and saves them to a file; the agent's
Read cannot render a PDF on this PC. This is the one command the agent may
run in a shell: it reads one .pdf file and prints its text, page by page,
each page's lines joined by spaces so a table row reads as one line.

    python -I pdftext.py <file.pdf> [first-last]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_CHARS = 60_000


def page_text(raw: str) -> str:
    return re.sub(r"\s+", " ", raw).strip()


def pages_of(spec: str | None, count: int) -> range:
    if not spec:
        return range(count)
    first, _, last = spec.partition("-")
    a = max(int(first), 1)
    b = min(int(last or first), count)
    return range(a - 1, b)


def text_of(path: Path, spec: str | None = None, max_chars: int = MAX_CHARS) -> str:
    import pymupdf

    with pymupdf.open(path) as doc:
        rng = pages_of(spec, doc.page_count)
        out, used = [f"[{path.name}: {doc.page_count} pages]"], 0
        for i in rng:
            chunk = f"--- page {i + 1}\n{page_text(doc[i].get_text())}"
            if used + len(chunk) > max_chars:
                out.append(f"[cut at page {i + 1}: ask again with a page range, for example {i + 1}-{doc.page_count}]")
                break
            out.append(chunk)
            used += len(chunk)
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if not argv or not argv[0].lower().endswith(".pdf"):
        print("usage: pdftext.py <file.pdf> [first-last]")
        return 2
    path = Path(argv[0])
    if not path.is_file():
        print(f"no such file: {path}")
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    print(text_of(path, argv[1] if len(argv) > 1 else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
