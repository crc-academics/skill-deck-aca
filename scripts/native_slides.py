#!/usr/bin/env python3
"""Compile native-copy mutations and verify a Google Slides readback; no network IO."""

import argparse
import copy
import hashlib
import json
import math
import re
from pathlib import Path

from confirmation_gate import ConfirmationGateError, validate_gate
from layout_policy import validate_manifest_contract

MASTER = "1FnQF3C46etGbUb-cV6eZ8hOod-HwTsdD5hH2haP-g4A"
MIN_PT = 10.5


def require(ok, message):
    if not ok:
        raise ValueError(message)


def utf16(text):
    return len(text.encode("utf-16-le")) // 2


def plain(element):
    return "".join(r["textRun"]["content"] for r in
                   element.get("shape", {}).get("text", {}).get("textElements", [])
                   if "textRun" in r)


def walk(elements):
    for element in elements:
        yield element
        yield from walk(element.get("elementGroup", {}).get("children", []))


def stable(value):
    if isinstance(value, dict):
        return {k: stable(v) for k, v in value.items()
                if k not in {"contentUrl", "thumbnailUrl", "revisionId", "autofit"}}
    if isinstance(value, list):
        return [stable(v) for v in value]
    return value


def geometry(element):
    def pt(d):
        return d["magnitude"] * {"EMU": 1 / 12700, "PT": 1}[d["unit"]]
    size = element.get("size", {})
    t = element.get("transform", {"scaleX": 1, "scaleY": 1, "unit": "PT"})
    factor = {"EMU": 1 / 12700, "PT": 1}[t.get("unit", "EMU")]
    return {"sizePt": {k: pt(v) for k, v in size.items()},
            "transformPt": {**{k: t.get(k, 0) for k in ("scaleX", "scaleY", "shearX", "shearY")},
                            **{k: t.get(k, 0) * factor for k in ("translateX", "translateY")}}}


def signature(element):
    result = geometry(element)
    result.update({k: element[k] for k in ("title", "description") if k in element})
    for kind, properties in (("shape", "shapeProperties"), ("image", "imageProperties"),
                             ("video", "videoProperties"), ("line", "lineProperties")):
        if kind in element:
            result["kind"] = kind
            result[properties] = stable(element[kind].get(properties, {}))
    if "shape" in element:
        result["shapeType"] = element["shape"].get("shapeType")
    if "elementGroup" in element:
        result["kind"] = "group"
        result["childCount"] = len(element["elementGroup"].get("children", []))
    if "image" in element and element["image"].get("sourceUrl"):
        result["sourceUrl"] = element["image"]["sourceUrl"]
    return result


def style_runs(element):
    return [r for r in element.get("shape", {}).get("text", {}).get("textElements", [])
            if "textRun" in r]


def styles(element):
    return [r["textRun"].get("style", {}) for r in style_runs(element)
            if r["textRun"]["content"].strip()]


def effective_bounds(element):
    """Return the axis-aligned text bounds after the native transform.

    Google Slides stores a canonical shape size and applies the visible bounds
    through ``scaleX``/``scaleY``.  Checking only the canonical size is the
    exact mistake that let the Cutebot body text pass a 236 pt template size
    while the rendered box was roughly 103 pt high.
    """
    g = geometry(element)
    size = g["sizePt"]
    transform = g["transformPt"]
    return (abs(size.get("width", 0) * transform.get("scaleX", 1)),
            abs(size.get("height", 0) * transform.get("scaleY", 1)))


