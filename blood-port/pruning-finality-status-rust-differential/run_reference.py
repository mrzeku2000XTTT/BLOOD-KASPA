#!/usr/bin/env python3
"""Compile exact original finality/status methods, modeled statuses only."""
from pathlib import Path
import argparse,hashlib,json,runpy,os,subprocess
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
PRE=P/'contextual-rust-reference-differential'
assert sha((PRE/'reference.rs').read_bytes())=='e11bf8925672e814090f1bf3b3ad5bc30aa9e445f55976ddf686041c1bc55621'
assert sha((PRE/'run_reference.py').read_bytes())=='08fb546e6d82a2b5406fda829f1e78af1706f9070eaaafe20975bd184dee9556'
assert sha((PRE/'stage_reference.py').read_bytes())=='bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799'
# The prior runner imports its adjacent stage module.
import sys
sys.path.insert(0,str(PRE))
prior=runpy.run_path(str(PRE/'run_reference.py'),run_name='previous_actual_context')
extract=prior['stage'].__globals__['extract']
UP={
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73'}
# 0 missing, 1 invalid, 2 header-only, 3 pending, 4 disqualified,
# 5 UTXO-valid: deliberately supplied *modeled* status, no real DB observation.
BASE=[0,206,402,602,802,1003,1202]
cases=[
 (320,[(0,2)]),(657,[(0,2),(206,2)]),(1452,[(q,2)for q in [0,206]]),(1452,[(q,2)for q in BASE]),(320,[(602,0)]),
 *[(1452,[(q,2)for q in BASE[:-1]]+[(1202,t)])for t in [0,1,3,4,5]],
 (1452,[(q,0)for q in BASE]),(1452,[(q,1)for q in BASE]),(1452,[]),
 (1452,[(q,2)for q in BASE]+[(1601,0)]),(657,[(0,2),(206,2),(402,2)]),
 (657,[(0,2),(206,2),(402,1)]),(657,[(0,2),(206,1),(402,4)]),
 (1452,[(q,0)for q in BASE[:-1]]+[(1202,4)]),
 (320,[(0,1)]),(320,[(0,5)])]
def fixture(out):
 h,e,*_=prior['load_inputs']();n=3056;h=h[:n];ix={v['hash']:i for i,v in enumerate(h)};lines=['KBFINST1',str(n)]
 v=lambda x:' '.join(map(str,[len(x)]+list(x)))
 for i,g in enumerate(h):
  direct=[ix[x]for x in g['parentsByLevel'][0]]if i else [];q=e[i];sp=q['selected']if i else n;blue=q['blue']if i else [];red=q['red']if i else [];pp=ix[g['pruningPoint']]if i else n
  lines.append(' '.join(map(str,[g['hash'],g['bits'],g['timestamp'],g['blueScore'],g['blueWork'].zfill(48),g['daaScore'],pp,sp,v(direct),v(blue),v(red)])))
 lines.append(str(len(cases)))
 for tip,rows in cases:
  lines.append(f'{tip} {len(rows)} '+' '.join(f'{r} {s}'for r,s in rows))
 raw=('\n'.join(lines)+'\n').encode();out.write_bytes(raw);return sha(raw)
def stage(out):
 prior['stage'](R,out)
 a={}
 for p,pin in UP.items():b=(R/p).read_bytes();assert sha(b)==pin;a[p]=b.decode()
 p=a['consensus/src/pipeline/virtual_processor/processor.rs'];s=a['consensus/core/src/blockstatus.rs']
 o='#[derive(Clone,Copy,Debug,Eq,PartialEq)]\n'+extract(s,'pub enum BlockStatus {')+'\nimpl BlockStatus{\n'+extract(s,'pub fn is_valid(')+'\n}\nimpl FinalityReference<\'_>{\n'+extract(p,'pub(crate) fn virtual_finality_point(')+'\n'+extract(p,'pub fn are_pruning_points_violating_finality(')+'\n}\n'
 (out/'status_selected.rs').write_text(o)
 prefix=(PRE/'reference.rs').read_text().split('fn main(){',1)[0]
 (out/'reference.rs').write_text(prefix+(H/'finality.rs').read_text())
 return sha(o.encode())
def compare(out):
 b=(out/'status.bin').read_bytes();assert b[:8]==b'KBFSOUT1';p=8
 def u():
  nonlocal p;x=int.from_bytes(b[p:p+8],'little');p+=8;return x
 assert u()==len(cases);res=[]
 for i,(tip,rows) in enumerate(cases):
  tid,point,vf,vff,last=[u()for _ in range(5)];violation=b[p];p+=1;assert tid==tip
  # The last supplied modeled non-invalid, nonmissing determination is
  # checked independently; it isn't evidence of actual status.
  assert last==next((q for q,s in rows[::-1]if s not in (0,1)),3056)
  res.append(dict(case=i,tip=tip,point=point,vf=vf,vff=vff,last=last,violation=bool(violation),history=rows))
 assert p==len(b)
 # Prior five header-prefix scenarios use exactly header-only known labels.
 import json
 prev=json.loads((P/'archive-contextual-depth-pruning/source-receipt.json').read_text())
 for x,y in zip(res[:5],prev['finality']):
  for k in ['tip','point','vf','vff','last','violation']:assert x[k]==y[k],(k,x,y)
 return dict(scope='original finality method with explicit modeled BlockStatus over original public archive, not historical/current status observation',cases=res,total=len(res),violations=sum(x['violation']for x in res),output_sha256=sha(b),upstream=UP)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',type=Path);a.add_argument('--compare-only',action='store_true');x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 if not x.compare_only:
  p=fixture(o/'input.txt');st=stage(o)
  print('input',p,'original status/method',st,flush=True)
  subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
  subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o)],check=True)
 r=compare(o);r['input_sha256']=sha((o/'input.txt').read_bytes());r['status_source_sha256']=sha((o/'status_selected.rs').read_bytes());(o/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,indent=2,sort_keys=True))
