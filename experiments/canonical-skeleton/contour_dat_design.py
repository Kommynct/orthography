"""Verify Experiment 1 recorded stimulus schedules and explicit source metadata, not responses."""
import hashlib
import itertools
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from contour_dat_format import manifest
from contour_learning_design import require
from contour_learning_linkage import load_design
from recognition_sources import get, file_meta, next_page
from recognition_source_followup import download
from contour_raw_source import HEADER_TERMS

ROOT = Path(__file__).parent
PRIOR = ROOT / "results/contour-dat-format/contour-dat-format-20261212-01/source.json"
PRIOR_BLOB = "e3a0d2ed956f91499a66e16951191362ed5d2164"
SAFE_WORDS = HEADER_TERMS | set("""
    experiment experimental experiments file data subject number participant session block trial
    condition category categories similarity high low highsimilarity lowsimilarity
    sim sim. interleaved interleave interleaving blocked blockwise sequential simultaneous
    response responses correct incorrect key pressed choice selected feedback
    target stimulus stimuli filename image fileinfo type code label
    program version started ended start end date time run total
    format practice test training study studyphase testphase order
    reaction latency duration seconds milliseconds accuracy result results
    trialtype trialnumber blocknumber subjectnumber conditionnumber
    corr_resp correctresp correctresponse respkey keypress reactiontime
    experimenter computer screen resolution datafile output
    is was are of for the to and in on with at by
    structure set design name fields columns column
    male female age sex gender
""".split())


def pinned_format():
    raw = PRIOR.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == PRIOR_BLOB, "format blob drift")
    j = json.loads(raw)
    require(j["status"] == "SOURCE_DAT_SYNTAX_ONLY" and not j["human_outcome_values_read"]
            and not j["protected_outcomes_read"] and j["summary"]["verified_files"] == 77,
            "format provenance")
    return {x["public_file_id"]: x for x in j["files"]}


def similarity_signals(s):
    """Record literal unambiguous metadata phrases; never interpret condition numbers."""
    words = re.sub(r"[_-]+", " ", s.lower())
    out = set()
    for value in ("high", "low"):
        if re.search(r"\b" + value + r"\s*(?:similarity\b|sim\.?(?=\s|$))", words) or words.strip() == value:
            out.add(value)
    return sorted(out)


def safe_schema(line):
    # Preserve known schema vocabulary and position only; no raw identifying values.
    return [t.lower() if t.lower() in SAFE_WORDS else
            "#" if re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", t) else "?"
            for t in line.split()]


def metadata(files, fetch=get):
    """Exact re-inventory of the prior public DAT node; no raw participant filenames exported."""
    expected = {m["public_file_id"]: m for m in files}
    result = {}
    queue = [("https://api.osf.io/v2/nodes/t8wzy/files/osfstorage/?page[size]=100", ())]
    seen = set()
    while queue:
        url, parents = queue.pop(0)
        require(url not in seen and len(seen) < 32, "metadata bound")
        seen.add(url)
        page = fetch(url)
        for v in page["data"]:
            a = v["attributes"]
            name = a["name"]
            require(0 < len(name) <= 240 and name not in (".", "..") and
                    "/" not in name and "\\" not in name, "path component")
            if a["kind"] == "folder":
                href = v["relationships"]["files"]["links"]["related"]
                queue.append((href["href"] if isinstance(href, dict) else href, parents + (name,)))
            elif a["kind"] == "file":
                m = file_meta(v, "t8wzy", [])
                ident = m["public_file_id"]
                if ident not in expected:
                    continue
                require(ident not in result and m["size"] == expected[ident]["size"] and
                        m["sha256"] == expected[ident]["sha256"], "original DAT metadata drift")
                folder_signals = sorted({x for p in parents for x in similarity_signals(p)})
                stem = PurePosixPath(name).stem
                result[ident] = {
                    "folder_similarity_signals": folder_signals,
                    "literal_condition_folders": [p for p in parents if re.fullmatch(r"(?:high|low)[ _-]+(?:sim\.?|similarity)[ _-]+condition",p,re.I)],
                    "file_similarity_signals": similarity_signals(stem),
                    "folder_schema_tokens": [safe_schema(p.replace("_", " ").replace("-", " "))
                                             for p in parents],
                }
        nxt = next_page(page)
        if nxt:
            queue.append((nxt, parents))
    require(set(result) == set(expected), "complete original metadata")
    return result


def signature(tokens):
    # Use only the already archived structural distinction, not trailing field values.
    left, right = tokens[10], tokens[11]
    if re.fullmatch(r"[+-]?[0-9]+", left) and re.fullmatch(r"[A-Za-z]+", right):
        return "S"
    if re.fullmatch(r"[A-Za-z]+", left) and re.fullmatch(r"[+-]?[0-9]+", right):
        return "T"
    return "?"


def phase_summary(study, test):
    train = [name for _,name,_ in study]
    tested = [name for _,name,_ in test]
    cats = sorted({name[0] for name in train})
    test_cats = sorted({name[0] for name in tested})
    train_set = set(train)
    counts = Counter(name[0] for name in train_set)
    expected = {f"{cat}{i:02d}.gif" for cat in cats for i in range(1,17)}
    blocks = []
    if len(train) == 288:
        for offset in range(0,288,72):
            block = train[offset:offset+72]
            labels = [name[0] for name in block]
            runs = [len(list(g)) for _,g in itertools.groupby(labels)]
            blocks.append({
                "category_counts": dict(sorted(Counter(labels).items())),
                "unique_images": len(set(block)),
                "category_run_lengths_histogram": dict(sorted(Counter(runs).items())),
                "adjacent_same_category_pairs": sum(a==b for a,b in zip(labels,labels[1:])),
            })
    return {
        "study_rows": len(train), "test_rows": len(tested),
        "study_categories": cats, "test_categories": test_cats,
        "study_distinct_images": len(train_set),
        "study_distinct_per_category": dict(sorted(counts.items())),
        "test_distinct_images": len(set(tested)),
        "test_complete_expected_48": len(cats)==3 and len(tested)==48 and set(tested)==expected,
        "test_old_count_from_filename": sum(name in train_set for name in tested),
        "test_novel_count_from_filename": sum(name not in train_set for name in tested),
        "study_24_distinct_8_per_category": len(cats)==3 and sorted(counts.values())==[8,8,8],
        "study_block_diagnostics": blocks,
    }


