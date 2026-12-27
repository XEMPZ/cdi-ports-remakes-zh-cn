"""Apply SHA-256 verified xdelta3 patches for FOER v1.4.2, WOGR v1.4.2, and ZeldasAdventure v0.1.4.

Usage:
    python tools/apply_xdelta_patches.py --game FOER --src "path/to/FOER v1.4.2 (Windows)" --dst "path/to/FOER v1.4.2 (zh-CN)"
    python tools/apply_xdelta_patches.py --game WOGR --src "path/to/WOGR v1.4.2 (Windows)" --dst "path/to/WOGR v1.4.2 (zh-CN)"
    python tools/apply_xdelta_patches.py --game ZAR  --src "path/to/ZeldasAdventure v0.1.4" --dst "path/to/ZeldasAdventure v0.1.4 (zh-CN)"
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

GAME_MAP = {
    "FOER": "FOER v1.4.2",
    "WOGR": "WOGR v1.4.2",
    "ZAR": "ZeldasAdventure v0.1.4",
}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def build_settings(dst: Path) -> bool:
    """The portable game runs without the optional Windows settings UI."""
    if sys.platform != "win32":
        return False
    root = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Microsoft.NET"
    source = Path(__file__).resolve().with_name("GameSettings.cs")
    for arch in ("Framework64", "Framework"):
        csc = root / arch / "v4.0.30319" / "csc.exe"
        if csc.is_file():
            try:
                subprocess.run([str(csc), "/nologo", "/target:winexe", "/optimize+",
                                "/out:" + str(dst / "中文设置.exe"), str(source)], check=True)
                return True
            except (OSError, subprocess.CalledProcessError) as error:
                print(f"可选设置工具编译失败 {error}", file=sys.stderr)
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", choices=sorted(GAME_MAP), required=True)
    ap.add_argument("--src", type=Path, required=True, help="Original untouched game directory")
    ap.add_argument("--dst", type=Path, required=True, help="Output patched game directory (created/copied)")
    ap.add_argument("--xdelta", default="xdelta3", help="Path to xdelta3 executable")
    args = ap.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    patch_dir = repo_root / "patches" / "fan-remakes"
    manifest = json.loads((patch_dir / "manifest.json").read_text(encoding="utf-8"))
    target_game = GAME_MAP[args.game]

    if not args.src.is_dir():
        print(f"ERROR: source dir not found: {args.src}", file=sys.stderr)
        return 1
    src, dst = args.src.resolve(), args.dst.resolve()
    if src == dst or src in dst.parents or dst in src.parents:
        ap.error("源目录和输出目录必须独立，不能相同或互相嵌套")
    if dst.exists() and (not dst.is_dir() or any(dst.iterdir())):
        ap.error("请指定空的输出目录，以免覆盖已有文件")
    if not shutil.which(args.xdelta) and not Path(args.xdelta).exists():
        print(f"ERROR: xdelta3 not found ({args.xdelta}). Install via `scoop install xdelta` or pass --xdelta.", file=sys.stderr)
        return 1

    entries = [p for p in manifest["patches"] if p["game"] == target_game]
    if not entries:
        ap.error("清单中没有对应的补丁")
    checks = [(patch_dir / e["patch"], e["patch_sha256"]) for e in entries]
    if args.game == "ZAR":
        checks.extend((patch_dir / "ZAR_Localization" / e["relpath"], e["sha256"])
                      for e in manifest["zar_localization_files"])
    for path, digest in checks:
        if not path.is_file() or sha256_file(path) != digest:
            ap.error(f"补丁文件缺失或 SHA-256 不符: {path}")
    for e in entries:
        src_file = args.src / e["file"]
        if not src_file.exists():
            print(f"ERROR: missing base file {src_file}", file=sys.stderr)
            return 2
        got = sha256_file(src_file)
        if got != e["base_sha256"]:
            print(f"ERROR: SHA-256 mismatch for {src_file}\n  got:      {got}\n  expected: {e['base_sha256']}", file=sys.stderr)
            return 3

    print(f"Copying {args.src} -> {args.dst} ...")
    shutil.copytree(args.src, args.dst, dirs_exist_ok=True)

    for e in entries:
        src_file = args.src / e["file"]
        dst_file = args.dst / e["file"]
        delta_file = patch_dir / e["patch"]
        print(f"Patching {e['file']} with {e['patch']} ...")
        subprocess.run([args.xdelta, "-d", "-f", "-s", str(src_file), str(delta_file), str(dst_file)], check=True)
        got = sha256_file(dst_file)
        if got != e["target_sha256"]:
            print(f"ERROR: patched SHA-256 mismatch for {dst_file}\n  got:      {got}\n  expected: {e['target_sha256']}", file=sys.stderr)
            return 4
        print(f"  OK {e['file']} -> {got[:16]}...")

    if args.game == "ZAR":
        loc_src = patch_dir / "ZAR_Localization"
        loc_dst = args.dst / "Localization"
        shutil.copytree(loc_src, loc_dst, dirs_exist_ok=True)
        print(f"Copied ZAR Localization files -> {loc_dst}")

    if args.game == "ZAR":
        print("完成。请在设置中选择简体中文并开启字幕。")
    elif build_settings(dst):
        print("完成。可运行输出目录中的「中文设置.exe」调整窗口、启用中文字幕或解锁奖励菜单。")
    else:
        print(f'完成。请在 %LOCALAPPDATA%/{args.game}/language.ini 的 [settings] 下设置 language="6"。')
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
