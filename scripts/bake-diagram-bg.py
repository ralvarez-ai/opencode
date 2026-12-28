#!/usr/bin/env python3 -I
"""Bake a white background rect into a rendered diagram SVG.

mmdc with htmlLabels:false emits real <text> but no explicit background, so dark
label text can vanish on a dark theme. This inserts
<rect x y width height fill="#ffffff"/> as the first child of <svg>, sized from
the SVG's own viewBox, so the canvas is opaque white behind the diagram.

Idempotent: a file whose first child is already a white rect is left untouched.
Best-effort in the render task: it exits 0 when there is nothing to do (no
viewBox, already baked) and only fails when the file cannot be read.
"""
import re
import sys

SVG_OPEN = re.compile(r"<svg\b[^>]*>", re.DOTALL)
VIEWBOX = re.compile(r'viewBox\s*=\s*"([^"]+)"')
BAKED = re.compile(r'\s*<rect\b[^>]*fill="#ffffff"')


def bake(path: str) -> str:
    """Return 'baked', 'skipped', or raise on an unreadable file."""
    with open(path, encoding="utf-8") as fh:
        doc = fh.read()
    svg = SVG_OPEN.search(doc)
    if svg is None:
        return "skipped"
    vb = VIEWBOX.search(svg.group(0))
    if vb is None:
        return "skipped"
    try:
        x, y, w, h = (float(v) for v in vb.group(1).replace(",", " ").split())
    except ValueError:
        return "skipped"
    if BAKED.match(doc, svg.end()):
        return "skipped"
    rect = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff"/>'
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc[: svg.end()] + rect + doc[svg.end():])
    return "baked"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: bake-diagram-bg.py <file.svg>", file=sys.stderr)
        return 2
    try:
        bake(argv[1])
    except OSError as exc:
        print(f"bake-diagram-bg: {argv[1]}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
