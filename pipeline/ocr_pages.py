"""Assemble per-page OCR text into the one-file-per-release input of the pipeline.

Usage: ``python -m pipeline.ocr_pages <page_dir> <out_dir> <release> [page_count]``

*page_dir* holds ``1.txt``, ``2.txt``, ... (one file per PDF page, as written by
``pipeline/vocr.swift``, macOS Vision OCR). Pages are concatenated in page
order into ``<out_dir>/<release>.md``. With *page_count*, a missing page is an
error rather than a silent gap.

Vision reads the two-column Outlook header table of a printed email
("From: | Immigration Representatives ...") column by column, so the label and
its value land on separate lines:

    From:
    Immigration Representatives / Représentants immigration (IRCC)
    Sent:
    January 7, 2026 3:33 PM

The splitter expects the row form ("From: Immigration Representatives ...")
that the earlier OCR produced, and classifies the sender from the From: line
alone. ``join_header_columns`` restores the row form. A label followed directly
by another label is left alone: that is a redacted value ("From:" then "Sent:"),
and it must stay empty. Subjects wrapped onto a second line are rejoined when
the second line is the registrar stamp ("B-2025-1296 - Due 25-Aug-25").
"""
from __future__ import annotations

import os
import re
import sys

_LABEL_ONLY_RE = re.compile(
    r"^\s*(From|Sent|To|Cc|Bcc|Subject|Subiect|Date|Objet|De|Envoyé|À)\s*:\s*$")
_ANY_LABEL_RE = re.compile(
    r"^\s*(?:#+\s*)?(From|Sent|To|Cc|Bcc|Subject|Subiect|Date|Importance|Sensitivity"
    r"|Attachments|Categories|Mail received time|Objet|De|Envoyé|À|Archived)\s*:",
    re.IGNORECASE)
# The registrar stamp that ends IRCC's forwarded subjects, when it wraps.
_STAMP_TAIL_RE = re.compile(
    r"^\s*(?:REP-|[A-Z]-\d{4}-\d{3,4}\b|\d{4}-\d{3,4}\s*-\s*Due"
    r"|-?\s*Due:?\s*\d{1,2}-[A-Za-z]{3}-\d{2})")


def join_header_columns(text: str) -> str:
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        # "Subiect:" is Vision's usual misreading of the label; the splitter
        # only knows "Subject:".
        line = re.sub(r"^(\s*)Subiect(\s*:)", r"\1Subject\2", lines[i])
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        if (_LABEL_ONLY_RE.match(line) and nxt is not None and nxt.strip()
                and not _ANY_LABEL_RE.match(nxt)):
            line = f"{line.strip()} {nxt.strip()}"
            i += 1
            nxt = lines[i + 1] if i + 1 < len(lines) else None
        if (re.match(r"\s*sub[ji]ect:", line, re.IGNORECASE) and nxt is not None
                and _STAMP_TAIL_RE.match(nxt) and not _ANY_LABEL_RE.match(nxt)):
            line = f"{line.rstrip()}{'' if line.rstrip().endswith('-') else ' '}{nxt.strip()}"
            i += 1
        out.append(line)
        i += 1
    return "\n".join(_restore_dropped_from(out))


_SENT_RE = re.compile(r"^\s*(?:#+\s*)?Sent\s*:", re.IGNORECASE)
_FROM_LINE_RE = re.compile(r"^\s*(?:#+\s*)?(?:From|De)\b", re.IGNORECASE)
_EXPORT_ONLY_RE = re.compile(r"^\s*(?:#+\s*)?Mail received time\s*:", re.IGNORECASE)


def _restore_dropped_from(lines: list[str]) -> list[str]:
    """Put back a From: label that OCR dropped above a Sent: header.

    In an email header table Sent: always comes right after From:. When the
    sender cell is a redaction box, Vision sometimes loses the From: label with
    it, and the quoted question then has no From: to split on, so it is glued
    onto IRCC's reply. The archived-export layout puts "Mail received time:"
    between the two; that is left alone.
    """
    out: list[str] = []
    for line in lines:
        if _SENT_RE.match(line):
            # A long sender address wraps over up to two more lines.
            prev = [p for p in reversed(out) if p.strip()][:3]
            if not any(_FROM_LINE_RE.match(p) or _EXPORT_ONLY_RE.match(p) for p in prev):
                out.append("From:")
        out.append(line)
    return out


def assemble(page_dir: str, out_dir: str, release: str,
             page_count: int | None = None) -> str:
    pages = sorted(
        (int(name[:-4]), name) for name in os.listdir(page_dir)
        if name.endswith(".txt") and name[:-4].isdigit()
    )
    if page_count is not None:
        missing = sorted(set(range(1, page_count + 1)) - {p for p, _ in pages})
        if missing:
            raise ValueError(f"{release}: missing OCR pages {missing[:10]}")
    parts = []
    for _, name in pages:
        with open(os.path.join(page_dir, name), encoding="utf-8") as fh:
            parts.append(join_header_columns(fh.read()))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{release}.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    return path


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (3, 4):
        print("usage: python -m pipeline.ocr_pages <page_dir> <out_dir> "
              "<release> [page_count]", file=sys.stderr)
        return 2
    count = int(args[3]) if len(args) == 4 else None
    print(assemble(args[0], args[1], args[2], count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
