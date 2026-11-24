"""Split one SVG export of the Figma icon sheet into plain icon files.

This replaces clean_icon_svg.py (one raw export per icon). The whole sheet
`Icons / first slice` (node 3:2) is exported once with the Figma connector
(`download_assets`, format svg) and saved as
`art_source/figma/icons_sheet_raw.svg`. Each icon is the group
`icon/<name>` inside it, drawn at the sheet position recorded in
`icons_manifest.json` (`sheet_xy`). This script moves every path back to
the icon's own 96 x 96 box, drops layer ids, checks that nothing but filled
paths is left and writes `assets/ui/icons/<name>.svg`.

Usage (from the project root):
    python art_source/figma/split_icon_sheet.py
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "art_source" / "figma" / "icons_sheet_raw.svg"
OUT = ROOT / "assets" / "ui" / "icons"
MANIFEST = ROOT / "art_source" / "figma" / "icons_manifest.json"
NS = "http://www.w3.org/2000/svg"
ALLOWED_ATTRS = {"d", "fill", "fill-rule", "clip-rule"}
TOKEN = re.compile(r"[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?")
# how many numbers each absolute command takes, and which of them are x / y
ARITY = {"M": "xy", "L": "xy", "C": "xyxyxy", "S": "xyxy", "Q": "xyxy", "T": "xy", "H": "x", "V": "y", "A": ".....xy", "Z": ""}


def num(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def translate(d: str, dx: float, dy: float, name: str) -> str:
    """Move an absolute-command path by (dx, dy)."""
    toks = TOKEN.findall(d)
    out = []
    i = 0
    cmd = None
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            if t not in ARITY:
                raise SystemExit(f"{name}: path command '{t}' is not absolute; cannot translate")
            cmd = t
            out.append(t)
            i += 1
            if cmd == "Z":
                continue
        if cmd is None:
            raise SystemExit(f"{name}: path data does not start with a command")
        kinds = ARITY[cmd]
        if not kinds:
            continue
        vals = toks[i:i + len(kinds)]
        if len(vals) < len(kinds):
            raise SystemExit(f"{name}: truncated path data")
        moved = []
        for kind, v in zip(kinds, vals):
            f = float(v)
            moved.append(num(f + dx) if kind == "x" else num(f + dy) if kind == "y" else num(f))
        out.append(" ".join(moved))
        i += len(kinds)
    return "".join(_join(out))


def _join(parts):
    # "M", "1 2", "L", "3 4" -> "M1 2L3 4"; repeated coordinate groups need a space between them
    res = []
    prev_num = False
    for p in parts:
        if p.isalpha():
            res.append(p)
            prev_num = False
        else:
            res.append((" " if prev_num else "") + p)
            prev_num = True
    return res


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    root = ET.parse(SHEET).getroot()
    groups = {el.get("id"): el for el in root.iter(f"{{{NS}}}g") if (el.get("id") or "").startswith("icon/")}
    OUT.mkdir(parents=True, exist_ok=True)
    for entry in manifest["icons"]:
        name = entry["name"]
        x, y = entry["sheet_xy"]
        group = groups.get(f"icon/{name}")
        if group is None:
            raise SystemExit(f"{name}: no group icon/{name} in the sheet export")
        lines = [f'<svg width="96" height="96" viewBox="0 0 96 96" fill="none" xmlns="{NS}">']
        for el in group.iter():
            if el is group:
                continue
            tag = el.tag.split("}")[1]
            if tag == "g":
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
            attrs["d"] = translate(attrs["d"], -x, -y, name)
            lines.append("<path " + " ".join(f'{k}="{v}"' for k, v in attrs.items()) + "/>")
        lines.append("</svg>")
        text = "\n".join(lines) + "\n"
        (OUT / f"{name}.svg").write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}.svg  {text.count('<path')} paths  {len(text)} bytes")


if __name__ == "__main__":
    sys.exit(main())
