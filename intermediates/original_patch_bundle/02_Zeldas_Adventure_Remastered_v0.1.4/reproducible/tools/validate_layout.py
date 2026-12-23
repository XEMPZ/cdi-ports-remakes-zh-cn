#!/usr/bin/env python3
"""Wrap Chinese lines to measured GameMaker widths and render offline proof sheets.

Run after build_cjk_fonts.py. Uses the actual injected font glyph manifests/atlases,
not host-system font metrics. Writes only the isolated ZAR_CN build and metadata.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
STRINGS = ROOT / "build/ZAR_CN/Localization/StringsCN.json"
AVAILABLE = ROOT / "build/ZAR_CN/Localization/AvailableLanguages.json"
ASSETS = ROOT / "build/font_assets"
OUT = ROOT / "build/metadata"
CANVAS_W, CANVAS_H = 384, 240
SUBTITLE_LIMIT = 224.0       # source GML width = 384 * 0.6 = 230.4px
TOOLTIP_LIMIT = 272.0        # source GML width = 384 * 0.73 = 280.32px
CLOSING = set("，。！？；：、）》】」』）〕〉”’…,.!?;:)]]}")
BREAK_AFTER = set("，。！？；：、,.!?;:… ")


def get_path(obj: dict[str, Any], path: str) -> Any:
    value: Any = obj
    for key in path.split("."):
        value = value[key]
    return value


def set_path(obj: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    node = obj
    for key in parts[:-1]:
        node = node[key]
    node[parts[-1]] = value


def load_font(name: str):
    meta = json.loads((ASSETS / f"{name}.json").read_text(encoding="utf-8"))
    atlas = Image.open(ASSETS / meta["AtlasFile"]).convert("RGBA")
    glyphs = {chr(g["Character"]): g for g in meta["Glyphs"]}
    return meta, atlas, glyphs


def width(text: str, glyphs: dict[str, dict[str, int]]) -> float:
    missing = sorted(set(text) - set(glyphs) - {"\n", "\r", "\t"})
    if missing:
        raise ValueError(f"Missing glyphs: {''.join(missing)}")
    return float(sum(int(glyphs[ch]["Shift"]) for ch in text if ch not in "\n\r\t"))


def wrap_one_line(line: str, max_width: float, glyphs: dict[str, dict[str, int]]) -> list[str]:
    if width(line, glyphs) <= max_width:
        return [line]
    result: list[str] = []
    rest = line
    while rest and width(rest, glyphs) > max_width:
        running = 0.0
        safe_break = 0
        cut = 0
        for i, ch in enumerate(rest):
            step = float(glyphs[ch]["Shift"])
            if running + step > max_width:
                break
            running += step
            cut = i + 1
            if ch in BREAK_AFTER:
                safe_break = cut
        if cut == 0:
            raise ValueError(f"Glyph too wide for box: {rest[0]!r}")
        cut = safe_break if safe_break > 0 else cut
        # Do not start the next line with a closing punctuation mark.
        while cut < len(rest) and rest[cut] in CLOSING and width(rest[:cut + 1], glyphs) <= max_width:
            cut += 1
        part = rest[:cut].rstrip()
        if not part:
            part = rest[:cut]
        result.append(part)
        rest = rest[cut:].lstrip()
    if rest:
        result.append(rest)
    return result


def wrap_text(text: str, max_width: float, glyphs: dict[str, dict[str, int]]) -> str:
    # Preserve source-authored line breaks; only split lines that exceed the safe width.
    return "\n".join(piece for line in text.split("\n") for piece in wrap_one_line(line, max_width, glyphs))


def draw_text(canvas: Image.Image, text: str, font, glyphs, x: float, y: float,
              color=(255, 255, 255, 255), align="left", line_step: int | None = None,
              clip_width: float | None = None) -> list[float]:
    meta, atlas, _ = font
    step = line_step or int(meta["LineHeight"])
    lines = text.split("\n")
    line_widths = [width(line, glyphs) for line in lines]
    top = int(y)
    for row, (line, line_width) in enumerate(zip(lines, line_widths)):
        if clip_width is not None and line_width > clip_width:
            raise ValueError(f"render overflow {line_width:.1f} > {clip_width:.1f}: {line}")
        if align == "center":
            pen_x = x - line_width / 2
        elif align == "right":
            pen_x = x - line_width
        else:
            pen_x = x
        base_y = top + row * step
        for ch in line:
            g = glyphs[ch]
            sw, sh = int(g["SourceWidth"]), int(g["SourceHeight"])
            if sw > 0 and sh > 0:
                sx, sy = int(g["SourceX"]), int(g["SourceY"])
                crop = atlas.crop((sx, sy, sx + sw, sy + sh))
                alpha = crop.getchannel("A")
                tinted = Image.new("RGBA", crop.size, color)
                tinted.putalpha(alpha.point(lambda a: int(a * color[3] / 255)))
                canvas.alpha_composite(tinted, (int(round(pen_x + int(g["Offset"]))), base_y + int(g["Offset"])))
            pen_x += int(g["Shift"])
    return line_widths


def walk_leaves(obj: Any, prefix: str = ""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            yield from walk_leaves(v, p)
    elif isinstance(obj, str):
        yield prefix, obj


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="write prewrapped text and language font flags")
    args = ap.parse_args()
    strings = json.loads(STRINGS.read_text(encoding="utf-8"))
    available = json.loads(AVAILABLE.read_text(encoding="utf-8"))
    subtitle_font = load_font("Font_Subtitles_1x")
    subtitle_glyphs = subtitle_font[2]

    wrap_rules = {"Subtitles.": (SUBTITLE_LIMIT, "Font_Subtitles_1x")}
    ui_wrap = {
        "UI.FirstSetupMenu.RemasteredModeFeatureList": TOOLTIP_LIMIT,
        "UI.SettingsMenu.MainSubMenu.UnsavedChangesHint": TOOLTIP_LIMIT,
        "UI.SettingsMenu.GameSubMenu.RemasteredModeHint": TOOLTIP_LIMIT,
    }
    wrapped_paths: list[dict[str, Any]] = []
    for path, text in list(walk_leaves(strings)):
        limit = None
        font_name = None
        if path.startswith("Subtitles."):
            limit, font_name = SUBTITLE_LIMIT, "Font_Subtitles_1x"
        elif path in ui_wrap:
            limit, font_name = ui_wrap[path], "Font_Subtitles_1x"
        if limit is not None:
            new = wrap_text(text, limit, subtitle_glyphs)
            if new != text:
                wrapped_paths.append({"path": path, "lines_before": text.count("\n") + 1,
                                      "lines_after": new.count("\n") + 1,
                                      "max_line_width_px": max(width(x, subtitle_glyphs) for x in new.split("\n"))})
                set_path(strings, path, new)

    # Measure every UI string in the actual font used at its draw call; keep
    # conservative printable areas around button/column centers from source GML.
    menu = load_font("Font_Menu")
    menu_small = load_font("Font_Menu_Smaller")
    fancy = load_font("Font_Fancy")
    fancy_small = load_font("Font_Fancy_Small")
    fancy_smaller = load_font("Font_Fancy_Smaller")
    settings = load_font("Font_Settings")
    regular = load_font("Font_Regular")
    small = load_font("Font_Small")
    world_title = load_font("Font_WorldMap_Title")
    compass = load_font("Font_WorldMap_Compass")
    fonts = {"Font_Menu": menu, "Font_Menu_Smaller": menu_small,
             "Font_Fancy": fancy, "Font_Fancy_Small": fancy_small,
             "Font_Fancy_Smaller": fancy_smaller, "Font_Settings": settings,
             "Font_Regular": regular, "Font_Small": small,
             "Font_WorldMap_Title": world_title, "Font_WorldMap_Compass": compass,
             "Font_Subtitles_1x": subtitle_font}
    ui_specs: dict[str, tuple[str, float]] = {}
    for key in ("PlayButton", "DeleteButton", "DeleteYouSure", "DeleteDeleted", "SettingsButton", "TutorialButton"):
        ui_specs[f"UI.MainMenu.{key}"] = ("Font_Menu", 96)
    ui_specs["UI.MainMenu.ExitButton"] = ("Font_Fancy", 96)
    ui_specs["UI.MainMenu.EmptySaveFile"] = ("Font_Settings", 120)
    ui_specs["UI.NameEntryMenu.EnterThyName"] = ("Font_Settings", 180)
    ui_specs["UI.NameEntryMenu.DoneButton"] = ("Font_Fancy", 120)
    ui_specs["UI.FirstSetupMenu.PreferencesInstructions"] = ("Font_Settings", 360)
    ui_specs["UI.FirstSetupMenu.RemasteredModeQuestion"] = ("Font_Settings", 360)
    for key in ("CurrentMode", "OptionClassicMode", "OptionRemasteredMode", "Confirm"):
        ui_specs[f"UI.FirstSetupMenu.{key}"] = ("Font_Settings", 180)
    for key in ("SaveAndQuit", "QuitWithoutSave", "ReturnToGame"):
        ui_specs[f"UI.ExitMenu.{key}"] = ("Font_Regular", 232)
    for key in ("TreasuresCategory", "WeaponsCategory"):
        ui_specs[f"UI.InventoryMenu.{key}"] = ("Font_Small", 72)
    for key in ("MapButton", "ExitButton"):
        ui_specs[f"UI.InventoryMenu.{key}"] = ("Font_Fancy", 70)
    for key in ("Tolemac", "ShrineOfEarth", "ShrineOfIllusion", "ShrineOfAir", "ShrineOfDestiny",
                "ShrineOfWater", "ShrineOfStrength", "ShrineOfFire", "GanonsGauntlet"):
        ui_specs[f"UI.MapMenu.LocationTitles.{key}"] = ("Font_WorldMap_Title", 60)
    for key in ("North", "South", "East", "West"):
        ui_specs[f"UI.MapMenu.CompassDirections.{key}"] = ("Font_WorldMap_Compass", 24)
    ui_specs["UI.SkipCutsceneHint"] = ("Font_Regular", 180)
    for parent in ("MainSubMenu", "GameSubMenu", "AudioSubMenu", "ControlsSubMenu"):
        def collect(node: Any, prefix: str):
            if isinstance(node, dict):
                for k, v in node.items():
                    collect(v, f"{prefix}.{k}")
            elif isinstance(node, str):
                path = f"UI.SettingsMenu.{prefix}"
                if path in ("UI.SettingsMenu.MainSubMenu.UnsavedChangesHint",
                            "UI.SettingsMenu.GameSubMenu.RemasteredModeHint"):
                    return
                ui_specs[path] = ("Font_Settings", 180)
        collect(strings["UI"]["SettingsMenu"][parent], parent)
    # Long wrapped UI explanations are explicitly checked at the measured box width.
    ui_specs["UI.FirstSetupMenu.RemasteredModeFeatureList"] = ("Font_Subtitles_1x", TOOLTIP_LIMIT)
    ui_specs["UI.SettingsMenu.MainSubMenu.UnsavedChangesHint"] = ("Font_Subtitles_1x", TOOLTIP_LIMIT)
    ui_specs["UI.SettingsMenu.GameSubMenu.RemasteredModeHint"] = ("Font_Subtitles_1x", TOOLTIP_LIMIT)

    ui_results = []
    for path, text in walk_leaves(strings["UI"], "UI"):
        font_name, limit = ui_specs.get(path, ("Font_Settings", 180))
        fnt = fonts[font_name]
        maximum = max((width(line, fnt[2]) for line in text.split("\n")), default=0.0)
        ui_results.append({"path": path, "font": font_name, "max_line_width_px": maximum,
                           "limit_px": limit, "status": "PASS" if maximum <= limit else "OVERFLOW"})

    required = set(json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))["required_codepoints"])
    target_chars = {ord(ch) for _, text in walk_leaves(strings) for ch in text if ch not in "\r\n\t"}
    missing_codepoints = sorted(target_chars - required)
    missing_glyphs = sorted({ch for _, text in walk_leaves(strings) for ch in text
                             if ch not in subtitle_glyphs and ch not in "\r\n\t"})

    all_subs = [(path, text) for path, text in walk_leaves(strings) if path.startswith("Subtitles.")]
    subtitle_stats = []
    for path, text in all_subs:
        widths = [width(line, subtitle_glyphs) for line in text.split("\n")]
        subtitle_stats.append({"path": path, "line_count": len(widths),
                               "max_line_width_px": max(widths, default=0.0),
                               "status": "PASS" if max(widths, default=0.0) <= SUBTITLE_LIMIT else "OVERFLOW"})

    if args.apply:
        STRINGS.write_text(json.dumps(strings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        AVAILABLE.write_text(json.dumps(available, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # A readable 4-panel offline simulation at 3x nearest-neighbour scale.
    sheet = Image.new("RGBA", (CANVAS_W * 2, CANVAS_H * 2), (18, 23, 31, 255))
    draw = ImageDraw.Draw(sheet)
    panel_names = ["LONG SUBTITLE / 230.4 px", "FIRST-SETUP EXPLANATION / 280.32 px",
                   "SETTINGS TOOLTIP / 280.32 px", "MENU BUTTONS / MEASURED GLYPH ADVANCE"]
    panel_coords = [(0, 0), (CANVAS_W, 0), (0, CANVAS_H), (CANVAS_W, CANVAS_H)]
    for title, (px, py) in zip(panel_names, panel_coords):
        draw.rectangle((px, py, px + CANVAS_W - 1, py + 17), fill=(34, 46, 63, 255))
        draw.text((px + 6, py + 3), title, fill=(220, 228, 238, 255))

    longest = max(all_subs, key=lambda item: (len(item[1]), max(width(x, subtitle_glyphs) for x in item[1].split("\n"))))
    subtitle_text = get_path(strings, longest[0])
    sub_lines = subtitle_text.split("\n")
    sub_height = int(subtitle_font[0]["LineHeight"])
    sub_y = 223 - max(0, len(sub_lines) - 1) * 12
    draw_text(sheet, subtitle_text, subtitle_font, subtitle_glyphs, CANVAS_W / 2, sub_y,
              color=(245, 245, 245, 255), align="center", line_step=12, clip_width=SUBTITLE_LIMIT)
    # Show identity of sample in a tiny caption line, not as game text.
    draw.text((6, 22), longest[0].replace("Subtitles.", "")[:46], fill=(127, 184, 225, 255))

    feature = strings["UI"]["FirstSetupMenu"]["RemasteredModeFeatureList"]
    draw_text(sheet, feature, subtitle_font, subtitle_glyphs, CANVAS_W + CANVAS_W / 2, 30,
              color=(255, 170, 100, 255), align="center", line_step=14, clip_width=TOOLTIP_LIMIT)

    tooltip = strings["UI"]["SettingsMenu"]["GameSubMenu"]["RemasteredModeHint"]
    draw_text(sheet, tooltip, subtitle_font, subtitle_glyphs, CANVAS_W / 2, CANVAS_H + 154,
              color=(255, 170, 100, 255), align="center", line_step=14, clip_width=TOOLTIP_LIMIT)

    # Main-menu centers are taken from Draw_64.gml (x=90,194,296; y=180).
    button_specs = [("PlayButton", "Font_Menu", 90, 180),
                    ("DeleteButton", "Font_Menu", 90, 206),
                    ("SettingsButton", "Font_Menu", 194, 180),
                    ("TutorialButton", "Font_Menu", 296, 180),
                    ("ExitButton", "Font_Fancy", 298, 148)]
    for key, font_name, x, y in button_specs:
        text = strings["UI"]["MainMenu"][key]
        fnt = fonts[font_name]
        draw_text(sheet, text, fnt, fnt[2], CANVAS_W + x, CANVAS_H + y,
                  color=(241, 219, 180, 255), align="center", line_step=int(fnt[0]["LineHeight"]), clip_width=96)

    # Scale for phone-friendly inspection without changing pixel art.
    preview = sheet.resize((CANVAS_W * 6, CANVAS_H * 6), Image.Resampling.NEAREST)
    preview_path = OUT / "layout_preview.png"
    OUT.mkdir(parents=True, exist_ok=True)
    preview.save(preview_path)

    max_sub = max((row["max_line_width_px"] for row in subtitle_stats), default=0.0)
    max_tip = max((row["max_line_width_px"] for row in ui_results
                   if row["font"] == "Font_Subtitles_1x"), default=0.0)
    overflow = [r for r in subtitle_stats if r["status"] != "PASS"] + [r for r in ui_results if r["status"] != "PASS"]
    report = {
        "method": "GameMaker glyph Shift advances and injected atlas PNGs; line breaks preserve authored newlines",
        "canvas": {"width": CANVAS_W, "height": CANVAS_H},
        "source_boxes": {"subtitle_px": 384 * 0.6, "tooltip_px": 384 * 0.73},
        "safe_wrap_limits_px": {"subtitle": SUBTITLE_LIMIT, "tooltip": TOOLTIP_LIMIT},
        "subtitle_strings_checked": len(subtitle_stats),
        "subtitle_strings_wrapped": len(wrapped_paths),
        "max_subtitle_line_width_px": max_sub,
        "tooltip_and_feature_strings_max_line_width_px": max_tip,
        "ui_strings_checked": len(ui_results),
        "ui_overflows": len([r for r in ui_results if r["status"] != "PASS"]),
        "subtitle_overflows": len([r for r in subtitle_stats if r["status"] != "PASS"]),
        "missing_glyph_count": len(missing_glyphs),
        "missing_glyphs": missing_glyphs,
        "codepoints_not_in_font_manifest_count": len(missing_codepoints),
        "codepoints_not_in_font_manifest": missing_codepoints,
        "samples": {"subtitle_path": longest[0], "subtitle_lines": len(sub_lines),
                    "subtitle_line_widths_px": [width(x, subtitle_glyphs) for x in sub_lines],
                    "feature_lines": feature.count("\n") + 1,
                    "tooltip_lines": tooltip.count("\n") + 1},
        "wrapped_paths": wrapped_paths,
        "ui_results": ui_results,
        "offline_preview": str(preview_path),
        "applied_to_strings": bool(args.apply),
        "validation": "PASS" if not overflow and not missing_glyphs and not missing_codepoints else "FAIL",
    }
    report_path = OUT / "layout_validation.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("subtitle_strings_checked", "subtitle_strings_wrapped",
                                             "max_subtitle_line_width_px", "ui_strings_checked",
                                             "ui_overflows", "subtitle_overflows", "missing_glyph_count",
                                             "validation", "offline_preview")}, ensure_ascii=False, indent=2))
    if report["validation"] != "PASS":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
