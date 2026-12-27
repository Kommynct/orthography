"""Fresh uncached renderer restart, dense maximization and decision evidence."""
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

import adaptive_support as support
import verify_adaptive_support as check_support
from feasibility_observations import d,t
from sampling_check import assess
from response_audit import read,save
from verify_joint_feasibility import rebuild
from verify_transform_transfer import panel
from placement_evidence import separate


def equal(first,second):
    assert first.shape==second.shape and first.dtype==second.dtype==np.float64
    assert np.isfinite(first).all() and np.isfinite(second).all()
    err = float(np.max(abs(first-second)))
    assert err<=1e-12 and np.array_equal(first>.74,second>.74)
    return err


def restart(folder):
    begin = perf_counter()
    name = folder.name
    summary = read(folder/"measurement.json")
    from verify_turn_pixels import capture,record
    with capture() as observed:
        records,group,archive,rendering = rebuild(folder,name,lambda g:support.guards(g,dual=True))
    record(group,archive,observed,folder)
    assert [r["state"] for r in records]==read(folder/"search/response.json")["final"]
    local,kept = check_support.inspect(archive)
    samples = assess(group,True)
    alt = np.stack([z.pop("scores") for z in samples])
    assert samples==summary["density"] and alt.shape==(2,6,2,1200)
    np.savez_compressed(folder/"density-verified.npz",scores=alt)
    with np.load(folder/"density.npz",allow_pickle=False) as data:
        primary = data["scores"]
        # On the alternate samplings compare all maxima and every selected witness.
        indices = primary.argmax(-1)
        chosen = np.take_along_axis(alt,indices[...,None],axis=-1)[...,0]
        err = equal(primary.max(-1),alt.max(-1))
        picked = equal(primary.max(-1),chosen)
    sensitivity = dict(error=err,selected=picked,peak=alt.max(axis=(1,2,3)),
                       maxima=alt.max(axis=-1),worst=alt.argmax(axis=-1),
                       passed=bool(alt.max()<=.74))
    held = panel(read(folder.parent/"transfer.json"))
    measured = {}
    for stem,grid in (("full",None),("supplement",held)):
        source = folder/(stem+".npz")
        independent = d.verify([group],folder,expected_groups=1,within=True,phase_count=33,
                                 filename=source.name,extra_grid=grid,fixed_views=True)
        assert independent["transforms"]==summary["panels"][stem]["scores"]
        assert independent["requests"]==summary["work"]["point_requests"]==796
        assert independent["hits"]==summary["work"]["cache_hits"]
        target = folder/(stem+"-verified.npz")
        (folder/"verified.npz").rename(target)
        with np.load(source,allow_pickle=False) as a,np.load(target,allow_pickle=False) as b:
            v = a["values"]
            assert np.array_equal(a["keys"],b["keys"]) and v.shape==(6,6535)
            assert independent["dense_error"]==equal(v,b["dense"])
            assert independent["winner_error"]==equal(v,b["winner"])
            assert independent["direction_error"]==equal(a["directed"],b["maxima"])
            assert independent["selected_error"]==equal(a["directed"],b["selected"])
            ties = a["tie_counts"]
            assert ties.shape==(6,6535,2,2) and 1<=ties.min()<=ties.max()<=(192 if grid is not None else 1200)
            assert np.all(ties[...,1]>=ties[...,0])
            different = (np.abs(np.diff(a["directed"],axis=-1)).ravel()<=1e-12).sum()
            layers = separate(a,b,archive)
            measured[stem] = dict(**independent,placement=layers,rows=v.size,peak=v.max(),flags=int((v>.74).sum()),
                     directional_ties=(ties>1).sum(axis=(0,1,2)),direction_near_ties=different,
                     failed=np.flatnonzero(b["dense"]>.74),pair_maxima=b["dense"].max(1))
    save(folder/"restart.json",dict(guards=local,support=kept,missing=len(archive["misses"]),
        density=sensitivity,panels=measured,render_seconds=rendering,seconds=perf_counter()-begin,
        peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise RuntimeError("verification requires assertions")
    restart(Path(sys.argv[1]))
