"""Explicit optional CPU/CUDA numerical smoke test, not solver or rendering parity."""
import argparse
import json
import os
import time


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cuda',action='store_true');p.add_argument('--atol',type=float,default=1e-10);a=p.parse_args()
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    import torch
    torch.use_deterministic_algorithms(True)
    g=torch.Generator(device='cpu').manual_seed(109)
    x=torch.randn((64,64),generator=g,dtype=torch.float64)
    t=time.monotonic();ref=x@x.T;elapsed=time.monotonic()-t
    out={'scope':'tensor matrix-product smoke only','torch':torch.__version__,'cuda_available':torch.cuda.is_available(),'cpu_seconds':elapsed,'cuda_tested':False}
    code=0
    if a.cuda:
        if not torch.cuda.is_available():raise SystemExit('CUDA unavailable; do not claim GPU parity')
        device=x.cuda();torch.cuda.synchronize();t=time.monotonic();actual=device@device.T;torch.cuda.synchronize()
        delta=float((actual.cpu()-ref).abs().max())
        out.update(cuda_tested=True,cuda_device=torch.cuda.get_device_name(),cuda_runtime=torch.version.cuda,cuda_seconds=time.monotonic()-t,max_absolute_difference=delta,atol=a.atol,passed=delta<=a.atol)
        code=int(delta>a.atol)
    print(json.dumps(out,indent=2));raise SystemExit(code)
