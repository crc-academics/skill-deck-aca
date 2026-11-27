#!/usr/bin/env python3
"""Deterministic CRC template selection and manifest-contract checks.

This module is local policy only. It does not read Google credentials or mutate
presentations. Native geometry remains authoritative in the fresh readback.
"""

import re


PLACEHOLDERS = {
    "judul slide",
    "judul teks",
    "judul pointer",
    "title",
    "subtitle",
    "text",
    "image",
    "sebuah mentari yang paras eloknya tersohor",
}

ROLES = {"cover", "agenda", "divider", "content", "closing"}
THEMES = {"native-core", "blue", "green", "orange", "pink", "purple"}
BODY_DENSITIES = {"none", "short", "long"}


def normalize(value):
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def theme_family(index):
    """Return the user-facing theme family for a master slide index."""
    if 16 <= index <= 31:
        return "blue"
    if 32 <= index <= 36:
        return "green"
    if 37 <= index <= 41:
        return "orange"
    if 42 <= index <= 46:
        return "pink"
    if 47 <= index <= 51:
        return "purple"
    return "native-core"


def layout_family(index, role=None):
    """Map the curated master index to a stable selection family."""
    if index == 1:
        return "cover-compact"
    if index == 2:
        return "cover-title-subtitle"
    if index in {53, 54}:
        return "divider"
    if index == 56:
        return "agenda"
    if index in {9, 19, 24, 26, 35, 40, 45, 50}:
        return "one-image"
    if index in {10, 20, 25, 27, 36, 41, 46, 51}:
        return "two-images"
    if index in {11, 12, 28, 29, 30, 31}:
        return "split-panel"
    if index in {5, 6, 7, 8, 13, 14, 15, 16, 17, 18, 21, 22, 23,
                 32, 33, 34, 37, 38, 39, 42, 43, 44, 47, 48, 49}:
        return "text-content"
    if role == "closing" and index in {53, 54}:
        return "divider"
    return "review-required"


def themed_candidates(family, theme):
    """Return curated indices in deterministic order for a family/theme pair."""
    families = {
        "cover-compact": [1],
        "cover-title-subtitle": [2],
        "divider": [53, 54],
        "agenda": [56],
        "one-image": {
            "native-core": [9], "blue": [19, 24, 26],
            "green": [35], "orange": [40], "pink": [45], "purple": [50],
        },
        "two-images": {
            "native-core": [10], "blue": [20, 25, 27],
            "green": [36], "orange": [41], "pink": [46], "purple": [51],
        },
        "split-panel": {
            "native-core": [11, 12],
            "blue": [28, 29, 30, 31],
        },
        "text-content": {
            "native-core": [5, 6, 7, 8, 13, 14, 15],
            "blue": [16, 17, 18, 21, 22, 23], "green": [32, 33, 34],
            "orange": [37, 38, 39], "pink": [42, 43, 44],
            "purple": [47, 48, 49],
        },
    }
    value = families.get(family)
    if isinstance(value, dict):
        return list(value.get(theme, value["native-core"]))
    return list(value or [])


