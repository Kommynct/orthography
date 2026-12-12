"""Source-only workbook rich-value audit. No experimental response cells opened."""
import hashlib,json,re,struct,sys,tempfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from wyllie_design import download, SHA
FILES=("xl/metadata.xml","xl/richData/rdrichvaluestructure.xml",
       "xl/richData/rdRichValueTypes.xml","xl/richData/richValueRel.xml",
       "xl/richData/rdrichvalue.xml","xl/richData/_rels/richValueRel.xml.rels")
def jpeg_dimensions(b):
    if b[:2]!=b"\xff\xd8":raise ValueError("JPEG signature")
    i=2
    while i<len(b):
        if b[i]!=255:raise ValueError("JPEG marker")
        while b[i]==255:i+=1
        m=b[i];i+=1
        if m in (0xd8,0xd9,0x01) or 0xd0<=m<=0xd7:continue
        n=int.from_bytes(b[i:i+2],"big")
        if n<2 or i+n>len(b):raise ValueError("JPEG segment")
        if m in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf):
            h,w=struct.unpack(">HH",b[i+3:i+7])
            return w,h
        i+=n
    raise ValueError("JPEG dimensions")
def main(out):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"source.xlsx";download(p)
        with zipfile.ZipFile(p) as z:
            xml={}
            for n in FILES:
                b=z.read(n)
                if len(b)>20000:raise ValueError("XML size")
                ET.fromstring(b)
                xml[n]={"sha256":hashlib.sha256(b).hexdigest(),"text":b.decode("utf-8-sig")}
            imgs=[]
            for m in z.infolist():
                if re.fullmatch(r"xl/media/image[0-9]+\.jpeg",m.filename):
                    b=z.read(m)
                    imgs.append({"path":m.filename,"sha256":hashlib.sha256(b).hexdigest(),"size":len(b),"dimensions":jpeg_dimensions(b)})
            obj={"status":"RICH_VALUE_SOURCE_ONLY","source_sha256":SHA,"xml":xml,"images":imgs,
                 "outcomes_read":False,"protected_outcomes_read":False,"independent_qualified":False}
        Path(out).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
