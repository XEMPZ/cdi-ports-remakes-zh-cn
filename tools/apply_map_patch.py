"""Apply a Link/Wand map-only delta to a user's local matching original BIN."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1] / "patches/static-recomp/map-bilingual"

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("game", choices=("link", "wand"))
    ap.add_argument("source", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    if a.source.resolve() == a.output.resolve() or a.output.exists():
        ap.error("Choose a new output filename")
    direction = "undo" if a.undo else "apply"
    row = next(x for x in json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
               if x["game"] == a.game and x["direction"] == direction)
    delta = ROOT / f"{a.game}-map-{direction}.xdelta"
    if digest(a.source) != row["source_sha256"] or digest(delta) != row["patch_sha256"]:
        ap.error("Source version or patch SHA-256 mismatch")
    tool = shutil.which("xdelta3")
    if not tool:
        ap.error("Install xdelta3 first")
    subprocess.run([tool, "-d", "-s", str(a.source), str(delta), str(a.output)], check=True)
    if digest(a.output) != row["target_sha256"]:
        raise ValueError("Output SHA-256 mismatch; do not use the output")
    print(row["target_sha256"])

if __name__ == "__main__":
    main()
