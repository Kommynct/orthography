"""Deterministic contour-preserving edits to existing SVG path geometry.

No raster-skeleton reconstruction: existing filled paths, winding and counters
remain editable. This is a conservative development operator, not human evidence.
"""
from __future__ import annotations

import math
import re
from xml.etree import ElementTree as ET

TOKEN = re.compile(r"[A-Za-z]|[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?")
ARITY = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Q": 4, "A": 7, "Z": 0}


def parse_path(d: str) -> list[tuple[str, list[float]]]:
    """Read the absolute commands present in T021; expand H/V to exact lines."""
    if TOKEN.sub("", d).strip(" ,\t\r\n"):
        raise ValueError("unsupported SVG path syntax")
    tokens = TOKEN.findall(d)
    result: list[tuple[str, list[float]]] = []
    i = 0
    command = None
    point = (0.0, 0.0)
    initial = (0.0, 0.0)
    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i]
            i += 1
            if command not in ARITY:
                raise ValueError(f"unsupported SVG command {command}")
            if command == "Z":
                result.append(("Z", []))
                point = initial
                command = None
                continue
        if command is None:
            raise ValueError("missing SVG path command")
        count = ARITY[command]
        if i + count > len(tokens) or any(t.isalpha() for t in tokens[i:i + count]):
            raise ValueError("incomplete SVG path arguments")
        values = [float(t) for t in tokens[i:i + count]]
        if not all(math.isfinite(v) for v in values):
            raise ValueError("nonfinite SVG coordinate")
        i += count
        kind = command
        if kind == "H":
            values = [values[0], point[1]]
            kind = "L"
        elif kind == "V":
            values = [point[0], values[0]]
            kind = "L"
        elif kind == "A":
            if min(values[0:2]) <= 0 or values[3] not in (0.0, 1.0) or values[4] not in (0.0, 1.0):
                raise ValueError("invalid SVG arc parameters")
        if kind == "M":
            initial = (values[0], values[1])
            command = "L"
        point = (values[-2], values[-1])
        result.append((kind, values))
    if not result or result[0][0] != "M":
        raise ValueError("path missing move")
    return result


def format_path(commands: list[tuple[str, list[float]]]) -> str:
    return " ".join(code + (" " + " ".join(
        str(int(v)) if v == int(v) else f"{v:.5f}" for v in args)
        if args else "") for code, args in commands)


def propose(glyph: ET.Element, rng, cfg: dict, attempt: int) -> int:
    """Mutate a copied SVG glyph in place, keeping primitive/fill semantics."""
    ns = "http://www.w3.org/2000/svg"
    paths = [el for el in glyph if el.tag == f"{{{ns}}}path"]
    if not paths or any(el.tag != f"{{{ns}}}path" for el in glyph):
        raise ValueError("contour proposal requires editable path-only glyph")
    parsed = [parse_path(el.attrib["d"]) for el in paths]
    anchors = [tuple(args[-2:]) for path in parsed for code, args in path if code not in ("Z",)]
    if len(anchors) < 2:
        raise ValueError("too few contour anchors")
    anchor = anchors[rng.randrange(len(anchors))]
    xlo = min(p[0] for p in anchors)
    xhi = max(p[0] for p in anchors)
    ylo = min(p[1] for p in anchors)
    yhi = max(p[1] for p in anchors)
    rx = max(48.0, (xhi - xlo) * 0.35)
    ry = max(75.0, (yhi - ylo) * 0.35)
    amp = min(float(cfg["perturbation"]), 16.0) * (0.55 + (attempt % 4) * 0.15)
    dx = amp * (1 if rng.randrange(2) else -1)
    dy = amp * (1 if rng.randrange(2) else -1)

    def warp(x: float, y: float) -> tuple[float, float]:
        # Separable monotone warp preserves straight horizontal/vertical edges.
        wx = math.exp(-0.5 * ((x-anchor[0])/rx)**2)
        wy = math.exp(-0.5 * ((y-anchor[1])/ry)**2)
        return (x + dx*wx, y + dy*wy)

    for element, commands in zip(paths, parsed):
        updated = []
        for code, args in commands:
            v = args.copy()
            # Arc radii, rotation and flags stay fixed. Curves keep their controls.
            indices = {"M": (0,), "L": (0,), "C": (0, 2, 4),
                       "Q": (0, 2), "A": (5,), "Z": ()}[code]
            for k in indices:
                v[k], v[k+1] = warp(v[k], v[k+1])
            updated.append((code, v))
        element.set("d", format_path(updated))
    return sum(len(path) for path in parsed)
