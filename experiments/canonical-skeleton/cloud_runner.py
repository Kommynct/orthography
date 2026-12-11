"""Isolated bounded renderer and provenance packer; no research qualification."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import cloud_request
import consensus
import engine
import perceptual_analysis
import reading_objectives
import public_source_probe

HERE = Path(__file__).resolve().parent
Q = engine.Q
CHARS = engine.CHARS
LINES = ("quick nymph bugs vex fjord waltz",
         "QUICK NYMPH BUGS VEX FJORD WALTZ", "0123456789")


def filehash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def chart(tree: ET.ElementTree, output: Path) -> None:
    root = ET.Element(Q("svg"), {"viewBox": "0 0 1080 1080",
                                   "width": "1080", "height": "1080"})
    ET.SubElement(root, Q("rect"), {"width": "1080", "height": "1080", "fill": "white"})
    for i, (letter, glyph) in enumerate(engine.groups(tree).items()):
        x, y = (i % 6)*180, (i//6)*180
        ET.SubElement(root, Q("text"), {"x": str(x+14), "y": str(y+25),
                                         "font-size": "22", "fill": "#000"}).text = letter
        ink = ET.SubElement(root, Q("g"),
                {"transform": f"translate({x+48} {y+157}) scale(.19 -.19)"})
        for part in glyph:
            ink.append(copy.deepcopy(part))
        ET.SubElement(root, Q("rect"), {"x": str(x+1), "y": str(y+1),
                "width": "178", "height": "178", "fill": "none",
                "stroke": "#ddd", "stroke-width": "1"})
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)
    import cairosvg
    cairosvg.svg2png(url=str(output), write_to=str(output.with_suffix(".png")))


def canonical_skeleton_figure(tree: ET.ElementTree, cfg: dict, output: Path,
                              focus: bool = False, raw: bool = False,
                              precomputed: dict | None = None) -> None:
    """Plot original or minimized skeletons with identical identity/size/layout."""
    names = ("m", "0", "c", "7") if focus else tuple(CHARS)
    glyphs = engine.groups(tree)
    masks = {}
    for name in names:
        if precomputed is not None:
            masks[name]=precomputed[name]
            continue
        image=engine.render(glyphs[name],cfg["analysis_px"])
        if raw:
            masks[name]=[before for before,_ in engine.observer_skeleton_stages(image,cfg)]
        else:
            masks[name]=engine.canonical_skeleton_masks(image,cfg)
    blurs = cfg["simplification_blurs"]
    font = ImageFont.load_default(size=17 if focus else 14)
    if focus:
        # Compare each reviewed pair at the identical blur, side-by-side.
        cell_w, cell_h, scale = 155, 195, 2
        image = Image.new("RGB", (cell_w * 6, cell_h * 2), "white")
        draw = ImageDraw.Draw(image)
        for row, pair in enumerate((("m", "0"), ("c", "7"))):
            for blur_index, blur in enumerate(blurs):
                for j, name in enumerate(pair):
                    left, top = (2 * blur_index + j)*cell_w, row*cell_h
                    draw.text((left+12, top+7), f"{name}  {cfg['skeleton_observer_sizes_px'][blur_index]}px",
                              fill="black", font=font)
                    x, y = left+13, top+35
                    mask = Image.fromarray(np.where(masks[name][blur_index], 0, 255)
                                           .astype("uint8"), "L")
                    image.paste(mask.resize((128,128), Image.Resampling.NEAREST)
                                .convert("RGB"), (x,y))
                    draw.rectangle((x-1,y-1,x+128,y+128),outline="#cccccc",width=1)
                    draw.rectangle((left,top,left+cell_w-1,top+cell_h-1),
                                   outline="#e6e6e6",width=1)
    else:
        cell_w, cell_h = 258, 132
        image = Image.new("RGB", (cell_w*6, cell_h*6), "white")
        draw = ImageDraw.Draw(image)
        for index,name in enumerate(names):
            left,top=(index%6)*cell_w,(index//6)*cell_h
            draw.text((left+11,top+6),name,fill="black",font=font)
            for blur_index,blur in enumerate(blurs):
                x,y=left+35+blur_index*73,top+39
                mask=Image.fromarray(np.where(masks[name][blur_index],0,255)
                                      .astype("uint8"),"L")
                image.paste(mask.convert("RGB"),(x,y))
                draw.rectangle((x-1,y-1,x+64,y+64),outline="#cccccc",width=1)
                draw.text((x+7,top+111),f"{cfg['skeleton_observer_sizes_px'][blur_index]}px",fill="black",font=font)
            draw.rectangle((left,top,left+cell_w-1,top+cell_h-1),
                           outline="#e6e6e6",width=1)
    image.save(output,optimize=True)


def skeleton_stage_diagnostic(tree: ET.ElementTree, cfg: dict, output: Path,
                              glyph_label: str, trace: list[dict] | None = None) -> dict:
    """Any glyph, three stages derived from the exact scoring mask."""
    glyph=engine.groups(tree)[glyph_label]
    image=engine.render(glyph,cfg["analysis_px"])
    legacy=engine.legacy_canonical_skeleton_masks(image,cfg)
    stages=engine.observer_skeleton_stages(image,cfg,model_traces=trace)
    rows=(legacy,[x for x,_ in stages],[y for _,y in stages])
    names=("Old high-res thinning","Optically visible centerline","Minimum-description model")
    font=ImageFont.load_default(size=16)
    card_w,card_h=180,186
    out=Image.new("RGB",(card_w*3,card_h*3),"white")
    draw=ImageDraw.Draw(out)
    for row,(name,series) in enumerate(zip(names,rows)):
        for column,mask in enumerate(series):
            x,y=column*card_w,row*card_h
            level=(0.,1.2,3.5)[column] if row==0 else cfg["simplification_blurs"][column]
            draw.text((x+8,y+8),name,fill="black",font=font)
            title=(f"112px  sigma {level:g}" if row==0 else
                   f"{cfg['skeleton_observer_sizes_px'][column]}px  sigma {level:g}")
            draw.text((x+8,y+29),title,fill="black")
            pixels=Image.fromarray(np.where(mask,0,255).astype("uint8"),"L")
            out.paste(pixels.resize((128,128),Image.Resampling.NEAREST).convert("RGB"),
                      (x+26,y+47))
            draw.rectangle((x+25,y+46,x+154,y+176),outline="#cccccc",width=1)
            draw.rectangle((x,y,x+card_w-1,y+card_h-1),outline="#eeeeee",width=1)
    out.save(output,optimize=True)
    from skeleton_geometry import topology
    return {
        "glyph":glyph_label,
        "legacy_skeleton_pixels":[int(x.sum()) for x in legacy],
        "observer_raw_pixels":[int(x.sum()) for x,_ in stages],
        "observer_simplified_pixels":[int(y.sum()) for _,y in stages],
        "pixel_changes_from_straightening":[int(np.count_nonzero(a!=b)) for a,b in stages],
        "pre_post_topology_equal":[topology(a)==topology(b) for a,b in stages],
        "blur_units":"legacy analysis pixels; new observer pixels",
        "observer_sizes_px":cfg["skeleton_observer_sizes_px"],
        "centerline_tolerance_native_px":cfg["skeleton_path_tolerance_native_px"],
        "algorithm":cfg["skeleton_representation"],
        "objective":"Fewest line/quadratic primitives subject to bounded fit and graph topology",
        "description_max_error_native_px":cfg["description_max_error_native_px"],
        "description_terminal_move_native_px":cfg["description_terminal_move_native_px"],
        "note":"Not a validated human feature-visibility model."
    }


def specimens(tree: ET.ElementTree, output: Path, sizes: list[int], phases: list[float]) -> None:
    glyphs=engine.groups(tree)
    for px in sizes:
        for phase in phases:
            char_w=max(1, round(px*400/600))
            char_h=max(1, round(px*740/600))
            margin=12
            width=margin*2+max(len(t) for t in LINES)*char_w
            height=margin*2+3*(char_h+10)
            img=Image.new("RGB", (width,height), "white")
            for row,text in enumerate(LINES):
                y=margin+row*(char_h+10)
                for index,ch in enumerate(text):
                    if ch==" ":continue
                    alpha=engine.render(glyphs[ch.lower()],px,phase)
                    rgba=Image.new("RGB",(alpha.shape[1],alpha.shape[0]),"#111111")
                    mask=Image.fromarray(np.clip(alpha*255,0,255).astype("uint8"),"L")
                    img.paste(rgba,(margin+index*char_w,y),mask)
                    if ch.isupper() and ch.isalpha():
                        draw=ImageDraw.Draw(img)
                        # Generic upper-case indicator; display-only, not a redefinition.
                        draw.line((margin+index*char_w,y,margin+(index+1)*char_w-1,y), fill="#111",width=1)
            name=f"native_{px}px_phase_{str(phase).replace('.','p')}"
            img.save(output/(name+".png"),optimize=True)
            img.filter(ImageFilter.GaussianBlur(.65)).save(output/(name+"_blur.png"),optimize=True)


def runtime() -> dict:
    versions={}
    for package in ("numpy","scipy","scikit-image","pillow","cairosvg","cairocffi"):
        versions[package]=importlib.metadata.version(package)
    cairo=subprocess.run(["dpkg-query","-W","-f=${Version}","libcairo2"],
                         capture_output=True,text=True,check=False)
    return {"python":sys.version.split()[0], "platform":platform.platform(),
            "packages":versions, "libcairo2":cairo.stdout if cairo.returncode==0 else "unknown"}


def main(argv: list[str] | None = None) -> int:
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args(argv)
    request=cloud_request.parse_request()
    if request["state"] != "requested":
        raise ValueError("idle request cannot execute")
    output=args.out
    output.mkdir(parents=True,exist_ok=False)
    # Request commit and exact source parent are recorded separately.
    source_commit=request["source_commit"]
    cfg=json.loads((HERE/"config.json").read_text())
    approved=HERE/"baseline"/"T021_G6_approved_123.svg.gz"
    source=approved if request["resume_from"] is None else (
        cloud_request.RUNS/request["resume_from"]/"candidate.svg")
    before_tree=engine.load_svg(source)
    candidate=output/"candidate.svg"
    if request["kind"]=="smoke":
        if engine.main(["verify"]) != 0:
            raise RuntimeError("baseline verification failed")
        subprocess.run([sys.executable,"-m","unittest","discover","-s",str(HERE),
                        "-p","test_*.py","-q"],
                       cwd=HERE,check=True,timeout=240,
                       env={**os.environ,"OPENBLAS_NUM_THREADS":"1",
                            "OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1"})
        tree=engine.load_svg(source)
        status="smoke_pass"
        result={"status":status,"human_validated":False,"accepted_steps":[],
                "attempts":[],"notes":"Full unit suite (including transactional fixture), no optimization request executed."}
    else:
        tree=engine.load_svg(source)
        try:
            result=engine.run(tree,cfg,request["target"],request["seed"],
                              request["max_evals"],request["max_changes"],output)
            provisional=output/"provisional.svg"
            if provisional.is_file():
                tree=engine.load_svg(provisional)
            status=result["status"]
        except (engine.InvalidGeometry, ValueError, FloatingPointError) as exc:
            # Preserve source-aligned failure evidence instead of losing the whole run.
            status="engine_error"
            result={"status":status,"human_validated":False,
                    "accepted_steps":[],"attempts":[{"outcome":"invalid","reason":str(exc)}]}
            (output/"report.json").write_text(json.dumps(result,indent=2)+"\n")
    engine.verify_identity(tree,engine.load_svg(approved))
    tree.write(candidate,encoding="utf-8",xml_declaration=True)
    # Keep all 630 pair diagnostics in every execution; machine heuristics only.
    sig=engine.signatures(tree,cfg)
    structure=engine.pair_scores(sig,cfg)
    natives=engine.native_signatures(tree,cfg)
    pairs_native={a+b:engine.native_similarity(natives[a],natives[b])
                  for i,a in enumerate(CHARS) for b in CHARS[i+1:]}
    pairs=engine.composite_pairs(structure,pairs_native,cfg)
    if request["kind"] == "smoke":
        metrics=engine.global_metrics(pairs,cfg)
        result.update({"original":metrics,"final":metrics})
    # Optional source audit only inventories public file metadata; no outcome bytes.
    metadata_listing = (public_source_probe.inventory(max_requests=4,max_entries=120)
                        if request["kind"]=="smoke"
                        and request["id"].startswith("smoke-osf-probe-") else None)
    # Diagnostics share the existing bounded all-pairs artifact, not new files.
    # They are neither observer calibration nor independent research evidence.
    structure_evidence=perceptual_analysis.inventory_pairs(sig,pairs,cfg,count=12)
    context_evidence=reading_objectives.context_diagnostic(
        tree,cfg,pairs,text=reading_objectives.SPECIMEN,pair_count=60)
    mapping_evidence=reading_objectives.mapping_swap_diagnostic(
        pairs,reading_objectives.SPECIMEN,max_swaps=2)
    (output/"all_pairs.json").write_text(json.dumps({
        "structural":structure,"native":pairs_native,"composite":pairs,
        "correspondence":structure_evidence,
        "context_diagnostic":context_evidence,
        "mapping_diagnostic":mapping_evidence,
        **({"external_source_metadata_only":metadata_listing}
           if metadata_listing is not None else {}),
        "human_evidence":{"status":"not_available","qualified":False,
                          "missing":"source- and reader-disjoint actual wrong-identity trials plus fully learned reading"},
        "thresholds":{"structural":cfg["collision_threshold"],
                      "native":cfg["native_collision_threshold"]}},sort_keys=True))
    chart(tree,output/"chart.svg")
    canonical_skeleton_figure(tree,cfg,output/"canonical_skeletons.png")
    canonical_skeleton_figure(tree,cfg,output/"raw_optical_skeletons.png",raw=True)
    # Keep the immutable 32-file budget in optimization/failure archives.
    # Cross-view consensus remains research diagnostics, not the scorer.
    shared_info={"algorithm":"diagnostic only",
                 "status":"not generated in optimization request"}
    if request["kind"]=="smoke":
        shared_masks,shared_info=consensus.inventory(tree,cfg)
        canonical_skeleton_figure(tree,cfg,output/"consensus_skeletons.png",
                                  precomputed=shared_masks)
    u_traces=[]
    details=skeleton_stage_diagnostic(tree,cfg,output/"u_skeleton_stages.png","u",u_traces)
    details["model_traces"]=u_traces
    details["cross_view_consensus"]=shared_info
    (output/"skeleton_diagnostics.json").write_text(json.dumps(details,indent=2)+"\n")
    cup_traces=[]
    cup_details=skeleton_stage_diagnostic(tree,cfg,output/"q_skeleton_stages.png",
                                           "q",cup_traces)
    (output/"junction_diagnostics.json").write_text(
        json.dumps({"summary":cup_details,"model_traces":cup_traces},indent=2)+"\n")
    canonical_skeleton_figure(before_tree,cfg,output/"canonical_focus_before.png",focus=True)
    canonical_skeleton_figure(tree,cfg,output/"canonical_focus_after.png",focus=True)
    specimens(tree,output,cfg["native_sizes"],cfg["native_phases"])
    manifest={"schema":1,"request":request,"request_commit":git("rev-parse","HEAD"),
              "source_commit":source_commit,
              "source_tree":git("rev-parse",source_commit+"^{tree}"),
              "engine_sha256":filehash(HERE/"engine.py"),
              "config_sha256":filehash(HERE/"config.json"),
              "approved_svg_sha256":filehash(approved),
              "original_svg_sha256":filehash(HERE/"baseline"/"T021_G6_original.svg.gz"),
              "input_svg_sha256":filehash(source),"runtime":runtime(),
              "status":status,"human_validated":False,
              "qualification":"not research evidence; Phase186 stop unchanged"}
    (output/"summary.json").write_text(json.dumps({
        "schema":1,"id":request["id"],"kind":request["kind"],
        "status":status,"human_validated":False,
        "accepted_changes":sum(len(step.get("labels",[step["label"]]))
                               for step in result["accepted_steps"]),
        "initial":result.get("original"),"final":result.get("final"),
        "review_pair_changes":result.get("review_pair_changes"),
        "chosen_focus_pairs":[s.get("focus_pair") for s in result["accepted_steps"]],
        "failures":[a for a in result["attempts"] if a.get("outcome")!="improved"][-16:]},
        indent=2)+"\n")
    files=[p for p in sorted(output.iterdir()) if p.is_file()]
    if len(files)>32 or sum(p.stat().st_size for p in files)>6*1024*1024:
        raise ValueError("bounded evidence limit exceeded (32 files / 6 MiB)")
    outputs={p.name:filehash(p) for p in files}
    manifest["outputs_sha256"]=outputs
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    return (0 if status in ("smoke_pass","provisional_screen_pass")
            else 2 if status=="engine_error" else 3)


if __name__=="__main__":
    try:
        sys.exit(main())
    except (RuntimeError,ValueError,OSError,subprocess.CalledProcessError,
            subprocess.TimeoutExpired,engine.InvalidGeometry) as exc:
        print(f"cloud-runner: {exc}",file=sys.stderr)
        sys.exit(2)
