#!/usr/bin/env python3
"""Build the 14 Chinese map-label PNGs for ZAR v0.1.4.

The script reads only the isolated build tree and original PSD map layers. It
preserves the source PNGs and writes localized overlays only into SpritesCN.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "vendor_psd"))
from psd_tools import PSDImage

PSD_ROOT = ROOT / "orig/ZAR_v0.1.4/Localization/#Source (Photoshop)"
LOC_ROOT = ROOT / "build/ZAR_CN/Localization"
EN_ROOT = LOC_ROOT / "SpritesEN"
CN_ROOT = LOC_ROOT / "SpritesCN"
FR_ROOT = LOC_ROOT / "SpritesFR"
FONT_FILE = ROOT / "work/fonts/fusion-pixel-12px-proportional-zh_hans.ttf"
FONT_INDEX = 0
OUT_DIR = ROOT / "build/metadata"

# Each target region is aligned to the English PSD type-layer locations. The
# map wording follows the user's supplied GB Zelda's Adventure DX translation.
MAPS: list[dict[str, Any]] = [
    {"psd": "ForestOfFindo_02.psd", "group": ["Template"], "only": None,
     "files": ["Maps/ForestOfFindo/ForestOfFindo_02_Below.png"],
     "labels": [{"text": "芬多森林", "box": [160, 34, 227, 56], "max_size": 12}]},
    {"psd": "ForestOfOgham_03.psd", "group": ["Template"], "only": None,
     "files": ["Maps/ForestOfOgham/ForestOfOgham_03_Below.png"],
     "labels": [{"text": "欧甘森林", "box": [171, 32, 273, 54], "max_size": 12}]},
    {"psd": "ForestOfTorian_10.psd", "group": ["Translation", "Template"], "only": None,
     "files": ["Maps/ForestOfTorian/ForestOfTorian_10_Above.png",
               "Maps/ForestOfTorian/ForestOfTorian_10_Below.png"],
     "labels": [{"text": "乌巴托丘陵", "box": [117, 85, 184, 113], "max_size": 12}]},
    {"psd": "ForestOfTorian_17.psd", "group": ["Translation", "Template", "Text"], "only": None,
     "files": ["Maps/ForestOfTorian/ForestOfTorian_17_Above.png",
               "Maps/ForestOfTorian/ForestOfTorian_17_Below.png"],
     "labels": [{"text": "托里安森林", "box": [211, 54, 286, 73], "max_size": 12}]},
    {"psd": "ForestOfTorian_18.psd", "group": ["Translation", "Template", "Text"], "only": None,
     "files": ["Maps/ForestOfTorian/ForestOfTorian_18_Below.png"],
     "labels": [
         {"text": "坎瓦拉森林", "box": [43, 24, 115, 40], "max_size": 12},
         {"text": "欢迎来到\n托里安", "box": [300, 45, 343, 66], "max_size": 8},
     ]},
    {"psd": "ForestOfTorian_31.psd", "group": ["Translation", "Template"], "only": None,
     "files": ["Maps/ForestOfTorian/ForestOfTorian_31_Above.png",
               "Maps/ForestOfTorian/ForestOfTorian_31_Below.png"],
     "labels": [{"text": "托里安森林", "box": [117, 112, 191, 139], "max_size": 12}]},
    {"psd": "MeadowOfSkotness_10.psd", "group": ["Template"], "only": None,
     "files": ["Maps/MeadowOfSkotness/MeadowOfSkotness_10_Below.png"],
     "labels": [{"text": "斯科特尼斯\n草甸", "box": [17, 26, 97, 58], "max_size": 12}]},
    {"psd": "PlainOfAndor_15.psd", "group": ["Translation", "Template"], "only": None,
     "files": ["Maps/PlainOfAndor/PlainOfAndor_15_Above.png",
               "Maps/PlainOfAndor/PlainOfAndor_15_Below.png"],
     "labels": [{"text": "莫布林客栈", "box": [68, 76, 134, 115], "max_size": 12}]},
    {"psd": "PlainOfDonora_03.psd", "group": ["Translation", "Group 1"], "only": ["English"],
     "files": ["Maps/PlainOfDonora/PlainOfDonora_03_Above.png",
               "Maps/PlainOfDonora/PlainOfDonora_03_Below.png"],
     "labels": [{"text": "阿尔邦森林", "box": [191, 76, 311, 121], "max_size": 12}]},
]


def descendants(layer):
    for child in layer:
        yield child
        if child.is_group():
            yield from descendants(child)


def find_path(psd, names: list[str]):
    node = psd
    for name in names:
        matches = [child for child in node if child.name == name]
        if not matches:
            raise ValueError(f"PSD layer path not found: {'/'.join(names)} (missing {name})")
        node = matches[0]
    if not node.is_group():
        raise ValueError(f"PSD target is not a group: {'/'.join(names)}")
    return node


def with_visible_ancestors(psd, layer):
    chain = []
    current = layer
    while current is not None and current is not psd:
        chain.append(current)
        current = getattr(current, "parent", None)
    old = [obj.visible for obj in chain]
    for obj in chain:
        obj.visible = True
    return chain, old


def text_layers(psd, group, only: list[str] | None):
    result = []
    for layer in descendants(group):
        if layer.kind != "type":
            continue
        if only is not None and layer.name not in only:
            continue
        result.append(layer)
    if not result:
        raise ValueError(f"No type layers in PSD group {group.name}")
    return result


def raster_type_layer(psd, layer):
    chain, old = with_visible_ancestors(psd, layer)
    try:
        layer.visible = True
        image = layer.topil()
        if image is None:
            raise ValueError(f"Could not rasterize PSD type layer {layer.name}")
        return image.convert("RGBA")
    finally:
        for obj, visible in zip(chain, old):
            obj.visible = visible


def make_text_mask(psd, selected_layers, canvas_size=(384, 240)):
    mask = np.zeros((canvas_size[1], canvas_size[0]), dtype=np.uint8)
    ink_samples = []
    layer_boxes = []
    for layer in selected_layers:
        image = raster_type_layer(psd, layer)
        left, top, right, bottom = map(int, layer.bbox)
        w, h = image.size
        # Clip defensively in case the PSD stores a layer beyond its canvas.
        x0, y0 = max(0, left), max(0, top)
        x1, y1 = min(canvas_size[0], left + w), min(canvas_size[1], top + h)
        if x0 >= x1 or y0 >= y1:
            continue
        alpha = np.array(image.getchannel("A"), dtype=np.uint8)
        src = alpha[y0 - top:y1 - top, x0 - left:x1 - left]
        if not np.any(src):
            # A hidden/incompatible PSD type layer still has a reliable tight bbox.
            src = np.full((y1 - y0, x1 - x0), 255, dtype=np.uint8)
        target = mask[y0:y1, x0:x1]
        np.maximum(target, src, out=target)
        layer_boxes.append([left, top, right, bottom])
        rgba = np.array(image, dtype=np.uint8)
        a = rgba[:, :, 3]
        strong = (a > 160)
        if strong.any():
            ink_samples.append(rgba[strong, :3])
    if not np.any(mask):
        raise ValueError("PSD yielded an empty English text mask")
    # Include anti-aliased edge pixels and small text shadows in the erasure mask.
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
    if ink_samples:
        samples = np.concatenate(ink_samples, axis=0).astype(np.int16)
        color = tuple(int(v) for v in np.median(samples, axis=0))
    else:
        color = (226, 218, 187)
    return mask, color, layer_boxes


def fit_font(draw: ImageDraw.ImageDraw, text: str, box, max_size: int):
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    for size in range(max_size, 2, -1):
        font = ImageFont.truetype(str(FONT_FILE), size=size, index=FONT_INDEX)
        bbox = draw.multiline_textbbox((0, 0), text, font=font, spacing=0, align="center", stroke_width=0)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if tw <= width - 4 and th <= height - 2:
            x = left + (width - tw) / 2 - bbox[0]
            y = top + (height - th) / 2 - bbox[1]
            return font, (int(round(x)), int(round(y))), (tw, th)
    font = ImageFont.truetype(str(FONT_FILE), size=3, index=FONT_INDEX)
    bbox = draw.multiline_textbbox((0, 0), text, font=font, spacing=0, align="center")
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    return font, (int(left + (width - tw) / 2 - bbox[0]), int(top + (height - th) / 2 - bbox[1])), (tw, th)


def apply_map(entry):
    psd = PSDImage.open(PSD_ROOT / entry["psd"])
    group = find_path(psd, entry["group"])
    layers = text_layers(psd, group, entry["only"])
    # Avoid using a shadow-only group as the foreground ink color where possible.
    color_layers = [l for l in layers if "Shadow" not in l.name and "Smudge" not in l.name]
    mask, ink_color, layer_boxes = make_text_mask(psd, layers)
    if color_layers:
        _, ink_color, _ = make_text_mask(psd, color_layers)

    results = []
    for rel in entry["files"]:
        en_path = EN_ROOT / rel
        fr_path = FR_ROOT / rel
        out_path = CN_ROOT / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if not en_path.exists() or not fr_path.exists():
            raise FileNotFoundError(f"Missing source sprite: {en_path} or {fr_path}")
        if not out_path.exists():
            raise FileNotFoundError(f"CN sprite copy is missing: {out_path}")

        source = Image.open(en_path).convert("RGBA")
        if source.size != (384, 240):
            raise ValueError(f"Unexpected map sprite dimensions for {rel}: {source.size}")
        rgba = np.array(source, dtype=np.uint8)
        rgb = rgba[:, :, :3]
        fixed = cv2.inpaint(rgb, mask, 3.0, cv2.INPAINT_TELEA)
        base = Image.fromarray(np.dstack((fixed, rgba[:, :, 3])), "RGBA")

        label_records = []
        for label in entry["labels"]:
            draw_probe = ImageDraw.Draw(base)
            font, xy, size = fit_font(draw_probe, label["text"], label["box"], label["max_size"])
            overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            draw.multiline_text(xy, label["text"], font=font, fill=(*ink_color, 232),
                                spacing=0, align="center", stroke_width=0)
            base = Image.alpha_composite(base, overlay)
            label_records.append({"text": label["text"], "box": label["box"],
                                  "font_size": font.size, "render_size": size,
                                  "ink_rgba": [*ink_color, 232]})

        base.save(out_path, optimize=True)
        results.append({"path": str(out_path.relative_to(ROOT)), "source": str(en_path.relative_to(ROOT)),
                        "psd": entry["psd"], "text_layer_boxes": layer_boxes,
                        "mask_pixels": int(np.count_nonzero(mask)), "labels": label_records})
        print(f"{out_path.name}: {len(label_records)} label(s), mask={np.count_nonzero(mask)} px, "
              f"ink={ink_color}, layers={len(layers)}")
    return results


def main():
    if not FONT_FILE.exists():
        raise FileNotFoundError(f"Fusion Pixel Simplified Chinese font not found: {FONT_FILE}")
    if not CN_ROOT.exists():
        raise FileNotFoundError(f"SpritesCN folder missing: {CN_ROOT}")
    all_results = []
    for entry in MAPS:
        all_results.extend(apply_map(entry))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "target_version": "Zelda's Adventure Remastered v0.1.4",
        "locale": "zh-CN",
        "font": "Fusion Pixel 12px Proportional zh-Hans",
        "source_terms": "GB Zelda's Adventure DX Chinese patch; CDI term cross-check",
        "png_count": len(all_results),
        "assets": all_results,
    }
    report_path = OUT_DIR / "map_sprite_validation.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(all_results)} Chinese map PNGs; report: {report_path}")


if __name__ == "__main__":
    main()
