# Phase114 — adaptive arbitrary curve regions

## Work and result

Phase113's restricted stroke-pool method remains rejected. Implemented adaptive line/cubic contour conversion and actual cubic control-point updates using Phase112's exact pixel-area boundary derivative, without stroke skeletons, fixed anchors, prescribed shape families, vertex count quotas or a drawability objective. Numerical tessellation only approximates the continuous curves during integration. No glyph synthesis, observer admission or qualification.

Protocol CURVE_PROTOCOL.md (370cde2). Exact tested source and evidence committed 95ae9dd33ea60a74153ce58584a0d49cea8728a7. curve-evidence.zip, 93739 bytes, SHA256 c9436feea2fe8e8bbb514fbd78bbadfc3aa2c9bbe959b6ba72e4cd9c9ee20538, Git blob d9e81656c07e0295eb9caa91e4ea8216d8b4ba2f. Source curve_regions.py, audit_curves.py. Input Phase112 frozen subpixel evidence SHA256 24ffc1754663a8d5c012265e95394df914935864bf72012fb1e1c0970a923497 verified; all sixteen final regions retained including the fragmented branch. Local Python, NumPy, Shapely, SciPy, CairoSVG, Pillow versions recorded in ZIP; no dependency installs or Actions usage. Commands: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase114/audit_curves.py phase112/subpixel-edit-evidence.zip OUT [indices]. With no indices runs derivative oracle. Complete JSON rows, SVG paths, failures and held-out coverage evidence included.

## Representation and derivative

Partition closed oriented ring into two arcs, recursively split on fitting residual, propose line or free two-handle cubic under chord-length parameterization. Validate bidirectional polyline Hausdorff distance on sampled source and flattened fit (not an exact continuous-source certificate). De Casteljau subdivision based on distance of control points to finite chord, then polygonal native integration. Differentiate through fixed subdivision sample positions by multiplying exact polygon area gradient by Bernstein basis; shared endpoints and independent cubic handles. Freeze tessellation during derivative, re-tessellate/re-evaluate before accepting motion. Curves can vary continuously, not only smoothed after polygonal optimization.

Fresh curved oracle, exterior/counter and separate component: analytic -0.18974599501137657 vs central difference -0.18974599735877007, absolute error 2.34739e-9. One actual free-control move accepted on supervised area recovery: .000302985759518 -> .000170379397572. Not a perceptual objective.

## Geometry diagnostics

Mean source polygon vertices 211.4375. Raw trial failure: fixture 10 at initial conversion had a tiny ring collapse to two chords, leading to LinearRing error. Retained error and repaired by preserving original edges when initial fitting yields fewer than three segments. This is a conservative implementation fallback, not a geometric restriction: even valid two-cubic rings may fall back unnecessarily; improve using finer tessellation/topology checking before exact edge fallback. Other raw fits can self-intersect or create invalid contacts; record all invalid fits. Safe fit backs off to finer approximation up to eight tries then preserves exact polygon. Validity and source component/hole count checked at both flattening tolerances. This does not prove continuous curve topology, nor correct the pre-existing failed branch topology.

| requested fit tolerance px | raw valid /16 | safe source topology /16 | mean segments | mean cubics | mean source IoU | min source IoU | backoff cases |
|---:|---:|---:|---:|---:|---:|---:|---:|
| .025 | 15 | 16 | 118.125 | 14.4375 | .99882369 | .99789580 | 1 |
| .05 | 16 | 16 | 69.1875 | 13.25 | .99668483 | .99479852 | 0 |
| .1 | 15 | 16 | 40.0 | 10.0625 | .99329652 | .98892460 | 1 |
| .2 | 14 | 16 | 25.5 | 7.5625 | .98730006 | .98157081 | 2 |

Fine flattening .00125 versus .005: worst raw symmetric-difference .06389 native square px. Independent CairoSVG output vs fine exact polygon coverage on valid raw fits: worst native RMSE .00995982, worst 8x-area-downsampled RMSE .00133503, worst 8x per-pixel absolute error .00969424. Native/export parity is not certified; no cutoff adopted. Geometry preservation is relative to source, not perceptual or original-target accuracy. Source geometries are controls, never seed glyphs. Current safe fit only rechecks topology/validity; future exact perceptual transaction must independently compare area/structural evidence and reject harmful approximation. No shape quota or compression reward chosen.

## Next

Integrate free cubic boundary motion and refinement into the joint Phase112 region exchange, preserving a finite, checkpointed whole-set transaction and arbitrary new topology. Prioritize the actual recognition objective: ShapeComp failed glyph-like transfer; do not repeat pure pixel-margin or stroke-bank search. Watson–Ahumada 2008 (DOI 10.1167/8.4.17) uses 2005 Standard A radial/oblique CSF, separately divided by mean OTF for neural filter and paired with condition-specific OTF; match full decision-stage and optics, not just Gaussian distance. 2005 Table 5 source https://courses.washington.edu/psy448/pdf/Watson-2005-jov-5-9-6.pdf p.737 inspected: HPmH parameters gain 373.08, f0 4.1726, f1 1.3625, a .8493, exponent .7786, peak 217.3 at 3.45 c/deg. No new observer implemented or validated this step. Need original stimuli and empirical data, exact conditions, published numerical comparison. The unqualified full-count development authorization remains in AGENTS, but no need to produce another invalid shape set just to display one. Both scientific gates blocked. No candidate generated.