def estimate_text_lines(text, width_pt, font_size_pt):
    """Conservatively estimate wrapped lines without pretending to render fonts."""
    if width_pt <= 0 or font_size_pt <= 0:
        return 0
    # Poppins at normal weight is close to 0.52em on average.  The 0.92
    # multiplier reserves room for paragraph padding and bullet indents.
    chars_per_line = max(1, int((width_pt * 0.92) / (font_size_pt * 0.52)))
    lines = 0
    for paragraph in text.rstrip("\n").split("\n") or [""]:
        words = paragraph.split()
        if not words:
            lines += 1
            continue
        current = 0
        for word in words:
            length = len(word)
            if length > chars_per_line:
                if current:
                    lines += 1
                    current = 0
                full_lines, remainder = divmod(length, chars_per_line)
                lines += full_lines
                current = remainder
                continue
            if current and current + 1 + length > chars_per_line:
                lines += 1
                current = length
            else:
                current += length if not current else 1 + length
        lines += 1
    return lines


def require_text_fits(element, text, font_size_pt):
    """Reject likely clipping before any native mutation is sent.

    This is intentionally a conservative preflight, not a substitute for the
    required browser screenshot review.  It catches the common failure mode of
    filling a short template body with a long paragraph at the source font.
    """
    width_pt, height_pt = effective_bounds(element)
    lines = estimate_text_lines(text, width_pt, font_size_pt)
    line_height = font_size_pt * 1.2
    estimated_height = lines * line_height + 4
    require(estimated_height <= height_pt + 0.5,
            f"Estimated text overflow: {element['objectId']} needs ~{estimated_height:.1f}pt "
            f"inside {height_pt:.1f}pt ({lines} lines); shorten or split the page")


def paragraphs(element):
    return [{k: stable(v) for k, v in r["paragraphMarker"].items() if k != "listId"} for r in
            element.get("shape", {}).get("text", {}).get("textElements", [])
            if "paragraphMarker" in r]


def page_signature(page):
    slide = page.get("slideProperties", {})
    return stable({"pageProperties": page.get("pageProperties", {}),
                   "layoutObjectId": slide.get("layoutObjectId"),
                   "masterObjectId": slide.get("masterObjectId")})


def page_fingerprint(page):
    data = {"page": page_signature(page), "elements": [
        {"id": e["objectId"], "signature": signature(e), "text": plain(e),
         "styles": styles(e), "paragraphs": paragraphs(e)}
        for e in walk(page.get("pageElements", []))]}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def text_requests(element, new_id, action):
    runs = style_runs(element)
    old = plain(element)
    source_styles = styles(element)
    require(old, f"Empty native text slot: {element['objectId']}")
    require(source_styles, "Resolve inherited text styles before compiling")
    font = action.get("fontSizePt")
    sizes = [s.get("fontSize", {}).get("magnitude") for s in source_styles]
    require(all(isinstance(n, (int, float)) for n in sizes),
            "Resolve inherited font sizes before compiling")
    require(action.get("purpose") == "caption" or all(n >= MIN_PT for n in sizes),
            "Source text is too small for narrative content; choose a suitable exemplar")
    if font is not None:
        require(isinstance(font, (int, float)) and math.isfinite(font), "Invalid font size")
        require(font >= MIN_PT, f"Font below {MIN_PT}pt; split the content")
        require(all(n is not None and font <= n for n in sizes),
                "Only deliberate font reductions within the template are allowed")
    if "text" in action:
        require(isinstance(action["text"], str), "text must be a string")
        require(all(s == source_styles[0] for s in source_styles),
                "Mixed-style slot needs segments, one per original text run")
        p = paragraphs(element)
        require(not p or all(x == p[0] for x in p),
                "Mixed paragraph styles need segment-preserving edits")
        body = old.rstrip("\n")
        replacements = [(0, body, action["text"].rstrip("\n"), source_styles[0])]
    else:
        segments = action.get("segments")
        require(isinstance(segments, list) and len(segments) == len(runs),
                "segments must map every source text run, including final newlines")
        replacements = []
        for run, new in zip(runs, segments):
            original = run["textRun"]["content"]
            require(isinstance(new, str) and original.count("\n") == new.count("\n"),
                    "Segment edits must preserve paragraph boundaries")
            tail = len(original) - len(original.rstrip("\n"))
            require(not tail or new.endswith("\n" * tail), "Preserve terminal newlines")
            before = original[:-tail] if tail else original
            after = new[:-tail] if tail else new
            replacements.append((run.get("startIndex", 0), before, after,
                                 run["textRun"].get("style", {})))
    requests = []
    expected = old
    expected_runs = []
    for start, before, after, source_style in sorted(replacements, reverse=True):
        require(not re.search(r"[\x00-\x08\x0c-\x1f\ue000-\uf8ff]", after),
                "Text includes characters Google Slides would strip")
        require(not re.search(r"(?m)^\s*[•◦▪‣]\s", after),
                "Use native paragraph bullets, not typed bullet glyphs")
        if before != after:
            if after:
                requests.append({"insertText": {"objectId": new_id, "insertionIndex": start,
                                                "text": after}})
            if before:
                requests.append({"deleteText": {"objectId": new_id, "textRange": {
                    "type": "FIXED_RANGE", "startIndex": start + utf16(after),
                    "endIndex": start + utf16(after) + utf16(before)}}})
        style = {k: v for k, v in source_style.items() if v != {}}
        if font is not None:
            style["fontSize"] = {"magnitude": font, "unit": "PT"}
        if after and style:
            requests.append({"updateTextStyle": {"objectId": new_id, "textRange": {
                "type": "FIXED_RANGE", "startIndex": start, "endIndex": start + utf16(after)},
                "style": style, "fields": ",".join(sorted(style))}})
        raw = expected.encode("utf-16-le")
        expected = (raw[:start * 2] + after.encode("utf-16-le") +
                    raw[(start + utf16(before)) * 2:]).decode("utf-16-le")
        if after.strip():
            expected_runs.insert(0, style)
    effective_font = font if font is not None else min(sizes)
    require_text_fits(element, expected, effective_font)
    return requests, expected, expected_runs


