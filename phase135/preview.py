import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import shapely as S
from medial import Canvas
p=Path(sys.argv[1]);j=json.loads(p.read_text());gs=[S.from_geojson(g) for g in j['regions']];c=Canvas(j['width'],scale=5);cols=min(len(gs),9);rows=(len(gs)+cols-1)//cols;im=Image.new('RGB',(cols*(c.shape[1]+25)+20,rows*(c.shape[0]+35)+40),(10,10,10));dr=ImageDraw.Draw(im);f=ImageFont.truetype('DejaVuSans.ttf',16);dr.text((10,9),'Phase135 | direct topology diagnostic',font=f,fill=(190,190,190))
for i,g in enumerate(gs):
 x=10+(i%cols)*(c.shape[1]+25);y=34+(i//cols)*(c.shape[0]+35);a=Image.fromarray(np.uint8(c.raster(g)*255));im.paste(Image.merge('RGB',(a,a,a)),(x,y));dr.text((x+c.shape[1]/2,y+c.shape[0]+3),str(i) if len(gs)!=36 else 'abcdefghijklmnopqrstuvwxyz0123456789'[i],font=f,anchor='mt',fill=(170,170,170))
im.save(p.with_name('preview.png'))
