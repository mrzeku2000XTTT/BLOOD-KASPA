#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,struct,json,runpy,subprocess,os,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda x:struct.pack('<Q',x);nums=lambda v:le(len(v))+b''.join(map(le,v));MAX=(1<<64)-1
from stage_reference import stage
Q=P/'trusted-cover-rust-reference-differential'
assert sha((Q/'run_reference.py').read_bytes())=='e2deeddd14512a47a2cefd25bcecdf01ab7b33d1dfee9f3d7c6bb67203135c02'
prior=runpy.run_path(str(Q/'run_reference.py'),run_name='previous_actual_cover')
BASE='23127fcdbdd3f764592d3ae72e4386e831045181131630cc649e897da736f4d2'
def compare(out):
 b=(out/'apply.bin').read_bytes();p=8;assert b[:8]==b'KBAPPLY1'
 def u():
  nonlocal p;x=int.from_bytes(b[p:p+8],'little');p+=8;return x
 def v():return [u()for _ in range(u())]
 def take(n):
  nonlocal p;assert p+n<=len(b);x=b[p:p+n];p+=n;return x
 n=u();assert n==2;r=[];source,_,_=prior['load']();prior_receipt=(P/'archive-retained-ghostdag-context/source-receipt.json').read_bytes();assert sha(prior_receipt)==BASE;old=json.loads(prior_receipt)['baseline']
 for j in range(n):
  start=p;point,relay,nr,l0,tr,tail,chain,o,fb,overlap,eq,diff=[u()for _ in range(12)];order=v()
  ref_n=321 if point==206 else 1053;remap=lambda x:ref_n if x==MAX else x
  wire=b'KBRGSEED'+le(nr)+le(l0)+le(chain);reach_rows=[]
  for _ in range(nr):
   row=u();ps=v();over=u();sel=u();anc=v();reach_rows.append(dict(row=row,parents=ps,override=over,selected=sel))
   wire+=le(row)+nums([remap(x)for x in ps])+le(over)+nums(anc)
  for _ in range(l0):
   row=u();rel=v();sp=u();bl=v();rd=v();sizes=[(u(),u())for _ in range(u())];score=u();work=take(24)
   wire+=le(row)+le(remap(sp))+nums([remap(x)for x in bl])+nums([remap(x)for x in rd])+le(len(sizes))+b''.join(le(remap(x))+le(z)for x,z in sizes)+le(score)+work
  digest=sha(b[start:p]);seed=sha(wire);ctrl=take(7);cutoff,cutoff_refs=u(),u()
  assert ctrl==bytes([1,1,1,1,1 if point==206 else 0,1,1])
  if point==206:assert seed==old['initial_digest'] and [nr,l0,o,fb]==[old['initial_reach'],old['level0'],old['proof_override'],old['originfallback']]
  stable_hash_order=sorted(order,key=lambda i:(int(source[i]['blueWork'],16),source[i]['hash']))
  order_diffs=[dict(index=q,stable=a,hash_sorted=z)for q,(a,z)in enumerate(zip(order,stable_hash_order))if a!=z];assert len(order_diffs)==diff
  r.append(dict(point=point,frontier=relay,reach=nr,level0=l0,trusted=tr,tail=tail,chain=chain,overrides=o,fallbacks=fb,overlap=overlap,equal_work_pairs=eq,stable_order_diff=diff,
       actual_level0_order=order,digest=digest,prior_style_seed_digest=seed,prior_seed_sentinel=ref_n,negative_controls=int(sum(ctrl)),cutoff=cutoff,cutoff_original_proof_level_refs=cutoff_refs,stable_order_differences=order_diffs,reach_parent_rows=reach_rows))
 assert take(3)==b'\x01'*3;assert p==len(b)
 return dict(scope='Original selected Rust apply_proof, link and reachability reconstruction under bounded semantic in-memory adapters; actual original compact archive point206/p602, explicit archive body markers and synthetic controls, not adopted current state',
  cases=r,original_synthetic_cross_level_controls=3,actual_original_controls=13,prior_blood_seed_receipt=BASE,output_sha256=sha(b),current_import_allowed=False,physical_db_verified=False,body_execution=False)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',type=Path);a.add_argument('--compare-only',action='store_true');x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 if not x.compare_only:
  p=prior['fixture'](o/'input.txt');print('input',p,flush=True)
  stage(R,o);subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
  subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o)],check=True)
 r=compare(o);r['input_sha256']=sha((o/'input.txt').read_bytes());(o/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,indent=2,sort_keys=True))
