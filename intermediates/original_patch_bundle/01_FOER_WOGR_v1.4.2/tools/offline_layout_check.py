#!/usr/bin/env python3
"""Render a deterministic, offline layout check from the injected GameMaker font atlas.

This does not emulate the YYC runtime's dialogue panel or wrapping code. The working
line width is explicit and configurable; default 320 px is derived from the observed
384 px viewport with 32 px side margins, not claimed as the game's measured box width.
"""
from __future__ import annotations
import argparse
import json
import pathlib
import re
from typing import Dict, List, Tuple
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parents[1]
MENU_ORDER = ["开始游戏", "新游戏", "继续", "选项", "加载", "保存游戏", "返回", "退出"]
CLOSE_PUNCT = set("，。！？；：、）》】」』”’!?.,;:)）】〉」』")
OPEN_PUNCT = set("（(《〈「『“‘【《")


def load_metrics(path: pathlib.Path) -> Dict[int, dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    result = {}
    for line in lines[2:]:
        if not line.strip() or line.startswith("#"):
            continue
        cp, x, y, w, h, shift, offset = line.split("\t")
        result[int(cp, 16)] = {
            "x": int(x), "y": int(y), "w": int(w), "h": int(h),
            "shift": int(shift), "offset": int(offset),
        }
    return result


def glyph_bounds(text: str, metrics: Dict[int, dict], fallback: int = 16) -> Tuple[int, int, List[str]]:
    pen = 0
    lo = 0
    hi = 0
    missing = []
    for ch in text:
        if ch in "\r\n":
            continue
        if ch == "\t":
            pen += fallback * 4
            hi = max(hi, pen)
            continue
        g = metrics.get(ord(ch))
        if g is None:
            missing.append(ch)
            pen += fallback
            hi = max(hi, pen)
            continue
        lo = min(lo, pen + g["offset"])
        hi = max(hi, pen + g["offset"] + g["w"], pen + g["shift"])
        pen += g["shift"]
    return hi - lo, lo, sorted(set(missing))


def wrap_text(text: str, metrics: Dict[int, dict], width_limit: int) -> List[str]:
    output: List[str] = []
    for paragraph in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not paragraph:
            output.append("")
            continue
        current = ""
        for ch in paragraph:
            trial = current + ch
            width, _, _ = glyph_bounds(trial, metrics)
            if current and width > width_limit:
                if ch in CLOSE_PUNCT and len(current) > 1:
                    # Keep punctuation attached to the preceding character.
                    last = current[-1]
                    current = current[:-1]
                    output.append(current)
                    current = last + ch
                elif current[-1] in OPEN_PUNCT:
                    output.append(current[:-1])
                    current = current[-1] + ch
                else:
                    output.append(current)
                    current = ch
            else:
                current = trial
        if current:
            output.append(current)
    return output


def draw_text(canvas: Image.Image, text: str, x: int, y: int, atlas: Image.Image,
              metrics: Dict[int, dict], color=(241, 244, 248, 255)) -> Tuple[int, int]:
    pen = 0
    max_right = x
    line_height = 26
    for ch in text:
        if ch == "\n":
            pen = 0
            y += line_height
            continue
        if ch == "\t":
            pen += 16 * 4
            continue
        g = metrics.get(ord(ch))
        if g is None:
            raise ValueError(f"Missing target glyph U+{ord(ch):04X} ({ch!r})")
        crop = atlas.crop((g["x"], g["y"], g["x"] + g["w"], g["y"] + g["h"])).convert("RGBA")
        alpha = crop.getchannel("A")
        if alpha.getbbox():
            tint = Image.new("RGBA", crop.size, color)
            tint.putalpha(alpha)
            canvas.alpha_composite(tint, (x + pen + g["offset"], y))
        max_right = max(max_right, x + pen + g["offset"] + g["w"])
        pen += g["shift"]
    return max_right - x, line_height


def viewport_from_evidence(game: str) -> Tuple[int, int]:
    path = ROOT / "work" / "patch_evidence" / f"{game}_display_dimensions.txt"
    text = path.read_text(encoding="utf-8", errors="replace")
    w = re.search(r"DefaultWindowWidth\s*=\s*(\d+)", text)
    h = re.search(r"DefaultWindowHeight\s*=\s*(\d+)", text)
    if not w or not h:
        raise ValueError(f"Missing viewport dimensions in {path}")
    return int(w.group(1)), int(h.group(1))


def render_screen(atlas: Image.Image, metrics: Dict[int, dict], viewport: Tuple[int, int],
                  width_limit: int, lines: List[str], kind: str) -> Image.Image:
    w, h = viewport
    screen = Image.new("RGBA", (w, h), (18, 25, 36, 255))
    draw = ImageDraw.Draw(screen)
    # The outlined panel is a visualization guide, not an extracted game sprite.
    draw.rectangle((16, 64, w - 17, h - 13), fill=(29, 38, 51, 255), outline=(104, 128, 151, 255), width=1)
    draw_text(screen, "LAYOUT TEST", 16, 16, atlas, metrics, (179, 199, 219, 255))
    y = 76
    for line in lines:
        draw_text(screen, line, 32, y, atlas, metrics)
        y += 26
    return screen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("game", choices=["FOER", "WOGR"])
    ap.add_argument("--width", type=int, default=320, help="assumed text width in px (default: 320)")
    ap.add_argument("--output", type=pathlib.Path)
    args = ap.parse_args()
    game = args.game
    translations = json.loads((ROOT / "docs" / "translations" / f"{game}_ru_to_zh.json").read_text(encoding="utf-8"))
    target_metrics = load_metrics(ROOT / "work" / "patch_evidence" / f"{game}_patched_font_metrics.tsv")
    base_metrics = load_metrics(ROOT / "work" / "patch_evidence" / f"{game}_base_font_metrics.tsv")
    atlas = Image.open(ROOT / "work" / "font_atlas" / game / "font_atlas.png").convert("RGBA")
    viewport = viewport_from_evidence(game)
    rows = []
    missing_target = set()
    missing_source = set()
    for e in translations["entries"]:
        if not e.get("patchable"):
            continue
        zh = e["zh"]
        source = e["source"]
        width, _, missing = glyph_bounds(zh, target_metrics)
        missing_target.update(missing)
        src_width, _, src_missing = glyph_bounds(source, base_metrics)
        missing_source.update(src_missing)
        wrapped = wrap_text(zh, target_metrics, args.width)
        rows.append({
            "source": source, "zh": zh, "unwrapped_width_px": width,
            "wrapped_lines": len(wrapped), "wrapped_widths_px": [glyph_bounds(x, target_metrics)[0] for x in wrapped],
            "source_font_missing_glyphs": sorted(set(src_missing)),
        })
    if missing_target:
        raise ValueError("Target font metrics missing glyphs: " + "".join(sorted(missing_target)))
    rows.sort(key=lambda r: (r["unwrapped_width_px"], len(r["zh"])), reverse=True)
    longest = rows[0]
    long_lines = wrap_text(longest["zh"], target_metrics, args.width)

    # Pick actual short UI/menu translations present in the table; do not invent labels.
    menu = []
    for label in MENU_ORDER:
        match = next((r for r in rows if r["zh"] == label), None)
        if match and label not in [m["zh"] for m in menu]:
            menu.append(match)
        if len(menu) == 5:
            break
    if not menu:
        menu = sorted((r for r in rows if len(r["zh"]) <= 8), key=lambda r: r["unwrapped_width_px"])[:5]
    menu_lines = [r["zh"] for r in menu]

    long_screen = render_screen(atlas, target_metrics, viewport, args.width, long_lines, "dialogue")
    menu_screen = render_screen(atlas, target_metrics, viewport, args.width, menu_lines, "menu")
    gap = Image.new("RGBA", (viewport[0], 8), (7, 12, 19, 255))
    combined = Image.new("RGBA", (viewport[0], viewport[1] * 2 + gap.height), (7, 12, 19, 255))
    combined.alpha_composite(long_screen, (0, 0))
    combined.alpha_composite(gap, (0, viewport[1]))
    combined.alpha_composite(menu_screen, (0, viewport[1] + gap.height))
    output = args.output or (ROOT / "work" / "patch_evidence" / f"{game}_layout_simulation.png")
    output.parent.mkdir(parents=True, exist_ok=True)
    combined.convert("RGB").save(output)

    report = {
        "game": game,
        "viewport_px": {"width": viewport[0], "height": viewport[1]},
        "assumed_text_width_px": args.width,
        "assumption": "The width is a simulation input derived from 384px viewport minus 32px margins on each side; exact runtime dialogue-box bounds and wrapping are not exposed by the YYC build.",
        "patchable_translation_count": len(rows),
        "unwrapped_entries_wider_than_assumed_px": sum(r["unwrapped_width_px"] > args.width for r in rows),
        "max_unwrapped_width_px": max(r["unwrapped_width_px"] for r in rows),
        "max_wrapped_line_count": max(r["wrapped_lines"] for r in rows),
        "max_wrapped_line_width_px": max(max(r["wrapped_widths_px"], default=0) for r in rows),
        "source_russian_glyphs_missing_from_original_font_metrics": sorted(missing_source),
        "longest_translation": longest,
        "menu_samples": [{"zh": r["zh"], "width_px": r["unwrapped_width_px"]} for r in menu],
        "simulation_png": str(output),
        "all_entries": rows,
    }
    report_path = output.with_suffix(".json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "all_entries"}, ensure_ascii=False, indent=2))
    print(f"REPORT={report_path}")

if __name__ == "__main__":
    main()
