"""Conventional-font renderer extracted unchanged from search83d; no generator imports."""
import sys,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from fontTools.ttLib import TTFont
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"orthography_phase58"))
import outline58 as O
CH="abcdefghijklmnopqrstuvwxyz0123456789"
NAMES=("DejaVu Sans Mono","Liberation Mono","Noto Sans Mono")
def control(name,pitch):
    path=subprocess.check_output(['fc-match','-f','%{file}',name],text=True)
    with TTFont(path) as f:
        h=f['hhea'];u=f['head'].unitsPerEm;ad=f['hmtx'].metrics[f.getBestCmap()[ord('a')]][0];ratio=ad/(h.ascent-h.descent+h.lineGap);em=pitch*u/(h.ascent-h.descent+h.lineGap);asc=h.ascent/u*em
    ss=4;w=round(pitch*ratio);font=ImageFont.truetype(path,round(em*ss));out=[]
    for c in CH:
        im=Image.new('L',(w*ss,pitch*ss));ImageDraw.Draw(im).text(((w*ss-font.getlength(c))/2,asc*ss),c,font=font,anchor='ls',fill=255);out.append(np.asarray(im.resize((w,pitch),Image.Resampling.LANCZOS),np.float32)/255)
    return np.array(out)
