"""Turn the Figma connector's SVG exports into plain icon files.

The connector's `download_assets` export of a component renders the node in
its canvas context, so each raw file also holds the page background and the
frames behind the icon. This script keeps only the `icon/<name>` group,
drops the layer ids, checks that nothing but filled paths is left and writes
`assets/ui/icons/<name>.svg`.

Usage (from the project root):
    python art_source/figma/clean_icon_svg.py

Input:  art_source/figma/icons_raw/<name>.svg   (raw exports, one per icon)
        art_source/figma/icons_manifest.json    (the list of icons)
Output: assets/ui/icons/<name>.svg
"""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "art_source" / "figma" / "icons_raw"
OUT = ROOT / "assets" / "ui" / "icons"
MANIFEST = ROOT / "art_source" / "figma" / "icons_manifest.json"
NS = "http://www.w3.org/2000/svg"
ALLOWED_ATTRS = {"d", "fill", "fill-rule", "clip-rule"}


def clean(name: str) -> str:
    tree = ET.parse(RAW / f"{name}.svg")
    root = tree.getroot()
    group = None
    for el in root.iter(f"{{{NS}}}g"):
        if el.get("id") == f"icon/{name}":
            group = el
            break
    if group is None:
        raise SystemExit(f"{name}: no group with id icon/{name} in the raw export")
    lines = [
        f'<svg width="{root.get("width")}" height="{root.get("height")}" '
        f'viewBox="{root.get("viewBox")}" fill="none" xmlns="{NS}">'
    ]
    for el in group.iter():
        if el is group:
            continue
        tag = el.tag.split("}")[1]
        if tag == "g":
            # plain grouping only: a transform, mask or filter here is an error
            extra = set(el.attrib) - {"id"}
            if extra:
                raise SystemExit(f"{name}: group with {sorted(extra)}")
            continue
        if tag != "path":
            raise SystemExit(f"{name}: unexpected <{tag}> (icons must be filled paths only)")
        attrs = {k: v for k, v in el.attrib.items() if k != "id"}
        bad = set(attrs) - ALLOWED_ATTRS
        if bad:
            raise SystemExit(f"{name}: path with {sorted(bad)} (strokes must be outlined in Figma)")
        lines.append("<path " + " ".join(f'{k}="{v}"' for k, v in attrs.items()) + "/>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    icons = json.loads(MANIFEST.read_text(encoding="utf-8"))["icons"]
    OUT.mkdir(parents=True, exist_ok=True)
    for entry in icons:
        name = entry["name"]
        text = clean(name)
        (OUT / f"{name}.svg").write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}.svg  {text.count('<path')} paths  {len(text)} bytes")


if __name__ == "__main__":
    sys.exit(main())
