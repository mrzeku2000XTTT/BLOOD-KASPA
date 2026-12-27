"""Stage exact prior header/body + existing active sequence evaluator once."""
import argparse,hashlib,pathlib as P,runpy,shutil
H=P.Path(__file__).resolve().parent
def checked(path,digest):
 b=path.read_bytes()
 if hashlib.sha256(b).hexdigest()!=digest:raise ValueError(f"unexpected source: {path.name}")
 return b
def stage(root,d):
 pins={'header-bound-lane-context/stage.py': '879c9a5140383b48453b20b1924502ca8eec5f3e639f7cba25b84b75dc890dd3', 'covenant-lane-body-guard/stage.py': 'c4af398c320e6a51252b2f204ed26a4f994cd660b96b27479d0f40b7d4353bd0', 'user-lane-script-context/stage.py': '817628924e6df173cc897aabd97d17b56a85e11a36a2fdd92600b8127694ff6a', 'chain-seq-script-context/stage.py': '6136ffce9caa0e89adfc20a779eb2f870d7854c92dd208b3afed775df0c559f3', 'active-sequence-state/package.blood': 'e402fd62518fbd4926c7b19263018a2ccb6465b8b9d96350891928baf45bd63e', 'sequence-commit/package.blood': '68a2c18aa1b89a073d8ec518da50583907d0aff0ff2169c4e2b45e09891a776c', 'sequence-commit/primitive.blood': '209aa3f75f490c74ad910fc20fae0041a7ee5fd2b8e5e2005c6564246be8b9c6', 'sequence-commit/short_hash.blood': '3bceb8a343b9c4ea6605fa8b1215f3ba91f807bc8a86f7ad745f7c42054458dd', 'sequence-commit/tags.blood': 'fbf08d512d9aaf8b03c1d78ae7f0be4ffa65d52cf21938bd84c95f1f28de513c'}
 for path,digest in pins.items():checked(root/path,digest)
 src=root/'header-bound-lane-context'
 ledger=checked(src/'STAGED-SHA256.txt','e84e60f52e452800be52ce58453089e996ae43b28f9bdab7e367c88c6c3b61ee')
 runpy.run_path(str(src/'stage.py'),run_name='prior_header_bound')['stage'](d)
 for line in ledger.decode().splitlines():
  digest,n=line.split('  ');checked(d/n,digest)
 # Stage same package owners with exact source hashes; tests are separate.
 for target,folder,files in [('seq','sequence-commit','package primitive short_hash tags'),('state','active-sequence-state','package state')]:
  out=d/target;out.mkdir()
  for n in files.split():
   p=root/folder/(n+'.blood');shutil.copyfile(p,out/p.name)
  pkg=out/'package.blood';pkg.write_text('\n'.join(l for l in pkg.read_text().splitlines() if 'toolchain:' not in l)+'\n')
 checked(d/'state/state.blood','1da706ed14332ba989e736ba80e2151df1b945cdcc560eb6384b059730342ba2')
 target=d/'headerbound'
 # Original staged context code remains untouched. Only add dependency and source.
 pkg=target/'package.blood';s=pkg.read_text();assert s.count('deps:[')==1
 pkg.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_active_sequence_state"},'))
 for n in ('source_join.blood','join_tests.blood','join_vectors.blood'):shutil.copyfile(H/n,target/n)
 w=d/'workspace.blood';s=w.read_text();assert s.count('members:[')==1;w.write_text(s.replace('members:[','members:["state","seq",'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path);p.add_argument('--blood-port',type=P.Path,default=H.parent);a=p.parse_args();stage(a.blood_port.resolve(),a.dest.resolve())
