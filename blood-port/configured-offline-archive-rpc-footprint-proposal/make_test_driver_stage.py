"""FUTURE ONLY: exact 210-source-file private archive command test workspace.
No compiler, existing stage modification, DB, network, or deletion.
"""
import argparse,pathlib as P,hashlib,json,shutil
H=P.Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--corrected-stage',type=P.Path,required=True);p.add_argument('--final-manifest',type=P.Path,required=True)
 p.add_argument('--out',type=P.Path,required=True);p.add_argument('--min-free-mib',type=int,default=1536)
 a=p.parse_args();dest=a.out.resolve();src=a.corrected_stage.resolve()
 assert not dest.exists() and dest.parent.is_dir() and dest!=src and src not in dest.parents
 raw=a.final_manifest.read_bytes();assert sha(raw)=='2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab'
 base={n:h for h,n in (l.split('  ',1)for l in raw.decode().splitlines())}
 actual={str(f.relative_to(src)):sha(f.read_bytes())for f in src.rglob('*')if f.is_file()and(f.suffix=='.blood'or f.name=='LICENSE')and '.blood'not in f.relative_to(src).parts}
 assert actual==base and len(base)==475
 j=json.loads((H/'proposal/SEGMENTATION.json').read_text());expected=j['archive_driver_src_hashes'];assert len(expected)==210
 replacements={'workspace.blood':H/'proposal/archive-driver-workspace.blood.proposal',
               'archive-fixture-front/driver_test_entry.blood':H/'proposal/archive-driver-entry.blood.proposal'}
 refs={}
 for n,h in expected.items():
  f=replacements.get(n,src/n)
  assert f.is_file() and not f.is_symlink() and sha(f.read_bytes())==h,n
  refs[n]=f
 total=sum(f.stat().st_size for f in refs.values());assert total==1828764
 assert shutil.disk_usage(dest.parent).free-total>=a.min_free_mib*1024**2
 dest.mkdir()
 for n,f in refs.items():
  b=f.read_bytes();assert sha(b)==expected[n]
  target=dest/n;target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('xb')as fp:fp.write(b)
 assert {str(f.relative_to(dest)):sha(f.read_bytes())for f in dest.rglob('*')if f.is_file()}==expected
 print('PASS fresh 65-package isolated archive driver test workspace,',len(expected),'files; not compiled')
if __name__=='__main__':main()
