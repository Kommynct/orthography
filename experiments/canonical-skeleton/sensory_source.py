"""Bounded source-only Li/Saito audit. Never load response arrays."""
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from scipy.io import whosmat
from recognition_source_followup import download, metadata_zip

ROOT=Path(__file__).parent
MANIFEST=ROOT/"results/recognition-source/recognition-source-memory-20261212-01/source.json"
MANIFEST_BLOB="64a6c923b268a5087fb84eb0f129ef93aeb3b859"
LI_SCRIPTS={"nv68u","xwf4b","ha5jc","exu38"}
LI_MAT={"d5nyv","m6q5f"}
SAITO_DOC="am8t9"
SAITO_DATA="7xsfg"
SKIP={"fonttbl","colortbl","stylesheet","info","pict","object","header","footer",
      "filetbl","listtable","listoverridetable","generator","expandedcolortbl",
      "datastore","themedata","colorschememapping","xmlnstbl","nonshppict","shppict"}
TERMS=re.compile(r"stim(?:ulus|uli)?|shape|similar|percept|experiment|participant|subject|trial|response|report|target|condition|choice|error|angle|degree|wheel|distance|rating|judg|memory|precision|practice|random|data|variable|matrix|column|row|calibrat|display|screen|load|save|read|write|file|morph|param|render|sample|contour|index|order|coordinate|image|task|session|block|correct|observ",re.I)

def rtf_text(raw):
    """Decode text and Unicode, skip ignorable/binary destinations; reject malformed RTF."""
    s=raw.decode("latin1")
    if not s.startswith("{\\rtf"):raise ValueError("RTF header")
    out=[];stack=[];skip=False;uc=1;fallback=0;i=0;codepage="cp1252"
    def emit(t):
        nonlocal fallback
        if fallback:fallback-=1
        elif not skip:out.append(t)
    while i<len(s):
        c=s[i];i+=1
        if c=="{":
            stack.append((skip,uc,codepage));continue
        if c=="}":
            if not stack:raise ValueError("RTF unbalanced")
            skip,uc,codepage=stack.pop();continue
        if c in "\r\n":continue
        if c!="\\":
            emit(c.encode("latin1").decode(codepage,errors="replace"));continue
        if i>=len(s):raise ValueError("RTF trailing slash")
        c=s[i];i+=1
        if c in "\r\n":
            if c=="\r" and i<len(s) and s[i]=="\n":i+=1
            emit("\n");continue
        if c in "\\{}":emit(c);continue
        if c=="'":
            if i+2>len(s):raise ValueError("RTF hex escape")
            emit(bytes([int(s[i:i+2],16)]).decode(codepage,errors="replace"));i+=2;continue
        if c=="*":skip=True;continue
        if c=="~":emit(" ");continue
        if c in "_-":emit("-");continue
        if not c.isascii() or not c.isalpha():continue
        start=i-1
        while i<len(s) and s[i].isascii() and s[i].isalpha():i+=1
        word=s[start:i];start=i
        if i<len(s) and s[i]=="-":i+=1
        while i<len(s) and s[i].isascii() and s[i].isdigit():i+=1
        n=int(s[start:i]) if s[start:i] not in ("","-") else None
        if i<len(s) and s[i]==" ":i+=1
        if word in SKIP:skip=True
        elif word=="bin":
            if n is None or n<0 or i+n>len(s):raise ValueError("RTF binary length")
            i+=n
        elif word=="ansicpg" and n in (1250,1251,1252,1253,1254,1257):codepage=f"cp{n}"
        elif word=="uc" and n is not None:
            if not 0<=n<=16:raise ValueError("RTF fallback length")
            uc=n
        elif word=="u" and n is not None:
            if not skip:out.append(chr(n%65536))
            fallback=uc
        elif word in ("par","line","tab"):emit("\t" if word=="tab" else "\n")
        elif word in ("emdash","endash","lquote","rquote","ldblquote","rdblquote"):
            emit({"emdash":"—","endash":"–","lquote":"‘","rquote":"’","ldblquote":"“","rdblquote":"”"}[word])
    if stack:raise ValueError("RTF unbalanced")
    return "".join(out).encode("utf-16","surrogatepass").decode("utf-16","replace")

