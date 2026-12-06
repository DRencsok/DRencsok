"""Draw a GitHub contribution calendar as timber and send one big pixel saw blade through it.

Usage: python scripts/sawgraph.py <github-user> <output.svg>

Reads the public calendar at github.com/users/<user>/contributions (no token
needed) and writes a self-contained animated SVG (SMIL, no external assets), so
it renders inside a README image tag. Standard library only. Colours are the
PICO-8 palette, text is a 5x7 bitmap font (see pixelfont.py).
"""

from __future__ import annotations

import math
import re
import sys
import urllib.request
from dataclasses import dataclass
from datetime import date

from pixelfont import (BLACK, BROWN, DGREY, LGREY, NAVY, ORANGE, PEACH, RED, WHITE,
                       text_path, text_width)

CELL = 11
GAP = 3
STEP = CELL + GAP
LEFT = 34
TOP = 58
PAD_RIGHT = 16

# level 0..4: empty slot, then brown -> fresh-cut pale wood
WOOD = [NAVY, BROWN, ORANGE, PEACH, WHITE]
CUT = DGREY  # what's left after the blade passes

# blade: radius in blade pixels, size of one blade pixel, number of teeth
R, U, TEETH = 15, 4, 12
FRAMES = 3  # discrete rotation frames per tooth, like a sprite
FRAME_TIME = 0.05

SWEEP = 6.0  # seconds for the blade to cross the board
PAUSE = 2.0


@dataclass(frozen=True)
class Day:
    col: int
    row: int  # 0 = Sunday
    day: date
    level: int
    count: int


def fetch(user: str) -> str:
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "sawgraph"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def parse(html: str) -> list[Day]:
    counts: dict[str, int] = {}
    for cell_id, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)', html):
        m = re.match(r"(\d+) contribution", text)
        counts[cell_id] = int(m.group(1)) if m else 0

    days = []
    for td in re.findall(r"<td[^>]*data-date[^>]*>", html):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', td))
        row, col = map(int, attrs["id"].rsplit("-", 2)[-2:])
        days.append(
            Day(col, row, date.fromisoformat(attrs["data-date"]),
                int(attrs["data-level"]), counts.get(attrs["id"], 0))
        )
    if not days:
        raise SystemExit("no calendar cells found: did GitHub change the page?")
    return days


def blade_frame(frame: int) -> dict[str, list[tuple[int, int]]]:
    """Rasterise the blade at one rotation step. Returns colour -> pixel list."""
    offset = frame / FRAMES * 2 * math.pi / TEETH
    out: dict[str, list[tuple[int, int]]] = {}
    for y in range(-R, R + 1):
        for x in range(-R, R + 1):
            d = math.hypot(x, y)
            ang = math.atan2(y, x) - offset
            frac = (ang * TEETH / (2 * math.pi)) % 1
            if d > R - 4.5 * frac:  # sawtooth rim: hook teeth
                continue
            if d <= 1.6:
                c = BLACK  # arbor hole
            elif d <= 3.6:
                c = DGREY  # hub
            elif d > R - 4.2:
                c = WHITE  # teeth
            elif 5.5 < d < 6.6:
                c = RED  # label ring
            else:
                c = LGREY  # plate
                # four expansion slots, turning with the blade
                rel = (ang - math.pi / 4) % (math.pi / 2)
                if 7.5 < d < R - 5.5 and min(rel, math.pi / 2 - rel) < 0.09:
                    c = DGREY
            out.setdefault(c, []).append((x, y))
    return out


def pixels_path(px: list[tuple[int, int]], fill: str) -> str:
    rows: dict[int, list[int]] = {}
    for x, y in px:
        rows.setdefault(y, []).append(x)
    d = []
    for y, xs in rows.items():
        xs.sort()
        start = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == prev + 1:
                prev = x
                continue
            w = (prev - start + 1) * U
            d.append(f"M{start * U - U / 2:g} {y * U - U / 2:g}h{w}v{U}h-{w}z")
            if x is not None:
                start = prev = x
    return f'<path fill="{fill}" d="{"".join(d)}"/>'


