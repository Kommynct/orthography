"""One reviewed numerical method per isolated process. No challenge code in this file."""
import ctypes as C
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import resource
import sys
import tempfile
from time import perf_counter

import numpy as np


def contain():
    """Default-deny process filter on the pinned Linux x64 runner, including new descriptors."""
    # Load numerical libraries before the filter. No checkout imports or inherited worker pool.
    import numpy.linalg
    import scipy.ndimage as nd
    # Force lazy imports in this trusted bootstrap before blocking file access.
    np.linalg.qr(np.arange(6.).reshape(3,2),mode="complete")
    np.linalg.svd(np.eye(2),compute_uv=False)
    np.linalg.eigh(np.eye(2))
    np.linalg.solve(np.eye(2),np.ones(2))
    np.linalg.det(np.eye(2))
    np.kron(np.eye(2),np.eye(2))
    np.sinc(np.array([0.,1.]))
    nd.gaussian_filter1d(np.ones(4),1.15)
    np.interp(np.linspace(0.,1.,3),[0.,1.],[0.,1.])
    np.r_[0.,np.ones(1)]
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("isolated interpreter required")
    if len(os.listdir("/proc/self/task"))!=1:
        raise RuntimeError("unexpected child threads")
    allowed = {"OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","LC_ALL"}
    if (os.environ.pop("LD_LIBRARY_PATH",None)!=str(Path(sys.base_prefix)/"lib")
        or any(os.environ.get(k)!="1" for k in allowed if k.endswith("_THREADS"))
        or set(os.environ)!=allowed):
        raise RuntimeError("unexpected environment")
    if any(int(x)>2 and os.path.exists("/proc/self/fd/"+x) for x in os.listdir("/proc/self/fd")):
        raise RuntimeError("unexpected descriptor")
    lib = C.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = (C.c_uint32,)
    lib.seccomp_init.restype = C.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = (C.c_char_p,)
    lib.seccomp_rule_add.argtypes = (C.c_void_p,C.c_uint32,C.c_int,C.c_uint)
    lib.seccomp_load.argtypes = (C.c_void_p,)
    lib.seccomp_release.argtypes = (C.c_void_p,)
    lib.seccomp_release.restype = None
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise RuntimeError("filter allocation")
    for name in ("read write close fstat brk mmap mprotect mremap munmap madvise futex "
                 "rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack clock_gettime "
                 "getpid gettid sched_yield exit exit_group").split():
        nr = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        if nr<0 or lib.seccomp_rule_add(ctx,0x7fff0000,nr,0)!=0:
            raise RuntimeError("allow "+name)
    if lib.seccomp_load(ctx)!=0:
        raise RuntimeError("filter installation")
    lib.seccomp_release(ctx)
    # Fail closed even for an unexpected error (e.g. probing an absent file).
    blocked = []
    for label,probe in (("checkout",lambda:os.open(__file__,os.O_RDONLY)),
                        ("directory",lambda:os.listdir(".")),
                        ("process",lambda:os.open("/proc/self/status",os.O_RDONLY)),
                        ("socket",socket.socket)):
        try:
            probe()
        except OSError as exc:
            if exc.errno!=errno.EPERM:
                raise
            blocked.append(label)
        else:
            raise RuntimeError("unexpected access to "+label)
    return blocked,dict(np=np,math=math,nd=nd)


def worker():
    # Input is only reviewed source and explicitly projected public numbers.
    source,data = json.loads(sys.stdin.buffer.read())
    code = compile(source,"<method>","exec",dont_inherit=True)
    blocked,scope = contain()
    exec(code,scope)
    answer = scope["propose"](data)
    print(json.dumps(dict(blocked=blocked,answer=answer),allow_nan=False,separators=(",",":")))


def invoke(source,inputs,timeout=45):
    payload = json.dumps([source,inputs],allow_nan=False,sort_keys=True,separators=(",",":")).encode()
    start = perf_counter()
    with tempfile.TemporaryDirectory() as scratch:
        result = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve())],
            cwd=scratch,env=dict(LD_LIBRARY_PATH=str(Path(sys.base_prefix)/"lib"),
                                 OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",
                                 MKL_NUM_THREADS="1",LC_ALL="C.UTF-8"),
            input=payload,capture_output=True,close_fds=True,timeout=timeout)
    if result.returncode:
        raise RuntimeError("worker stopped",result.returncode,result.stderr.decode(errors="replace")[-1200:])
    response = json.loads(result.stdout)
    if result.stderr or set(response)!={"blocked","answer"} or response["blocked"]!=[
        "checkout","directory","process","socket"]:
        raise RuntimeError("worker protocol",result.stderr.decode(errors="replace")[-500:])
    return response["answer"],dict(filter_checks=response["blocked"],
            seconds=perf_counter()-start,child_peak_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            payload_sha256=hashlib.sha256(payload).hexdigest(),payload_bytes=len(payload),
            method_sha256=hashlib.sha256(source.encode()).hexdigest())


if __name__=="__main__":
    worker()
