#!/usr/bin/env python3
"""Build the ZAR v0.1.4 Simplified Chinese localization on an isolated copy.

Inputs are the user's extracted v0.1.4 release, translation drafts, the uploaded
GB dictionary, and reviewed CDI transcript alignments. It never writes to orig/.
"""
from __future__ import annotations
import collections
import json
import re
import shutil
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "orig" / "ZAR_v0.1.4"
BUILD = ROOT / "build" / "ZAR_CN"
TR = ROOT / "build" / "translations"
GB_FILE = ROOT / "refs" / "DX_CN_unar" / "Zeldas_Adventure_DX_CN_汉化包" / "译文" / "zh_all.json"
CDI_REVIEW = TR / "cdi_matches_reviewed.json"

# These five were in a preliminary path-alignment accept list, but a strict
# source-line review found partial, composite, or mismatched content. Keep the
# original candidate in the audit; do not write it to the game strings.
MANUAL_CDI_REJECTS = {
    "Subtitles.Dialogue.PlainOfAndor.MobilinsHeadInn.LotharTheInnKeeper.Intro.Line02":
        "partial: Chinese omits the offered cup of Andor cider",
    "Subtitles.Dialogue.PlainOfAndor.MobilinsHeadInn.LotharTheInnKeeper.PurchaseCalmSpell.Line03":
        "composite: Chinese adds content not present in this English line",
    "Subtitles.Dialogue.ShrineOfEarth.YellowSardak.ShesComing.Line01":
        "name mismatch: English says Llort, candidate says Zelda",
    "Subtitles.Dialogue.GreatWimbich.Alice.PeculiarLittleTown.Line03":
        "composite: candidate adds the next line's market-square content",
    "Subtitles.Dialogue.GreatWimbich.Alice.NothingMoreToSay.Line02":
        "mismatch: candidate means 'come visit me again', not this English line",
}

TOKEN_RE = re.compile(
    r"(?:\\[A-Za-z]{1,3}|%[0-9]*\$?[bcdeEfgGosuxX]|"
    r"\{[^{}]+\}|\[[A-Za-z0-9_]+\]|<[^>]+>|\$[A-Za-z_][A-Za-z0-9_]*)"
)


def read_jsonc(path: Path) -> Any:
    """Parse JSON with // comments, ignoring comment markers inside strings."""
    text = path.read_text(encoding="utf-8-sig")
    out: list[str] = []
    in_string = escaped = False
    i = 0
    while i < len(text):
        ch = text[i]
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
        elif ch == '"':
            in_string = True
            out.append(ch)
            i += 1
        elif text.startswith("//", i):
            while i < len(text) and text[i] not in "\r\n":
                i += 1
        else:
            out.append(ch)
            i += 1
    return json.loads("".join(out))


def deep_merge(dst: dict[str, Any], src: dict[str, Any]) -> None:
    for key, value in src.items():
        if isinstance(value, dict) and isinstance(dst.get(key), dict):
            deep_merge(dst[key], value)
        else:
            dst[key] = value


def flatten(d: dict[str, Any], prefix: tuple[str, ...] = ()) -> Iterable[tuple[tuple[str, ...], Any]]:
    for key, value in d.items():
        path = prefix + (key,)
        if isinstance(value, dict):
            yield from flatten(value, path)
        else:
            yield path, value


def get_path(d: dict[str, Any], path: tuple[str, ...]) -> Any:
    value: Any = d
    for part in path:
        value = value[part]
    return value


def set_path(d: dict[str, Any], path: tuple[str, ...], value: Any) -> None:
    node = d
    for part in path[:-1]:
        node = node[part]
    node[path[-1]] = value


def path_text(path: tuple[str, ...]) -> str:
    return ".".join(path)


def normalize_english(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.casefold())


def iter_string_leaves(obj: dict[str, Any]) -> Iterable[tuple[tuple[str, ...], str]]:
    for path, value in flatten(obj):
        if isinstance(value, str) and path[0] != "Meta":
            yield path, value