def scan(path, names, previous, meta):
    records = []
    headers = []
    header_signals = set()
    auxiliary = 0
    nonblank = 0
    phase_counts = Counter()
    with path.open("rb") as f:
        for row, raw in enumerate(f):
            require(len(raw)<=8192, "line bound")
            if not raw.strip():
                continue
            nonblank += 1
            line = raw.decode("utf-8-sig").strip()
            tokens = line.split()
            if len(tokens)==12 and tokens[9] in names:
                phase = signature(tokens)
                records.append((row,tokens[9],phase))
                phase_counts[phase] += 1
            else:
                auxiliary += 1
                # Only pre-trial lines with alphabetic start, not numeric practice rows.
                if not records and tokens and re.fullmatch(r"[A-Za-z]+",tokens[0]) and len(headers)<8:
                    headers.append(safe_schema(line))
                    header_signals.update(similarity_signals(line))
    require(nonblank == previous["rows"], "row count drift")
    require(len(records) == previous["exact_asset_token_positions"].get("9",0), "trial count drift")
    names_actual = Counter(name for _,name,_ in records)
    require(dict(names_actual)=={v["token"]:v["rows"] for v in previous["exact_asset_tokens"]},
            "original filename histogram drift")
    runs = [(k,list(g)) for k,g in itertools.groupby(records,key=lambda x:x[2])]
    run_signature = [[k,len(group)] for k,group in runs]
    complete = run_signature == [["S",288],["T",48],["S",288],["T",48]]
    phases = []
    if complete:
        phases = [phase_summary(runs[i][1],runs[i+1][1]) for i in (0,2)]
    signals = sorted(set(meta["folder_similarity_signals"]+meta["file_similarity_signals"]+list(header_signals)))
    return {
        "nonblank_rows":nonblank, "asset_rows":len(records),"auxiliary_rows":auxiliary,
        "structural_phase_counts":dict(phase_counts),"structural_phase_runs":run_signature,
        "complete_published_schedule_candidate":complete,
        "phase_diagnostics":phases,
        "disjoint_three_category_sets":complete and
            len(set(phases[0]["study_categories"])|set(phases[1]["study_categories"]))==6 and
            len(phases[0]["study_categories"])==len(phases[1]["study_categories"])==3,
        "header_schema_tokens":headers,
        "header_similarity_signals":sorted(header_signals),
        "metadata":meta,
        "consistent_literal_similarity_signal":signals[0] if len(signals)==1 else None,
        "conflicting_literal_similarity_signals":len(signals)>1,
        "source_row_filename_sha256":hashlib.sha256(json.dumps(
            [[row,name] for row,name,_ in records],separators=(",",":")).encode()).hexdigest(),
        "response_semantics_certified":False,
        "offer_set_semantics_certified":False,
        "exact_structure_asset_mapping_certified":False,
        "physical_order_not_independently_certified_chronological":True,
    }


def audit():
    files = manifest()
    prior = pinned_format()
    require(set(prior)=={m["public_file_id"] for m in files},"pinned file membership")
    names = {PurePosixPath(m["path"]).name for m in load_design()["assets"]}
    require(len(names)==96,"exact asset basenames")
    meta = metadata(files)
    result={"status":"SOURCE_DAT_DESIGN_DIAGNOSTIC_ONLY","prior_blob":PRIOR_BLOB,
            "human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"files":[]}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        def check(m):
            ident=m["public_file_id"]
            require(prior[ident]["sha256"]==m["sha256"],"file hash lineage")
            return {"public_file_id":ident,"sha256":m["sha256"],**scan(
                download(m,root),names,prior[ident],meta[ident])}
        with ThreadPoolExecutor(max_workers=6) as pool:
            result["files"]=list(pool.map(check,files))
    rows=result["files"]
    complete=[x for x in rows if x["complete_published_schedule_candidate"]]
    phases=[p for x in complete for p in x["phase_diagnostics"]]
    result["summary"]={
        "verified_files":len(rows),
        "asset_rows":sum(x["asset_rows"] for x in rows),
        "complete_structural_schedules":len(complete),
        "complete_test_image_sets":sum(p["test_complete_expected_48"] for p in phases),
        "study_8_exemplars_per_category":sum(p["study_24_distinct_8_per_category"] for p in phases),
        "disjoint_category_sets":sum(x["disjoint_three_category_sets"] for x in complete),
        "literal_similarity_signals":dict(Counter(
            x["consistent_literal_similarity_signal"] or "unresolved" for x in rows)),
        "conflicting_literal_similarity_files":sum(x["conflicting_literal_similarity_signals"] for x in rows),
        "reader_eligibility_unverified":True,
        "source_column_dictionary_verified":False,
    }
    require(result["summary"]["asset_rows"]==51332,"corpus row drift")
    return result


if __name__=="__main__":
    dest=Path(sys.argv[1])
    try:
        result=audit()
    except Exception as exc:
        result={"status":"FAILED_DAT_DESIGN_AUDIT","exception":type(exc).__name__,
                "human_outcome_values_read":False,"protected_outcomes_read":False,
                "independent_qualified":False}
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
