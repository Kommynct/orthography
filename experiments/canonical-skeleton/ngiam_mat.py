"""Bounded MATLAB v5 field projection: never interpret response or demographic fields."""
import struct,zlib
from pathlib import Path
import numpy as np

MAX=32*1024*1024
MI_MATRIX=14
MI_COMPRESSED=15
NUMERIC={1:"i1",2:"u1",3:"<i2",4:"<u2",5:"<i4",6:"<u4",7:"<f4",9:"<f8",12:"<i8",13:"<u8"}

def element(b,pos,compressed_unpadded=False):
    if pos+8>len(b):raise ValueError("truncated tag")
    t,n=struct.unpack_from("<II",b,pos)
    if t>>16:
        n=t>>16;t&=65535
        if not 1<=n<=4:raise ValueError("small tag")
        return t,b[pos+4:pos+4+n],pos+8
    start=pos+8;end=start+n
    stop=end if compressed_unpadded and t==MI_COMPRESSED else (end+7)&~7
    if end>len(b) or stop>len(b):raise ValueError("truncated element")
    return t,b[start:end],stop

def matrices(path):
    b=path.read_bytes()
    if len(b)>MAX or len(b)<128 or b[126:128]!=b"IM":raise ValueError("unsupported MAT v5")
    b=memoryview(b);pos=128
    while pos<len(b):
        t,v,pos=element(b,pos,True)
        if t==MI_COMPRESSED:
            dec=zlib.decompressobj()
            raw=dec.decompress(v,MAX+1)
            if len(raw)>MAX or not dec.eof or dec.unused_data:raise ValueError("compressed MAT bound")
            t,v,end=element(memoryview(raw),0)
            if end!=len(raw):raise ValueError("compressed MAT trailing bytes")
        if t!=MI_MATRIX:raise ValueError("top-level matrix tag")
        yield v

def matrix_header(b):
    t,f,p=element(b,0)
    if t!=6 or len(f)!=8:raise ValueError("flags")
    flags=struct.unpack_from("<I",f)[0]
    t,d,p=element(b,p)
    if t!=5 or len(d)%4 or len(d)<8:raise ValueError("dimensions")
    dims=tuple(np.frombuffer(d,dtype="<i4").tolist())
    if any(x<0 or x>100000 for x in dims) or len(dims)>4:raise ValueError("shape bound")
    t,n,p=element(b,p)
    if t!=1:raise ValueError("matrix name type")
    return bytes(n).decode("ascii"),flags,dims,p

def scalar_struct_fields(b,allowed):
    name,flags,dims,p=matrix_header(b)
    if flags&255!=2 or dims!=(1,1):raise ValueError("scalar struct required")
    t,v,p=element(b,p)
    if t!=5 or len(v)!=4:raise ValueError("field width")
    width=struct.unpack_from("<i",v)[0]
    t,v,p=element(b,p)
    if t!=1 or width<1 or width>128 or len(v)%width:raise ValueError("field names")
    names=[bytes(v[i:i+width]).split(b"\0",1)[0].decode("ascii") for i in range(0,len(v),width)]
    if len(set(names))!=len(names):raise ValueError("duplicate fields")
    result={};schemas={}
    for n in names:
        t,field,p=element(b,p)
        if t!=MI_MATRIX:raise ValueError("nested field matrix")
        _,f,shape,offset=matrix_header(field)
        schemas[n]={"shape":list(shape),"class":int(f&255)}
        if n not in allowed:continue
        if f&0x800:raise ValueError("complex projected field")
        t,data,end=element(field,offset)
        if t not in NUMERIC or end!=len(field):raise ValueError("non-numeric projected field")
        a=np.frombuffer(data,dtype=NUMERIC[t])
        if a.size!=np.prod(shape,dtype=np.int64):raise ValueError("array size")
        result[n]=a.reshape(shape,order="F").copy()
    if p!=len(b) or set(result)!=set(allowed):raise ValueError("missing fields or trailing struct")
    return result,schemas

def project_structs(path,allow):
    result={};schema={}
    for b in matrices(path):
        n,_,_,_=matrix_header(b)
        if n not in allow:continue
        if n in result:raise ValueError("duplicate struct")
        result[n],schema[n]=scalar_struct_fields(b,allow[n])
    if set(result)!=set(allow):raise ValueError("missing top-level structure")
    return result,schema