def lines(s):
    # Source instructions only; exclude likely numerical results and bound excerpts.
    found=[]
    for n,l in enumerate(s.splitlines(),1):
        l=" ".join(l.split())
        if TERMS.search(l) and not re.search(r"\b(?:mean|accuracy|p.value|effect.size|SD)\s*[=:]\s*\d",l,re.I):
            found.append({"line":n,"text":l[:320]})
    return found[:100]

def doczip(p):
    out=[]
    with zipfile.ZipFile(p) as z:
        infos=[x for x in z.infolist() if not x.is_dir()]
        if len(infos)!=16 or sum(x.file_size for x in infos)>100_000:raise ValueError("RTF archive bound")
        if len({x.filename for x in infos})!=len(infos):raise ValueError("duplicate archive path")
        for n,x in enumerate(infos):
            q=PurePosixPath(x.filename)
            if q.is_absolute() or ".." in q.parts or q.suffix.lower()!=".rtf":raise ValueError("RTF member allowlist")
            b=z.read(x)
            record={"ordinal":n,"name":q.name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
            if q.parts[0]=="__MACOSX" and b.startswith(b"\x00\x05\x16\x07"):
                record["kind"]="appledouble_metadata"
            else:
                try:
                    text=rtf_text(b.removeprefix(b"\xef\xbb\xbf"))
                    record.update({"kind":"rtf","decoded_chars":len(text),"source_lines":lines(text)})
                except ValueError as e:
                    record.update({"kind":"unresolved","exception":str(e),"prefix_hex":b[:12].hex()})
            out.append(record)
    return out

def main(out):
    b=MANIFEST.read_bytes()
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=MANIFEST_BLOB:raise ValueError("source manifest blob")
    j=json.loads(b)
    result={"status":"SOURCE_ONLY","human_outcome_values_read":False,"protected_outcomes_read":False,
            "independent_qualified":False,"li":[],"saito":[]}
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for name,allow,key in (("li_vcs",LI_SCRIPTS|LI_MAT,"li"),("saito_memory",{SAITO_DOC,SAITO_DATA},"saito")):
            records={m["public_file_id"]:m for m in j[name]["files"] if m["public_file_id"] in allow}
            if records.keys()!=allow:raise ValueError("source allowlist missing")
            for ident,m in sorted(records.items()):
                record={"id":ident,"sha256":m["sha256"],"bytes":m["size"]}
                try:
                    p=download(m,root)
                    if ident in LI_SCRIPTS:
                        raw=p.read_bytes().decode("utf-8-sig",errors="replace")
                        record.update({"kind":"matlab_source","line_count":len(raw.splitlines()),"source_lines":lines(raw)})
                    elif ident in LI_MAT:
                        record.update({"kind":"mat_header_only","variables":[{"name":n,"shape":list(s),"class":c} for n,s,c in whosmat(p)]})
                    elif ident==SAITO_DOC:
                        record.update({"kind":"rtf_documentation","documents":doczip(p)})
                    else:
                        record.update({"kind":"data_zip_directory_only",**metadata_zip(p)})
                        with zipfile.ZipFile(p) as z:
                            # Directory groups, file extensions, counts only; never open a data member.
                            groups=Counter()
                            for x in z.infolist():
                                if x.is_dir():continue
                                parts=PurePosixPath(x.filename).parts
                                # Do not export raw potential participant identifiers.
                                keypath="/".join(re.sub(r"\d+","#",v) for v in parts[:-1])
                                groups[(keypath,PurePosixPath(x.filename).suffix.lower())]+=1
                            record["directory_patterns"]=[{"path":k[0],"extension":k[1],"count":v} for k,v in sorted(groups.items())]
                    record["verified"]=not any(d["kind"]=="unresolved" for d in record.get("documents",[]))
                except Exception as e:
                    record.update({"verified":False,"exception":type(e).__name__})
                result[key].append(record)
    if not all(x["verified"] for k in ("li","saito") for x in result[k]):result["status"]="PARTIAL_SOURCE_ONLY"
    Path(out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":main(sys.argv[1])
