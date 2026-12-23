#!/usr/bin/env python3
"""Extract readable UTF-8 Cyrillic NUL-terminated literals from FOER/WOGR PE files.

Read-only. Unlike extract_yyc_subtitles.py, this does not infer script ownership from
nearby GameMaker symbol strings. It records exact NUL-delimited offsets so a later
patcher can target only verified literal boundaries in an isolated copy.
"""
from __future__ import annotations
import json
import re
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAMES = {"FOER": "FOER.exe", "WOGR": "WOGR.exe"}
CYRILLIC = re.compile(r"[\u0400-\u04ff]")


def is_candidate(text: str) -> bool:
    if not text:
        return False
    cy = len(CYRILLIC.findall(text))
    letters = sum(ch.isalpha() for ch in text)
    printable = sum(ch.isprintable() or ch in "\r\n\t" for ch in text)
    return cy >= 2 and letters >= 4 and printable / len(text) >= 0.92


def extract(exe: bytes) -> list[dict]:
    grouped: OrderedDict[str, dict] = OrderedDict()
    start = 0
    for end in (m.start() for m in re.finditer(b"\\0", exe)):
        raw = exe[start:end]
        if len(raw) >= 4:
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = ""
            if is_candidate(text):
                rec = grouped.setdefault(text, {
                    "text": text,
                    "utf8_bytes": len(raw),
                    "characters": len(text),
                    "cyrillic_characters": len(CYRILLIC.findall(text)),
                    "offsets": [],
                })
                rec["offsets"].append(start)
        start = end + 1
    return list(grouped.values())


def main() -> None:
    for game, exe_name in GAMES.items():
        exe_path = ROOT / "build" / f"{game}_v1.4.2_CN" / exe_name
        records = extract(exe_path.read_bytes())
        out = ROOT / "docs" / "extract" / game / "cyrillic_literals.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "game": game,
            "exe_name": exe_name,
            "source_exe": str(exe_path),
            "source_bytes": exe_path.stat().st_size,
            "records": records,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{game}: {len(records)} unique readable Cyrillic literals; "
              f"{sum(len(r['offsets']) for r in records)} literal occurrences; {out}")


if __name__ == "__main__":
    main()
