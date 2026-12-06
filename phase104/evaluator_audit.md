# Exact native evaluation reuse

`FastNative` retains the Phase 102 four-identity fixture and its unchanged policy. It caches evidence, not decisions. Every evaluation reconstructs the native batch and recomputes all pair, family, load, visibility, area and contextual residuals from the current state.

## Wasted work removed

The previous evaluator extracted identical latent paths twice, once for the legacy observer and again for the anchored diagnostic. It also reconstructed unchanged identities' descriptors, repeated pair comparisons that involved no changed identity, and rebuilt every shifted optical basis during each local derivative probe.

The new evaluator computes the two descriptors together, reuses exact coverage-byte-keyed descriptors and ordered pair scores, and caches each identity's optical basis. The complete scene basis is then reassembled in the original order. Context Gram products, exhaustive context enumeration, nuisance enumeration, tie handling and minimum reductions remain identical to Phase 100. Legacy pair orientation remains higher identity index first; anchored orientation remains lower index first. No module-global function is replaced.

Caches are bounded per evaluator: 256 descriptors, 2,048 legacy pairs, 2,048 anchored pairs, 64 optical bases and four full contextual results. No prior glyph, per-glyph acceptance or proposal bank is introduced. Native geometry is still recomputed for the whole batch. `FastNative` is not safe for concurrent calls on the same mutable model instance.

## Failure classification fixed

Only errors from native geometry construction and rasterization become invalid-candidate results. Observer exceptions propagate instead of being silently reported as invalid geometry. The original `Native.eval` wrapped the entire `assess_model` call in `except ValueError`, which could hide observer defects. A focused injected observer-error regression confirms the new boundary.

## Verification

`test_fast_native.py` checks baseline, four separate local perturbations, a joint perturbation, simultaneous topology changes, a repeated baseline and empty native geometry. A second small-cache evaluator exercises eviction. Across these valid cases, **2,990 float64 residual comparisons are byte-for-byte identical**, with identical constraint insertion order. Complete contextual and family witnesses also match. Exact copies and empty geometry remain rejected; observer errors are visible.

On this runtime, the nine-state sequence took 7.638 seconds with the original evaluator and 4.324 seconds with the new evaluator, an observed **1.77× speedup**. This timing includes native construction and complete evaluation. It is one measured sequence, not a production-scale performance guarantee. Full contextual scores are still rescanned; no sampling or approximation was introduced.

Evidence is in `fast_native_validation.json`. Run with the restored project environment:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/test_fast_native.py
```

These tests establish implementation parity on the four-identity fixture. They do not establish feasibility, adequacy of the observer, 36-identity scaling or human reading performance.
