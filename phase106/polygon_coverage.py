"""Area coverage of the hardened polygon, without subpixel point sampling."""
from functools import lru_cache
import numpy as np
import shapely as S

@lru_cache(maxsize=32)
def pixels(cell, offset, scale):
    w, h = (round(v * scale) for v in cell)
    y, x = np.meshgrid(np.arange(h) / scale + offset[1],
                       np.arange(w) / scale + offset[0], indexing='ij')
    return S.box(x, y, x + 1 / scale, y + 1 / scale)

def area_coverage(shapes, cell, offset=(0., 0.), scale=2):
    grid = pixels(tuple(cell), tuple(offset), scale)
    out = []
    for shape in shapes:
        if not shape.is_valid or shape.is_empty:
            raise ValueError('empty or invalid native geometry')
        if min(shape.bounds[:2]) < 0 or shape.bounds[2] > cell[0] or shape.bounds[3] > cell[1]:
            raise ValueError('ink outside cell')
        S.prepare(shape)
        inside = S.covers(shape, grid)
        boundary = S.intersects(shape, grid) & ~inside
        coverage = inside.astype(float)
        coverage[boundary] = S.area(S.intersection(shape, grid[boundary])) * scale ** 2
        if coverage.min() < -1e-12 or coverage.max() > 1 + 1e-12:
            raise ValueError('invalid polygon coverage')
        out.append(np.clip(coverage, 0, 1))
    return np.stack(out)
