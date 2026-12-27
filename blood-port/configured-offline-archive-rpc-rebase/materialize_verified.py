"""Future only: copy pinned sources into one fresh standalone compiler workspace.
Never writes any input stage, never invokes Blood or a network, never deletes."""
import argparse,hashlib,json,pathlib as P,shutil
sha=lambda b:hashlib.sha256(b).hexdigest()
def clean(root,rel):
 path=P.PurePosixPath(rel)
 assert not path.is_absolute() and '..' not in path.parts
 f=root/path
 assert f.is_file() and not f.is_symlink() and root.resolve() in f.resolve().parents,rel
 return f
def main():
 p=argparse.ArgumentParser()
 for k in ('configured-stage','overlay','plan','out'):p.add_argument('--'+k,type=P.Path,required=True)
 p.add_argument('--min-free-mib',type=int,default=1536)
 p.add_argument('--max-stage-mib',type=int,default=32)
 a=p.parse_args();assert not a.out.exists();assert a.out.parent.is_dir()
 dest=a.out.resolve()
 assert all(dest!=s.resolve() and s.resolve() not in dest.parents for s in (a.configured_stage,a.overlay))
 j=json.loads(a.plan.read_text());expected=j['expected_combined_stage_sha256'];overlay=j['overlay_sha256']
 assert j['status']=='SOURCE_ONLY_CONFIGURED_REBASE_UNCOMPILED' and not j['compile_or_runtime_run']
 assert j['final_packages']==107 and len(expected)==475 and len(overlay)==105
 actual_overlay={str(f.relative_to(a.overlay))for f in a.overlay.rglob('*')if f.is_file()}
 assert actual_overlay==set(overlay),'overlay inventory drift'
 # Preflight all pinned bytes and output budget before any destination write.
 refs={};total=0
 for name,h in expected.items():
  p=clean(a.overlay if name in overlay else a.configured_stage,name)
  raw=p.read_bytes();assert sha(raw)==h,name
  if name in overlay:assert overlay[name]==h,name
  total+=len(raw);refs[name]=p
 assert total<=a.max_stage_mib*1024**2,('stage bytes',total)
 assert shutil.disk_usage(a.out.parent).free-total>=a.min_free_mib*1024**2,'shared disk below requested floor'
 a.out.mkdir(exist_ok=False)
 for name,src in refs.items():
  raw=src.read_bytes();assert sha(raw)==expected[name],name
  target=a.out/name;target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('xb')as fp:fp.write(raw)
 assert {str(f.relative_to(a.out)):sha(f.read_bytes()) for f in a.out.rglob('*') if f.is_file()}==expected
 print('PASS exact fresh source-only stage',len(refs),'files',total,'bytes; no DB or compile')
if __name__=='__main__':main()
