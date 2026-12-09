"""Fixed-scale R550/current before-after figures for the continuation batch."""
from pathlib import Path
import argparse
import json
import sys
from PIL import Image,ImageDraw
from svg_inventory import ROOT,SVGInventory,label,paste_line


def main():
    p=argparse.ArgumentParser();p.add_argument('--svg',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--include-p',action='store_true');a=p.parse_args()
    count='four' if a.include_p else 'three'
    height=1332 if a.include_p else 1050
    current=SVGInventory(a.svg);im=Image.new('RGB',(1440,height),'white');d=ImageDraw.Draw(im)
    label(d,(24,15),f'R550 above {current.name} | {count} isolated geometry changes, combined here',24)
    label(d,(24,52),'Native 24px then18px per frozen600-unit body; phase(.375,.25). No individual fitting.',16)
    probes=[('z | two terminals shortened30units','zizi zlzl ztzt zzzz zZzZ ZZZZ'),('7 | upper attached terminal extended80units','n7n7 7j7j 7z7z 7777 nN7N'),('8 | shaft/cup intersection filled','8s8 8h8 8q8 818 8888')]
    if a.include_p:probes.append(('p | projecting foot shortened30units','pipi pnpn pqpq pppp pPpP PPPP'))
    receipts=[]
    for col,mode in enumerate(['equal','natural']):
        x=24+col*715;label(d,(x,88),mode+' | declared origins/advances, common baseline',17)
        old,new=SVGInventory(ROOT/'accepted/R550.svg',mode),SVGInventory(a.svg,mode)
        for row,(title,text) in enumerate(probes):
            y=135+row*282;label(d,(x,y),title,17)
            for j,b in enumerate([24,18]):
                by=y+65+j*109
                label(d,(x,by-23),str(b)+'px',13)
                receipts.append({'mode':mode,'target':title,'body':b,'role':'R550',**paste_line(im,old,text,x+65,by,body=b)})
                receipts.append({'mode':mode,'target':title,'body':b,'role':current.name,**paste_line(im,new,text,x+65,by+45,body=b)})
    saving='z and p' if a.include_p else 'z only'
    label(d,(24,height-40),f'Width savings derive from {saving}. Added 7/8 ink changes structural cues; human benefit remains unmeasured.',16)
    im.save(a.output)
    a.output.with_suffix('.json').write_text(json.dumps({'current_sha256':current.sha256,'parent':'accepted/R550.svg','rows':receipts},indent=2)+'\n')
if __name__=='__main__':
    try: main()
    except Exception as e:
        print('continuation-figure: '+str(e).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