def main() -> None:
    strings_path = ORIG / "Localization" / "StringsEN.json"
    available_path = ORIG / "Localization" / "AvailableLanguages.json"
    original = read_jsonc(strings_path)
    target = json.loads(json.dumps(original, ensure_ascii=False))

    # Merge the human-created translations into the exact v0.1.4 key structure.
    ui_cutscenes = read_jsonc(TR / "ui_cutscenes.json")
    dialogue_a = read_jsonc(TR / "dialogue_a.json")
    dialogue_b = read_jsonc(TR / "dialogue_b.json")
    for part in (ui_cutscenes, dialogue_a, dialogue_b):
        if "Subtitles" not in part and ("Cutscenes" in part or "Dialogue" in part):
            part = {"Subtitles": part}
        deep_merge(target, part)

    # Strictly reviewed CDI transcript-to-line mappings.
    review = json.loads(CDI_REVIEW.read_text(encoding="utf-8"))
    cdi_candidates = dict(review.get("accepted", {}))
    cdi_accepted = {p: v for p, v in cdi_candidates.items() if p not in MANUAL_CDI_REJECTS}
    cdi_rejected = dict(review.get("rejected", {}))
    cdi_rejected.update({p: f"manual strict review: {why}" for p, why in MANUAL_CDI_REJECTS.items()})

    # The GB archive has English keys. Use only a unique normalized English-key
    # match; collisions are left to the translated draft and recorded for review.
    gb_raw = json.loads(GB_FILE.read_text(encoding="utf-8-sig"))
    gb_index: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    for en, zh in gb_raw.items():
        if isinstance(en, str) and isinstance(zh, str):
            gb_index[normalize_english(en)].append((en, zh))

    gb_matches: dict[str, str] = {}
    gb_ambiguous: list[dict[str, Any]] = []
    strict_gb = 0
    for path, en in iter_string_leaves(original):
        if en in gb_raw:
            strict_gb += 1
        matches = gb_index.get(normalize_english(en), [])
        if len(matches) == 1:
            gb_matches[path_text(path)] = matches[0][1]
        elif len(matches) > 1:
            gb_ambiguous.append({"path": path_text(path), "english": en, "candidate_count": len(matches)})

    # Apply CDI first. Where both sources map the same line, preserve CDI's
    # original-game wording; otherwise use the unique GB English-key match.
    for path, zh in cdi_accepted.items():
        set_path(target, tuple(path.split(".")), zh)
    for full_path, zh in gb_matches.items():
        if full_path not in cdi_accepted:
            set_path(target, tuple(full_path.split(".")), zh)

    # Localized metadata lives in the strings file as well as in the language list.
    meta = target.get("Meta", {})
    for key in list(meta):
        low = key.casefold()
        if "native" in low:
            meta[key] = "简体中文"
        elif "local" in low:
            meta[key] = "简体中文"

    # Build a new language entry at index 0 so a fresh ZAR profile defaults to
    # Simplified Chinese; keep English and every existing language selectable.
    avail = read_jsonc(available_path)
    languages = avail["Languages"]
    existing = next((x for x in languages if x.get("StringsFile") == "StringsCN.json"), None)
    cn_entry = {
        "LanguageNameNative": "简体中文",
        "LanguageNameLocal": "简体中文",
        "StringsFile": "StringsCN.json",
        "SpritesFolder": "SpritesCN",
    }
    flag_keys = sorted({k for lang in languages for k in lang if k.startswith("UseSmallerFont_")})
    cn_entry.update({k: "false" for k in flag_keys})
    if existing is None:
        languages.insert(0, cn_entry)
    else:
        existing.clear()
        existing.update(cn_entry)
        languages.remove(existing)
        languages.insert(0, existing)

    loc = BUILD / "Localization"
    loc.mkdir(parents=True, exist_ok=True)
    (loc / "StringsCN.json").write_text(
        json.dumps(target, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (loc / "AvailableLanguages.json").write_text(
        json.dumps(avail, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Seed the Chinese tree from English, but never overwrite localized assets
    # already present there when this script is rerun.
    sprites_en = loc / "SpritesEN"
    sprites_cn = loc / "SpritesCN"
    if not sprites_en.exists():
        shutil.copytree(ORIG / "Localization" / "SpritesEN", sprites_en)
    if not sprites_cn.exists():
        shutil.copytree(sprites_en, sprites_cn)
    else:
        for source_asset in sprites_en.rglob("*"):
            relative = source_asset.relative_to(sprites_en)
            target_asset = sprites_cn / relative
            if source_asset.is_dir():
                target_asset.mkdir(parents=True, exist_ok=True)
            elif not target_asset.exists():
                target_asset.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source_asset, target_asset)

    source_strings = {path_text(p): s for p, s in iter_string_leaves(original)}
    target_strings = {path_text(p): s for p, s in iter_string_leaves(target)}
    source_keys = set(source_strings)
    target_keys = set(target_strings)
    missing_keys = sorted(source_keys - target_keys)
    extra_keys = sorted(target_keys - source_keys)
    missing_or_empty = [p for p in source_strings if not isinstance(target_strings.get(p), str) or not target_strings[p].strip()]
    same_as_english = [p for p, en in source_strings.items() if target_strings.get(p) == en]
    source_tokens = {p: collections.Counter(TOKEN_RE.findall(s)) for p, s in source_strings.items()}
    target_tokens = {p: collections.Counter(TOKEN_RE.findall(s)) for p, s in target_strings.items()}
    token_mismatches = [
        {"path": p, "source": dict(source_tokens[p]), "target": dict(target_tokens.get(p, {}))}
        for p in source_strings if source_tokens[p] != target_tokens.get(p, collections.Counter())
    ]
    cdi_gb_overlap = sorted(set(cdi_accepted) & set(gb_matches))
    # All direct candidates are subtitle paths; retain counts by exact category.
    path_categories = collections.Counter(p.split(".")[1] for p in source_strings)
    direct_by_category = collections.Counter(
        p.split(".")[1] for p in (set(cdi_accepted) | set(gb_matches))
    )
    high_level_categories = collections.Counter(
        (p.split(".")[1] if p.startswith("Subtitles.") else "UI")
        for p in source_strings
    )
    audit = {
        "target_release": "Zelda's Adventure Remastered v0.1.4",
        "target_build": str(BUILD),
        "source_translatable_strings": len(source_strings),
        "source_categories": dict(path_categories),
        "source_high_level_categories": dict(high_level_categories),
        "keys_exactly_match_source": not missing_keys and not extra_keys,
        "missing_source_keys": missing_keys,
        "extra_target_keys": extra_keys,
        "complete_nonempty_strings": len(source_strings) - len(missing_or_empty),
        "missing_or_empty_paths": missing_or_empty,
        "unchanged_english_paths": same_as_english,
        "gb_exact_english_key_matches": strict_gb,
        "gb_unique_normalized_english_key_matches": len(gb_matches),
        "gb_ambiguous_normalized_keys": gb_ambiguous,
        "cdi_candidate_paths_reviewed": len(cdi_candidates) + len(review.get("rejected", {})),
        "cdi_high_confidence_accepted": len(cdi_accepted),
        "cdi_rejected_or_unmatched_total": 416 - len(cdi_accepted),
        "cdi_rejected_candidates": cdi_rejected,
        "cdi_gb_overlap": len(cdi_gb_overlap),
        "direct_reuse_unique_paths": len(set(cdi_accepted) | set(gb_matches)),
        "direct_reuse_by_category": dict(direct_by_category),
        "non_direct_source_alignment_paths": len(source_strings) - len(set(cdi_accepted) | set(gb_matches)),
        "source_placeholder_control_tokens": sum(sum(c.values()) for c in source_tokens.values()),
        "target_placeholder_control_tokens": sum(sum(c.values()) for c in target_tokens.values()),
        "placeholder_control_token_mismatches": token_mismatches,
        "validation": "PASS" if not missing_or_empty and not token_mismatches and not missing_keys and not extra_keys else "FAIL",
    }
    (ROOT / "build" / "metadata").mkdir(parents=True, exist_ok=True)
    (ROOT / "build" / "metadata" / "translation_validation.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    final_cdi = {
        "accepted": cdi_accepted,
        "rejected": cdi_rejected,
        "counts": {
            "candidate_paths": len(cdi_candidates) + len(review.get("rejected", {})),
            "accepted": len(cdi_accepted),
            "rejected": len(cdi_rejected),
            "remaining_without_confident_CDI_alignment": 416 - len(cdi_accepted),
        },
    }
    (TR / "cdi_matches_final.json").write_text(
        json.dumps(final_cdi, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(json.dumps({
        "StringsCN": str(loc / "StringsCN.json"),
        "AvailableLanguages": str(loc / "AvailableLanguages.json"),
        "SpritesCN": str(sprites_cn),
        "source_strings": len(source_strings),
        "GB_exact": strict_gb,
        "GB_normalized": len(gb_matches),
        "CDI_accepted": len(cdi_accepted),
        "direct_union": audit["direct_reuse_unique_paths"],
        "remaining_non_direct": audit["non_direct_source_alignment_paths"],
        "missing_or_empty": len(missing_or_empty),
        "missing_keys": len(missing_keys),
        "extra_keys": len(extra_keys),
        "token_mismatches": len(token_mismatches),
        "validation": audit["validation"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
