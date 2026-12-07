# Phase152 architecture audit

The Phase119 high-level constrained bilevel inverse-design architecture remains appropriate. Its implemented Phase146–152 inner recognition model and outer proposal/search policy are materially weaker than the intended architecture. Source-level findings and a new exact group-hypothesis coverage audit follow. This is not a new synthesis or empirical human validation.

## Concrete source findings

1. **Recognition is a fixed learned comparison score, not a learned reader in the bilevel sense.** Phase146 solver.py Reader.primary compares intact exemplars against the current set, subtracts the intact self-match cost, and returns margins. Frozen coefficients fitted to eight-way novel-category choices are reused at 36-way alphabet size. There is no per-alphabet constrained adaptation of a human-calibrated reader or learned response distribution across perceptual uncertainty and contexts. Positive and high margins cannot imply learned human fluency. Coarea.py and Reader._pair use nearest local/relational arc matches in both directions; they can reuse one template feature repeatedly and do not enforce consistent joint structural correspondence. Per-anchor normalized relationship histograms discard actual correspondence binding. Reader.costs conditions via best and set mean; a shared structure present in a minority family can still be strong relative to the mean, rather than distinctive against that family's nearest competitors. Correct with jointly inferred persistent structural relationships, limited-capacity partial matching/ownership and uncertainty, rival-specific diagnostic evidence and restricted empirically justified adaptation. Earlier coarse region/transport fits failed transfer: do not simply replace current score with those failed fits or arbitrary graph-edit distance. Test revised mechanisms on existing evidence and frozen negative/conventional controls.
2. **Complete-group-loss coverage is severely incomplete.** Phase132 observer.py group_masks derives masks from disconnected components and eroded core splits at .6/1.2. Phase146 guard.py ContinuousGuard.pair returns positive infinity when the selected variant list is empty, so identities with no loss hypotheses cannot fail. A fresh count on the exact final selected Phase152 design gives 33/36 identities with zero hypotheses, and 11 total masks on only a (3), b (5), w (3), identically at 1x, 2x, 4x. Thus "0 complete-group-loss errors" applies only to those generated hypotheses, not all 36 identities' perceptually meaningful features. This also creates a plausible optimization incentive to merge/thicken or simplify geometry to avoid hypotheses; causal effect not yet isolated. Report tested/not-applicable/untested denominators separately, detect coverage gaming, infer multiscale uncertain structural parts within single connected regions. Do not require impossible recognition after removal of all identity evidence or impose a minimum component/feature count. Preserve the old result as a narrow diagnostic, not an acceptance proof.
3. **Context tests are optical, not learned contextual discrimination.** Phase146 context.py computes exact squared-distance differences to intact optical sequence templates, including adjacent Gaussian overlap. This is a useful physical guard, not a human joint response likelihood. Phase151 audit.py computes capacity ownership only for one weakest-pair context and blank alternative per resolution, and it is not used as the whole-set geometry objective. Integrate plausible uncertain position, assignment, migration and ambiguity into learned contextual recognition across actual competing identities; retain exhaustive optical audit separately.
4. **Birth/search distribution has a strong implicit topology bias.** Phase147 networks.py Networks.birth uses randomly positioned nodes, a Delaunay graph, minimum spanning tree, optional additional Delaunay edges, tapered ribbons, predominantly straight edges and optional cuts. Networks.births is a list of independent birth draws; Phase149 screen.py run initializes gs from that function before any joint recognition optimization. Joint evaluation of an independently sampled complete block is not coupled construction from the empty state. The proposal distribution favors connected branches and triangular cycles even though the retained geometry can be arbitrary. Phase149 propose repeatedly generates complete fresh network draws plus signed fields/open/close. Its screen_key prioritizes physical/loss restoration then affine separation, not learned recognition. Phase150 repair and Phase152 native shortlist only a few top-ranked candidates for exact learned evaluation; most directions never reach it. These observations explain plausible search bias but do not prove how much each mechanism contributes. Replace independent birth with simultaneous conflict-directed finite-region initialization/optimization; diversify free-form signed field/topology directions without a motif catalog. Use the actual robust reader for proposal direction and selection; preserve multiscale signed/free cubic machinery, exact full-set verification, and computational acceleration only where it does not systematically discard useful primary directions.
5. **Objective ordering can miss meaningful regressions.** Restoration keys use zero clipping and counts; once physical/optical rows are positive, many margins can become smaller without crossing zero. Width and mapping evaluations use unvalidated proxies. Do not elevate numerical positivity to adequacy or use arbitrary sums of unrelated metrics. Retain immutable acceptance-v1 and independent constraint families; human-supported uncertainty and robust rival/sequence discrimination must guide primary search, not merely be checked at the end.

## Exact hypothesis-coverage reproduction

Local archived source members compared byte-for-byte to files inspected: Phase146 coarea.py, solver.py, context.py, guard.py, frozen.json; Phase147 networks.py; Phase149 screen.py; Phase150 refine.py; Phase151 audit.py; Phase152 native.py; Phase152 selected.json. Git Phase132 observer.py blob d6bf0b07260f1e5f48bbdc759866cea1279ac906 matches local bytes. Phase152 results archive SHA256 2e2e0e6de6381061083713263e6355b0d1f8ceaa15c861593c2b4ae724e49817. Exact selected.json SHA256 e620dec9542b9eab751bb51dbe812a1193b09ecec591a7fae224c9e1f5295fea. Run from extracted repository root:

```python
import json
import shapely as S
from phase132.observer import Canvas, group_masks

j = json.load(open("phase152/selected.json"))
gs = [S.from_geojson(g) for g in j["regions"]]
mp = j["score"]["mapping"]
for scale in (1, 2, 4):
    c = Canvas(j["width"], scale=scale)
    counts = [len(group_masks(g, c)) for g in gs]
    print(scale, sum(x == 0 for x in counts), sum(counts),
          [(l, counts[i]) for l, i in zip("abcdefghijklmnopqrstuvwxyz0123456789", mp) if counts[i]])
```

Output:
```
1 33 11 [('a', 3), ('b', 5), ('w', 3)]
2 33 11 [('a', 3), ('b', 5), ('w', 3)]
4 33 11 [('a', 3), ('b', 5), ('w', 3)]
```

No response outcomes accessed from the independent reserve; no acquisition, acceptance change or new design. Prior visual rejection remains authoritative. Implement structural hypothesis coverage and primary reader/search integration before further full-count generation. Use Phase152 as a negative fixture only. Do not impose fixed families, topology counts, stroke grammar, uniform complexity or uniform thickness. Preserve all current checks while fixing blind spots; no relaxation. No need for new user data at this stage.
