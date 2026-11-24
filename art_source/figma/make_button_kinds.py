"""Colour the greyscale 9-slice buttons with the exact token colours.

The greyscale pair (assets/ui/9slice/button.png, button_pressed.png) tinted
with StyleBoxTexture.modulate_color gives a lip that is 60% of the fill,
which is browner than the *-deep token on the gold button. This script
writes one pre-coloured pair per button kind instead, so the game can use
them without modulate and get the same colours as the Figma frames:

    assets/ui/9slice/button_<kind>.png
    assets/ui/9slice/button_<kind>_pressed.png
    assets/ui/9slice/button_disabled.png

Grey levels in the source: 255 = face (top half), 226 = shaded lower half,
153 = lip, ink = outline. Each pixel is mapped through that ramp, so
anti-aliased edge pixels stay smooth. Slice margins are unchanged.

Usage (from the project root):
    python art_source/figma/make_button_kinds.py
"""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "assets" / "ui" / "9slice"
TOKENS = json.loads((ROOT / "data" / "ui_tokens.json").read_text(encoding="utf-8"))
# file suffix -> theme variation in data/ui_tokens.json
KINDS = {
    "green": "GreenButton",
    "gold": "GoldButton",
    "blue": "BlueButton",
    "orange": "OrangeButton",
    "danger": "DangerButton",
    "recessed": "RecessedButton",
}


def rgb(token: str):
    h = TOKENS["color"][token].lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def recolour(src: Image.Image, fill, lip) -> Image.Image:
    ink = rgb("ink")
    shade_alpha = TOKENS["button_common"]["shade"]["alpha"]
    shade = mix(fill, ink, shade_alpha)
    # grey level -> colour, as a ramp
    stops = [(16, ink), (153, lip), (226, shade), (255, fill)]
    out = Image.new("RGBA", src.size)
    sp, op = src.load(), out.load()
    for y in range(src.height):
        for x in range(src.width):
            r, g, b, a = sp[x, y]
            v = max(r, g)  # ink is (11, 16, 32): take the grey part, ignore its blue
            if v <= stops[0][0]:
                c = ink
            else:
                c = stops[-1][1]
                for (v0, c0), (v1, c1) in zip(stops, stops[1:]):
                    if v <= v1:
                        c = mix(c0, c1, (v - v0) / (v1 - v0))
                        break
            op[x, y] = (*c, a)
    return out


def main() -> None:
    normal = Image.open(DIR / "button.png").convert("RGBA")
    pressed = Image.open(DIR / "button_pressed.png").convert("RGBA")
    made = []
    for suffix, variation in KINDS.items():
        spec = TOKENS["button"][variation]
        fill, lip = rgb(spec["fill"]), rgb(spec["lip"])
        for img, tail in ((normal, ""), (pressed, "_pressed")):
            path = DIR / f"button_{suffix}{tail}.png"
            recolour(img, fill, lip).save(path)
            made.append(path)
    dis = TOKENS["button_common"]["disabled"]
    path = DIR / "button_disabled.png"
    recolour(normal, rgb(dis["fill"]), rgb(dis["lip"])).save(path)
    made.append(path)
    for p in made:
        Image.open(p).verify()
        im = Image.open(p)
        im.load()
        print(p.name, im.size, im.mode)


if __name__ == "__main__":
    main()
