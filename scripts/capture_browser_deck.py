#!/usr/bin/env python3
"""Read every native editor page and screenshot after reload; never edits slide content."""

import argparse
import json
import subprocess
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-id", required=True)
    parser.add_argument("--presentation-id", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    helper = Path(__file__).with_name("browser_ui.mjs")

    def ui(operation, *values):
        return json.loads(subprocess.check_output(
            ["node", str(helper), args.target_id, operation, *map(str, values)], text=True, timeout=35))

    current = ui("eval", "location.pathname.split('/')[3]")
    if current != args.presentation_id:
        raise ValueError("The scoped tab is not the requested presentation")
    ui("reload")
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        time.sleep(.5)
        if ui("eval", "Boolean(document.querySelector('.punch-filmstrip-thumbnail'))"):
            break
    else:
        raise TimeoutError("Editor did not load after reload")
    inventory = ui("inventory")
    (args.output_dir / "inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2))
    pages = []
    for index, slide in enumerate(inventory["slides"], 1):
        sid = slide["slideId"]
        ui("navigate", f"https://docs.google.com/presentation/d/{args.presentation_id}/edit#slide=id.{sid}")
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            time.sleep(.4)
            ready = ui("eval", "Boolean(document.getElementById('editor-'+location.hash.split('id.')[1]))")
            if ready:
                break
        else:
            raise TimeoutError(f"Slide did not render: {sid}")
        time.sleep(.4)
        page = ui("snapshot")
        if page["slideId"] != sid:
            raise ValueError("Navigation did not select the requested slide")
        screenshot = f"page-{index:03}.png"
        ui("screenshot", (args.output_dir / screenshot).resolve())
        page["screenshot"] = screenshot
        pages.append(page)
        print(f"Captured {index}/{inventory['slideCount']}: {sid}", flush=True)
    readback = {"presentationId": args.presentation_id, "title": inventory["title"],
                "persistedAfterReload": True, "slideCount": len(pages), "slides": pages}
    (args.output_dir / "readback.json").write_text(json.dumps(readback, ensure_ascii=False, indent=2) + "\n")
    print("Readback captured. Layout and visual review are still required; no completion pass was generated.")


if __name__ == "__main__":
    main()