def media_request(element, action, new_id, slide_id):
    require(action.get("type") in {"image", "youtube"}, "Media type must be image or youtube")
    width, height = action.get("width"), action.get("height")
    require(all(isinstance(n, (int, float)) and math.isfinite(n) and n > 0
                for n in (width, height)), "Media intrinsic width/height required")
    t = element.get("transform", {})
    require(not t.get("shearX") and not t.get("shearY"),
            "Rotated media slot needs a separately inspected native operation")
    unit = t.get("unit", "EMU")
    factor = {"EMU": 1 / 12700, "PT": 1}.get(unit)
    require(factor is not None, "Unknown transform unit")
    size = element.get("size", {})
    def pt(dimension):
        d = size[dimension]
        return d["magnitude"] * {"PT": 1, "EMU": 1 / 12700}[d["unit"]]
    w, h = pt("width") * t.get("scaleX", 1), pt("height") * t.get("scaleY", 1)
    require(w > 0 and h > 0, "Mirrored media slot requires explicit native fitting")
    scale = min(w / width, h / height)
    fit_w, fit_h = width * scale, height * scale
    props = {"pageObjectId": slide_id,
             "size": {"width": {"magnitude": fit_w, "unit": "PT"},
                      "height": {"magnitude": fit_h, "unit": "PT"}},
             "transform": {"scaleX": 1, "scaleY": 1,
                           "translateX": t.get("translateX", 0) * factor + (w - fit_w) / 2,
                           "translateY": t.get("translateY", 0) * factor + (h - fit_h) / 2,
                           "unit": "PT"}}
    if action["type"] == "image":
        require(isinstance(action.get("url"), str) and action["url"].startswith("https://"),
                "Media needs an accessible HTTPS URL; never upload without authorization")
        request = {"createImage": {"objectId": new_id, "url": action["url"],
                                   "elementProperties": props}}
    else:
        require(re.fullmatch(r"[A-Za-z0-9_-]{11}", action.get("youtubeId", "")),
                "Expected an 11-character YouTube video ID")
        request = {"createVideo": {"objectId": new_id, "source": "YOUTUBE",
                                   "id": action["youtubeId"], "elementProperties": props}}
    return request, props


