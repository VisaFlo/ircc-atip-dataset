"""Outlook print layout of the 2026 packages: OCR page assembly + splitting."""
from pipeline.ocr_pages import assemble, join_header_columns
from pipeline.split_threads import split_threads

PRINTOUT = """Ruscito, Giovanni (IRCC/IRCC)
From:
Immigration Representatives / Représentants immigration (IRCC)
Sent:
January 7, 2026 3:33 PM
To:
Cc:
Immigration Representatives / Représentants immigration (IRCC)
Subject:
FW: Clarification on CRS points for two or more education credentials - REP-
B-2025-1296 - Due 25-Aug-25
Good day,
Thank you for contacting the Immigration Representatives Mailbox.
A candidate may be awarded Comprehensive Ranking System (CRS) points for having two or more
post-secondary program credentials if the education credentials represent separate certificates.
Thank you kindly,
The Immigration Representatives Mailbox
From:
Sent: Thursday, July 24, 2025 9:59 PM
To: Immigration Representatives / Représentants immigration (IRCC)
Subject: Clarification on CRS points for two or more education credentials
Dear Officer, can a candidate claim points for two credentials when one is part of the other?
"""

ARCHIVED = """Archived: Tuesday, August 4, 2026 8:27:53 AM
From: Immigration Representatives / Représentants immigration (IRCC)
Sent: Friday, January 2, 2026 9:34:03 AM
To:
Subject: RE: Iranian policy work permit extension
Sensitivity: None
Hello, please note that we do not answer case specific inquiries.
From:
Sent: December 30, 2025 9:34 PM
Subject: Iranian policy work permit extension
Dear Officer, is an Iranian national who re-entered Canada eligible?
"""


def test_join_header_columns_restores_rows():
    out = join_header_columns(PRINTOUT)
    assert "From: Immigration Representatives / Représentants immigration (IRCC)" in out
    assert "Sent: January 7, 2026 3:33 PM" in out
    assert ("Subject: FW: Clarification on CRS points for two or more education "
            "credentials - REP-B-2025-1296 - Due 25-Aug-25") in out


def test_redacted_value_stays_empty():
    out = join_header_columns("From:\nSent: Thursday, July 24, 2025 9:59 PM\nTo:\nCc:\n")
    assert out.splitlines()[:3] == ["From:", "Sent: Thursday, July 24, 2025 9:59 PM", "To:"]


def test_printouts_after_archived_exports_are_split():
    text = join_header_columns(ARCHIVED + PRINTOUT + PRINTOUT.replace("REP-\nB-2025-1296", "REP-\nB-2025-1297"))
    threads = split_threads(text)
    assert len(threads) == 3
    printed = threads[1]
    assert printed["date"] == "2026-01-07"
    assert "REP-B-2025-1296" in printed["subject"]
    assert printed["answer"] and "Comprehensive Ranking System" in printed["answer"]
    assert printed["question"] and "two credentials" in printed["question"]


def test_text_without_print_headers_is_unchanged():
    # Regression guard: the print-header path must not touch older layouts.
    from pipeline.split_threads import _split_exports
    assert split_threads(ARCHIVED) == _split_exports(ARCHIVED)


def test_assemble_orders_pages_and_flags_gaps(tmp_path):
    pages = tmp_path / "p"
    pages.mkdir()
    (pages / "2.txt").write_text("second\n")
    (pages / "10.txt").write_text("tenth\n")
    (pages / "1.txt").write_text("first\n")
    path = assemble(str(pages), str(tmp_path / "out"), "A-2026-00001")
    assert open(path).read().split() == ["first", "second", "tenth"]
    try:
        assemble(str(pages), str(tmp_path / "out"), "A-2026-00001", page_count=10)
    except ValueError as e:
        assert "missing OCR pages" in str(e)
    else:
        raise AssertionError("gap not detected")


def test_dropped_from_label_is_restored():
    text = ("The Immigration Representatives Mailbox\n"
            "Sent: Wednesday, April 15, 2026 2:34 PM\nTo: Immigration Representatives\n")
    lines = join_header_columns(text).splitlines()
    assert lines[1] == "From:" and lines[2].startswith("Sent:")


def test_export_header_and_normal_from_untouched():
    export = "From:\nMail received time: Tue, 1 May 2018 12:37:58\nSent: Tue, 1 May 2018 12:37:57\n"
    assert join_header_columns(export) == export
    normal = "From: Immigration Representatives (IRCC)\nSent: January 2, 2026\n"
    assert join_header_columns(normal) == normal
