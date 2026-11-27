#!/usr/bin/env python3
"""Reject unsafe deck-wide replacements and incomplete browser-authored decks."""

import argparse
import hashlib
import json
from pathlib import Path

from layout_policy import PLACEHOLDERS, normalize, validate_manifest_contract


def fingerprint(page):
    return hashlib.sha256(json.dumps(page, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def unique_slides(snapshot):
    slides = snapshot["slides"]
    ids = [s["slideId"] for s in slides]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Slide inventory is empty or contains duplicate IDs")
    if snapshot.get("slideCount") != len(ids):
        raise ValueError("Inventory is partial: count differs from captured slide IDs")
    return slides


def replacement_preflight(inventory, slide_id, find):
    slides = unique_slides(inventory)
    term = normalize(find)
    if not term or "\n" in find or "\r" in find:
        raise ValueError("Use one nonempty single-paragraph literal search")
    matches = [(s["slideId"], normalize(s["text"]).count(term)) for s in slides]
    count = sum(n for _, n in matches)
    errors = []
    if count != 1:
        errors.append(f"Deck-wide search matches {count} times; expected exactly one")
    if not any(sid == slide_id and n == 1 for sid, n in matches):
        errors.append("The unique match is not on the intended slide")
    return errors


def inventory_check(inventory, expected_count):
    slides = unique_slides(inventory)
    if not isinstance(expected_count, int) or expected_count < 1:
        raise ValueError("A positive expected slide count is required")
    return [] if len(slides) == expected_count else [f"Expected {expected_count} slides, found {len(slides)}"]


def batch_changes(before, after, editable):
    b = {s["slideId"]: s for s in unique_slides(before)}
    a = {s["slideId"]: s for s in unique_slides(after)}
    errors = []
    if not before.get("presentationId") or before.get("presentationId") != after.get("presentationId"):
        errors.append("Different presentation IDs")
    if not editable or not set(editable) <= b.keys():
        errors.append("Editable slide IDs are missing or unknown")
    if list(b) != list(a):
        errors.append("Slide count/order changed during text population")
    for sid in b.keys() & a.keys() - set(editable):
        if b[sid] != a[sid]:
            errors.append(f"Untargeted slide changed: {sid}")
    return errors


def complete(manifest, readback, visual, base):
    # Browser completion uses a compact manifest, but it must still carry the
    # same narrative/layout/media contract as the native compiler.
    try:
        catalog_path = Path(__file__).resolve().parent.parent / "references" / "template-catalog.json"
        validate_manifest_contract(
            manifest,
            json.loads(catalog_path.read_text())["slides"],
            require_keys=False,
            reject_placeholders=False,
            require_body_mapping=False,
        )
    except (ValueError, KeyError, TypeError, OSError) as exc:
        return [f"Manifest contract failed: {exc}"]
    actual = unique_slides(readback)
    intended = unique_slides(manifest)
    errors = []
    pid = manifest["presentationId"]
    if pid == "1FnQF3C46etGbUb-cV6eZ8hOod-HwTsdD5hH2haP-g4A":
        errors.append("Master cannot be a completed output")
    if readback.get("presentationId") != pid or visual.get("presentationId") != pid:
        errors.append("Presentation IDs do not match")
    if readback.get("title") != manifest.get("title") or not manifest.get("title"):
        errors.append("Deck title differs from intended title")
    if readback.get("persistedAfterReload") is not True:
        errors.append("No saved readback after reload")
    if [s["slideId"] for s in intended] != [s["slideId"] for s in actual]:
        errors.append(f"Slide count/order differs: expected {len(intended)}, found {len(actual)}")
    pages = {s["slideId"]: s for s in actual}
    reviews = visual.get("pages", [])
    review_ids = [r["slideId"] for r in reviews]
    if len(set(review_ids)) != len(review_ids):
        errors.append("Duplicate visual review IDs")
    if set(review_ids) != set(pages):
        errors.append("Visual review does not cover every actual slide exactly once")
    review_map = {r["slideId"]: r for r in reviews}
    for spec in intended:
        sid = spec["slideId"]
        page = pages.get(sid)
        if not page:
            errors.append(f"Missing slide: {sid}")
            continue
        expected = spec["text"]
        actual_text = page.get("text", {})
        object_ids = page.get("objectIds", [])
        if not object_ids or len(object_ids) != len(set(object_ids)) or not set(actual_text) <= set(object_ids):
            errors.append(f"Native object inventory invalid: {sid}")
        if not expected or any(not isinstance(v, str) for v in expected.values()):
            raise ValueError("Manifest must map every text slot to a string")
        editorial_title = normalize(spec["editorialTitle"])
        title_object_ids = [oid for oid, value in expected.items() if normalize(value) == editorial_title]
        if len(title_object_ids) != 1:
            errors.append(f"Editorial title must map to exactly one text object: {sid}")
        for oid, value in expected.items():
            if oid not in object_ids or actual_text.get(oid, "") != value:
                errors.append(f"Text mismatch: {sid}/{oid}")
            if normalize(value) in PLACEHOLDERS:
                errors.append(f"Placeholder/sample text remains: {sid}/{oid}")
        if set(actual_text) - set(expected):
            errors.append(f"Unmapped text objects: {sid}")
        body_ids = spec.get("bodyObjectIds", [])
        if spec.get("role") == "content" and not body_ids:
            errors.append(f"Content slide has no mapped body: {sid}")
        for oid in body_ids:
            value = normalize(expected.get(oid, ""))
            if not value or value.casefold() in {"text", "image", "judul teks", "judul slide", "judul pointer"} or "Sebuah Mentari" in value:
                errors.append(f"Missing authored body: {sid}/{oid}")
        if page.get("layoutCheckPassed") is not True:
            errors.append(f"Source geometry/font/media check missing or failed: {sid}")
        if page.get("boundsCheckPassed") is not True:
            errors.append(f"Text bounds/overflow check missing or failed: {sid}")
        r = review_map.get(sid, {})
        if r.get("passed") is not True or not r.get("reviewer") or r.get("pageSha256") != fingerprint(page):
            errors.append(f"Visual review missing, failed, or stale: {sid}")
            continue
        screenshot = base / r.get("screenshot", "")
        if not screenshot.is_file():
            errors.append(f"Screenshot missing: {sid}")
            continue
        data = screenshot.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or hashlib.sha256(data).hexdigest() != r.get("screenshotSha256"):
            errors.append(f"Screenshot invalid or changed: {sid}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["inventory", "replacement", "batch", "complete"])
    for name in ["inventory", "before", "after", "manifest", "readback", "visual"]:
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--slide-id", action="append", default=[])
    parser.add_argument("--find")
    parser.add_argument("--expected-count", type=int)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    def read(name):
        path = getattr(args, name)
        if path is None:
            raise ValueError(f"--{name} is required")
        return json.loads(path.read_text())

    try:
        if args.stage == "inventory":
            errors = inventory_check(read("inventory"), args.expected_count)
        elif args.stage == "replacement":
            if len(args.slide_id) != 1 or args.find is None:
                raise ValueError("Replacement requires one --slide-id and --find")
            errors = replacement_preflight(read("inventory"), args.slide_id[0], args.find)
        elif args.stage == "batch":
            errors = batch_changes(read("before"), read("after"), args.slide_id)
        else:
            errors = complete(read("manifest"), read("readback"), read("visual"), args.visual.parent)
        result = {"stage": args.stage, "passed": not errors, "errors": errors,
                  "scope": "Browser evidence gate; visual inspection is performed by the named reviewer"}
        code = int(bool(errors))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        result = {"stage": args.stage, "passed": False, "errors": [str(exc)]}
        code = 2
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"passed": result["passed"], "errorCount": len(result["errors"])}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
