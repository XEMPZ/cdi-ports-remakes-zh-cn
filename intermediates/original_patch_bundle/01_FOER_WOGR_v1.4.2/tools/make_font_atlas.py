#!/usr/bin/env python3
"""Build a deterministic GameMaker font atlas preserving the game's original glyph block."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GAMES = {
    "FOER": {"crop": (536, 1614, 256, 256)},
    "WOGR": {"crop": (936, 1737, 256, 256)},
}
FONT_PATH = ROOT / "work/fonts/fusion-pixel-12px-monospaced-zh_hans.ttf"
PAGE_SIZE = (2048, 512)
CELL_W, CELL_H = 22, 28
GLYPH_W, GLYPH_H = 18, 26
FONT_SIZE = 16
START_X = 256


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if not FONT_PATH.is_file():
        raise SystemExit(f"font not found: {FONT_PATH}")
    font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    if not hasattr(font, "getbbox"):
        raise SystemExit("Pillow FreeType metrics are unavailable")
    for game, cfg in GAMES.items():
        translation_path = ROOT / f"docs/translations/{game}_ru_to_zh.json"
        translation = json.loads(translation_path.read_text(encoding="utf-8"))
        text_chars = {c for e in translation["entries"] if e.get("patchable") for c in e["zh"]}
        text_chars.update(chr(cp) for cp in range(32, 127))
        # Control characters are handled by the game's text renderer, not a visible glyph.
        chars = sorted((c for c in text_chars if c not in "\r\n\t\0"), key=ord)
        han_count = sum("\u3400" <= c <= "\u9fff" for c in chars)
        base_path = ROOT / f"work/texture_previews/{game}_texture1.png"
        base = Image.open(base_path).convert("RGBA")
        if base.size != (2048, 2048):
            raise SystemExit(f"{game}: unexpected source texture size {base.size}")
        ox, oy, ow, oh = cfg["crop"]
        original_font = base.crop((ox, oy, ox + ow, oy + oh))
        region_path = ROOT / f"work/texture_previews/{game}_font_region.png"
        if region_path.exists():
            old_region = Image.open(region_path).convert("RGBA")
            if old_region.size == original_font.size and old_region.tobytes() != original_font.tobytes():
                raise SystemExit(f"{game}: source font crop differs from saved original font preview")

        atlas = Image.new("RGBA", PAGE_SIZE, (0, 0, 0, 0))
        atlas.alpha_composite(original_font, (0, 0))
        columns = (PAGE_SIZE[0] - START_X) // CELL_W
        rows = PAGE_SIZE[1] // CELL_H
        capacity = columns * rows
        if len(chars) > capacity:
            raise SystemExit(f"{game}: {len(chars)} glyphs exceed atlas capacity {capacity}")
        draw = ImageDraw.Draw(atlas)
        glyph_rows = []
        for index, ch in enumerate(chars):
            col, row = index % columns, index // columns
            cell_x = START_X + col * CELL_W
            cell_y = row * CELL_H
            src_x, src_y = cell_x + 2, cell_y + 1
            bbox = font.getbbox(ch, anchor="lt")
            bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
            if bw > GLYPH_W or bh > GLYPH_H:
                raise SystemExit(f"{game}: U+{ord(ch):04X} {ch!r} bbox {bbox} exceeds {GLYPH_W}x{GLYPH_H}")
            text_x = src_x + (GLYPH_W - bw) // 2 - bbox[0]
            text_y = src_y + (GLYPH_H - bh) // 2 - bbox[1]
            draw.text((text_x, text_y), ch, font=font, fill=(255, 255, 255, 255), anchor="lt")
            glyph_rows.append((ord(ch), src_x, src_y, GLYPH_W, GLYPH_H, FONT_SIZE, 0))

        out_dir = ROOT / f"work/font_atlas/{game}"
        out_dir.mkdir(parents=True, exist_ok=True)
        atlas_path = out_dir / "font_atlas.png"
        atlas.save(atlas_path, optimize=True)
        map_path = out_dir / "glyphs.tsv"
        map_path.write_text("".join(f"{cp:X}\t{x}\t{y}\t{w}\t{h}\t{shift}\t{offset}\n" for cp, x, y, w, h, shift, offset in glyph_rows), encoding="ascii")
        manifest = {
            "game": game,
            "atlas": str(atlas_path),
            "atlas_size": list(PAGE_SIZE),
            "source_texture": str(base_path),
            "source_font_crop": [ox, oy, ow, oh],
            "retained_original_font_block": True,
            "font_file": str(FONT_PATH),
            "font_sha256": sha256(FONT_PATH),
            "texture_sha256": sha256(base_path),
            "render_size_px": FONT_SIZE,
            "glyph_cell_px": [CELL_W, CELL_H],
            "glyph_source_px": [GLYPH_W, GLYPH_H],
            "glyphs_in_map": len(glyph_rows),
            "han_chars_in_map": han_count,
            "full_printable_ascii_requested": True,
            "capacity": capacity,
        }
        (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{game}: {len(glyph_rows)} glyph cells ({han_count} Han), atlas={PAGE_SIZE[0]}x{PAGE_SIZE[1]}, capacity={capacity}; {atlas_path}")

if __name__ == "__main__":
    main()
