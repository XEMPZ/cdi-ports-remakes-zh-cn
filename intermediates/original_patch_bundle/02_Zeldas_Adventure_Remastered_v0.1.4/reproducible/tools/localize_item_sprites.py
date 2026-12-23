#!/usr/bin/env python3
"""Localize the five English item sprites used by ZAR v0.1.4.

The source PSDs and English release assets are read-only. Output is written only
under build/ZAR_CN/Localization/SpritesCN/Sprites/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PSD_VENDOR = ROOT / "tools" / "vendor_psd"
sys.path.insert(0, str(PSD_VENDOR.resolve()))
from psd_tools import PSDImage  # noqa: E402

PSD_DIR = ROOT / "orig" / "ZAR_v0.1.4" / "Localization" / "#Source (Photoshop)"
EN_DIR = ROOT / "orig" / "ZAR_v0.1.4" / "Localization" / "SpritesEN" / "Sprites"
OUT_DIR = ROOT / "build" / "ZAR_CN" / "Localization" / "SpritesCN" / "Sprites"
FONT_PATH = ROOT / "work" / "fonts" / "fusion-pixel-12px-proportional-zh_hans.ttf"
REPORT_PATH = ROOT / "build" / "metadata" / "item_sprite_validation.json"


def descendants(psd):
    return list(psd.descendants())


def find_child(parent, name: str):
    matches = [layer for layer in parent if layer.name == name]
    if len(matches) != 1:
        raise ValueError(f"Expected one direct child named {name!r}; found {len(matches)}")
    return matches[0]


def find_group(psd, name: str):
    matches = [layer for layer in descendants(psd) if layer.name == name and layer.is_group()]
    if len(matches) != 1:
        raise ValueError(f"Expected one group named {name!r}; found {len(matches)}")
    return matches[0]


def set_tree_visible(layer, visible: bool) -> None:
    layer.visible = visible
    if layer.is_group():
        for child in layer:
            set_tree_visible(child, visible)


def render_template(psd_path: Path, template_name: str) -> tuple[Image.Image, object]:
    psd = PSDImage.open(psd_path)
    layers = descendants(psd)
    for layer in layers:
        layer.visible = False
    template = next((layer for layer in layers if layer.name == template_name), None)
    if template is None:
        raise ValueError(f"Template layer {template_name!r} missing from {psd_path.name}")
    parent = getattr(template, "parent", None)
    while parent is not None and parent is not psd:
        parent.visible = True
        parent = getattr(parent, "parent", None)
    template.visible = True
    image = psd.composite(force=True).convert("RGBA")
    return image, psd


def bbox_union(layers: Iterable[object]) -> tuple[int, int, int, int]:
    boxes = [tuple(layer.bbox) for layer in layers]
    return (
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    )


def color_from_layer(layer) -> tuple[int, int, int]:
    pixels = Counter(
        pixel[:3]
        for pixel in layer.topil().convert("RGBA").getdata()
        if pixel[3] > 0
    )
    if not pixels:
        raise ValueError(f"No visible pixels in color reference layer {layer.name!r}")
    return pixels.most_common(1)[0][0]


def draw_centered(image: Image.Image, text: str, box: tuple[int, int, int, int],
                  font_path: Path, size: int, color: tuple[int, int, int]) -> None:
    font = ImageFont.truetype(str(font_path), size)
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    bounds = draw.textbbox((0, 0), text, font=font)
    width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
    if width > right - left or height > bottom - top:
        raise ValueError(f"{text!r} at {size}px ({width}x{height}) does not fit {box}")
    x = left + (right - left - width) // 2 - bounds[0]
    y = top + (bottom - top - height) // 2 - bounds[1]
    draw.text((x, y), text, font=font, fill=(*color, 255))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def image_info(path: Path) -> dict:
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        alpha = rgba.getchannel("A")
        return {
            "file": str(path.relative_to(ROOT)),
            "size": list(rgba.size),
            "mode": im.mode,
            "alpha_bbox": list(alpha.getbbox()) if alpha.getbbox() else None,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        }


def exact_tile_match(pickup_name: str, atlas_name: str, index: int) -> bool:
    pickup = Image.open(EN_DIR / pickup_name).convert("RGBA")
    atlas = Image.open(EN_DIR / atlas_name).convert("RGBA")
    tile = atlas.crop((index * 32, 0, (index + 1) * 32, 32))
    return pickup.size == (32, 32) and pickup.tobytes() == tile.tobytes()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="workspace root (default: project workspace)")
    args = parser.parse_args()
    root = args.root.resolve()
    if root != ROOT:
        raise SystemExit(f"This checked-in script is bound to its workspace root: {ROOT}")
    for required in (PSD_DIR, EN_DIR, FONT_PATH):
        if not required.exists():
            raise FileNotFoundError(required)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    spell_img, spell_psd = render_template(PSD_DIR / "Sprite_Inventory_Spells.psd", "Background_Template")
    translation = find_group(spell_psd, "Translation")
    german = find_child(translation, "German")
    dutch = find_child(translation, "Dutch")
    french = find_child(translation, "French")
    calm_box = bbox_union((find_child(dutch, "K"), find_child(german, "R")))
    noise_box = bbox_union((find_child(dutch, "G"), find_child(french, "B"), find_child(german, "L")))
    calm_color = color_from_layer(find_child(german, "R"))
    noise_color = color_from_layer(find_child(german, "L"))
    draw_centered(spell_img, "静", calm_box, FONT_PATH, 10, calm_color)
    draw_centered(spell_img, "声", noise_box, FONT_PATH, 10, noise_color)
    spell_atlas_path = OUT_DIR / "Sprite_Inventory_Spells.png"
    spell_img.save(spell_atlas_path, optimize=True)

    treasure_img, treasure_psd = render_template(PSD_DIR / "Sprite_Inventory_Treasure.psd", "Template")
    treasure_translation = find_group(treasure_psd, "Translation")
    treasure_german = find_child(treasure_translation, "German")
    ticket_text_layer = find_child(treasure_german, "Text Texture")
    # The French source has the tallest reference text box; its union with the
    # Dutch/German boxes keeps the localized label inside the ticket face.
    treasure_french = find_child(treasure_translation, "French")
    french_ticket_layer = find_child(treasure_french, "Layer 1")
    treasure_dutch = find_child(treasure_translation, "Dutch")
    dutch_ticket_layer = find_child(treasure_dutch, "Text Texture")
    ticket_box = bbox_union((ticket_text_layer, french_ticket_layer, dutch_ticket_layer))
    ticket_color = color_from_layer(ticket_text_layer)
    draw_centered(treasure_img, "入场券", ticket_box, FONT_PATH, 7, ticket_color)
    treasure_atlas_path = OUT_DIR / "Sprite_Inventory_Treasure.png"
    treasure_img.save(treasure_atlas_path, optimize=True)

    pickup_specs = [
        ("Sprite_Pickup_SpellOfCalm.png", "Sprite_Inventory_Spells.png", 3),
        ("Sprite_Pickup_NoiseSpell.png", "Sprite_Inventory_Spells.png", 13),
        ("Sprite_Pickup_Ticket.png", "Sprite_Inventory_Treasure.png", 1),
    ]
    pickup_results = []
    for pickup_name, atlas_name, index in pickup_specs:
        if not exact_tile_match(pickup_name, atlas_name, index):
            raise ValueError(f"English pickup {pickup_name} no longer exactly matches atlas cell {index}")
        atlas = Image.open(OUT_DIR / atlas_name).convert("RGBA")
        tile = atlas.crop((index * 32, 0, (index + 1) * 32, 32))
        target = OUT_DIR / pickup_name
        tile.save(target, optimize=True)
        pickup_results.append({
            "file": str(target.relative_to(ROOT)),
            "atlas": atlas_name,
            "cell_index": index,
            "english_pickup_matches_english_atlas_tile_pixel_exact": True,
        })

    outputs = [spell_atlas_path, treasure_atlas_path] + [ROOT / item["file"] for item in pickup_results]
    expected_sizes = {
        "Sprite_Inventory_Spells.png": (768, 32),
        "Sprite_Inventory_Treasure.png": (1632, 32),
        "Sprite_Pickup_SpellOfCalm.png": (32, 32),
        "Sprite_Pickup_NoiseSpell.png": (32, 32),
        "Sprite_Pickup_Ticket.png": (32, 32),
    }
    asset_checks = []
    for path in outputs:
        with Image.open(path) as im:
            expected = expected_sizes[path.name]
            if im.size != expected:
                raise ValueError(f"Unexpected dimensions for {path.name}: {im.size} != {expected}")
            if im.convert("RGBA").getchannel("A").getbbox() is None:
                raise ValueError(f"Transparent/empty output: {path}")
        asset_checks.append(image_info(path))

    report = {
        "project": "Zelda's Adventure Remastered v0.1.4",
        "source_policy": "PSD and English release inputs read-only; output only in build/ZAR_CN",
        "labels": [
            {"text": "静", "meaning": "平静咒", "box": list(calm_box), "font_px": 10, "rgb": list(calm_color)},
            {"text": "声", "meaning": "声响咒语", "box": list(noise_box), "font_px": 10, "rgb": list(noise_color)},
            {"text": "入场券", "meaning": "Admit Ticket", "box": list(ticket_box), "font_px": 7, "rgb": list(ticket_color)},
        ],
        "pickup_matches": pickup_results,
        "assets": asset_checks,
        "all_outputs_nonempty_with_alpha_and_expected_dimensions": True,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"assets": len(outputs), "report": str(REPORT_PATH.relative_to(ROOT)), "labels": [x["text"] for x in report["labels"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
