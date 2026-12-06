"""Draw the README's pixel header banner and section titles into assets/.

Usage: python scripts/titles.py
Run it again after changing any text below. Only needed by hand, not by the Action.
"""

from __future__ import annotations

import math
from pathlib import Path

from pixelfont import (BLACK, BROWN, DGREY, LGREY, NAVY, ORANGE, PEACH, RED, WHITE,
                       text_path, text_width)

WIDTH = 800
ASSETS = Path(__file__).resolve().parent.parent / "assets"

SECTIONS = {
    "now": "NOW BUILDING",
    "next": "NEXT",
    "log": "OPEN-SOURCE LOG",
    "help": "WHAT I CAN HELP WITH",
    "stack": "STACK",
    "edu": "EDUCATION & COURSES",
}


def frame(w: int, h: int) -> str:
    return (
        f'<rect width="{w}" height="{h}" fill="{BLACK}"/>'
        f'<rect x="2" y="2" width="{w - 4}" height="{h - 4}" fill="none" stroke="{BROWN}" stroke-width="2"/>'
        f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" fill="none" stroke="{NAVY}" stroke-width="2"/>'
    )


def log_end(cx: int, cy: int, r: int = 11, u: int = 4) -> str:
    """A pixel log cross-section: bark, growth rings, pith and a drying crack."""
    rects = []
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            d = math.hypot(x, y)
            if d > r + 0.3:
                continue
            if d > r - 1.2:
                c = DGREY  # bark
            elif d < 1:
                c = BROWN  # pith
            else:
                c = [PEACH, ORANGE, PEACH, BROWN][int(d) % 4]  # rings
            if 0 <= x <= 1 and -r + 1 < y < -2 and abs(x - (y % 2)) < 1:
                c = BLACK  # crack
            rects.append(f'<rect x="{cx + x * u}" y="{cy + y * u}" width="{u}" height="{u}" fill="{c}"/>')
    return "".join(rects)


def header() -> str:
    h = 196
    x = 30
    lines = [
        frame(WIDTH, h),
        text_path("DOMINIK RENCSOK", x, 30, 4, WHITE),
        f'<rect x="{x + text_width("DOMINIK RENCSOK ", 4)}" y="54" width="20" height="4" fill="{RED}">'
        '<animate attributeName="opacity" values="1;0" keyTimes="0;0.5" dur="1s" '
        'calcMode="discrete" repeatCount="indefinite"/></rect>',
        text_path("TIMBER CONSTRUCTION STUDENT", x, 78, 2, ORANGE),
        text_path("PYTHON · OPTIMISATION · CONSTRUCTION SOFTWARE", x, 98, 2, LGREY),
        text_path("> OPEN TO VOLUNTEER + OPEN-SOURCE WORK ON", x, 134, 2, PEACH),
        text_path("  TIMBER, CONSTRUCTION AND BIM SOFTWARE", x, 154, 2, PEACH),
        log_end(WIDTH - 90, 98),
    ]
    return svg(WIDTH, h, lines)


def section(title: str) -> str:
    h = 34
    x = 18
    tw = text_width("> " + title, 2)
    dots = "".join(
        f'<rect x="{dx}" y="16" width="2" height="2" fill="{NAVY}"/>'
        for dx in range(x + tw + 14, WIDTH - 16, 6)
    )
    return svg(WIDTH, h, [
        frame(WIDTH, h),
        text_path(">", x, 10, 2, RED),
        text_path(title, x + text_width("> ", 2), 10, 2, WHITE),
        dots,
    ])


def svg(w: int, h: int, body: list[str]) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" shape-rendering="crispEdges">{"".join(body)}</svg>\n')


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "header.svg").write_text(header(), encoding="utf-8")
    for key, title in SECTIONS.items():
        (ASSETS / f"h-{key}.svg").write_text(section(title), encoding="utf-8")


if __name__ == "__main__":
    main()
