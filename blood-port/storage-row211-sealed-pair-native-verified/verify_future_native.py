"""UNRUN. Exact subprocess acceptance specification; authenticated historical fixtures only.
Use reviewed binaries inside private offline namespace with evidence/workspace mounted read-only.
The only temporary data written is a truncated COPY on empty capped private scratch.
Never point either executable at a live database. No public network, actual store changes,
compilation, fixture generation, or execution is performed by the proposal verifier."""
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def read(p): 
 assert p.is_file() and not p.is_symlink() and stat.S_ISREG(p.stat().st_mode)
 return p.read_bytes()
def tree(d):
 assert d.is_dir() and not d.is_symlink()
 names={}
 for p in sorted(d.rglob('*')):
  assert not p.is_symlink()
  name=p.relative_to(d).as_posix()
  if p.is_file(): names[name]=H(read(p))
  else: assert p.is_dir()
 return names
def pin(d):return H(''.join(f'{v}  {k}\n' for k,v in sorted(d.items())).encode())
def checked_byte_file(p,h):assert H(read(p))==h,(p.name,'sha')
def main():
 import argparse
 ap=argparse.ArgumentParser(__doc__)
 for k in ('base_binary','candidate_binary','workspace','old_fixture','depth_fixture','scratch'):
  ap.add_argument(k,type=Path)
 ap.add_argument('outer_netns')
 a=ap.parse_args()
 assert __debug__ and sys.flags.optimize==0
 assert os.readlink('/proc/self/ns/net')!=a.outer_netns
 assert {s.split(':')[0].strip() for s in Path('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
 w=a.workspace.resolve(); q=a.scratch.resolve()
 assert not q.exists() and not q.is_relative_to(w) and not w.is_relative_to(q)
 assert os.statvfs(q.parent).f_blocks*os.statvfs(q.parent).f_frsize<=768*1024**2
 assert not os.statvfs(q.parent).f_flag&os.ST_RDONLY
 planp=w/'storage-row211-layout-lintfix-plan-11/package/PLAN.json'
 checked_byte_file(planp,'3908187e089cd1e5a2eabe83656df8ee0a20962171d60c3435dcd6d15f4f7363')
 plan=json.loads(read(planp))
 src=[w/plan['input_dir']/x for x in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]+[w/plan['whole']]
 proof=w/plan['proof_prefix']; phys=w/plan['physical_owner']; bad=w/plan['bad_owner']; archive=w/plan['physical_archive']
 inputs={w/k:v for k,v in plan['original_input_bytes_sha256'].items()}
 assert set(inputs)==set(src)
 inputs.update({archive:plan['physical_archive_sha256'],a.base_binary:'eeef67958b493e223c0bf56325b769b4bca9efe4ef80de0d4c3dda692aa3a572',
                a.old_fixture:'598c3c998e838412b3055c5a4fb419f670dd09c4f3946bd6e84a6f5b5e76cf17',
                a.depth_fixture:'ef7fae3353c3d21991e3d88c7b7e98a30a203b66ada54a001879d6d8374c4203'})
 test_digest=H(read(a.candidate_binary));assert test_digest!=inputs[a.base_binary]
 inputs[a.candidate_binary]=test_digest
 dirs={proof.parent:('proof_state_tree_sha256',43),phys:('physical_owner_tree_sha256',None),bad:('bad_owner_tree_sha256',None)}
 for p in [w,*dirs,*inputs]:
  assert os.statvfs(p).f_flag&os.ST_RDONLY,('read-only mount required',p.name)
  assert not q.is_relative_to(p.resolve()) and not p.resolve().is_relative_to(q)
 for p,z in inputs.items(): checked_byte_file(p,z)
 before={p:tree(p) for p in dirs}
 for p,(key,count) in dirs.items():assert pin(before[p])==plan[key] and (count is None or len(before[p])==count)
 q.mkdir(mode=0o700)
 short=q/'compact-header-index-lab-truncated-readonly';short.mkdir(mode=0o700)
 for file in ('header-index.cp','header-index.wal'):
  source=read(phys/file); assert len(source)>2
  (short/file).write_bytes(source[:-1] if file.endswith('.wal') else source)
 before[short]=tree(short)
 def unchanged():
  assert all(tree(p)==v for p,v in before.items())
  for p,z in inputs.items():checked_byte_file(p,z)
 reports=[]
 def run(binary,key,argv,code):
  result=subprocess.run([str(binary.resolve()),*map(str,argv)],capture_output=True,timeout=600,check=False)
  unchanged()
  assert result.returncode==code,(key,result.returncode,code)
  reports.append((key,code));return result.stdout,result.stderr
 common=[*src,proof]
 strict=common+['--strict-row211-pow']; shared=[phys,archive]
 old=common+['--archived-cross211-readonly',*shared]
 new=common+['--archived-cross211-missing-depth-pair',*shared]
 olds=[strict,old,common+['--archived-cross211-layout-readonly',*shared,a.old_fixture],common+['--archived-cross211-layout-v2-readonly',*shared,a.old_fixture,a.depth_fixture]]
 baseout=[]
 for i,argv in enumerate(olds):
  original=run(a.base_binary,f'base-{i}',argv,0);baseout.append(original)
  updated=run(a.candidate_binary,f'legacy-{i}',argv,0)
  assert original==updated,('legacy changed',i)
 assert b'strict InvalidPoW no_physical_locator no_status no_write no_authority\n' in baseout[0][1]
 assert b'cross refusals rev1 stale_historical stale_active absent_rev20 invalid_archive\n' in baseout[1][1]
 id='258e01573e2beab8c058595d0ca79cae7c39e84588b60995c30453b59d5f246e'
 expected=[f'physical_missing_pair rev {rev} {gen} 03{id} 04{id} no_03_04_rows fixture_schema_excludes_03_04 archive_only no_status no_write no_authority\n'.encode()
           for rev,gen in [(2,'917ba5cf8366669f9c0e82d9b65fd0707dae0a15058656770302dae2889ef781'),(19,'1999219b62e935f76cbacc4bd015ef2c439d559b31db40f301c28eb706b864de')]]
 for i in range(2):
  out,err=run(a.candidate_binary,f'pair-{i}',new,0)
  lines=err.splitlines(keepends=True)
  assert [n for n in lines if n.startswith(b'physical_missing_pair ')]==expected
  assert (out,b''.join(n for n in lines if not n.startswith(b'physical_missing_pair ')))==baseout[1]
 for key,argv,code in [('old-rejects-new',new,3),('short-args',new[:-1],3),('extra-arg',new+['unused'],3),('bad-owner',new[:-2]+[bad,archive],16),('truncated-copy',new[:-2]+[short,archive],16),('no-source',new[:-1]+[short/'absent.bin'],16)]:
  _,err=run(a.base_binary if key=='old-rejects-new' else a.candidate_binary,key,argv,code)
  assert b'physical_missing_pair ' not in err
 unchanged()
 print(json.dumps(dict(scope='fixture store schema excludes both tags',candidate_binary_sha256=test_digest,baseline_binary_sha256=inputs[a.base_binary],calls=reports,all_fixture_hashes_unchanged=True,fixture_proof_state_files=43,positive_original_database_records_verified=False,authority=False),sort_keys=True))
if __name__=='__main__':main()
