#!/usr/bin/env python3
"""Patch verified EN cs_sub literals in a copy of a FOER/WOGR PE executable.

The TSV must have script_key, line_no, source_en, zh_translation and status
columns. Only statuses reuse/new are written. The tool re-derives byte ranges
from the YYC script-name boundaries and verifies exact UTF-8 bytes and NULs.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

SCRIPT_RE = re.compile(rb"gml_(?:Global)?Script_cs_sub_([A-Za-z0-9_]+)")

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def validate_pe(data: bytes) -> int:
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise ValueError("input is not an MZ executable")
    peoff = int.from_bytes(data[0x3C:0x40], "little")
    if peoff + 4 > len(data) or data[peoff:peoff + 4] != b"PE\0\0":
        raise ValueError("input does not contain a valid PE signature")
    return peoff

def likely_text(value: str) -> bool:
    if len(value) < 4:
        return False
    if value.startswith(("key_", "verb", "input_", "scr_")):
        return False
    if re.fullmatch(r"[A-Za-z0-9_ .-]+", value) and " " not in value and not re.search(r"[.!?]", value):
        return False
    return sum(ch.isalpha() for ch in value) >= 3

def script_segments(data: bytes) -> list[dict]:
    matches = list(SCRIPT_RE.finditer(data))
    starts: list[tuple[str, int, int]] = []
    i = 0
    while i < len(matches):
        key = matches[i].group(1).decode("ascii")
        j = i + 1
        last_end = matches[i].end()
        while j < len(matches) and matches[j].group(1).decode("ascii") == key:
            last_end = matches[j].end()
            j += 1
        starts.append((key, matches[i].start(), last_end))
        i = j
    result = []
    for idx, (key, begin, content_start) in enumerate(starts):
        end = starts[idx + 1][1] if idx + 1 < len(starts) else len(data)
        segment = data[content_start:end]
        candidates = []
        cursor = 0
        for chunk in segment.split(b"\0"):
            if len(chunk) >= 2:
                try:
                    raw = chunk.decode("utf-8")
                except UnicodeDecodeError:
                    raw = ""
                value = raw.strip()
                if value and not value.startswith("gml_") and likely_text(value):
                    leading = len(raw) - len(raw.lstrip())
                    trailing = len(raw.rstrip())
                    raw_begin = content_start + cursor
                    raw_end = raw_begin + len(raw.encode("utf-8"))
                    text_begin = raw_begin + len(raw[:leading].encode("utf-8"))
                    text_end = raw_begin + len(raw[:trailing].encode("utf-8"))
                    candidates.append({
                        "line_no": len(candidates) + 1,
                        "text": value,
                        "raw": raw,
                        "raw_offset": raw_begin,
                        "raw_end": raw_end,
                        "offset": text_begin,
                        "end": text_end,
                        "has_trimmed_whitespace": raw != value,
                    })
            cursor += len(chunk) + 1
        result.append({"script_key": key, "begin": begin, "content_start": content_start, "end": end, "candidates": candidates})
    return result

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game", required=True, choices=("FOER", "WOGR"))
    ap.add_argument("--input-exe", required=True, type=Path)
    ap.add_argument("--output-exe", required=True, type=Path)
    ap.add_argument("--translations-tsv", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.input_exe.resolve() == args.output_exe.resolve():
        raise SystemExit("refusing to overwrite input executable")
    original = args.input_exe.read_bytes()
    peoff = validate_pe(original)
    segments = script_segments(original)
    by_key: dict[str, list[dict]] = {}
    for seg in segments:
        if seg["script_key"].startswith("en_"):
            by_key.setdefault(seg["script_key"], []).append(seg)
    with args.translations_tsv.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    needed = {"script_key", "line_no", "source_en", "zh_translation", "status"}
    if not rows or not needed.issubset(rows[0]):
        raise ValueError(f"translation TSV must contain columns: {sorted(needed)}")
    output = bytearray(original)
    operations = []
    skipped = []
    status_counts = Counter()
    used_offsets = {}
    for row in rows:
        status = (row.get("status") or "").strip().lower()
        status_counts[status] += 1
        if status not in ("reuse", "new"):
            skipped.append({"script_key": row.get("script_key"), "line_no": row.get("line_no"), "source_en": row.get("source_en"), "status": status, "reason": row.get("notes", "")})
            continue
        key = (row.get("script_key") or "").strip()
        try:
            line_no = int(row.get("line_no", ""))
        except ValueError as exc:
            raise ValueError(f"invalid line_no for {key!r}: {row.get('line_no')!r}") from exc
        source_text = row.get("source_en") or ""
        zh_text = row.get("zh_translation") or ""
        if not key.startswith("en_") or not source_text or not zh_text:
            raise ValueError(f"empty or non-English source/translation in row: {row}")
        source = source_text.encode("utf-8")
        translated = zh_text.encode("utf-8")
        if b"\0" in translated:
            raise ValueError(f"NUL in Chinese translation for {key}:{line_no}")
        if len(translated) > len(source):
            raise ValueError(f"translation exceeds source capacity for {key}:{line_no}: {len(translated)}>{len(source)}")
        targets = []
        for seg in by_key.get(key, []):
            for cand in seg["candidates"]:
                if cand["line_no"] == line_no and cand["text"] == source_text:
                    targets.append((cand, seg["begin"]))
        if not targets:
            raise ValueError(f"could not locate exact EN cs_sub literal {key}:{line_no}: {source_text!r}")
        for cand, seg_begin in targets:
            raw_literal = cand["raw"].encode("utf-8")
            prefix_text = cand["raw"][:len(cand["raw"]) - len(cand["raw"].lstrip())]
            suffix_text = cand["raw"][len(cand["raw"].rstrip()):]
            prefix = prefix_text.encode("utf-8")
            suffix = suffix_text.encode("utf-8")
            replacement = prefix + translated + suffix
            offset = cand["raw_offset"]
            end = cand["raw_end"]
            if end - offset != len(raw_literal) or end >= len(output):
                raise ValueError(f"literal length/bounds mismatch for {key}:{line_no} at {offset}")
            if cand["text"].encode("utf-8") != source or output[offset:end] != raw_literal or output[end] != 0:
                raise ValueError(f"exact UTF-8 source bytes/NUL mismatch for {key}:{line_no} at {offset}")
            if len(replacement) > len(raw_literal):
                raise ValueError(f"translation plus preserved whitespace exceeds literal capacity for {key}:{line_no}: {len(replacement)}>{len(raw_literal)}")
            if offset in used_offsets and used_offsets[offset] != zh_text:
                raise ValueError(f"conflicting translations for same offset {offset}")
            used_offsets[offset] = zh_text
            output[offset:end + 1] = replacement + b"\0" * (len(raw_literal) + 1 - len(replacement))
            content_end = offset + len(prefix) + len(translated)
            if output[offset:content_end] != prefix + translated or output[offset + len(replacement)] != 0:
                raise AssertionError("post-write NUL check failed")
            operations.append({
                "script_key": key,
                "line_no": line_no,
                "source": source_text,
                "zh": zh_text,
                "source_bytes": len(source),
                "literal_bytes": len(raw_literal),
                "translation_bytes": len(translated),
                "preserved_leading_whitespace_bytes": len(prefix),
                "preserved_trailing_whitespace_bytes": len(suffix),
                "offset": offset,
                "script_begin": seg_begin,
                "status": status,
            })
    written = bytes(output)
    if len(written) != len(original) or validate_pe(written) != peoff:
        raise ValueError("output file size or PE signature changed")
    if not args.dry_run:
        args.output_exe.parent.mkdir(parents=True, exist_ok=True)
        args.output_exe.write_bytes(written)
    report = {
        "game": args.game,
        "input": str(args.input_exe.resolve()),
        "output": None if args.dry_run else str(args.output_exe.resolve()),
        "dry_run": args.dry_run,
        "input_sha256": sha(original),
        "output_sha256": sha(written),
        "input_bytes": len(original),
        "output_bytes": len(written),
        "pe_offset": peoff,
        "candidate_rows": len(rows),
        "status_counts": dict(status_counts),
        "written_occurrences": len(operations),
        "written_script_lines": len({(x['script_key'], x['line_no']) for x in operations}),
        "skipped_rows": skipped,
        "operations": operations,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("operations", "skipped_rows")}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
