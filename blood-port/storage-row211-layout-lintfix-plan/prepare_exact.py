"""SOURCE-ONLY correction of exactly two loop clones; future stage in sole private cap only."""
import argparse,hashlib,json,os,runpy
from pathlib import Path
H=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
def read(p,h=None):
 assert p.is_file()and not p.is_symlink(),p
 b=p.read_bytes()
 if h is not None:assert SHA(b)==h,p
 return b
def ledger(paths):return ''.join(f'{SHA(v)}  {k}\n'for k,v in sorted(paths.items())).encode()
def tree(p):
 assert p.is_dir() and not p.is_symlink()
 out={}
 for f in sorted(p.rglob('*')):
  assert not f.is_symlink(),f
  if f.is_file():out[str(f.relative_to(p))]=read(f)
 return out
def verify(p,z):
 for l in read(p/'PACKAGE-SHA256.txt',z).decode().splitlines():
  h,n=l.split('  ',1);read(p/n,h)
def previous(W):
 p=W/'storage-row211-layout-hardcap-plan-09/package'
 q=W/'storage-row211-layout-capped-result-10/package'
 verify(p,'eeca8407129d1c6fb9ce4ab72345e7b5bf0165c9466d45d8d7d5b6d4fdbb2375')
 verify(q,'4b9e599e1ab962c2d5a94a9ba1505c247e7c74ffff2dc6bac7dcc1a345baf918')
 r=json.loads(read(q/'VERIFICATION.json','aaa40b60ae07c722baaf5df9a671523913b0c5a3e5ca582741d2b7da5ffa62c4'))
 assert r['stage_manifest_sha256']=='7f9baf1a1c812946c5de89a5f6c761f9580e1789f657d6b5b70694c5cb128f9f'
 assert r['result']=='CHECK_PASS_LINT_REFUSAL_NO_BUILD' and r['build_attempts']==0 and r['all_prior_bytes_and_source_unchanged']
 assert r['lanes'][1]['log_tail'].count('warning lint[clone_in_loop]')==2
 assert r['actual_layout_cases']==0 and r['actual_prefix_refusals']==0 and r['actual_vm_cases']==0
 return p,q,runpy.run_path(str(p/'prepare_exact.py'))
def plan(W):
 p,q,x=previous(W)
 r,fs,witness,oldledger=x['plan'](W)
 assert read(p/'PLAN.json')==(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
 assert oldledger==read(p/'FINAL-STAGE-SHA256.txt')
 name='complete/supplied_layout_read.blood'
 old=fs[name];assert SHA(old)=='981a8a6c48ff289b67df6cb441180d4d59f727e39e01eb66d061934ed74fbd38'
 pairs=[
 (b'let hb=if c.group==1{c.left.clone()}else{f.header.clone()}',b'let hb=if c.group==1{c.left.view_of()}else{f.header.view_of()}'),
 (b'let gb=if c.group==2{c.left.clone()}else{f.ghost.clone()}',b'let gb=if c.group==2{c.left.view_of()}else{f.ghost.view_of()}')]
 new=old
 for a,b in pairs:
  assert new.count(a)==1;new=new.replace(a,b)
 assert SHA(new)=='f9e7f42b22bbad242f5d8fb9f3e2783b00bb005c64f4dd679f712575e3bd90c3'
 pins=json.loads(read(q/'PROPOSED-LINT-FIX.json'))
 assert pins['prior_sha']==SHA(old) and pins['suggested_sha']==SHA(new)
 fs[name]=new;newledger=ledger(fs)
 diffs={n for n in set(oldledger.decode().splitlines())^set(newledger.decode().splitlines())}
 assert len(diffs)==2 and all(v.endswith('  '+name)for v in diffs)and len(fs)==394
 r['previous_attempt_source_manifest_sha256']=r['source_stage_manifest_sha256']
 r['previous_attempt_receipt_sha256']='aaa40b60ae07c722baaf5df9a671523913b0c5a3e5ca582741d2b7da5ffa62c4'
 r['source_stage_manifest_sha256']=SHA(newledger);r['source_stage_bytes']=sum(map(len,fs.values()))
 r['postlint_single_changed_path']=name;r['postlint_changed_expressions']=2
 r['postlint_previous_source_sha256']=SHA(old);r['postlint_corrected_source_sha256']=SHA(new)
 r['status']='SOURCE_ONLY_TWO_CLONE_CORRECTION_NEW_BLOOD_UNRUN'
 return r,fs,witness,newledger
def prepare(W,C,outer):
 # same prior environment policy, no stage created until both checks pass
 _,_,x=previous(W);x['check_mount'](W,C,outer)
 r,fs,fixture,manifest=plan(W)
 assert read(H/'PLAN.json')==(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
 assert read(H/'FINAL-STAGE-SHA256.txt')==manifest
 stage=C/'ws';stage.mkdir()
 for n,b in fs.items():
  p=stage/n;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open('xb')as f:f.write(b)
 assert ledger(tree(stage))==manifest
 (C/'witness').mkdir()
 with (C/'witness/layout.bin').open('xb')as f:f.write(fixture)
 assert SHA(read(C/'witness/layout.bin'))==r['fixture_sha256']
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('workspace',type=Path);p.add_argument('--plan-manifest-out',type=Path);a=p.parse_args()
 r,f,fx,l=plan(a.workspace.resolve())
 if a.plan_manifest_out:
  with a.plan_manifest_out.open('xb')as o:o.write(l)
 print(json.dumps(r,sort_keys=True,indent=2))