def build_svg(days: list[Day]) -> str:
    ncols = max(d.col for d in days) + 1
    width = LEFT + ncols * STEP + PAD_RIGHT
    grid_h = 7 * STEP - GAP
    height = TOP + grid_h + 44
    mid_y = TOP + grid_h / 2

    x0 = LEFT - (R + 2) * U  # blade starts off the board, left
    x1 = LEFT + ncols * STEP + (R + 2) * U
    total = SWEEP + PAUSE

    def cut_time(col: int) -> float:
        cx = LEFT + col * STEP + CELL / 2
        return (cx - x0) / (x1 - x0) * SWEEP

    def kt(t: float) -> str:
        return f"{min(max(t / total, 0.0), 1.0):.4f}"

    anim = f'dur="{total:.2f}s" repeatCount="indefinite"'
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" shape-rendering="crispEdges">',
        '<defs><clipPath id="board">'
        f'<rect x="4" y="4" width="{width - 8}" height="{height - 8}"/></clipPath></defs>',
        f'<rect width="{width}" height="{height}" fill="{BLACK}"/>',
        # 8-bit double frame
        f'<rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="none" stroke="{BROWN}" stroke-width="2"/>',
        f'<rect x="6" y="6" width="{width - 12}" height="{height - 12}" fill="none" stroke="{NAVY}" stroke-width="2"/>',
        text_path("SAWMILL", LEFT, 16, 2, RED),
        text_path("// CONTRIBUTIONS, LAST 12 MONTHS", LEFT + text_width("SAWMILL ", 2), 16, 2, WHITE),
    ]

    seen = None
    for d in sorted(days, key=lambda d: (d.col, d.row)):
        if d.row == 0 and d.day.month != seen and d.day.day <= 7:
            seen = d.day.month
            out.append(text_path(d.day.strftime("%b"), LEFT + d.col * STEP, TOP - 12, 1, LGREY))
    for row, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        out.append(text_path(name, 12, TOP + row * STEP + 2, 1, LGREY))

    dust = []
    for d in days:
        x, y = LEFT + d.col * STEP, TOP + d.row * STEP
        tip = f"<title>{d.day.isoformat()}: {d.count}</title>"
        if d.level == 0:
            out.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{WOOD[0]}">{tip}</rect>')
            continue
        t = cut_time(d.col)
        out.append(
            f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{WOOD[d.level]}">{tip}'
            f'<animate attributeName="fill" {anim} calcMode="discrete" '
            f'values="{WOOD[d.level]};{CUT}" keyTimes="0;{kt(t)}"/></rect>'
        )
        # sawdust thrown up and back behind the blade, in hard 4 px steps
        for i in range(1 + d.level // 2):
            dx = -(4 + 4 * ((d.row + i) % 3))
            dy = -(8 + 4 * ((d.col + i) % 3))
            steps = ";".join(f"{dx * k // 3} {dy * k // 3}" for k in range(4))
            keys = ";".join(kt(t + 0.08 * k) for k in range(4))
            cx, cy = x + 4, y + 4
            dust.append(
                f'<rect x="{cx}" y="{cy}" width="3" height="3" fill="{PEACH if i % 2 else ORANGE}" opacity="0">'
                f'<animate attributeName="opacity" {anim} calcMode="discrete" '
                f'values="0;1;0" keyTimes="0;{kt(t)};{kt(t + 0.32)}"/>'
                f'<animateTransform attributeName="transform" type="translate" {anim} calcMode="discrete" '
                f'values="0 0;{steps}" keyTimes="0;{keys}"/></rect>'
            )
    out.extend(dust)

    # the blade: FRAMES pre-rasterised sprites, shown one at a time
    frames = []
    for f in range(FRAMES):
        vis = ";".join("1" if i == f else "0" for i in range(FRAMES))
        keys = ";".join(f"{i / FRAMES:.4f}" for i in range(FRAMES))
        paths = "".join(pixels_path(px, c) for c, px in blade_frame(f).items())
        frames.append(
            f'<g opacity="{1 if f == 0 else 0}">{paths}<animate attributeName="opacity" '
            f'dur="{FRAME_TIME * FRAMES:.2f}s" repeatCount="indefinite" calcMode="discrete" '
            f'values="{vis}" keyTimes="{keys}"/></g>'
        )
    out.append(
        f'<g clip-path="url(#board)"><g transform="translate({x0} {mid_y})">'
        f'<animateTransform attributeName="transform" type="translate" {anim} '
        f'values="{x0} {mid_y};{x1} {mid_y};{x1} {mid_y}" keyTimes="0;{kt(SWEEP)};1"/>'
        f'{"".join(frames)}</g></g>'
    )

    total_count = sum(d.count for d in days)
    active = sum(1 for d in days if d.count)
    best = max(days, key=lambda d: d.count)
    out.append(text_path(
        f"{total_count} CONTRIBUTIONS · {active} ACTIVE DAYS · BEST DAY {best.count} "
        f"({best.day.strftime('%d %b %Y')})",
        LEFT, height - 22, 1, WHITE))
    lx = width - PAD_RIGHT - 5 * STEP - text_width("MORE ") - 4
    out.append(text_path("LESS", lx - text_width("LESS "), height - 22, 1, LGREY))
    for i, c in enumerate(WOOD):
        out.append(f'<rect x="{lx + i * STEP}" y="{height - 24}" width="{CELL}" height="{CELL}" fill="{c}"/>')
    out.append(text_path("MORE", lx + 5 * STEP + 3, height - 22, 1, LGREY))
    out.append("</svg>")
    return "\n".join(out)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    user, dest = sys.argv[1], sys.argv[2]
    svg = build_svg(parse(fetch(user)))
    with open(dest, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