def compile_deck(presentation, manifest):
    target = presentation.get("presentationId")
    require(target and target != MASTER, "Compile only against a verified copy, never the master")
    require(manifest.get("copyPresentationId") == target, "Copy presentation ID mismatch")
    require(manifest.get("sourcePresentationId") == MASTER, "Wrong CRC master")
    require(presentation.get("revisionId"), "Read an editable copy resource including revisionId")
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,18}", manifest.get("runId", "")), "Invalid runId")
    validate_gate(manifest.get("confirmationGate"))
    pages = {s["objectId"]: s for s in presentation["slides"]}
    catalog_path = Path(__file__).resolve().parent.parent / "references" / "template-catalog.json"
    catalog_data = json.loads(catalog_path.read_text())
    validate_manifest_contract(manifest, catalog_data["slides"])
    catalog = {s["slideId"]: s for s in catalog_data["slides"]}
    role_sources = {"cover": {"cover", "title"}, "divider": {"divider"},
                    "agenda": {"agenda"}, "closing": {"divider"},
                    "content": {"text-content", "one-image", "two-images", "split-panel", "agenda"}}
    existing = {x["objectId"] for s in pages.values() for x in [s, *walk(s.get("pageElements", []))]}
    duplicate, populate, checks = [], [], []
    keys = set()
    require(manifest.get("slides"), "No destination slides")
    for spec in manifest["slides"]:
        key = spec.get("key", "")
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,18}", key) and key not in keys, "Invalid/duplicate key")
        keys.add(key)
        source_id = spec.get("sourceSlideId")
        require(source_id in pages, f"Source slide not present in copy: {source_id}")
        require(spec.get("role") and spec.get("reason"), "Record narrative role and exemplar reason")
        require(source_id in catalog and catalog[source_id]["role"] in role_sources.get(spec["role"], set()),
                "Narrative role does not match the source exemplar; inspect the catalog")
        source = pages[source_id]
        elements = {e["objectId"]: e for e in walk(source.get("pageElements", []))}
        require(not any("table" in e or "sheetsChart" in e for e in elements.values()),
                "Native tables/charts require a specialized slot-preserving operation")
        ids = {oid: "crc_" + hashlib.sha256(
            f"{manifest['runId']}:{key}:{oid}".encode()).hexdigest()[:32]
               for oid in [source_id, *elements]}
        require(not (existing & set(ids.values())), "Run already exists; read back instead of reapplying")
        existing.update(ids.values())
        duplicate.append({"duplicateObject": {"objectId": source_id, "objectIds": ids}})
        text = spec.get("text", {})
        media = spec.get("media", {})
        review = spec.get("mediaReview", {})
        require(set(text) <= set(elements) and set(media) <= set(elements), "Unknown slot object ID")
        require(not (set(text) & set(media)), "Slot assigned both text and media")
        image_ids = {oid for oid, e in elements.items() if "image" in e or "video" in e}
        require(set(review) == image_ids, "Review every source image/video as keep or delete")
        require(all(v in {"keep", "delete"} for v in review.values()), "Invalid media review action")
        require(all(v == "keep" or spec.get("mediaReasons", {}).get(k)
                    for k, v in review.items()), "Explain each source-media deletion")
        texts = {}
        for oid, e in elements.items():
            if plain(e).strip():
                require(oid in text or oid in media, f"Unmapped source text: {oid}")
                if plain(e).strip().lower() == "image":
                    require(oid in media, "Fill native media placeholders or choose a text-first exemplar")
        for oid, action in text.items():
            require(plain(elements[oid]), f"Object is not a text slot: {oid}")
            ops, expected, expected_styles = text_requests(elements[oid], ids[oid], action)
            populate.extend(ops)
            source_sizes = [s.get("fontSize", {}).get("magnitude", MIN_PT)
                            for s in styles(elements[oid])]
            floor = (min([MIN_PT, *source_sizes]) if action.get("purpose") == "caption" else MIN_PT)
            p = paragraphs(elements[oid])
            profiles = ([p[0]] * max(1, expected.count("\n"))
                        if p and all(x == p[0] for x in p) else p)
            texts[ids[oid]] = {"value": expected, "styles": expected_styles, "minimumPt": floor,
                              "paragraphs": profiles}
        added = {}
        group_children = {e["objectId"] for e in elements.values()
                          for e in walk(e.get("elementGroup", {}).get("children", []))}
        for oid, action in media.items():
            e = elements[oid]
            require(oid not in group_children, "Grouped media needs separately composed transforms")
            require(plain(e).strip().lower() == "image", "Use a native image placeholder slot")
            populate.append({"deleteText": {"objectId": ids[oid], "textRange": {"type": "ALL"}}})
            texts[ids[oid]] = {"value": "\n", "styles": [], "minimumPt": MIN_PT}
            new_id = "crc_" + hashlib.sha256(f"{ids[oid]}:media".encode()).hexdigest()[:32]
            require(new_id not in existing, "Media ID collision")
            existing.add(new_id)
            op, props = media_request(e, action, new_id, ids[source_id])
            populate.append(op)
            added[new_id] = {"size": props["size"], "transform": props["transform"],
                             "type": action["type"]}
        deleted = {ids[oid] for oid, action in review.items() if action == "delete"}
        populate.extend({"deleteObject": {"objectId": oid}} for oid in sorted(deleted))
        checks.append({"key": key, "sourceSlideId": source_id, "slideId": ids[source_id],
                       "role": spec["role"], "page": page_signature(source),
                       "objects": {ids[oid]: signature(e) for oid, e in elements.items()
                                   if ids[oid] not in deleted},
                       "texts": texts, "addedMedia": added, "deletedMedia": sorted(deleted)})
    return {"schemaVersion": 1, "masterPresentationId": MASTER, "presentationId": target,
            "runId": manifest["runId"], "librarySlideIds": list(pages),
            "baseRevisionId": presentation["revisionId"],
            "libraryFingerprints": {oid: page_fingerprint(page) for oid, page in pages.items()},
            "duplicateRequests": duplicate, "populateRequests": populate, "checks": checks,
            "requiresNativeReadback": True, "requiresVisualQA": True}


