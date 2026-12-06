"""Fresh thin feature specificity; chunked exact source-disjoint tests."""
import argparse,json,time
from pathlib import Path
from thin_feature_fixtures import families
from thin_feature import stressed
from structural_admission import states,compare
from shapely import affinity as A
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def run(seed,start,count):
    t=time.monotonic();f=DEST/f'thin-feature-{seed}.jsonl';done={x['id'] for x in map(json.loads,f.read_text().splitlines())} if f.exists() else set()
    with f.open('a') as w:
        for i,row in enumerate(families(seed)):
            if i<start or i>=start+count or row['id'] in done:continue
            a,ma=stressed(row['a']);results=[]
            for rel in ('thin','strong','distinct'):
                b,mb=stressed(row[rel]);old=compare([x for x in a if not x.label.startswith('opened')],[x for x in b if not x.label.startswith('opened')],max_boxes=5000,detail=False)
                new=compare(a,b,max_boxes=5000,detail=False)
                results.append({'relation':rel,'expected':'near' if rel=='thin' else 'separated','base':old,'stressed':new,'states':mb})
            out={'id':row['id'],'thin_mass':row['thin_mass'],'strong_mass':row['strong_mass'],'a':ma,'results':results};w.write(json.dumps(out,allow_nan=False,default=lambda x:x.item(),separators=(',',':'))+'\n');w.flush();print(row['id'],[(x['relation'],x['base']['status'],x['stressed']['status']) for x in results],round(time.monotonic()-t,2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('seed',type=int);p.add_argument('start',type=int);p.add_argument('count',type=int);a=p.parse_args();run(a.seed,a.start,a.count)
