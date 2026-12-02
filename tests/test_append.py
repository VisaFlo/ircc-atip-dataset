"""Tests for pipeline.append — adding new releases to a published dataset."""
import json
from pathlib import Path

from pipeline.append import _free_id, append, load_records
from pipeline.emit import emit, write_records
from pipeline.split_threads import split_threads

FIXTURES = Path(__file__).parent / "fixtures"


def _published(tmp_path, text, release):
    """Publish *text* as *release* through the full emit path."""
    threads = split_threads(text)
    for t in threads:
        t["atip_release"] = release
    out = tmp_path / "data"
    emit(threads, str(out))
    return out, load_records(str(out))


def test_duplicate_release_only_extends_atip_release(tmp_path):
    text = (FIXTURES / "boundary_chunk.md").read_text(encoding="utf-8")
    _, existing = _published(tmp_path, text, "A-2025-85182")
    assert len(existing) >= 2

    records, stats = append(existing, {"A-2026-39320": text})

    assert len(records) == len(existing)
    assert stats["A-2026-39320"]["new_records"] == 0
    assert stats["A-2026-39320"]["matched_existing"] == stats["A-2026-39320"]["threads"]
    before = {r["id"]: r for r in existing}
    for rec in records:
        old = before[rec["id"]]
        assert rec["atip_release"] == ["A-2025-85182", "A-2026-39320"]
        # Published text is never rewritten by an append.
        for key in ("subject", "date", "question", "answer", "quality"):
            assert rec[key] == old[key]


def test_new_threads_become_new_records(tmp_path):
    old_text = (FIXTURES / "redacted_sender_chunk.md").read_text(encoding="utf-8")
    new_text = (FIXTURES / "boundary_chunk.md").read_text(encoding="utf-8")
    _, existing = _published(tmp_path, old_text, "A-2021-10866")

    records, stats = append(existing, {"A-2026-37384": new_text})

    added = records[len(existing):]
    assert stats["A-2026-37384"]["new_records"] == len(added) > 0
    assert all(r["atip_release"] == ["A-2026-37384"] for r in added)
    assert len({r["id"] for r in records}) == len(records)
    # Existing records untouched.
    assert records[:len(existing)] == existing


def test_existing_input_not_mutated(tmp_path):
    text = (FIXTURES / "boundary_chunk.md").read_text(encoding="utf-8")
    _, existing = _published(tmp_path, text, "A-2025-85182")
    snapshot = json.dumps(existing, sort_keys=True)
    append(existing, {"A-2026-39320": text})
    assert json.dumps(existing, sort_keys=True) == snapshot


def test_already_published_release_is_skipped(tmp_path):
    text = (FIXTURES / "boundary_chunk.md").read_text(encoding="utf-8")
    _, existing = _published(tmp_path, text, "A-2025-85182")
    records, stats = append(existing, {"A-2025-85182": text})
    assert stats == {}
    assert records == existing


def test_free_id_never_collides():
    assert _free_id("REP-2026-0001", set()) == "REP-2026-0001"
    assert _free_id("REP-2026-0001", {"REP-2026-0001"}) == "REP-2026-0001-2"
    assert _free_id("GEN-abc", {"GEN-abc", "GEN-abc-2"}) == "GEN-abc-3"


def test_rewrite_of_loaded_records_is_byte_identical(tmp_path):
    text = (FIXTURES / "boundary_chunk.md").read_text(encoding="utf-8")
    out, existing = _published(tmp_path, text, "A-2025-85182")
    files = {p.name: p.read_bytes() for p in out.glob("*.json") if p.name != "index.json"}
    write_records(existing, str(out))
    assert {p.name: p.read_bytes() for p in out.glob("*.json") if p.name != "index.json"} == files
