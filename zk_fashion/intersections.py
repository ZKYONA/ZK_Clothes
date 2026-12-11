"""Local non-adjacent triangle contact scanner (includes touching)."""
import numpy as np
import json,struct
from pathlib import Path

def components(w):
 # Edge connectivity after position quantization. Point contacts do not join shells.
 parent=list(range(len(w))); edges={}
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i,tri in enumerate(w):
  for a,b in zip(tri,np.roll(tri,-1)):
   if a==b:continue
   key=tuple(sorted((int(a),int(b))))
   j=edges.setdefault(key,i);x,y=root(i),root(j)
   if x!=y:parent[x]=y
 return np.array([root(i) for i in range(len(w))])

def scan(vertices,faces,tol=1e-7,limit=100000):
 v=np.asarray(vertices,float);f=np.asarray(faces)
 if v.ndim!=2 or v.shape[1]!=3 or not len(v) or not np.isfinite(v).all():raise ValueError('Invalid vertices')
 if f.ndim!=2 or f.shape[1]!=3 or not np.issubdtype(f.dtype,np.integer) or not len(f) or f.min()<0 or f.max()>=len(v):raise ValueError('Invalid faces')
 scale=np.ptp(v,axis=0).max()
 if scale<=0 or not 1e-10<=tol<=1e-4 or limit<1:raise ValueError('Invalid settings')
 v=(v-v.min(0))/scale;_,ids=np.unique(np.rint(v/tol).astype('int64'),axis=0,return_inverse=True);w=ids[f];t=v[f];e=np.roll(t,-1,axis=1)-t;n=np.cross(e[:,0],e[:,1]);valid=np.linalg.norm(n,axis=1)>1e-14
 shell=components(w);unit=n/np.where(valid,np.linalg.norm(n,axis=1),1)[:,None]
 counts={k:0 for k in ('same_shell_transverse','between_shells_transverse','same_shell_other','between_shells_other')};marked={k:set() for k in counts};classified_examples={k:[] for k in counts}
 lo=t.min(1);hi=t.max(1);order=np.argsort(lo[:,0]);sx=lo[order,0];pairs=hits=adj=0;examples=[];complete=True
 for k,i in enumerate(order):
  if not valid[i]:continue
  js=order[k+1:np.searchsorted(sx,hi[i,0]+tol,side='right')];js=js[valid[js]&np.all(hi[js,1:]>=lo[i,1:]-tol,axis=1)&np.all(lo[js,1:]<=hi[i,1:]+tol,axis=1)]
  shared=(w[js,:,None]==w[i,None,:]).any((1,2));adj+=int(shared.sum());js=js[~shared]
  if pairs+len(js)>limit:js=js[:limit-pairs];complete=False
  if len(js):
   a=np.broadcast_to(e[i],(len(js),3,3));b=e[js];na=np.broadcast_to(n[i],(len(js),3));nb=n[js]
   axes=np.concatenate([na[:,None,:],nb[:,None,:],np.cross(a[:,:,None,:],b[:,None,:,:]).reshape(-1,9,3),np.cross(na[:,None,:],a),np.cross(nb[:,None,:],b)],1)
   norms=np.linalg.norm(axes,axis=2);good=norms>1e-14;axes=axes/np.where(good,norms,1)[:,:,None];pa=np.einsum('vc,nac->nva',t[i],axes);pb=np.einsum('nvc,nac->nva',t[js],axes)
   sep=good&((pa.max(1)<pb.min(1)-tol)|(pb.max(1)<pa.min(1)-tol));found=js[~sep.any(1)];pairs+=len(js);hits+=len(found);examples.extend([int(i),int(j)] for j in found[:max(0,100-len(examples))])
   for j in found:
    da=(t[j]-t[i,0])@unit[i];db=(t[i]-t[j,0])@unit[j]
    transverse=da.min() < -tol and da.max() > tol and db.min() < -tol and db.max() > tol
    key=('same_shell' if shell[i]==shell[j] else 'between_shells')+('_transverse' if transverse else '_other')
    counts[key]+=1;marked[key].update((int(i),int(j)))
    if len(classified_examples[key])<25:classified_examples[key].append([int(i),int(j)])
  if not complete:break
 return dict(components=len(set(shell.tolist())),classified_counts=counts,marked_triangles={k:sorted(v) for k,v in marked.items()},classified_examples=classified_examples,triangles=len(f),tested_pairs=pairs,contact_pairs=hits,excluded_adjacent_pairs=adj,degenerate_skipped=int((~valid).sum()),complete_within_scope=complete,examples=examples,status='INCOMPLETE' if not complete else ('REVIEW' if hits or not valid.all() else 'NO_CONTACT_DETECTED'),scope='Nonadjacent triangle contacts including touching; no deformation or cage checks')

def read_glb_geometry(path):
 d=Path(path).read_bytes();magic,ver,total=struct.unpack_from('<4sII',d);assert (magic,ver,total)==(b'glTF',2,len(d));length,kind=struct.unpack_from('<II',d,12);assert kind==0x4e4f534a;j=json.loads(d[20:20+length]);size,kind=struct.unpack_from('<II',d,20+length);assert kind==0x004e4942;data=d[28+length:28+length+size]
 assert len(j['meshes'])==len(j['meshes'][0]['primitives'])==1;p=j['meshes'][0]['primitives'][0];assert p.get('mode',4)==4
 def acc(i):
  a=j['accessors'][i];b=j['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);n={'SCALAR':1,'VEC3':3}[a['type']];s=b.get('byteStride',dt.itemsize*n);off=b.get('byteOffset',0)+a.get('byteOffset',0);assert not a.get('sparse') and b.get('buffer',0)==0 and s>=dt.itemsize*n and off>=0 and off+(a['count']-1)*s+dt.itemsize*n<=len(data);return np.ndarray((a['count'],n),dtype=dt,buffer=data,offset=off,strides=(s,dt.itemsize)).copy()
 return acc(p['attributes']['POSITION']),acc(p['indices']).reshape(-1,3)

def scan_glb(path):
 return scan(*read_glb_geometry(path))
