"""Offline resource checks. No game files, compiler or third-party packages needed."""
from collections import Counter
import hashlib
import json
import re
import struct
import zlib

from apply_static_patches import BASES, ROOT, overlay_files


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lines(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            yield line


def check_static(game):
    folder = ROOT / game
    for name in overlay_files(game) + ["changes.patch"]:
        require((folder / name).is_file(), f"{game} missing {name}")
    ui = {}
    for line in lines(folder / "ui_strings.txt"):
        key, value = map(str.strip, line.split("\t", 1))
        require(key and value and key not in ui, f"invalid UI entry {line}")
        ui[key] = value
    used = set("".join(ui.values()))
    ends = {}
    count = 0
    for line in lines(folder / "subtitles.txt"):
        key, start, end, text = line.split(None, 3)
        require(ends.get(key, 0) <= float(start) < float(end), f"invalid timing {line}")
        ends[key] = float(end)
        used.update(text)
        count += 1
    for name in ["changes.patch", "runtime/ui_zh.c"]:
        source = (folder / name).read_text(encoding="utf-8")
        for literal in re.findall(r'"([^"\n]*[一-鿿][^"\n]*)"', source):
            used.update(literal)
    pixels = (folder / "font_atlas.rgba").read_bytes()
    require(len(pixels) == 512 * 1024 * 4, "invalid atlas size")
    header = (folder / "font_atlas.h").read_text(encoding="utf-8")
    glyphs = []
    for cp, x, y in re.findall(r"\{0x([A-F0-9]+), (\d+), (\d+), 14, 14,", header):
        char = chr(int(cp, 16))
        glyphs.append(char)
        offset = (int(y) * 512 + int(x)) * 4
        if not char.isspace():
            require(any(pixels[offset + row * 2048 + col * 4]
                        for row in range(14) for col in range(14)), f"blank glyph {char}")
    require(glyphs == sorted(set(glyphs)), "glyph table must be sorted and unique")
    require(not used.difference(glyphs), f"missing glyphs {used.difference(glyphs)}")
    if game.startswith("zelda-adventures-"):
        require(324 <= ends.get("voice9", 0) <= 329.6, "incomplete PAL tutorial")
        # The PAL introduction and shrine cutscenes share one physical
        # audio channel. Each clip has its own zero-based subtitle clock.
        clip_counts = (14, 4, 3, 4, 3, 6, 4, 3, 8)
        cues = [line.split(None, 3) for line in lines(folder / "subtitles.txt")]
        keys = Counter(cue[0] for cue in cues)
        marker = "（斯瓦西里语）"
        # 15 unresolved fragments (13 unique); marker is a legacy label, not proof of language.
        require(len(cues) == 987, "ZA final edge38 subtitle count")
        tagged = Counter(ch for ch, _, _, text in cues if text.startswith(marker))
        require(tagged == {"voice1": 11, "voice6": 2, "voice7": 2},
                f"check unresolved-language markers: {tagged}")
        require(all("用另一种语言说话" not in text and "阿姆祖里" not in text
                    for _, _, _, text in cues), "unrevised coastal dialogue")
        for clip, expected in enumerate(clip_counts, 10):
            require(keys[f"voice{clip}"] == expected, f"incomplete PAL clip {clip}")
        require(ui.get("Forest of Ogham") == "欧甘森林", "forest sign")
        require((folder / "za_menu_zh.rgba").stat().st_size == 640 * 480 * 4, "PAL menu size")
    if game.startswith(("link-", "zelda-wand-")):
        # Mirror the 300-sector gap used by cdfm.c. The remaining group has music only.
        previous, expected = -301, 1
        groups = Counter()
        for sector, (ordinal,) in enumerate(struct.iter_unpack("<I", (folder / "voice_map.bin").read_bytes())):
            if not ordinal:
                continue
            require(ordinal == expected, f"voice index at sector {sector}")
            if sector - previous > 300:
                group = f"voice:{sector}"
            groups[group] += 1
            previous, expected = sector, expected + 1
        music = "voice:76500" if game.startswith("link-") else "voice:88500"
        # Help and the two disc warnings are in the data file. The selected
        # mono channel advances by 16/75 second per sector, just like 4032/18900.
        help_sectors = (
            (16, 23, 17, 17, 11, 19, 15, 15, 17, 8, 17, 12, 34, 21, 19, 22, 26, 21, 20, 19, 19, 21, 23, 25, 14, 25, 27)
            if game.startswith("link-") else
            (15, 16, 14, 12, 9, 12, 16, 13, 12, 6, 12, 9, 31, 18, 14, 21, 22, 16, 17, 18, 17, 17, 21, 22, 16, 27, 24)
        )
        for clip, sectors in enumerate(help_sectors):
            key = f"help:{clip}"
            groups[key] = sectors
            require(ends.get(key, 0) >= sectors * 16 / 75 - 0.12, f"incomplete {key}")
        require(set(groups) == set(ends) | {music} and music not in ends, "voice groups")
        for key, end in ends.items():
            require(end <= groups[key] * 4032 / 18900 + 0.01, f"overrun {key}")
    print(f"{game}: {count} subtitles, {len(ui)} UI entries, {len(glyphs)} glyphs")


def bps_number(data):
    value, shift = 0, 1
    for byte in data:
        value += (byte & 127) * shift
        if byte & 128:
            return value
        shift <<= 7
        value += shift
    raise ValueError("truncated BPS integer")


def check_dx_font():
    folder = ROOT.parents[1] / "intermediates/gb-gbc-demake/tools"
    def load(name):
        return json.loads((folder / name).read_text(encoding="utf-8"))

    chars = load("cjk_charset.json")["charset"]
    index = load("cjk_index.json")
    require(len(chars) == len(index) and all(index[c] == i for i, c in enumerate(chars)),
            "DX index mismatch")
    for table in ("zh_all.json", "zh_extra.json", "ui_labels.json"):
        for text in load(table).values():
            for ch in text:
                require(ch.isspace() or ch in index, f"DX missing {ch!r} in {table}")
    # Fusion Pixel's missing glyph is a nonempty 12x12 hollow square.
    missing = bytes.fromhex("fff0" + "8010" * 10 + "fff0")
    for bank, start in enumerate(range(0, len(chars), 512)):
        data = (folder / f"cjk_font_{bank}.c").read_text(encoding="utf-8")
        glyphs = [bytes(int(x, 16) for x in re.findall(r"0x([0-9A-F]{2})", row))
                  for row in data.splitlines() if row.startswith("0x")]
        group = chars[start:start + 512]
        require(len(glyphs) == len(group), f"DX bank {bank} size")
        for ch, glyph in zip(group, glyphs):
            require(len(glyph) == 24, f"DX malformed {ch!r}")
            if not ch.isspace():
                require(any(glyph) and glyph != missing, f"DX placeholder {ch!r}")
    print(f"DX: {len(chars)} glyphs verified")


def check_deltas():
    folder = ROOT.parent / "fan-remakes"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    files = [(folder / p["patch"], p["patch_sha256"]) for p in manifest["patches"]]
    files += [(folder / "ZAR_Localization" / p["relpath"], p["sha256"])
              for p in manifest["zar_localization_files"]]
    for path, digest in files:
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, str(path))
    print(f"GameMaker: {len(files)} files verified")
    for suffix in ("", "_DMG"):
        path = ROOT.parent / "gb-gbc-demake" / f"Zeldas_Adventure_DX_v2.2.0_CN{suffix}_fixed.bps"
        patch = path.read_bytes()
        require(patch[:4] == b"BPS1", path.name)
        data = iter(patch[4:-12])
        require(bps_number(data) == bps_number(data) == 2097152, "BPS source/target size")
        require(zlib.crc32(patch[:-4]) == int.from_bytes(patch[-4:], "little"), "BPS checksum")
        manifest = json.loads((path.parent / "latest_manifest_20261230.json").read_text(encoding="utf-8"))
        row = next(p for p in manifest if p["patch"] == path.name)
        require(hashlib.sha256(patch).hexdigest() == row["patch_sha256"], "BPS manifest hash")
        print(f"{path.name}: header, CRC and SHA-256 verified")


def check_maps():
    folder = ROOT / "map-bilingual"
    rows = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    require(len(rows) == 4, "expected Link/Wand apply/undo pairs")
    for row in rows:
        f = folder / f"{row['game']}-map-{row['direction']}.xdelta"
        require(f.stat().st_size == row["patch_size"] and
                hashlib.sha256(f.read_bytes()).hexdigest() == row["patch_sha256"], str(f))
    print("Link/Wand: four map-only xdelta files verified")


if __name__ == "__main__":
    require((ROOT / "gpu_preference.h").is_file(), "missing shared DXGI selector")
    for name in BASES.values():
        check_static(name)
    check_dx_font()
    check_deltas()
    check_maps()