def near(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-4)
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(near(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(near(x, y) for x, y in zip(a, b))
    return a == b


def compress_styles(items):
    result = []
    for style in items:
        style = {k: v for k, v in style.items() if v != {}}
        if not result or style != result[-1]:
            result.append(style)
    return result


def verify(presentation, compiled, final=False):
    errors = []
    if presentation.get("presentationId") != compiled["presentationId"]:
        return ["Wrong presentation readback"]
    pages = {s["objectId"]: s for s in presentation.get("slides", [])}
    for expected in compiled["checks"]:
        sid = expected["slideId"]
        if sid not in pages:
            errors.append(f"Missing output slide {sid}")
            continue
        page = pages[sid]
        if not near(page_signature(page), expected["page"]):
            errors.append(f"Changed page background/layout: {sid}")
        elements = {e["objectId"]: e for e in walk(page.get("pageElements", []))}
        allowed = set(expected["objects"]) | set(expected["addedMedia"])
        if set(elements) != allowed:
            errors.append(f"Missing or unexpected native objects: {sid}")
        for oid, sig in expected["objects"].items():
            if oid in elements and not near(signature(elements[oid]), sig):
                errors.append(f"Changed native geometry/decoration: {oid}")
        for oid, text in expected["texts"].items():
            if oid not in elements:
                continue
            e = elements[oid]
            if plain(e).rstrip("\n") != text["value"].rstrip("\n"):
                errors.append(f"Text mismatch: {oid}")
            observed = styles(e)
            if text.get("paragraphs") and not near(paragraphs(e), text["paragraphs"]):
                errors.append(f"Changed native paragraph hierarchy: {oid}")
            for style in observed:
                scale = e.get("shape", {}).get("shapeProperties", {}).get("autofit", {}).get("fontScale", 1)
                if style.get("fontSize", {}).get("magnitude", 0) * scale < text["minimumPt"]:
                    errors.append(f"Narrative font below {text['minimumPt']}pt: {oid}")
            if observed:
                observed_font = min(s.get("fontSize", {}).get("magnitude", MIN_PT)
                                    for s in observed)
                observed_scale = e.get("shape", {}).get("shapeProperties", {}).get("autofit", {}).get("fontScale", 1)
                try:
                    require_text_fits(e, plain(e), observed_font * observed_scale)
                except ValueError as exc:
                    errors.append(f"Text bounds/overflow: {oid}: {exc}")
            actual_styles, wanted_styles = compress_styles(observed), compress_styles(text["styles"])
            if wanted_styles and (len(actual_styles) != len(wanted_styles) or
                                  not all(all(near(actual.get(k), v) for k, v in wanted.items())
                                          for actual, wanted in zip(actual_styles, wanted_styles))):
                errors.append(f"Changed native text style/order: {oid}")
        for oid, media in expected["addedMedia"].items():
            if oid not in elements:
                continue
            e = elements[oid]
            if not near(geometry(e), geometry(media)):
                errors.append(f"Media distorted or moved outside fitted frame: {oid}")
            if ("video" if media["type"] == "youtube" else "image") not in e:
                errors.append(f"Wrong native media type: {oid}")
    if final and list(pages) != [s["slideId"] for s in compiled["checks"]]:
        errors.append("Final slide order/count mismatch or template library remains")
    return sorted(set(errors))


def finalize(presentation, compiled):
    require(not verify(presentation, compiled), "Native verification failed; do not delete template library")
    outputs = [x["slideId"] for x in compiled["checks"]]
    known = set(compiled["librarySlideIds"]) | set(outputs)
    current = {x["objectId"] for x in presentation["slides"]}
    require(current <= known, "Unrecognized concurrent slides; do not delete or reorder")
    for page in presentation["slides"]:
        oid = page["objectId"]
        if oid in compiled["libraryFingerprints"]:
            require(page_fingerprint(page) == compiled["libraryFingerprints"][oid],
                    "Template library changed concurrently; preserve it and inspect")
    require(presentation.get("revisionId"), "Fresh revisionId required before cleanup")
    return {"baseRevisionId": presentation["revisionId"],
            "reorderRequests": [{"updateSlidesPosition": {"slideObjectIds": outputs,
                                                           "insertionIndex": 0}}],
            "cleanupRequests": [{"deleteObject": {"objectId": oid}}
                                for oid in compiled["librarySlideIds"] if oid in current]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["compile", "verify", "finalize"])
    parser.add_argument("--presentation", required=True)
    parser.add_argument("--manifest")
    parser.add_argument("--compiled")
    parser.add_argument("--output", required=True)
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    load = lambda p: json.loads(Path(p).read_text())
    presentation = load(args.presentation)
    try:
        if args.command == "compile":
            require(args.manifest, "--manifest required")
            result = compile_deck(presentation, load(args.manifest))
        else:
            require(args.compiled, "--compiled required")
            compiled = load(args.compiled)
            if args.command == "verify":
                errors = verify(presentation, compiled, args.final)
                result = {"nativeStructurePassed": not errors, "errors": errors,
                          "visualQAPassed": False}
            else:
                result = finalize(presentation, compiled)
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({"output": args.output, "command": args.command,
                          "errors": result.get("errors", [])}, ensure_ascii=False))
        if result.get("errors"):
            raise SystemExit(1)
    except (ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Rejected: {exc}\n")


if __name__ == "__main__":
    main()
