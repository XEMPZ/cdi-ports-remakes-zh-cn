#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 MesenCE + mesen-for-ai 的 Lua 桥生成原生 .mss 即时存档。

依赖：
  - MesenCE 2.2.1（--testrunner + Lua socket/io 已启用）
  - D:/.../MesenCE/mesen-for-ai（含修改后的 bridge.lua saveState/loadState）
  - 该仓库的 src 在 PYTHONPATH 中，或通过 --mesen-repo 指定

用法：
  python qa_report/scripts/mesen_make_states.py <rom> <outdir> [--dmg] \
      --mesen-bin <MesenCE.exe> --mesen-repo <mesen-for-ai>
"""
import argparse
import os
import sys
from pathlib import Path

from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("outdir")
    ap.add_argument("--dmg", action="store_true")
    ap.add_argument("--mesen-bin", required=True)
    ap.add_argument("--mesen-repo", required=True)
    args = ap.parse_args()

    repo = Path(args.mesen_repo).resolve()
    sys.path.insert(0, str(repo / "src"))
    from mesen_mcp.session import SessionManager
    from mesen_mcp.bridge_client import BridgeClient

    out = Path(args.outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(os.environ.get("TEMP", r"C:\Users\evilbaby\AppData\Local\Temp")) / "zdx_mesen_states"
    work.mkdir(parents=True, exist_ok=True)

    manager = SessionManager()
    session = manager.create(
        str(Path(args.rom).resolve()),
        str(Path(args.mesen_bin).resolve()),
        timeout=3600,
    )
    print("SESSION", session.handle, "PORT", session.port, "ROOT", session.root)
    client = BridgeClient("127.0.0.1", session.port, timeout=3600)

    def run(frames):
        return client.request("runFrames", {"frames": frames, "reset": False})

    def button(name, pressed):
        return client.request("setInput", {
            "port": 0, "subport": 0, "buttons": {name: pressed},
        })

    def tap(name, hold=6, after=30):
        button(name, True)
        run(hold)
        button(name, False)
        run(after)

    def shot(name):
        ppm = work / (name + ".ppm")
        client.request("exportFrame", {"path": str(ppm)})
        image = Image.open(ppm).convert("RGB")
        image.resize((image.width * 3, image.height * 3), 0).save(out / (name + ".png"))
        print("SHOT", name, "frame", client.request("status")["frame"])

    def save(name):
        mss = work / (name + ".mss")
        result = client.request("saveState", {"path": str(mss)})
        print("SAVE", name, result, "->", mss)
        (out / (name + ".mss")).write_bytes(mss.read_bytes())

    try:
        run(180)
        shot("00_boot")
        button("down", True)
        run(105)
        button("down", False)
        run(15)
        shot("01_language_cn")
        save("01_language_cn")

        tap("a", 20, 30)
        run(700)
        shot("02_title_logo")
        tap("start", 20, 90)
        shot("02_title_choice_cn")
        save("02_title_choice_cn")

        tap("a", 20, 500)
        shot("03_new_game_map")
        save("03_new_game_map")

        tap("start", 20, 120)
        shot("04_inventory_cn")
        save("04_inventory_cn")
    finally:
        try:
            client.request("shutdown")
        except Exception as exc:
            print("shutdown warning:", exc)
        try:
            manager.close(session.handle)
        except Exception:
            pass


if __name__ == "__main__":
    main()
