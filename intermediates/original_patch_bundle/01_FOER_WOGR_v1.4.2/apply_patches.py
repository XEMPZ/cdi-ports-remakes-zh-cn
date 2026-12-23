#!/usr/bin/env python3
"""Apply the FOER/WOGR v1.4.2 zh-CN xdelta patches to verified originals.

Usage:
  python apply_patches.py --foer /path/to/FOER --wogr /path/to/WOGR --out /path/to/output

Only the four changed files are written beneath output/FOER and output/WOGR.
Original input files are never modified.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
MANIFEST = ROOT / "manifest.json"


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--foer", required=True, type=pathlib.Path, help="folder with original FOER.exe and data.win")
    parser.add_argument("--wogr", required=True, type=pathlib.Path, help="folder with original WOGR.exe and data.win")
    parser.add_argument("--out", required=True, type=pathlib.Path, help="new output folder; must not contain generated files")
    args = parser.parse_args()

    if not MANIFEST.is_file():
        parser.error(f"manifest not found: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    xdelta = shutil.which("xdelta3") or shutil.which("xdelta3.exe")
    if not xdelta:
        parser.error("xdelta3 was not found on PATH; install xdelta3 and retry")

    bases = {"FOER": args.foer, "WOGR": args.wogr}
    for item in manifest["patches"]:
        game = item["game"]
        source = bases[game] / item["source_file"]
        patch = ROOT / item["patch_file"]
        destination = args.out / game / item["source_file"]
        if not source.is_file():
            raise FileNotFoundError(f"missing original file: {source}")
        if not patch.is_file():
            raise FileNotFoundError(f"missing patch: {patch}")
        actual_source_hash = sha256(source)
        if actual_source_hash.lower() != item["source_sha256"].lower():
            raise ValueError(f"wrong base file for {game}/{item['source_file']}: expected SHA-256 {item['source_sha256']}, got {actual_source_hash}")
        actual_patch_hash = sha256(patch)
        if actual_patch_hash.lower() != item["patch_sha256"].lower():
            raise ValueError(f"patch file hash mismatch: {patch}")
        if destination.exists():
            raise FileExistsError(f"refusing to overwrite existing output: {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temp = destination.with_name(destination.name + ".tmp")
        if temp.exists():
            temp.unlink()
        try:
            subprocess.run([xdelta, "-d", "-s", str(source), str(patch), str(temp)], check=True)
            actual_target_hash = sha256(temp)
            if actual_target_hash.lower() != item["target_sha256"].lower():
                raise ValueError(f"decoded output hash mismatch for {game}/{item['source_file']}: expected {item['target_sha256']}, got {actual_target_hash}")
            temp.replace(destination)
        except Exception:
            if temp.exists():
                temp.unlink()
            raise
        print(f"OK  {game}/{item['source_file']}  SHA-256 {actual_target_hash}")
    print(f"Done. Four changed files are in: {args.out.resolve()}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
