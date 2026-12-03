"""Recolor the SVG illustrations to the CMU/Tepper palette (one-time; kept for reproducibility).

Blue-grays become neutral grays of the same lightness (black, Iron Gray, Steel Gray);
amber lights become Gold Thread; teal stays Teal Thread as an accent; brick and the
car/logo accents become Carnegie Red.  python3 scripts/recolor_tepper.py
"""
import colorsys
import glob
import os
import re

IMG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "img")
FIXED = {
    "#f4a62a": "#fdb515", "#ffd58a": "#ffe39a", "#c9a05a": "#c9962a",      # sodium amber -> Gold Thread
    "#2a9d8f": "#008f91", "#1f6f66": "#1f4c4c",                            # teal -> Teal Thread / Hornbostel Teal
    "#c8553d": "#c41230",                                                  # brick -> Carnegie Red
    "#fbf6ee": "#ffffff",
}
RED_ACCENT = {"#2a9d8f": "#c41230", "#1f6f66": "#941120"}                  # cars and logo: the brand red is the star
RED_FILES = ("car-", "logo")


def neutral(hexc: str) -> str:
    """Blue-grays become a neutral gray of the same lightness; saturated accent colors are left alone."""
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue, _lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    if saturation > 0.45 and not (0.5 < hue < 0.75):      # a real accent color, not a blue-gray
        return hexc
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b     # perceived brightness (Rec. 709 weights)
    v = round(luminance * 255)
    return f"#{v:02x}{v:02x}{v:02x}"


def recolor(name: str, svg: str) -> str:
    """Every #rrggbb color in one SVG mapped to the palette (car and logo files get the red accents)."""
    def replace(match: re.Match) -> str:
        color = match.group(0).lower()
        if name.startswith(RED_FILES) and color in RED_ACCENT:
            return RED_ACCENT[color]
        return FIXED.get(color) or neutral(color)
    return re.sub(r"#[0-9a-fA-F]{6}\b", replace, svg)


def main():
    """Recolor every SVG in public/img in place."""
    for path in glob.glob(os.path.join(IMG, "*.svg")):
        name = os.path.basename(path)
        with open(path) as f:
            svg = f.read()
        with open(path, "w") as f:
            f.write(recolor(name, svg))
        print("recolored", name)


if __name__ == "__main__":
    main()
