import hashlib, json, sys
from pathlib import Path
import numpy as np
import torch
from inference import Dino, MEAN, STD, vectors

def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

@torch.inference_mode()
def run(out, weights, start, stop):
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    assert sha(out/'metadata.json') == 'c895b6e39ce3a47cc959e08c830d04228cb95c9e0b3a8536b32c91d579dac42c'
    assert sha(out/'rasters.npz') == '27549d5b7fa8b288ab4d2734ce43179a69e9f895c7e2ed1ea46acd13c5e43465'
    raw = np.load(out/'rasters.npz')['rgb']
    u, inv = np.unique(raw.reshape(len(raw), -1), axis=0, return_inverse=True)
    imgs = u.reshape(-1, 224, 224, 3)
    assert len(imgs) == 884 and 0 <= start < stop <= len(imgs)
    d = Dino(weights)
    def prep(a):
        return (torch.from_numpy(a.copy()).permute(0,3,1,2).float()/255-MEAN)/STD
    test = prep(imgs[:2]); y = d(test)
    parity = float((y-d(test, explicit=True)).abs().max())
    dup = d(test[:1].expand(2,-1,-1,-1))
    duplicate = float((dup[0]-dup[1]).abs().max())
    assert max(parity, duplicate) < 2e-4
    parts = {k:[] for k in ('cls','mean','spatial')}
    for i in range(start,stop,16):
        for k,v in vectors(d(prep(imgs[i:min(i+16,stop)]))).items():
            assert float((v.double().norm(dim=1)-1).abs().max()) < 1e-6
            parts[k].append(v.numpy())
    path = out/f'features178-{start}-{stop}.npz'
    np.savez(path, inv=inv, **{k:np.concatenate(v) for k,v in parts.items()})
    print(json.dumps({'parity':parity,'duplicate':duplicate,'start':start,'stop':stop,'sha256':sha(path),'torch':torch.__version__},sort_keys=True),flush=True)

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
