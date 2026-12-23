"""Apply the Chinese overlay to a fresh checkout of a supported tools81 revision."""
import argparse
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1] / "patches" / "static-recomp"
BASES = {
    "119a70edcde8ff5644e66bd212b5ec66a51f8de5": "hotel-mario-static-recomp",
    "67c1d8c3df091b5ea97461cc7a1151371d3e72f3": "link-faces-of-evil-static-recomp",
    "4f27deb971203c7ead00cb805810096c3f8b36a9": "zelda-adventures-static-recomp",
    "ea07346c21f617a6d67278c896181b9c6b267086": "zelda-wand-of-gamelon-static-recomp",
}


def overlay_files(game):
    files = ["runtime/ui_zh.c", "runtime/ui_zh.h", "runtime/subtitle.c",
             "font_atlas.rgba", "font_atlas.h", "subtitles.txt", "ui_strings.txt"]
    if game.startswith(("link-", "zelda-wand-")):
        files.append("voice_map.bin")
    if game.startswith("zelda-adventures-"):
        files.append("za_menu_zh.rgba")
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src", type=Path, help="Clean upstream checkout")
    ap.add_argument("--check", action="store_true", help="Verify without writing")
    args = ap.parse_args()
    src = args.src.resolve()

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=src, encoding="utf-8").strip()

    if not src.is_dir() or Path(git("rev-parse", "--show-toplevel")).resolve() != src:
        ap.error("请指定上游仓库的根目录")
    game = BASES.get(git("rev-parse", "HEAD"))
    if not game:
        ap.error("不支持此提交，请按 README 检出对应版本")
    if git("status", "--porcelain", "--untracked-files=no"):
        ap.error("上游文件已有改动，请使用干净的检出目录")
    patch = ROOT / game
    files = {name: patch / name for name in overlay_files(game)}
    files["runtime/gpu_preference.h"] = ROOT / "gpu_preference.h"
    for name, source in files.items():
        if not source.is_file():
            ap.error(f"缺少汉化文件 {name}")
        if (src / name).exists() or (src / name).is_symlink():
            ap.error(f"已有同名文件 {name}，已停止以免覆盖")
    diff = str(patch / "changes.patch")
    git("apply", "--check", diff)
    if args.check:
        print(f"{game} 预检通过")
        return
    git("apply", diff)
    for name, source in files.items():
        shutil.copyfile(source, src / name)
    print(f"{game} 已应用补丁，请按上游说明准备光盘文件并运行 build.bat")


if __name__ == "__main__":
    main()
