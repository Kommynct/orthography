import ctypes as C
import ctypes.util
import hashlib
from pathlib import Path
import tempfile
import zipfile

ARCHIVE_SHA = 'da90732a87939ee4116d1df3a7f83b60e26a04856d88385072bb2297789579bc'

class Value(C.Union):
    _fields_ = [('integer', C.c_int), ('real', C.c_double), ('text', C.c_char_p)]

class Cell(C.Structure):
    _fields_ = [('type', C.c_ubyte), ('value', Value)]

def bind():
    lib = C.CDLL(ctypes.util.find_library('freexl'))
    p, u, s = C.c_void_p, C.c_uint, C.c_ushort
    signatures = {'version': (C.c_char_p, []), 'open': (C.c_int, [C.c_char_p, C.POINTER(p)]), 'close': (C.c_int, [p]), 'get_worksheets_count': (C.c_int, [p, C.POINTER(u)]), 'get_worksheet_name': (C.c_int, [p,s,C.POINTER(C.c_char_p)]), 'select_active_worksheet': (C.c_int,[p,s]), 'worksheet_dimensions': (C.c_int,[p,C.POINTER(u),C.POINTER(s)]), 'get_cell_value': (C.c_int,[p,u,s,C.POINTER(Cell)])}
    for name,(rest,args) in signatures.items():
        fn = getattr(lib, 'freexl_'+name); fn.restype=rest; fn.argtypes=args
    return lib

def check(result):
    if result != 0: raise ValueError(f'FreeXL error {result}')

def sheets(archive, member, header_only=False):
    if hashlib.sha256(Path(archive).read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError('archive hash mismatch')
    lib=bind()
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as td:
        path=Path(td)/'source.xls'; path.write_bytes(z.read(member))
        handle=C.c_void_p()
        try:
            check(lib.freexl_open(str(path).encode(),C.byref(handle)))
            count=C.c_uint(); check(lib.freexl_get_worksheets_count(handle,C.byref(count)))
            for i in range(count.value):
                name=C.c_char_p(); check(lib.freexl_get_worksheet_name(handle,i,C.byref(name)))
                check(lib.freexl_select_active_worksheet(handle,i))
                nr,nc=C.c_uint(),C.c_ushort(); check(lib.freexl_worksheet_dimensions(handle,C.byref(nr),C.byref(nc)))
                def cell(r,c):
                    v=Cell(); check(lib.freexl_get_cell_value(handle,r,c,C.byref(v)))
                    if v.type==101: return None
                    if v.type==102: return v.value.integer
                    if v.type==103: return v.value.real
                    if 104<=v.type<=108: return v.value.text.decode('utf-8')
                    raise ValueError(f'Unknown FreeXL cell type {v.type}')
                # Installed FreeXL API returns counts; validate the last cell and reject any ambiguous bounds.
                cell(nr.value-1,nc.value-1)
                for r,c in [(nr.value,0),(0,nc.value)]:
                    v=Cell()
                    if lib.freexl_get_cell_value(handle,r,c,C.byref(v)) == 0:
                        raise ValueError('unexpected worksheet bounds')
                rows=[[cell(r,c) for c in range(nc.value)] for r in range(1 if header_only else nr.value)]
                yield name.value.decode(), (nr.value,nc.value), rows
        finally:
            if handle.value: check(lib.freexl_close(handle))
