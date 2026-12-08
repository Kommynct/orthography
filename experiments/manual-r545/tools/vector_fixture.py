"""Read-only outline rendering. No font compilation, geometry fitting or assignment search."""
from __future__ import annotations

import ctypes as C
import ctypes.util
import hashlib
import json
import math
from pathlib import Path
import statistics
import xml.etree.ElementTree as ET

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen, ControlBoundsPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.path import Path as MPath
from matplotlib.transforms import Affine2D
from PIL import Image
from scipy.ndimage import gaussian_filter

BASE = "abcdefghijklmnopqrstuvwxyz0123456789"
FULL = BASE + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
EXPECTED = "8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943"
EXPECTED_SVG = "b271c3def71c2ea1f0c3b2204aaac9cca3be79e74b710a511ecdf45716335331"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def label_font_path():
    bundled = Path(__file__).resolve().parents[1] / "inputs/fonts/DejaVuSans.ttf"
    if bundled.exists():
        return str(bundled)
    observed = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if observed.exists():
        return str(observed)
    raise ValueError("Exact DejaVu label font unavailable; use the bundled input")


class OutlinePen(BasePen):
    def __init__(self, glyph_set=None):
        super().__init__(glyph_set)
        self.vertices, self.codes = [], []
        self.start = None

    def _add(self, points, code):
        self.vertices.extend(points)
        self.codes.extend([code] * len(points))

    def _moveTo(self, p):
        self.start = p
        self._add([p], MPath.MOVETO)

    def _lineTo(self, p):
        self._add([p], MPath.LINETO)

    def _curveToOne(self, p1, p2, p3):
        self._add([p1, p2, p3], MPath.CURVE4)

    def _qCurveToOne(self, p1, p2):
        self._add([p1, p2], MPath.CURVE3)

    def _closePath(self):
        self._add([self.start], MPath.CLOSEPOLY)

    def path(self):
        if not self.vertices:
            return None
        p = MPath(np.asarray(self.vertices), np.asarray(self.codes, dtype=np.uint8))
        p.should_simplify = False
        return p


def svg_outline(path):
    p = OutlinePen()
    parse_path(path, p)
    return p.path()


def svg_bounds(path, control=False):
    p = ControlBoundsPen(None) if control else BoundsPen(None)
    parse_path(path, p)
    return tuple(float(v) for v in p.bounds)


def rectangle(x, y, width, height):
    return MPath([(x, y), (x + width, y), (x + width, y + height),
                  (x, y + height), (x, y)],
                 [MPath.MOVETO, MPath.LINETO, MPath.LINETO, MPath.LINETO, MPath.CLOSEPOLY])


class Candidate:
    name = "R545"

    def __init__(self, directory):
        self.directory = Path(directory)
        path = self.directory / "active/R545_geometry.json"
        if sha(path) != EXPECTED:
            raise ValueError("R545 geometry digest mismatch")
        self.input_path = path
        self.sha256 = sha(path)
        self.document = json.loads(path.read_text())
        self.data = self.document["variant"]["data"]
        self.mapping = dict(zip(BASE, self.document["variant"]["mapping"], strict=True))
        self.paths, self.bounds, self.control_bounds, self.advances, self.path_hashes = {}, {}, {}, {}, {}
        self.upm = 1000
        self.pitch = self.data["line_pitch"]
        self.bars = {}
        ns = {"s": "http://www.w3.org/2000/svg"}
        svg_file = self.directory / "active/R545_vectors.svg"
        if sha(svg_file) != EXPECTED_SVG:
            raise ValueError("R545 case SVG digest mismatch")
        self.svg_sha256 = sha(svg_file)
        root = ET.parse(svg_file).getroot()
        groups = {int(g.attrib["data-encoding"][2:], 16): g for g in root.findall("s:g", ns)
                  if "data-encoding" in g.attrib}
        for c in BASE:
            g = self.data["glyphs"][self.mapping[c]]
            self.paths[c] = [svg_outline(g["path"])]
            self.bounds[c] = svg_bounds(g["path"])
            self.control_bounds[c] = svg_bounds(g["path"], True)
            self.path_hashes[c] = hashlib.sha256(g["path"].encode()).hexdigest()
            self.advances[c] = self.data["advance"]
            if groups[ord(c)].find("s:path", ns).attrib["d"] != g["path"]:
                raise ValueError("SVG / JSON outline mismatch for " + c)
            if c.isalpha():
                group = groups[ord(c.upper())]
                if group.find("s:path", ns).attrib["d"] != g["path"]:
                    raise ValueError("Uppercase body mismatch for " + c)
                bar = {k: float(v) for k, v in group.find("s:rect", ns).attrib.items()}
                if abs(bar["height"] - self.data["bar_thickness"]) > 1e-8:
                    raise ValueError("Uppercase thickness mismatch")
                if abs(bar["x"] - self.data["bar_inset"]) > 1e-8:
                    raise ValueError("Uppercase inset mismatch")
                self.bars[c.upper()] = bar
                self.paths[c.upper()] = [self.paths[c][0], rectangle(**bar)]
                b = self.bounds[c]
                self.bounds[c.upper()] = (min(b[0], bar["x"]), b[1],
                                          max(b[2], bar["x"] + bar["width"]), bar["y"] + bar["height"])
                cb = self.control_bounds[c]
                self.control_bounds[c.upper()] = (min(cb[0], bar["x"]), cb[1],
                                                   max(cb[2], bar["x"] + bar["width"]),
                                                   max(cb[3], bar["y"] + bar["height"]))
                self.advances[c.upper()] = self.data["advance"]
        self.paths[" "] = []
        self.advances[" "] = self.data["advance"]
        self.median26 = statistics.median(self.bounds[c][3] - self.bounds[c][1] for c in BASE[:26])
        self.median36 = statistics.median(self.bounds[c][3] - self.bounds[c][1] for c in BASE)

    def shape(self, text):
        x, out = 0, []
        for c in text:
            if c not in self.paths:
                raise ValueError("R545 out-of-scope character " + repr(c))
            out.append((self.paths[c], x, 0))
            x += self.advances[c]
        return out, x


