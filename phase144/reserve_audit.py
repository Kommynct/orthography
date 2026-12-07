"""Audit archive linkage, not responses. No outcome values inspected or scored."""
import zipfile,hashlib,io,re,json,sys
from pathlib import Path
import numpy as np
from scipy.io import loadmat
p=Path(sys.argv[1]);f=p.open('rb');h=hashlib.file_digest(f,'sha256').hexdigest();f.close();assert h=='2e292e8d20eadc7a550c1788d058797832f00e1a6f3dc87582221627d1dcb1f3'
with zipfile.ZipFile(p) as z:
 d=loadmat(io.BytesIO(z.read('1shot/data/1shot_data.mat')),simplify_cells=True)['data'];keys=[]
 for v in d['stim_name']:
  m=re.fullmatch(r'obj_(\d+)_c_(1|16)_bin_(\d+)_shape_(\d+)\.png',v);assert m,v;keys.append(tuple(map(int,m.groups())))
 k=np.array(keys);assert len(set(keys))==len(keys)==10000 and np.array_equal(k[:,0],d['obj_id']) and np.array_equal(k[:,1],d['contxt_id']) and np.array_equal(k[:,2],d['dist_id'])
 readers=np.unique(d['subj']);assert len(readers)==500 and all(len(set(k[d['subj']==i,0]))==20 for i in readers)
 geometry=0;shapes=0;maxclosure=0;span_min=1e9;span_max=0;point_counts=set()
 for obj in sorted(set(k[:,0])):
  for c in (1,16):
   a=loadmat(io.BytesIO(z.read(f'1shot/stim/obj_sil_{obj}_c_{c}.mat')),simplify_cells=True)['stim_mat'];assert a.shape==(25,10,c+1);mask=(k[:,0]==obj)&(k[:,1]==c);assert mask.sum()==250;assert set(map(tuple,k[mask,2:]))=={(i,j) for i in range(1,26) for j in range(1,11)};geometry+=250
   for v in a.flat:
    q=np.asarray(v.c);assert q.ndim==2 and q.shape[1]==2 and np.isfinite(q).all();shapes+=1;point_counts.add(len(q));maxclosure=max(maxclosure,float(np.linalg.norm(q[0]-q[-1])));s=float(np.ptp(q,axis=0).max());span_min=min(span_min,s);span_max=max(span_max,s)
 r=dict(sha256=h,stimulus_rows=len(k),unique_readers=len(readers),class_count=len(set(k[:,0])),classes=sorted(set(map(int,k[:,0]))),context_counts={str(c):int((k[:,1]==c).sum()) for c in (1,16)},geometry_rows=geometry,geometry_contours=shapes,coordinate_point_counts=sorted(point_counts),max_endpoint_difference=maxclosure,span_min=span_min,span_max=span_max,stim_num_matches_filename_shape=int((k[:,3]==d['stim_num']).sum()),outcomes_scored=False)
 Path(__file__).with_name('reserve_audit.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
