from __future__ import annotations

import json
import unittest

import numpy as np

import engine
from test_engine import glyph

C = json.loads((engine.HERE / "config.json").read_text())


class OperationalRenderingTests(unittest.TestCase):
    def test_padded_render_preserves_exact_native_crop(self):
        tree = engine.load_svg(engine.HERE / "baseline" / "T021_G6_approved_123.svg.gz")
        for label in "ai":
            for px in [C["analysis_px"], *C["native_sizes"]]:
                for phase in C["native_phases"]:
                    g = engine.groups(tree)[label]
                    normal = engine.render(g, px, phase)
                    padded = engine.render(g, px, phase, padding=px)
                    np.testing.assert_array_equal(normal, padded[px:-px, px:-px])

    def test_t030_collision_at_operational_resolution(self):
        w = glyph([("M89 368 C43 482 129 566 208 451 C275 583 353 476 307 376 C278 308 197 288 173 201", 51),
                   ("M173 201 Q130 105 218 4", 49.98)])
        z = glyph([("M80 577 L324 577 L324 345 L171 345 L171 103 Q172 36 314 -24", 51)])
        score = engine.similarity(
            engine.describe(engine.render(w, C["analysis_px"]), C),
            engine.describe(engine.render(z, C["analysis_px"]), C), C)
        self.assertGreater(score, C["collision_threshold"])


if __name__ == "__main__":
    unittest.main()