class HbInfo(C.Structure):
    _fields_ = [("codepoint", C.c_uint32), ("mask", C.c_uint32), ("cluster", C.c_uint32),
                ("var1", C.c_uint32), ("var2", C.c_uint32)]


class HbPosition(C.Structure):
    _fields_ = [("x_advance", C.c_int32), ("y_advance", C.c_int32),
                ("x_offset", C.c_int32), ("y_offset", C.c_int32), ("var", C.c_uint32)]


class HarfBuzz:
    def __init__(self, filename, upm):
        self.lib = C.CDLL(ctypes.util.find_library("harfbuzz"))
        spec = {
            "hb_blob_create_from_file_or_fail": (C.c_void_p, [C.c_char_p]),
            "hb_face_create": (C.c_void_p, [C.c_void_p, C.c_uint]),
            "hb_font_create": (C.c_void_p, [C.c_void_p]),
            "hb_font_set_scale": (None, [C.c_void_p, C.c_int, C.c_int]),
            "hb_ot_font_set_funcs": (None, [C.c_void_p]),
            "hb_buffer_create": (C.c_void_p, []),
            "hb_buffer_add_utf8": (None, [C.c_void_p, C.c_char_p, C.c_int, C.c_uint, C.c_int]),
            "hb_buffer_set_direction": (None, [C.c_void_p, C.c_int]),
            "hb_buffer_set_script": (None, [C.c_void_p, C.c_uint32]),
            "hb_language_from_string": (C.c_void_p, [C.c_char_p, C.c_int]),
            "hb_buffer_set_language": (None, [C.c_void_p, C.c_void_p]),
            "hb_shape": (None, [C.c_void_p, C.c_void_p, C.c_void_p, C.c_uint]),
            "hb_buffer_get_glyph_infos": (C.POINTER(HbInfo), [C.c_void_p, C.POINTER(C.c_uint)]),
            "hb_buffer_get_glyph_positions": (C.POINTER(HbPosition), [C.c_void_p, C.POINTER(C.c_uint)]),
            "hb_buffer_destroy": (None, [C.c_void_p]),
            "hb_version_string": (C.c_char_p, []),
        }
        for name, (result, args) in spec.items():
            f = getattr(self.lib, name)
            f.restype, f.argtypes = result, args
        self.blob = self.lib.hb_blob_create_from_file_or_fail(str(filename).encode())
        if not self.blob:
            raise ValueError("HarfBuzz cannot load font")
        self.face = self.lib.hb_face_create(self.blob, 0)
        self.font = self.lib.hb_font_create(self.face)
        self.lib.hb_ot_font_set_funcs(self.font)
        self.lib.hb_font_set_scale(self.font, upm, upm)
        self.version = self.lib.hb_version_string().decode()

    def shape(self, text):
        lib = self.lib
        buf = lib.hb_buffer_create()
        data = text.encode()
        lib.hb_buffer_add_utf8(buf, data, len(data), 0, len(data))
        lib.hb_buffer_set_direction(buf, 4)
        lib.hb_buffer_set_script(buf, int.from_bytes(b"Latn", "big"))
        lib.hb_buffer_set_language(buf, lib.hb_language_from_string(b"en", -1))
        lib.hb_shape(self.font, buf, None, 0)
        count = C.c_uint()
        infos = lib.hb_buffer_get_glyph_infos(buf, C.byref(count))
        positions = lib.hb_buffer_get_glyph_positions(buf, C.byref(count))
        x, out = 0, []
        for i in range(count.value):
            p = positions[i]
            out.append((int(infos[i].codepoint), x + p.x_offset, p.y_offset))
            x += p.x_advance
        lib.hb_buffer_destroy(buf)
        return out, x


