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
    """Edit one existing feature without altering path topology or adding ink motifs."""
    ns = "http://www.w3.org/2000/svg"
    paths = [el for el in glyph if el.tag == f"{{{ns}}}path"]
    if not paths or len(paths) != len(glyph):
        raise ValueError("contour proposal requires editable path-only glyph")
    parsed = [parse_path(el.attrib["d"]) for el in paths]
    curves = [(p, j) for p, commands in enumerate(parsed)
              for j, (op, _) in enumerate(commands) if op in ("A", "C", "Q")]
    if curves and attempt % 4 == 3:
        p, j = curves[(rng.randrange(len(curves)) + attempt) % len(curves)]
        op, values = parsed[p][j]
        trial = values.copy()
        amount = 0.06 + 0.02*(attempt % 4)
        if op == "A":
            # Preserve ellipse ratio, endpoints, winding, and existing counter.
            scale = 1 + (amount if attempt % 2 == 0 else -amount)
            trial[0], trial[1] = values[0]*scale, values[1]*scale
        else:
            position = (0.0, 0.0)
            initial = position
            for preceding, args in parsed[p][:j]:
                if preceding == "M":
                    initial = (args[0], args[1])
                    position = initial
                elif preceding == "Z":
                    position = initial
                else:
                    position = tuple(args[-2:])
            endpoint = (values[-2], values[-1])
            # Move existing controls toward their chord, never create strokes.
            factor = amount if attempt % 2 == 0 else -amount
            controls = (1, 2) if op == "C" else (1,)
            n = 3 if op == "C" else 2
            for k in controls:
                ix = 2*(k-1)
                target = (position[0] + (endpoint[0]-position[0])*k/n,
                          position[1] + (endpoint[1]-position[1])*k/n)
                trial[ix] += factor*(target[0]-values[ix])
                trial[ix+1] += factor*(target[1]-values[ix+1])
        parsed[p][j] = (op, trial)
    else:
        # Preserve clean line directions while shortening an existing extremity.
        # This alters an existing branch/crossbar; it creates no decorative mark.
        anchors = [tuple(args[-2:]) for commands in parsed for op, args in commands if op != "Z"]
        if len(anchors) < 2:
            raise ValueError("too few contour anchors")
        side = attempt % 4
        axis = 0 if side < 2 else 1
        coordinates = [pt[axis] for pt in anchors]
        low, high = min(coordinates), max(coordinates)
        if high-low < 1:
            raise ValueError("no geometric range on selected contour axis")
        boundary = low if side in (0, 2) else high
        sign = 1 if side in (0, 2) else -1
        spread = max(24.0, min(56.0, (high-low)*0.13))
        amount = float(cfg["perturbation"])*(0.85+0.15*rng.random())
        for p, commands in enumerate(parsed):
            updated = []
            for op, args in commands:
                v = args.copy()
                indices = {"M": (0,), "L": (0,), "C": (0, 2, 4),
                           "Q": (0, 2), "A": (5,), "Z": ()}[op]
                for k in indices:
                    u = v[k+axis]
                    v[k+axis] = u + sign*amount*math.exp(-0.5*((u-boundary)/spread)**2)
                updated.append((op, v))
            parsed[p] = updated
    for element, commands in zip(paths, parsed):
        element.set("d", format_path(commands))
    return sum(len(commands) for commands in parsed)


def guided_deform(glyph: ET.Element, guidance: dict, cfg: dict, attempt: int,
                  step_fraction: float = 1.0) -> int:
    """Local finite-displacement proposal around structurally ambiguous core.

    The guidance originates in multiscale skeleton correspondence. Both
    directions of the local normal and radial alternatives are evaluated in
    separate bounded trials; only the full 630-pair acceptance gate may accept.
    No pair identities, hand-designed motifs, or new contour primitives.
    """
    ns = "http://www.w3.org/2000/svg"
    paths = [child for child in glyph if child.tag == f"{{{ns}}}path"]
    if not paths or len(paths) != len(glyph):
        raise ValueError("guided contour deformation needs path-only glyph")
    parsed = [parse_path(path.attrib["d"]) for path in paths]
    location = guidance["point_svg"]
    directions = guidance["directions_svg"]
    if len(directions) != 4:
        raise ValueError("expected normal and radial bidirectional guidance")
    direction = directions[attempt % len(directions)]
    if not 0 < step_fraction <= 1:
        raise ValueError("invalid backtracked displacement fraction")
    amount = (float(cfg["perturbation"]) *
              (0.5 if attempt % 8 < 4 else 0.9) * step_fraction)
    radius = float(cfg.get("repulsion_radius_svg", 100.0))
    if amount <= 0 or radius <= 0:
        raise ValueError("invalid directed repulsion controls")
    moved = 0
    for path, commands in zip(paths, parsed):
        updated = []
        for op, args in commands:
            values = args.copy()
            coords = {"M": (0,), "L": (0,), "C": (0, 2, 4),
                      "Q": (0, 2), "A": (5,), "Z": ()}[op]
            for index in coords:
                dx = values[index]-location[0]
                dy = values[index+1]-location[1]
                falloff = math.exp(-.5*(dx*dx+dy*dy)/(radius*radius))
                displacement = amount*falloff
                if displacement >= .0001:
                    values[index] += displacement*direction[0]
                    values[index+1] += displacement*direction[1]
                    moved += 1
            updated.append((op, values))
        path.set("d", format_path(updated))
    if moved == 0:
        raise ValueError("repulsion site cannot influence editable contour")
    return moved
