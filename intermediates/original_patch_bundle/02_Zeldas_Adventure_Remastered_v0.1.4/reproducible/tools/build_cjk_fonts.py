#!/usr/bin/env python3
"""Generate packed bitmap-font atlases for Zelda's Adventure Remastered v0.1.4.

This script only reads the isolated build metadata and Chinese strings, then writes
new atlas PNGs and per-font glyph manifests under build/font_assets/.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ORIGINAL = ROOT / "build/metadata/font_export"
DEFAULT_STRINGS = ROOT / "build/ZAR_CN/Localization/StringsCN.json"
DEFAULT_FONT = ROOT / "work/fonts/fusion-pixel-12px-proportional-zh_hans.ttf"
DEFAULT_OUT = ROOT / "build/font_assets"
MAX_ATLAS_DIMENSION = 2048


def walk_strings(obj: Any):
    if isinstance(obj, dict):
        for value in obj.values():
            yield from walk_strings(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk_strings(value)
    elif isinstance(obj, str):
        yield obj


def power_of_two(value: int) -> int:
    return 1 << max(0, (value - 1).bit_length())


def render_cjk(char: str, font: ImageFont.FreeTypeFont, advance: int,
               line_height: int, baseline_y: int) -> Image.Image:
    """Render one white/alpha glyph into the source font's line-height cell."""
    width = max(1, advance)
    cell = Image.new("RGBA", (width, line_height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(cell)
    draw.text((0, baseline_y), char, font=font, fill=(255, 255, 255, 255), anchor="ls")
    # The source font atlas has a fixed line-height. Keep it, even when the ink is
    # shorter, so GameMaker's baseline remains consistent for every glyph.
    return cell


def shelf_pack(items: list[tuple[int, Image.Image]], padding: int = 1,
               max_dimension: int = MAX_ATLAS_DIMENSION):
    """Pack (codepoint, image) pairs into a power-of-two RGBA atlas."""
    if not items:
        raise ValueError("font atlas has no visible glyphs")
    ordered = sorted(items, key=lambda x: (x[1].height, x[1].width), reverse=True)
    candidates = []
    for max_width in (256, 512, 1024, 2048):
        if max_width > max_dimension:
            continue
        x = padding
        y = padding
        row_h = 0
        positions: dict[int, tuple[int, int]] = {}
        max_used_x = 0
        failed = False
        for codepoint, image in ordered:
            w, h = image.size
            if w + 2 * padding > max_width or h + 2 * padding > max_dimension:
                failed = True
                break
            if x + w + padding > max_width:
                y += row_h + padding
                x = padding
                row_h = 0
            if y + h + padding > max_dimension:
                failed = True
                break
            positions[codepoint] = (x, y)
            x += w + padding
            row_h = max(row_h, h)
            max_used_x = max(max_used_x, x)
        if failed:
            continue
        used_h = y + row_h + padding
        atlas_w = min(max_dimension, power_of_two(max_used_x + padding))
        atlas_h = min(max_dimension, power_of_two(used_h))
        if atlas_w < max_width and max_used_x > atlas_w:
            atlas_w = max_width
        if atlas_w <= max_dimension and atlas_h <= max_dimension:
            candidates.append((atlas_w * atlas_h, max(atlas_w, atlas_h), atlas_w, atlas_h, positions))
    if not candidates:
        raise ValueError(f"glyphs do not fit a {max_dimension}x{max_dimension} atlas")
    _, _, width, height, positions = min(candidates, key=lambda c: (c[0], c[1]))
    return width, height, positions


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--original-fonts", type=Path, default=DEFAULT_ORIGINAL)
    ap.add_argument("--strings", type=Path, default=DEFAULT_STRINGS)
    ap.add_argument("--font-file", type=Path, default=DEFAULT_FONT)
    ap.add_argument("--font-index", type=int, default=0,
                    help="TTF collection face index (Fusion Pixel standalone TTF uses 0)")
    ap.add_argument("--max-dimension", type=int, default=MAX_ATLAS_DIMENSION,
                    help="maximum atlas side (project limit: 2048)")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    if args.max_dimension > MAX_ATLAS_DIMENSION or args.max_dimension < 256:
        raise ValueError(f"--max-dimension must be between 256 and {MAX_ATLAS_DIMENSION}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    all_chars = set("".join(walk_strings(json.loads(args.strings.read_text(encoding="utf-8"))))
                    + "芬多森林欧甘托里安坎瓦拉乌巴托丘陵斯科特尼斯草甸莫布林客栈阿尔邦欢迎来到")
    all_chars.difference_update("\r\n\t\0")
    non_bmp = sorted(ord(c) for c in all_chars if ord(c) > 0xFFFF)
    if non_bmp:
        raise ValueError(f"GameMaker font glyphs in this target are BMP-only; found {non_bmp}")
    codepoints = sorted(ord(c) for c in all_chars)

    fonts = json.loads((args.original_fonts / "fonts.json").read_text(encoding="utf-8"))
    manifest = {
        "schema_version": 1,
        "font_family": "Fusion Pixel 12px Proportional zh-Hans",
        "font_file": str(args.font_file),
        "font_face_index": args.font_index,
        "source_game_font_count": len(fonts),
        "required_codepoints": codepoints,
        "font_assets": [],
    }

    for meta in fonts:
        name = meta["Name"]
        source_png = args.original_fonts / f"{name}.png"
        source_atlas = Image.open(source_png).convert("RGBA")
        original_glyphs = {int(g["Character"]): dict(g) for g in meta["Glyphs"]}
        required_missing = [cp for cp in codepoints if cp not in original_glyphs]
        em_size = max(1, int(round(float(meta["EmSize"]))))
        line_height = max(int(g["SourceHeight"]) for g in original_glyphs.values())
        cjk_font = ImageFont.truetype(str(args.font_file), size=em_size, index=args.font_index)

        # Use the original capital-H ink bottom as the common baseline. The
        # Fusion Pixel face aligns to that baseline while filling the source em.
        h_meta = original_glyphs.get(ord("H"))
        baseline_y = line_height - 2
        if h_meta and h_meta["SourceWidth"] > 0:
            crop = source_atlas.crop((h_meta["SourceX"], h_meta["SourceY"],
                                      h_meta["SourceX"] + h_meta["SourceWidth"],
                                      h_meta["SourceY"] + h_meta["SourceHeight"]))
            ink = crop.getchannel("A").getbbox()
            if ink:
                cjk_box = cjk_font.getbbox("中", anchor="ls")
                baseline_y = int(ink[3] - cjk_box[3])
        baseline_y = max(0, min(line_height - 1, baseline_y))

        glyph_images: dict[int, Image.Image] = {}
        for cp, glyph in original_glyphs.items():
            sw, sh = int(glyph["SourceWidth"]), int(glyph["SourceHeight"])
            sx, sy = int(glyph["SourceX"]), int(glyph["SourceY"])
            if sw > 0 and sh > 0:
                if sx + sw > source_atlas.width or sy + sh > source_atlas.height:
                    raise ValueError(f"{name} glyph U+{cp:04X} outside original atlas")
                glyph_images[cp] = source_atlas.crop((sx, sy, sx + sw, sy + sh))

        new_metrics: dict[int, dict[str, int]] = {}
        advance = max(1, int(round(float(meta["EmSize"]) * float(meta.get("ScaleX", 1.0)))))
        for cp in required_missing:
            char = chr(cp)
            glyph = render_cjk(char, cjk_font, advance, line_height, baseline_y)
            if glyph.getchannel("A").getbbox() is None:
                raise ValueError(f"Font face did not render U+{cp:04X} {char!r}")
            glyph_images[cp] = glyph
            new_metrics[cp] = {
                "Character": cp,
                "SourceWidth": advance,
                "SourceHeight": line_height,
                "Shift": advance,
                "Offset": 0,
            }

        visible_items = list(glyph_images.items())
        atlas_padding = 1
        try:
            atlas_w, atlas_h, packed_positions = shelf_pack(
                visible_items, padding=atlas_padding, max_dimension=args.max_dimension)
        except ValueError:
            # The largest subtitle sheet is nearly full; its source glyph cells
            # already contain transparent margins, so zero inter-cell padding
            # keeps that one atlas within the game's 2048px texture-side limit.
            atlas_padding = 0
            atlas_w, atlas_h, packed_positions = shelf_pack(
                visible_items, padding=atlas_padding, max_dimension=args.max_dimension)
        atlas = Image.new("RGBA", (atlas_w, atlas_h), (255, 255, 255, 0))
        packed_glyphs: list[dict[str, int]] = []
        all_codepoints = sorted(set(original_glyphs) | set(required_missing))
        for cp in all_codepoints:
            original = original_glyphs.get(cp)
            if cp in glyph_images:
                x, y = packed_positions[cp]
                glyph_img = glyph_images[cp]
                atlas.alpha_composite(glyph_img, (x, y))
                if original is not None:
                    metrics = {
                        "Character": cp,
                        "SourceX": x,
                        "SourceY": y,
                        "SourceWidth": int(original["SourceWidth"]),
                        "SourceHeight": int(original["SourceHeight"]),
                        "Shift": int(original["Shift"]),
                        "Offset": int(original["Offset"]),
                    }
                else:
                    m = new_metrics[cp]
                    metrics = {"Character": cp, "SourceX": x, "SourceY": y,
                               "SourceWidth": m["SourceWidth"], "SourceHeight": m["SourceHeight"],
                               "Shift": m["Shift"], "Offset": m["Offset"]}
            else:
                # Spaces or other zero-width original glyphs need no atlas pixels.
                g = original
                metrics = {"Character": cp, "SourceX": 0, "SourceY": 0,
                           "SourceWidth": int(g["SourceWidth"]),
                           "SourceHeight": int(g["SourceHeight"]),
                           "Shift": int(g["Shift"]), "Offset": int(g["Offset"])}
            packed_glyphs.append(metrics)

        atlas_path = args.out_dir / f"{name}_atlas.png"
        atlas.save(atlas_path, optimize=True)
        font_manifest = {
            "Name": name,
            "AtlasFile": atlas_path.name,
            "AtlasWidth": atlas_w,
            "AtlasHeight": atlas_h,
            "RangeStart": min(int(meta["RangeStart"]), min(all_codepoints)),
            "RangeEnd": max(int(meta["RangeEnd"]), max(all_codepoints)),
            "OriginalGlyphCount": len(original_glyphs),
            "AddedGlyphCount": len(required_missing),
            "GlyphCount": len(packed_glyphs),
            "BaselineY": baseline_y,
            "LineHeight": line_height,
            "AtlasPadding": atlas_padding,
            "Glyphs": packed_glyphs,
        }
        json_path = args.out_dir / f"{name}.json"
        json_path.write_text(json.dumps(font_manifest, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        manifest["font_assets"].append({
            "Name": name,
            "AtlasFile": atlas_path.name,
            "ManifestFile": json_path.name,
            "AtlasWidth": atlas_w,
            "AtlasHeight": atlas_h,
            "OriginalGlyphCount": len(original_glyphs),
            "AddedGlyphCount": len(required_missing),
            "GlyphCount": len(packed_glyphs),
            "AtlasPadding": atlas_padding,
            "RangeStart": font_manifest["RangeStart"],
            "RangeEnd": font_manifest["RangeEnd"],
        })
        print(f"{name}: +{len(required_missing)} glyphs, {len(packed_glyphs)} total, "
              f"atlas {atlas_w}x{atlas_h}, padding={atlas_padding}")

    (args.out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(fonts)} font atlases to {args.out_dir}")


if __name__ == "__main__":
    main()
