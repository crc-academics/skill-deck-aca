#!/usr/bin/env python3
"""Build a self-contained selection index from the CRC 57-slide audit snapshot."""

import argparse
import json
from pathlib import Path

MASTER = "1FnQF3C46etGbUb-cV6eZ8hOod-HwTsdD5hH2haP-g4A"
ONE = {9, 19, 24, 26, 35, 40, 45, 50}
TWO = {10, 20, 25, 27, 36, 41, 46, 51}
SPLIT = {11, 12, 28, 29, 30, 31}


def role(index):
    if index == 1:
        return "cover"
    if index in {2, 4}:
        return "title"
    if index in {53, 54}:
        return "divider"
    if index in ONE:
        return "one-image"
    if index in TWO:
        return "two-images"
    if index in SPLIT:
        return "split-panel"
    if index == 56:
        return "agenda"
    if index in {52, 55, 57}:
        return "visual-review-required"
    return "text-content"


def theme(index):
    if 16 <= index <= 31:
        return "blue"
    for start, end, name in [(32, 36, "green"), (37, 41, "orange"),
                             (42, 46, "pink"), (47, 51, "purple")]:
        if start <= index <= end:
            return name
    return "native-core"


def build(snapshot):
    if len(snapshot) != 57 or len({s["slideId"] for s in snapshot}) != 57:
        raise ValueError("Expected 57 unique source slide records")
    records = []
    for s in snapshot:
        records.append({"index": s["index"], "slideId": s["slideId"],
                        "role": role(s["index"]), "theme": theme(s["index"]),
                        "slots": [{"objectId": e["id"], "kind": e["kind"],
                                   "sampleText": e["text"], "fontSnapshot": e["font"],
                                   "positionPtSnapshot": e["pos"], "sizePtSnapshot": e["size"]}
                                  for e in s["elements"] if e.get("text")],
                        "sourceMediaIds": [e["id"] for e in s["elements"]
                                           if e["kind"] in {"image", "video"}]})
    return {"masterPresentationId": MASTER, "snapshotDate": "2026-11-01",
            "geometryAuthority": "fresh-native-readback-only",
            "notes": ["Selection index from a rounded historical snapshot, not a mutation source.",
                      "Role labels combine user rules and structural inference; inspect chosen native slides.",
                      "Do not use raw SVG glyphs or historical HTML for editable narrative text.",
                      "Colors must be read from the chosen native exemplar; historical hex values vary."],
            "slides": records}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    data = build(json.loads(Path(a.snapshot).read_text()))
    Path(a.output).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"Indexed {len(data['slides'])} source slides: {a.output}")


if __name__ == "__main__":
    main()
