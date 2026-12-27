"""Read-only exact input/source plan; optionally stage *only* inside approved private hard-capped tmpfs.
No compiler or native test. No original files are edited."""
import argparse,contextlib,hashlib,io,json,os,runpy,sys
from pathlib import Path
H=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
def read(p,h=None):
 assert p.is_file() and not p.is_symlink(),p
 d=p.read_bytes()
 if h is not None:assert SHA(d)==h,p
 return d
def ledger(paths):
 return ''.join(f'{SHA(v)}  {k}\n'for k,v in sorted(paths.items())).encode()
def tree(p):
 assert p.is_dir() and not p.is_symlink()
 a={}
 for f in sorted(p.rglob('*')):
  assert not f.is_symlink(),f
  if f.is_file():a[str(f.relative_to(p))]=read(f)
 return a
def invoke(path,args,want):
 saved=sys.argv[:];sys.argv=[str(path),*map(str,args)];out=io.StringIO()
 try:
  with contextlib.redirect_stdout(out):r=runpy.run_path(str(path),run_name='__main__')
 finally:sys.argv=saved
 assert out.getvalue().encode()==want,path
 return r
def plan(W):
 # All previous source-only helper receipts are independently frozen first.
 orig=W/'header211-cross-runtime-01';src=orig/'stage';prior=orig/'package/FINAL-STAGE-SHA256.txt'
 integration=W/'storage-row211-supplied-layout-integration-08/package'
 edge=W/'storage-row211-strict-edge-audit-07';es=edge/'package'
 depth=W/'storage-row211-depth-nondaa-proposal-06/package'
 serde=W/'storage-row211-bincode-verify-04';ss=serde/'package'
 semantic=W/'header211-independent-verification-01/package'
 physical_review=W/'storage-row211-owner-check-02/package'
 layout=W/'storage-row211-full-record-proposal-03/package'
 root_cross=W/'root-row211-cross-0734.json'
 package_pins={
 integration:'aff0ac141a12502f6f5fb5bccab97ed79f9370b6d48f5d467d1efe3cd09f1b5d',
 es:'23e81337a10d23dd4531e8f28b41398d418a061c038d8c256b242e311d9beb37',
 depth:'1238c7c1bf36db2ceace7c78da5a1168fcb2863afb62ecdef61ed95529dd9c53',
 ss:'97c2e14647547649540913273210d3a293cfcc3b0c4da3b2468007a950d9bce6',
 physical_review:'b48943c027d101230d000c0b13fb9669e07315ee8569bf1e59575bc9e882a78e'}
 for p,z in package_pins.items():
  raw=read(p/'PACKAGE-SHA256.txt',z)
  for l in raw.decode().splitlines():
   h,n=l.split('  ',1)
   read(p/n,h)
 old=read(prior,'9b697dccb95e4d2003bf57322102aa142cdacc89b74fb5e01f85edc3643de3b4')
 files={n:read(src/n,z)for z,n in (l.split('  ',1)for l in old.decode().splitlines())}
 assert len(files)==391 and len(old.decode().splitlines())==391
 want=read(integration/'SOURCE-PLAN.json','0efc698ed81194b6c26a08b386ecfe013f0553fb5e97ee1cd2da6cd178cf7f8c')
 overlays=invoke(integration/'overlay.py',[src,prior,edge/'proposed/full_header_gd_preview.blood',edge/'proposed/strict_full_records.blood',depth/'depth_nondaa_preview.blood'],want)['files']
 assert len(overlays)==5
 assert len(set(overlays)&set(files))==2
 files.update({n:s.encode()for n,s in overlays.items()})
 assert len(files)==394 and all(n.startswith('complete/')for n in overlays)
 newledger=ledger(files)
 # Both actual original serializer executions have identical result bytes.
 fixture_want=read(integration/'FIXTURE-PLAN.json','9242230cad276d03018e7f5c6b3f5be02094dbaeb6a7713372a56e2173276e81')
 common=[ss/'VERIFY.json',layout/'EXPECTED-LAYOUT.json',es/'edge_controls.py',es/'EDGE-RECEIPT.json',
 edge/'proposed/revised_controls.py',es/'UPDATED-PRIOR-CONTROLS.json',depth/'reference.py',depth/'EXPECTED-LAYOUT.json',
 W/'rusty-kaspa-reference-resume',semantic,physical_review,root_cross,es/'SOURCE-PINS.json']
 fx=[]
 for name in ('raw-reference.txt','raw-reference-alloc.txt'):
  f=serde/name;read(f,'32ec486492d4e69d2366be78425b83c0fa240c31f6ddd3abfdc5a27b6430afb6')
  fx.append(invoke(integration/'fixture_plan.py',[f,*common],fixture_want)['fixture'])
 assert fx[0]==fx[1] and len(fx[0])==72828 and SHA(fx[0])=='598c3c998e838412b3055c5a4fb419f670dd09c4f3946bd6e84a6f5b5e76cf17'
 fixture=fx[0]
 # Exact original private captured evidence; never copy or modify the store.
 inputs=W/'consensus-ultra-ivy-pr119-review/inputs'
 whole=W/'header211-independent-verification-01/reconstruction/whole.bin'
 proof=W/'consensus-ultra-ivy-pr119-review/actual-fresh/durable/proof'
 owner=W/'storage-ultra-ghostdag-compact-01/work/runtime/compact-header-index-lab-ghost-projection'
 archive=W/'consensus-ultra-cold-parent-rule/test-run/ws/headers.bin'
 bad=W/'storage-ultra-coherent-store-view-01/work/reproduce/runtime/compact-header-index-lab-wrong-late-crc'
 paths=[inputs/n for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]+[whole]
 prec=json.loads(read(semantic/'NATIVE-REVIEW.json','2a6e687dc4c1955f791269b3e6ec1a0303a257c373cf77dd85c38af0e831de9f'))
 cc=json.loads(read(root_cross,'e5c04e432ddf1aecd132746726fe154c9ad4a7ae3705d4a0f0234537c29751fd'))
 pinput={str(p.relative_to(W)):SHA(read(p))for p in paths}
 assert list(pinput.values())==prec['input_sha256']==cc['six_input_pins_unchanged']
 pt=tree(proof.parent);alt=tree(W/'ivy-pr119-root-0516/run2/durable')
 assert len(pt)==43 and pt==alt,'existing proof/state copies differ'
 ot=tree(owner);bt=tree(bad)
 assert {n:SHA(b)for n,b in ot.items()}==cc['physical_fixture_pins']
 assert len(bt)==2 and bt!=ot
 assert SHA(read(archive))==cc['physical_archive_sha']
 report=dict(
 status='SOURCE_ONLY_PLAN_NEW_BLOOD_UNRUN',
 prior_stage_manifest_sha256=SHA(old), prior_stage_files=391, source_stage_files=len(files),
 source_stage_bytes=sum(map(len,files.values())), source_stage_manifest_sha256=SHA(newledger),
 changed_source_paths=sorted(overlays), fixture_sha256=SHA(fixture),fixture_bytes=len(fixture),
 fixture_original_serializer_outputs=2,fixture_model03_04_only=True,
 original_input_bytes_sha256=pinput, proof_prefix=str(proof.relative_to(W)),
 proof_state_files=43, proof_state_tree_sha256=SHA(ledger(pt)),
 physical_owner=str(owner.relative_to(W)), physical_owner_tree_sha256=SHA(ledger(ot)),
 bad_owner=str(bad.relative_to(W)), bad_owner_tree_sha256=SHA(ledger(bt)),
 physical_archive=str(archive.relative_to(W)),physical_archive_sha256=SHA(read(archive)),
 input_dir=str(inputs.relative_to(W)),whole=str(whole.relative_to(W)),
 prior_semantic_receipt=str((semantic/'NATIVE-REVIEW.json').relative_to(W)), prior_cross_receipt=str(root_cross.relative_to(W)),
 compiler_sha256=SHA(read(W/'blood-toolchain-resume/release/blood','00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88')),
 clang_sha256=SHA(read(W/'blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin/clang','0a3c55936ac43954fbe4914e6e73b577ca9e35e75d89ef13d3e28c187f41ca1a')),
 expected_cases_per_read=105,expected_prefix_refusals_per_read=1780,
 expected_success_reads=4,expected_native_driver_calls=19,expected_native_positive_calls=4,
 expected_layout_read_pins=json.loads(fixture_want)['expected_layout_read_pins'],
 no_database_change=True,current_admission=False,compile_executed=False,native_executed=False)
 return report,files,fixture,newledger
def check_mount(W,C,outer):
 mib=1024**2;gib=1024**3
 assert os.readlink('/proc/self/ns/net')!=outer
 assert {l.split(':')[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
 assert os.statvfs(C).f_frsize*os.statvfs(C).f_blocks==512*mib
 assert not os.statvfs(C).f_flag&os.ST_RDONLY
 for p in (W,Path('/workspace/shared'),Path('/tmp')):assert os.statvfs(p).f_flag&os.ST_RDONLY,p
 assert os.statvfs(W).f_bavail*os.statvfs(W).f_frsize>=int(1.15*gib)
 assert os.statvfs('/tmp').f_bavail*os.statvfs('/tmp').f_frsize>=int(2.6*gib)
 assert int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024>=int(4.2*gib)
 assert not list(C.iterdir())
def prepare(W,C,outer):
 check_mount(W,C,outer)
 r,fs,fixture,manifest=plan(W)
 assert (H/'PLAN.json').read_bytes()==(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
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
