"""Run the exposed-study controls on the current verified submissions only."""
from pathlib import Path
import sys

from placement_coverage import digest,write
from purchase_study import receipts
from repair_study import arm
from response_audit import read


class Current:
    def __init__(self,root):
        self.root = root
        self.seal = read(root/"sealed.json")
        self.checked = {}

    def file(self,name):
        label,tail = name.split("/",1)
        assert label in list("ABCP") and tail in {"search/response.json","crossings.npz"}
        path = self.root/name
        assert path.resolve()==path.absolute() and path.is_file()
        value = digest(path)
        if tail.startswith("search/"):
            assert self.seal[name]==value
        assert self.checked.setdefault(name,value)==value
        return path

    def read(self,name):
        return read(self.file(name))


def contrasts(reply,trace,record):
    """All 15 possible rivals for every late tag, in the original role order."""
    log = reply["journal"]
    event = log["events"][-1]
    order = reply["input"]["order"]
    assert sorted(order)==list(range(4))
    def tag(k):
        return k-k%4+order[k%4]
    def raw(k):
        return k-k%4+order.index(k%4)
    nom,full = receipts(log["table"]["records"])
    def peaks(k,j):
        p = tuple(sorted((raw(k),raw(j))))
        return [max(table[p]) if p in table else None for table in (nom,full)]
    def local(k):
        return log["items"][raw(k)]["local"]["score"]
    pivot = record["pivot"]["tags"]
    changes = []
    for slot,source in enumerate(record["sources"]):
        k = 16+slot
        original = pivot[slot]
        applied = raw(k) in trace["torque"]["tags"]
        edit = event["edits"][order.index(slot)]
        assert applied==bool(edit.get("torque",{}).get("applied"))
        expected = edit["source"] if edit["action"]=="terminal reserve" else raw(original)
        assert source==tag(expected)
        rivals = [dict(tag=j,local=local(j),pivot=j in pivot,before=peaks(original,j),
                       donor=peaks(source,j),after=peaks(k,j))
                  for j in range(20) if j%4!=slot]
        assert len(rivals)==15 and sum(r["pivot"] for r in rivals)==3
        assert all(r["before"][1] is not None for r in rivals if r["pivot"])
        changes.append(dict(tag=k,parent=original,source=source,torque=applied,
                            before=local(original),donor=local(source),after=local(k),rivals=rivals))
    return changes


def report(root):
    proof = read(root/"verification.json")
    assert proof["verified"] and proof["equivariant"] and all(proof["search_parity"].values())
    assert proof["rows"]==392100 and proof["directional_maxima"]==proof["confirmed_winners"]==784200
    folder = Current(root)
    summary = read(root/"summary.json")
    arms,hashes = {},{}
    for name in "ABCP":
        try:
            trace = summary[name]["search"]["trace"]
            result,groups,reindexed = arm(folder,name,trace)
            result["changes"] = contrasts(folder.read(name+"/search/response.json"),trace,result)
            if name=="A":
                baseline = reindexed
            if name=="P":
                assert reindexed==baseline and result==arms["A"]
            path = root/name/"targets.json"
            write(path,groups)
            hashes[name] = digest(path)
            arms[name] = result
        except Exception as exc:
            exc.add_note(f"Current group verification on {name}")
            raise
    checks = [r["control"] for r in arms.values()]
    write(root/"targets.json",dict(schema=1,run=root.name,arms=arms,files=hashes,
          inputs=folder.checked,groups=sum(r["groups"] for r in checks),
          subsets=sum(r["subsets"] for r in checks),permutation=True))


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    report(Path(sys.argv[1]))
