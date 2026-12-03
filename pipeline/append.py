"""Incremental ingest: add new ATIP releases to an already-published dataset.

Usage: ``python -m pipeline.append <ocr_dir> <data_dir>``

``pipeline.run`` rebuilds the whole dataset from the OCR text of every
release. This adds only the releases found in *ocr_dir* to the records
already in *data_dir*, with the same split -> classify -> dedup steps:

* New threads that duplicate a published record (same ``dedup`` matching
  rules) do not create a second record. The published record keeps its id
  and text; only its ``atip_release`` list gains the new release number.
* New threads that match nothing published are deduplicated among
  themselves and emitted as new records, with ids that never collide with
  an existing one.
* Published records are never merged with each other or rewritten, so an
  append cannot change a record anyone has already cited.

Releases already present in the dataset are skipped with a warning.
"""
from __future__ import annotations

import json
import os
import sys

from pipeline.dedup import _releases, clusters
from pipeline.emit import _to_record, make_id, write_records
from pipeline.quality import classify
from pipeline.run import discover_releases
from pipeline.split_threads import split_threads

_NON_THREAD_FILES = {"index.json", "sources_pages.json"}


def load_records(data_dir: str) -> list[dict]:
    """Every published record in *data_dir* (year files + undated.json)."""
    records: list[dict] = []
    for name in sorted(os.listdir(data_dir)):
        if not name.endswith(".json") or name in _NON_THREAD_FILES:
            continue
        with open(os.path.join(data_dir, name), encoding="utf-8") as fh:
            records.extend(json.load(fh)["threads"])
    return records


def _free_id(base: str, used: set[str]) -> str:
    if base not in used:
        return base
    n = 2
    while f"{base}-{n}" in used:
        n += 1
    return f"{base}-{n}"


def append(existing: list[dict], releases: dict[str, str]) -> tuple[list[dict], dict]:
    """Merge parsed *releases* (release -> OCR text) into *existing* records.

    Returns (all records, per-release stats). *existing* is not mutated.
    """
    published = {r for rec in existing for r in rec["atip_release"]}
    new_threads: list[dict] = []
    stats: dict[str, dict] = {}
    for release, text in releases.items():
        if release in published:
            print(f"skip {release}: already in the dataset", file=sys.stderr)
            continue
        threads = split_threads(text)
        st = {"threads": len(threads), "answered": 0, "deflected": 0,
              "partial": 0, "matched_existing": 0, "new_records": 0}
        for t in threads:
            t["atip_release"] = release
            t["quality"] = classify(t)
            st[t["quality"]] += 1
        stats[release] = st
        new_threads.extend(threads)

    records = [dict(rec, atip_release=list(rec["atip_release"])) for rec in existing]
    n_old = len(records)
    combined = records + new_threads
    used = {rec["id"] for rec in records}
    added: list[dict] = []
    for members in clusters(combined):
        old = [i for i in members if i < n_old]
        new = [i for i in members if i >= n_old]
        if not new:
            continue
        new_rels = {r for i in new for r in _releases(combined[i])}
        if old:
            for i in old:
                combined[i]["atip_release"] = sorted(
                    set(combined[i]["atip_release"]) | new_rels)
            for i in new:
                stats[combined[i]["atip_release"]]["matched_existing"] += 1
            continue
        winner = max(new, key=lambda i: len(combined[i].get("raw") or ""))
        merged = dict(combined[winner], atip_release=sorted(new_rels))
        rec_id = _free_id(make_id(merged), used)
        used.add(rec_id)
        added.append(_to_record(merged, rec_id))
        for rel in new_rels:
            stats[rel]["new_records"] += 1
    return records + added, stats


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("usage: python -m pipeline.append <ocr_dir> <data_dir>",
              file=sys.stderr)
        return 2
    ocr_dir, data_dir = args
    existing = load_records(data_dir)
    records, stats = append(existing, discover_releases(ocr_dir))
    index = write_records(records, data_dir)

    print(f"{'release':<16} {'threads':>7} {'answered':>8} {'deflected':>9} "
          f"{'partial':>7} {'dup-of-old':>10} {'new':>5}")
    for rel, st in stats.items():
        print(f"{rel:<16} {st['threads']:>7} {st['answered']:>8} "
              f"{st['deflected']:>9} {st['partial']:>7} "
              f"{st['matched_existing']:>10} {st['new_records']:>5}")
    print(f"records: {len(existing)} before, {index['total']} after")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