class FontInventory:
    def __init__(self, name, filename):
        self.name, self.input_path = name, Path(filename)
        self.sha256 = sha(filename)
        self.font = TTFont(filename)
        self.gs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.glyph_order = self.font.getGlyphOrder()
        self.upm = self.font["head"].unitsPerEm
        hhea = self.font["hhea"]
        self.pitch = hhea.ascent - hhea.descent + hhea.lineGap
        self.paths, self.bounds, self.control_bounds, self.advances = {}, {}, {}, {}
        self._glyph_paths = {}
        self.hb = HarfBuzz(filename, self.upm)
        for c in FULL + " ":
            if ord(c) not in self.cmap:
                continue
            name = self.cmap[ord(c)]
            self.paths[c] = self.get_paths(name)
            self.advances[c] = self.font["hmtx"][name][0]
            pen = BoundsPen(self.gs)
            self.gs[name].draw(pen)
            if pen.bounds:
                self.bounds[c] = tuple(float(v) for v in pen.bounds)
                pen = ControlBoundsPen(self.gs)
                self.gs[name].draw(pen)
                self.control_bounds[c] = tuple(float(v) for v in pen.bounds)
        if any(c not in self.bounds for c in BASE):
            raise ValueError(name + " lacks base36 coverage")
        self.median26 = statistics.median(self.bounds[c][3] - self.bounds[c][1] for c in BASE[:26])
        self.median36 = statistics.median(self.bounds[c][3] - self.bounds[c][1] for c in BASE)

    def get_paths(self, name):
        if name not in self._glyph_paths:
            pen = OutlinePen(self.gs)
            self.gs[name].draw(pen)
            path = pen.path()
            self._glyph_paths[name] = [] if path is None else [path]
        return self._glyph_paths[name]

    def shape(self, text):
        shaped, advance = self.hb.shape(text)
        if any(gid == 0 for gid, _, _ in shaped):
            raise ValueError(self.name + " missing requested glyph")
        return [(self.get_paths(self.glyph_order[gid]), x, y) for gid, x, y in shaped], advance


def scale_for(inventory, body_px, normalization="median36", pixel_ratio=1):
    return body_px * pixel_ratio / getattr(inventory, normalization)


def render_placed(placements, width, height, sigma=0):
    renderer = RendererAgg(int(width), int(height), 96)
    renderer.clear()
    gc = renderer.new_gc()
    gc.set_foreground((0, 0, 0, 1))
    gc.set_linewidth(0)
    gc.set_antialiased(True)
    gc.set_snap(False)
    for paths, transform in placements:
        for path in paths:
            renderer.draw_path(gc, path, transform, rgbFace=(0, 0, 0, 1))
    coverage = np.asarray(renderer.buffer_rgba())[:, :, 3].astype(np.float32) / 255
    if sigma:
        coverage = gaussian_filter(coverage, sigma=sigma, mode="constant", cval=0, truncate=5)
    return coverage


def render_text(inventory, text, body_px=14, normalization="median36", phase=(.375, .25),
                sigma=0, pixel_ratio=1, width=None, height=None, origin=None, baseline=None):
    scale = scale_for(inventory, body_px, normalization, pixel_ratio)
    glyphs, advance = inventory.shape(text)
    origin = (6 + phase[0]) * pixel_ratio if origin is None else origin
    # Common ample physical canvas; it never changes alignment by glyph ink.
    baseline = (body_px * 2.5 + 8 + phase[1]) * pixel_ratio if baseline is None else baseline
    height = math.ceil((body_px * 4 + 20) * pixel_ratio) if height is None else height
    width = math.ceil(advance * scale + origin + 8 * pixel_ratio) if width is None else width
    placements = [(paths, Affine2D().scale(scale).translate(origin + x * scale, height - baseline + y * scale))
                  for paths, x, y in glyphs]
    out = render_placed(placements, width, height, sigma * pixel_ratio)
    return out, {"advance_px": advance * scale, "scale_px_per_unit": scale,
                 "baseline_from_top_px": baseline, "origin_x_px": origin,
                 "width_px": width, "height_px": height}


def as_image(coverage):
    return Image.fromarray(np.rint(255 * (1 - np.clip(coverage, 0, 1))).astype(np.uint8))


def ink_bbox(coverage, threshold=0):
    y, x = np.nonzero(coverage > threshold)
    return None if len(x) == 0 else [int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1]


def angular_degrees(body_px96, distance_mm=600):
    return math.degrees(2 * math.atan(body_px96 * 25.4 / 96 / (2 * distance_mm)))
