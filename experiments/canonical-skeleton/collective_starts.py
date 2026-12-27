"""Fresh starts, paired replay and evidence sealing. No feedback from an audit."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw

from collective_worker import run
from verify_worker_inputs import sources
from feasibility_observations import a, q, t
from response_audit import check, read, save

NAMES = ("A","B","C","P","H")
PERM = [2,0,3,1]


def starts(raw):
    check(len(raw)==64,"streams")
    parts = [raw[k:k+16].hex() for k in range(0,64,16)]
    check(len(set(parts))==4,"repeated stream")
    plan = {}
    for name,(basis,initial) in zip(NAMES,((0,1),(2,3),(0,3),(0,1),(0,1)),strict=True):
        plan[name] = dict(basis=parts[basis],initial=parts[initial],
                   order=PERM if name=="P" else list(range(4)),
                   method="linear" if name=="H" else "poll")
    return plan


def show(folder,archive,pixels):
    journal = archive["journal"]
    budget = 36 if archive["input"]["method"]=="linear" else 35
    check(journal["cost"]==budget and journal["table"]["units"]<=1295,"work")
    probes = journal["items"]
    keys = [(k,h) for k,z in enumerate(probes) for h in range(z["phases"])]
    check(len(keys)==budget and all(len(x)==budget for x in pixels.values()),"render count")
    states = [t.f.restore(z["export"]["state"]) for z in probes]
    for s,v in zip(states,probes,strict=True):
        check(q.v.path(s.region(q.v.FINE_TOL))==v["export"]["path"]==v["paths"][0],"probe path")
        for delta,path in zip(journal["phases"][1:v["phases"]],v["paths"][1:],strict=True):
            check(q.v.path(q.translated(s,np.array(delta)).region(q.v.FINE_TOL))==path,"shifted path")

    sets = []
    labels = []
    seen = []
    for label,tags,h in journal["frames"]:
        ds,gs = [],[]
        check(0<len(tags)<=4,"frame")
        cells = []
        for k in tags:
            i = keys.index((k,h))
            ds.append(dict(ink=pixels["ink"][i],stages=[pixels[f"masks_{s}"][i] for s in (14,18,24)]))
            gs.append(q.translated(states[k],np.array(journal["phases"][h])).graph)
            cells.append(f'{probes[k]["export"]["identity"]} / {k}')
            seen.append(i)
        sets.append((label,gs,ds))
        labels.append("| "+label+" | "+str(h)+" | "+", ".join(cells)+" |")
    check(sorted(seen)==list(range(budget)),"gallery coverage")
    a.charts(sets,folder)
    text = ["# Development views","",
        "Every rendered probe, including displaced observations and rejected choices. "
        "Columns follow the identities and measurement tags listed for each row. "
        "All simultaneous combinations reference these exact component images. "
        "See [ordered choices, paths, measurements and final selection](response.json). "
        "Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).","",
        "| Row | Offset | Slot / tag, left to right |","|---|---:|---|",*labels,""]
    if journal["events"]:
        outcomes = list(product(*(range(i,20,4) for i in range(4))))
        check(len(set(outcomes))==len(outcomes)==625,"choice coverage")
        selected = [tuple(event["selected"]) for event in journal["events"]]
        shifted = {tuple(v) for e in journal["events"] for v in e.get("tested",[])}
        unit = 38
        width = 4*unit+37
        image = Image.new("L",(width*10,40*63),255)
        draw = ImageDraw.Draw(image)
        thumbnails = {}
        for key in range(20):
            ink = pixels["ink"][keys.index((key,0))]
            tile = Image.fromarray(np.uint8(np.rint(255*(1.-ink))))
            thumbnails[key] = tile.resize((unit,unit),Image.Resampling.LANCZOS)
        for k,tags in enumerate(outcomes):
            y,x = divmod(k,10)
            x,y = x*width,y*40
            mark = "*" if tags==selected[-1] else "+" if tags in shifted else ""
            draw.text((x+2,y+12),f"{k}{mark}",fill=0)
            for i,key in enumerate(tags):
                image.paste(thumbnails[key],(x+33+unit*i,y))
        image.save(folder/"choices.png")
        text.extend(["","Choices 0–624 follow four base-five digits in slot order. "
                     "Digit zero retains activation. Digits 1–2 use the early edits. "
                     "Digit 3 reallocates turning in response to pair conflicts. "
                     "Digit 4 uses contact motion on supported pivot paths, terminal recovery "
                     "on eligible donors or the earlier reallocation on other paths. Pivot "
                     f"(choice {outcomes.index(selected[3])}). "
                     "A plus marks a complete two-position choice. A star marks the submission. "
                     "Unmarked groups include incomplete comparisons, never implied passes. "
                     "The larger plates give every nominal and displaced component.","",
                     "![All 625 choices](choices.png)","","## Joint decisions",""])
        for h,row in enumerate(journal["events"],1):
            tags = tuple(row["selected"])
            detail = "two-position decision" if "tested" in row else "active sites " + str(row.get("sites"))
            if "greedy" in row:
                detail = "single predecessor " + str(outcomes.index(tuple(row["greedy"])))
            text.append(f"* {h}. Choice {outcomes.index(tags)}, tags {tags}, {detail}")
    for key in ("controls","generated-axes","raw-controls","minimized-controls"):
        text.extend(["",f"![{key}]({key}.png)"])
    (folder/"GALLERY.md").write_text("\n".join(text)+"\n")


def two_lanes(names,first,second):
    """Queue all first passes, then their dependent second passes on the same lanes."""
    def follow(k,prior):
        return second(k,prior.result())
    with ThreadPoolExecutor(max_workers=2) as pool:
        initial = [pool.submit(first,k) for k in names]
        final = [pool.submit(follow,k,f) for k,f in zip(names,initial,strict=True)]
        return [f.result() for f in final]


def collect(root,name):
    task = read(root/"starts.json")["requests"][name]
    folder = root/name/"search"
    folder.mkdir(parents=True)
    reply,images,cost = run(task)
    sources(reply["imports"])
    save(folder/"response.json",reply)
    np.savez_compressed(folder/"pixels.npz",**images)
    show(folder,reply,images)
    return cost,set(images)


def replay_search(root,name,first):
    cost,keys = first
    task = read(root/"starts.json")["requests"][name]
    folder = root/name/"search"
    replay,others,work = run(task)
    check(read(folder/"response.json")==replay and keys==set(others) and
          cost["response_sha256"]==work["response_sha256"] and
          cost["input_sha256"]==work["input_sha256"],"response drift")
    with np.load(folder/"pixels.npz",allow_pickle=False) as stored:
        check(set(stored.files)==set(others) and all(stored[k].dtype==v.dtype and
              np.array_equal(stored[k],v) for k,v in others.items()),"replay pixels")
    save(folder/"receipt.json",dict(first=cost,second=work,exact=True))


def generate(root):
    original = t.wire([dict(state=q.serial(s),path="") for s in q.joint_empty()])
    t.reload_bytes(original)
    (root/"empty.json").write_bytes(original)
    raw = os.urandom(64)
    save(root/"starts.json",dict(entropy=raw.hex(),requests=starts(raw)))
    print("Start commitment",sha256((root/"starts.json").read_bytes()).hexdigest(),flush=True)
    two_lanes(NAMES,lambda k:collect(root,k),lambda k,cost:replay_search(root,k,cost))
    manifest = {str(p.relative_to(root)):sha256(p.read_bytes()).hexdigest()
                for name in NAMES for p in sorted((root/name/"search").iterdir())}
    save(root/"sealed.json",manifest)
    print("All submissions sealed",sha256((root/"sealed.json").read_bytes()).hexdigest(),flush=True)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==2,"generation mode")
    generate(Path(sys.argv[1]))