def choose_layout(profile):
    """Choose a family and ordered candidates from a content profile.

    The profile is intentionally small so a brief can be converted to it before
    any native mutation. Callers still inspect the chosen exemplar's live slots.
    """
    role = profile.get("role", "content")
    if role == "cover":
        family = "cover-title-subtitle" if profile.get("hasSubtitle") else "cover-compact"
    elif role == "agenda":
        family = "agenda"
    elif role in {"divider", "closing"}:
        family = "divider"
    elif profile.get("imageCount", 0) >= 2 and profile.get("bodyDensity") != "long":
        family = "two-images"
    elif profile.get("imageCount", 0) == 1:
        family = "one-image"
    elif profile.get("splitPanel") or profile.get("imageOnRight"):
        family = "split-panel"
    else:
        family = "text-content"
    theme = profile.get("themeFamily", "native-core")
    if theme not in THEMES:
        raise ValueError(f"Unknown theme family: {theme}")
    return {"family": family, "candidates": themed_candidates(family, theme)}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_manifest_contract(manifest, catalog_slides, *, require_keys=True,
                              reject_placeholders=True, require_body_mapping=True):
    """Reject a manifest that cannot support deterministic layout/media QA.

    Native compilation requires a short deterministic ``key`` for every page.
    Browser evidence manifests may identify a page with its resulting
    ``slideId`` instead, so the latter is accepted as a read-only fallback.
    Placeholder/body checks can be deferred in that path so the browser gate
    can report the affected slide and object rather than hiding it behind a
    generic contract error.
    """
    _require(isinstance(manifest.get("slides"), list) and manifest["slides"],
             "Manifest needs at least one authored slide")
    catalog_by_id = {s["slideId"]: s for s in catalog_slides}
    seen_keys = set()
    for spec in manifest["slides"]:
        key = spec.get("key") or (spec.get("slideId") if not require_keys else None)
        _require(isinstance(key, str) and key and key not in seen_keys,
                 "Manifest keys must be unique")
        seen_keys.add(key)
        role = spec.get("role")
        _require(role in ROLES, f"Invalid narrative role: {role}")
        editorial_title = spec.get("editorialTitle")
        _require(isinstance(editorial_title, str) and editorial_title.strip() and
                 (not reject_placeholders or normalize(editorial_title) not in PLACEHOLDERS),
                 f"Missing editorial title: {key}")
        _require(isinstance(spec.get("layoutReason"), str) and spec["layoutReason"].strip(),
                 f"Missing layout reason: {key}")
        source_id = spec.get("sourceSlideId")
        _require(source_id in catalog_by_id, f"Unknown source slide ID: {source_id}")
        catalog = catalog_by_id[source_id]
        index = catalog["index"]
        family = spec.get("layoutFamily")
        _require(family == layout_family(index, role),
                 f"Layout family mismatch for {key}: expected {layout_family(index, role)}")
        theme = spec.get("themeFamily")
        _require(theme in THEMES, f"Invalid theme family for {key}: {theme}")
        _require(theme == theme_family(index),
                 f"Theme family mismatch for {key}: expected {theme_family(index)}")
        profile = spec.get("contentProfile")
        _require(isinstance(profile, dict), f"Missing content profile: {key}")
        _require(profile.get("bodyDensity") in BODY_DENSITIES,
                 f"Invalid body density: {key}")
        _require(isinstance(profile.get("pointCount"), int) and profile["pointCount"] >= 0,
                 f"Invalid point count: {key}")
        _require(isinstance(profile.get("imageCount"), int) and profile["imageCount"] >= 0,
                 f"Invalid image count: {key}")
        media = spec.get("media", {})
        media_slots = spec.get("mediaSlots", {})
        _require(isinstance(media, dict) and isinstance(media_slots, dict),
                 f"Media and mediaSlots must be objects: {key}")
        _require(set(media) == set(media_slots),
                 f"Every authored media item needs one native slot decision: {key}")
        _require(profile["imageCount"] == len(media),
                 f"Media count does not match content profile: {key}")
        if family == "one-image":
            _require(profile["imageCount"] == 1,
                     f"One-image layout requires exactly one authored media item: {key}")
        if family == "two-images":
            _require(profile["imageCount"] == 2,
                     f"Two-image layout requires exactly two authored media items: {key}")
        text = spec.get("text", {})
        _require(isinstance(text, dict), f"Text mapping must be an object: {key}")
        _require(not set(text) & set(media), f"A slot cannot be both text and media: {key}")
        for oid, action in text.items():
            if isinstance(action, dict):
                value = action.get("text")
                if value is None and isinstance(action.get("segments"), list):
                    value = " ".join(action["segments"])
            else:
                value = action
            if reject_placeholders:
                _require(normalize(value) not in PLACEHOLDERS and
                         "sebuah mentari yang paras eloknya tersohor" not in normalize(value),
                         f"Placeholder/sample text is not authored content: {key}/{oid}")
        if role == "content":
            body_ids = spec.get("bodyObjectIds", [])
            _require(isinstance(body_ids, list) and len(body_ids) == len(set(body_ids)),
                     f"Content body slots must be a unique list: {key}")
            if require_body_mapping:
                _require(body_ids and set(body_ids) <= set(text),
                         f"Content slide needs mapped body slots / Unmapped source text: {key}")
        for oid, slot in media_slots.items():
            _require(isinstance(slot, dict) and isinstance(slot.get("slotRole"), str)
                     and slot["slotRole"].strip(),
                     f"Media slot needs slotRole: {key}/{oid}")
            _require(slot.get("fit") == "contain",
                     f"Media slot must explicitly use contain fitting: {key}/{oid}")
    return []
