#!/usr/bin/env python3
"""Stage exact prior scalable native implementation for full 5000 scope."""
from pathlib import Path
import hashlib,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent/'archive-continuous-pruning-scalable'
PINS={'engine.py': '4f7a1948c265987e3e51abc82fa1e37e10dadfa90a5d9cbc830167ddeb997e5f', 'replay.blood': '86fad6bab42508ddee4fbef16868b5daceba1698cbb17fa62111510bd8f13b53', 'prune_context.blood': 'dea968972516f62504f06e85cd71b74bfe80fbe6b5425e0b2e99de9c8b2f0bdd'}
KEEP=[316, 402, 602, 641, 645, 657, 802, 855, 1003, 1052, 1202, 1252, 1403, 1452, 1601, 1652, 1802, 1855, 2002, 2054, 2200, 2255, 2401, 2455, 2604, 2653, 2803, 2852, 3007, 3055, 3201, 3254, 3403, 3456, 3602, 3652, 3801, 3853, 4004, 4055, 4202, 4252, 4403, 4456, 4654, 4853, 5000]
def exact(f):
 raw=(P/f).read_bytes();assert hashlib.sha256(raw).hexdigest()==PINS[f],f
 return raw.decode()
def rep(t,a,b):
 assert t.count(a)>=1,(a,'missing exact marker')
 return t.replace(a,b)
def ns(t):return t.replace('kaspa_archive_continuous_pruning_scalable','kaspa_archive_continuous_pruning_full').replace('kaspa.archive_scalable','kaspa.archive_full').replace('kaspa.scalable_','kaspa.fullarchive_')
def transformed():
 exact('engine.py');e=runpy.run_path(str(P/'engine.py'),run_name='pinned_scalable_engine')
 out={f:ns(t)for f,t in e['transformed']().items()}
 out['coloring.blood']=rep(out['coloring.blood'],'MAX_VERTICES:u64=2055','MAX_VERTICES:u64=5001')
 # Rename two shadowing loop variables only; coloring algorithm unchanged.
 out['coloring.blood']=rep(out['coloring.blood'],'for k in offsets[row]..offsets[row+1]{last_use[edges[k]]=row}','for edge_index in offsets[row]..offsets[row+1]{last_use[edges[edge_index]]=row}')
 out['coloring.blood']=rep(out['coloring.blood'],'for k in first..last{let parent=edges[k];','for edge_index in first..last{let parent=edges[edge_index];')
 out['windows.blood']=rep(out['windows.blood'],'m.len()>2055','m.len()>5001')
 out['context.blood']=rep(out['context.blood'],'source.len()>2054','source.len()>5000')
 out['prune_context.blood']=ns(exact('prune_context.blood'))
 t=ns(exact('replay.blood'));t=rep(t,'END:u64=2054','END:u64=5000')
 t=rep(t,'316u64,402,602,641,645,657,802,855,1003,1052,1202,1252,1403,1452,1601,1652,1855,2054',str(KEEP[0])+'u64,'+','.join(map(str,KEEP[1:])))
 out['replay.blood']=t
 return out,e['sequence']()
def digests():
 out,sequence=transformed();return {**{f:hashlib.sha256(t.encode()).hexdigest()for f,t in out.items()},'sequence/state.blood':hashlib.sha256(sequence.encode()).hexdigest()}
if __name__=='__main__':
 assert len(sys.argv)==3
 d=Path(sys.argv[1]);seq=Path(sys.argv[2]);assert d.is_dir() and seq.is_dir()
 out,t=transformed()
 out2={d/f:s for f,s in out.items()};out2[seq/'state.blood']=t
 for path,s in out2.items():
  if path.exists():assert path.read_text()==s,(path.name,'refuse overwrite')
  else:path.write_text(s)
