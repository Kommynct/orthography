"""Task-aware human-perception evidence fusion v1. EXPOSED DEVELOPMENT ONLY.

Separate from frozen geometry_observer.py and independent_prescore.py. Shared
quantity is relative geometry-based rival evidence; each experimental task
retains a distinct correctness mechanism. No sealed outcomes or protected
source partitions are read by this module.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import minimize, minimize_scalar
from scipy.special import expit, logsumexp

import collins_observer as collins

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
COLLINS_SHA256 = "fccbaff571899f0c0c1685c71db0b171299034ef50bb08421b71b4183f4117ab"
FROZEN_160_BLOB = "a05325fc881410332ff4b26f68c659495c7b4e4e"
DISTANCES_164_BLOB = "f54953dce9873a72844f60b2418a3481b480bbce"
RESULTS_164_BLOB = "d8040017c847eb15df99dc5e9997c2998f301c99"
FAMILY = {
    "collins": ("EXPOSED_DEV", "nine_way_identification", "collins_radial_2024"),
    "sable": ("EXPOSED_DEV", "six_way_delayed_matching", "sable_meyer_2022"),
}
SOURCE_TREE = "204a4d6daa3b09df416aaa78d67d80772b2615f0"
SOURCE_REPO = "MaxencePajot/geometry_in_neural_networks"
BETA_MAX = 30.0


@dataclass(frozen=True)
class Episode:
    reader: int
    target: int
    offered: tuple[int, ...]
    counts: tuple[int, ...]
    presentations: int = 1

    @property
    def responses(self) -> int:
        return sum(self.counts)

    @property
    def wrong(self) -> int:
        return self.responses - self.counts[self.offered.index(self.target)]


@dataclass
class Evidence:
    name: str
    family: str
    task: str
    labels: tuple[str, ...]
    distances: np.ndarray
    episodes: list[Episode]
    readers: int

    def validate(self) -> None:
        if self.name not in FAMILY or (FAMILY[self.name][0] != "EXPOSED_DEV"
                or (self.task, self.family) != FAMILY[self.name][1:]):
            raise ValueError("source is not registered exposed development evidence")
        n = len(self.labels)
        d = np.asarray(self.distances)
        if (n < 3 or len(set(self.labels)) != n or d.shape != (n, n)
                or not np.all(np.isfinite(d)) or np.any(d < 0)
                or not np.allclose(d, d.T, atol=1e-10)
                or not np.allclose(np.diag(d), 0., atol=1e-10)):
            raise ValueError("invalid optical distance or identity inventory")
        if self.readers < 2 or not self.episodes:
            raise ValueError("insufficient development reader data")
        seen = set()
        for x in self.episodes:
            if (not 0 <= x.reader < self.readers or not 0 <= x.target < n
                    or len(x.offered) != (9 if self.name == "collins" else 6)
                    or len(set(x.offered)) != len(x.offered)
                    or x.target not in x.offered
                    or len(x.counts) != len(x.offered)
                    or any(not 0 <= i < n for i in x.offered)
                    or any(type(v) is not int or v < 0 for v in x.counts)
                    or type(x.presentations) is not int or x.presentations <= 0
                    or x.responses > x.presentations):
                raise ValueError("invalid actual offered-set/count record")
            key = (x.reader, x.target, x.offered)
            if key in seen:
                raise ValueError("duplicate reader/target/offer episode")
            seen.add(key)


def git_blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\x00" + raw).hexdigest()


def pinned_json(path: Path, blob: str) -> dict:
    raw = path.read_bytes()
    if git_blob_sha(raw) != blob:
        raise ValueError("changed exposed source or distance provenance")
    return json.loads(raw)


def collins_evidence() -> Evidence:
    if hashlib.sha256(collins.DATA.read_bytes()).hexdigest() != COLLINS_SHA256:
        raise ValueError("Collins data source not pinned")
    counts, _ = collins.load_counts()
    d = collins.optical_distance({x: collins.image_mask(x) for x in collins.IDS})
    records = []
    for r in range(len(collins.READERS)):
        for i in range(len(collins.IDS)):
            records.append(Episode(r, i, tuple(range(len(collins.IDS))),
                                   tuple(int(v) for v in counts[r, i]),
                                   collins.TRIALS_PER_TARGET))
    evidence = Evidence("collins", "collins_radial_2024",
                        "nine_way_identification", tuple(collins.IDS), d,
                        records, len(collins.READERS))
    evidence.validate()
    return evidence


def _get_exposed_dev_file(path: str, expected_blob: str) -> bytes:
    if (not path.startswith("2_shape_LoT/language_shapes/")
            or "/" in path.removeprefix("2_shape_LoT/language_shapes/")
            or len(expected_blob) != 40
            or any(c not in "0123456789abcdef" for c in expected_blob)):
        raise ValueError("source outside pinned exposed development manifest")
    url = ("https://raw.githubusercontent.com/" + SOURCE_REPO + "/"
           + SOURCE_TREE + "/" + path)
    with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": "orthography-task-fusion-v1"}),
            timeout=20) as response:
        if response.status != 200:
            raise ValueError("source not available")
        raw = response.read(150_001)
    if len(raw) > 150_000 or git_blob_sha(raw) != expected_blob:
        raise ValueError("exposed raw source blob mismatch")
    return raw


def sable_evidence() -> Evidence:
    """Only fetch the 50 already-exposed DEV readers, NEVER the 75 HOLD files."""
    frozen = pinned_json(ROOT / "phase160/FROZEN.json", FROZEN_160_BLOB)
    distances = pinned_json(ROOT / "phase164/DISTANCES.json", DISTANCES_164_BLOB)
    old = pinned_json(ROOT / "phase164/results.json", RESULTS_164_BLOB)
    if (frozen["source"] != SOURCE_REPO or frozen["tree"] != SOURCE_TREE
            or len(frozen["dev"]) != 50 or len(frozen["hold"]) != 75
            or len(frozen["labels"]) != 68 or distances["labels"] != frozen["labels"]
            or distances["paths"] != frozen["paths"] or old["n"] != 3400
            or old["wrong"] != 65):
        raise ValueError("changed or incompatible exposed development inventory")
    lookup = {"./" + p: i for i, p in enumerate(frozen["paths"])}
    records, observed = [], {}
    for r, file in enumerate(frozen["dev"]):
        # No content-addressed file in frozen["hold"] is ever requested.
        raw = _get_exposed_dev_file(file["path"], file["sha"])
        rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        need = {"trial_type", "trial_index", "ID", "responses",
                "reference", "distractors", "rot"}
        if not need.issubset(rows.fieldnames or ()):
            raise ValueError("Sable response schema changed")
        seen_targets, seen_trials = set(), set()
        for row in rows:
            if row["trial_type"] != "oddball-grid-img":
                continue
            target = row["reference"]
            if target.startswith("./stimuli_train/"):
                continue
            if target not in lookup:
                raise ValueError("unknown experimental target")
            i = lookup[target]
            opts = tuple(lookup[p] for p in row["distractors"].split(","))
            if len(opts) != 6 or len(set(opts)) != 6 or i not in opts:
                raise ValueError("non-six-choice source presentation")
            if row["responses"] not in lookup:
                raise ValueError("missing or non-offered response")
            j = lookup[row["responses"]]
            if j not in opts or row["rot"] != "0,0,0,0,0,0":
                raise ValueError("outcome or original experimental orientation changed")
            trial = row["trial_index"]
            if not trial or trial in seen_trials or i in seen_targets:
                raise ValueError("repeated trial/target for one reader")
            seen_trials.add(trial)
            seen_targets.add(i)
            counts = tuple(int(k == j) for k in opts)
            records.append(Episode(r, i, opts, counts))
            key = str(i * 68 + j)
            observed[key] = observed.get(key, 0) + 1
        if len(seen_targets) != 68:
            raise ValueError("incomplete Sable development reader schedule")
    if (len(records) != 3400 or sum(x.wrong for x in records) != 65
            or observed != old["observed"]):
        raise ValueError("Sable count parity against archived exposed Phase164 failed")
    d = np.asarray(distances["M"]["pixel64"], dtype=float)
    evidence = Evidence("sable", "sable_meyer_2022",
                        "six_way_delayed_matching", tuple(frozen["labels"]),
                        d, records, 50)
    evidence.validate()
    return evidence


def _train(e: Evidence, held_fold: int) -> list[Episode]:
    return [x for x in e.episodes if x.reader % 5 != held_fold]


def _test(e: Evidence, held_fold: int) -> list[Episode]:
    return [x for x in e.episodes if x.reader % 5 == held_fold]


def nearest(e: Evidence, x: Episode, d: np.ndarray | None = None) -> float:
    mat = e.distances if d is None else d
    return min(float(mat[x.target, j]) for j in x.offered if j != x.target)


def fit_error(e: Evidence, rows: list[Episode], d: np.ndarray | None = None) -> tuple[float, float]:
    if not rows:
        raise ValueError("empty train fold")
    x = np.asarray([nearest(e, item, d) for item in rows], dtype=float)
    n = np.asarray([item.responses for item in rows], dtype=float)
    w = np.asarray([item.wrong for item in rows], dtype=float)
    if not 0 < sum(w) < sum(n):
        raise ValueError("error calibration unidentifiable at all-zero/all-one boundary")
    q = float(sum(w) / sum(n))
    start = [math.log(q / (1 - q)), 1.]
    def loss(theta):
        z = theta[0] - theta[1] * x
        p = expit(z)
        delta = n * p - w
        return (float(np.sum(n * np.logaddexp(0., z) - w * z)),
                np.asarray([delta.sum(), -float(np.dot(delta, x))]))
    fitted = minimize(loss, start, jac=True, method="L-BFGS-B",
                      bounds=[(-12., 12.), (0., 30.)],
                      options={"maxiter": 250, "ftol": 1e-12})
    if not fitted.success or not np.all(np.isfinite(fitted.x)):
        raise ValueError("nonconverged task-specific error fit")
    return tuple(float(v) for v in fitted.x)


def rival_nll(e: Evidence, rows: list[Episode], beta: float,
              d: np.ndarray | None = None) -> float:
    if not 0 <= beta <= BETA_MAX or not math.isfinite(beta):
        raise ValueError("invalid rival scale")
    mat = e.distances if d is None else d
    loss = 0.
    for item in rows:
        if not item.wrong:
            continue
        ds = np.asarray([mat[item.target, j] for j in item.offered
                         if j != item.target], dtype=float)
        actual = [item.counts[k] for k, j in enumerate(item.offered)
                  if j != item.target]
        loss += item.wrong * float(logsumexp(-beta * ds))
        loss += beta * float(np.dot(actual, ds))
    return loss


def fit_beta(e: Evidence, rows: list[Episode], d: np.ndarray | None = None) -> float:
    if sum(item.wrong for item in rows) == 0:
        raise ValueError("no observed wrong-choice evidence")
    fitted = minimize_scalar(lambda b: rival_nll(e, rows, float(b), d),
                             bounds=(0., BETA_MAX), method="bounded",
                             options={"xatol": 1e-7, "maxiter": 250})
    if not fitted.success or not math.isfinite(fitted.fun):
        raise ValueError("nonconverged conditional rival fit")
    return float(fitted.x)


def fit_joint_beta(a: Evidence, a_rows: list[Episode],
                   b: Evidence, b_rows: list[Episode],
                   sigma: float | None) -> tuple[float, float]:
    """sigma=None: full sharing; positive finite sigma: explicit ridge sensitivity."""
    if sigma is None:
        f = minimize_scalar(lambda beta: rival_nll(a, a_rows, beta)
                           + rival_nll(b, b_rows, beta),
                           bounds=(0., BETA_MAX), method="bounded",
                           options={"xatol": 1e-7})
        if not f.success:
            raise ValueError("joint beta failed")
        return float(f.x), float(f.x)
    if sigma <= 0 or not math.isfinite(sigma):
        raise ValueError("positive declared prior scale required")
    start = [fit_beta(a, a_rows), fit_beta(b, b_rows)]
    def loss(x):
        return (rival_nll(a, a_rows, float(x[0])) +
                rival_nll(b, b_rows, float(x[1])) +
                float((x[0] - x[1]) ** 2) / (2 * sigma**2))
    fit = minimize(loss, start, method="L-BFGS-B",
                   bounds=[(0., BETA_MAX)] * 2,
                   options={"maxiter": 250, "ftol": 1e-11})
    if not fit.success or not np.all(np.isfinite(fit.x)):
        raise ValueError("partial-pooling fit failed")
    return float(fit.x[0]), float(fit.x[1])


def predict(e: Evidence, item: Episode, risk: tuple[float, float],
            beta: float, d: np.ndarray | None = None) -> np.ndarray:
    if beta < 0 or beta > BETA_MAX or not math.isfinite(beta):
        raise ValueError("beta must be calibrated")
    mat = e.distances if d is None else d
    error = float(expit(risk[0] - risk[1] * nearest(e, item, mat)))
    other = np.asarray([k for k, j in enumerate(item.offered)
                        if j != item.target], dtype=int)
    weights = -beta * np.asarray([mat[item.target, item.offered[k]]
                                  for k in other], dtype=float)
    rival = np.exp(weights - logsumexp(weights))
    p = np.zeros(len(item.offered), dtype=float)
    p[other] = error * rival
    p[item.offered.index(item.target)] = 1 - error
    return p


def coarsened_binary_correctness(p: np.ndarray, correct_index: int) -> tuple[float, float]:
    """Same multinomial trial coarsened once; NEVER a second independent witness."""
    if (p.ndim != 1 or len(p) < 2 or not 0 <= correct_index < len(p)
            or np.any(p < 0) or not np.all(np.isfinite(p))
            or not math.isclose(float(p.sum()), 1., abs_tol=1e-10)):
        raise ValueError("invalid complete choice probabilities")
    q = float(p[correct_index])
    return q, 1. - q


def binary_wrong_identity_bounds(correct_probability: float, choices: int) -> dict:
    """Sharp bounds: binary correctness cannot identify any directed wrong rival."""
    if (type(choices) is not int or choices < 3 or
            not math.isfinite(correct_probability)
            or not 0 <= correct_probability <= 1):
        raise ValueError("invalid binary identification evidence")
    wrong = 1. - correct_probability
    return {"wrong_total": wrong, "each_wrong_rival_lower": 0.,
            "each_wrong_rival_upper": wrong,
            "rival_sum_constraint": wrong,
            "point_identified": wrong == 0.}


def measurement_likelihood(task: str, response: int, probability: float,
                           *, source_link_verified: bool = False) -> float:
    """Binary/threshold measurements stay task-specific without a verified link."""
    if task not in {"binary_correctness", "pairwise_discrimination",
                    "binary_detection", "similarity", "contrast_threshold", "reaction_time"}:
        raise ValueError("unknown observation task")
    if task != "binary_correctness" or not source_link_verified:
        raise ValueError("ABSTAIN: no experimentally justified geometry-to-task link")
    if response not in (0, 1) or not 0 <= probability <= 1:
        raise ValueError("invalid binary coarsening")
    return -math.log(max(probability if response else 1 - probability, 1e-300))


def shuffled_geometry(e: Evidence) -> np.ndarray:
    """Fixed source-only negative control; never change offered identity labels."""
    rng = np.random.default_rng(186 if e.name == "collins" else 164)
    permutation = rng.permutation(len(e.labels))
    return e.distances[np.ix_(permutation, permutation)]
