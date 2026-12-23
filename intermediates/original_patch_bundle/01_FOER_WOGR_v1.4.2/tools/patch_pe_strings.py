#!/usr/bin/env python3
"""Patch only verified UTF-8 NUL-terminated literals in an isolated PE copy."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def validate_pe(data: bytes) -> int:
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise ValueError("input is not an MZ executable")
    peoff = int.from_bytes(data[0x3C:0x40], "little")
    if peoff + 4 > len(data) or data[peoff:peoff + 4] != b"PE\0\0":
        raise ValueError("input does not contain a valid PE signature")
    return peoff

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True, choices=("FOER", "WOGR"))
    ap.add_argument("--source-exe", type=Path, required=True)
    ap.add_argument("--output-exe", type=Path, required=True)
    ap.add_argument("--limit-strings", type=int, default=0, help="patch only the first N patchable source strings")
    ap.add_argument("--only-source", help="patch only the exact source literal supplied")
    ap.add_argument("--only-first-occurrence", action="store_true", help="smoke test: patch only first offset per source")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args()

    src_path = args.source_exe.resolve()
    out_path = args.output_exe.resolve()
    if src_path == out_path:
        raise SystemExit("refusing to overwrite the input executable")
    literal_path = ROOT / "docs" / "extract" / args.game / "cyrillic_literals.json"
    translation_path = ROOT / "docs" / "translations" / f"{args.game}_ru_to_zh.json"
    literal_doc = json.loads(literal_path.read_text(encoding="utf-8"))
    translation_doc = json.loads(translation_path.read_text(encoding="utf-8"))
    original = src_path.read_bytes()
    peoff = validate_pe(original)
    if literal_doc.get("source_bytes") != len(original):
        raise ValueError(f"literal manifest expects {literal_doc.get('source_bytes')} bytes, got {len(original)}")

    entries = {e["source"]: e for e in translation_doc["entries"]}
    if len(entries) != len(translation_doc["entries"]):
        raise ValueError("translation table contains duplicate source keys")
    records = literal_doc["records"]
    missing = [r["text"] for r in records if r["text"] not in entries]
    if missing:
        raise ValueError(f"translation table is missing {len(missing)} source strings")
    selected = [r for r in records if entries[r["text"]].get("patchable")]
    if args.only_source is not None:
        selected = [r for r in selected if r["text"] == args.only_source]
        if not selected:
            raise ValueError("--only-source did not match a patchable extracted literal")
    if args.limit_strings:
        if args.limit_strings < 0:
            raise ValueError("--limit-strings must be non-negative")
        selected = selected[:args.limit_strings]
    out = bytearray(original)
    operations: list[dict] = []
    patched_occurrences = 0
    for rec in selected:
        source = rec["text"].encode("utf-8")
        translated = entries[rec["text"]]["zh"].encode("utf-8")
        if b"\0" in translated:
            raise ValueError(f"NUL in translation for {rec['text']!r}")
        if len(source) != rec["utf8_bytes"]:
            raise ValueError(f"manifest byte length mismatch for {rec['text']!r}")
        if len(translated) > len(source):
            raise ValueError(f"translation exceeds source byte capacity: {rec['text']!r}")
        offsets = rec["offsets"][:1] if args.only_first_occurrence else rec["offsets"]
        for offset in offsets:
            end = offset + len(source)
            if offset < 0 or end >= len(out):
                raise ValueError(f"offset out of bounds: {offset}")
            if out[offset:end] != source or out[end] != 0:
                raise ValueError(f"source bytes/NUL mismatch at offset {offset} for {rec['text']!r}")
            out[offset:end + 1] = translated + (b"\0" * (len(source) + 1 - len(translated)))
            if out[offset:offset + len(translated)] != translated or out[offset + len(translated)] != 0:
                raise AssertionError("post-write NUL termination check failed")
            patched_occurrences += 1
        operations.append({
            "source": rec["text"], "zh": entries[rec["text"]]["zh"],
            "source_bytes": len(source), "translation_bytes": len(translated),
            "offsets_written": offsets,
        })

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out)
    written = out_path.read_bytes()
    if len(written) != len(original) or validate_pe(written) != peoff:
        raise ValueError("output executable size or PE header changed")
    for op in operations:
        translated = op["zh"].encode("utf-8")
        for offset in op["offsets_written"]:
            if written[offset:offset + len(translated)] != translated or written[offset + len(translated)] != 0:
                raise ValueError(f"output verification failed at offset {offset}")

    report = {
        "game": args.game,
        "input": str(src_path),
        "output": str(out_path),
        "input_bytes": len(original),
        "output_bytes": len(written),
        "pe_offset": peoff,
        "strings_selected": len(operations),
        "occurrences_patched": patched_occurrences,
        "only_first_occurrence": args.only_first_occurrence,
        "operations": operations,
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "operations"}, ensure_ascii=False))

if __name__ == "__main__":
    main()
