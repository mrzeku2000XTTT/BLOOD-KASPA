"""Inside fresh private cap: authenticate original provenance and deterministically stage reviewed lab/parity."""
from pathlib import Path as P
import sys,json,hashlib,importlib.util
cap=P(sys.argv[1]);root=cap/'source';sha=lambda b:hashlib.sha256(b).hexdigest()
sys.dont_write_bytecode=True
pfile=root/'blood-port/node-rpc-genesis-parity/verify_parity.py'
spec=importlib.util.spec_from_file_location('new_parity_exact',pfile);p=importlib.util.module_from_spec(spec);sys.modules[spec.name]=p;spec.loader.exec_module(p)
# Exact original functions, no write=True or --write-fixtures.
r,l,dv,cp,base,oracle=p.provenance(False)
text,m=p.vectors(r,l,dv,cp,oracle,'/usr/bin/vtkprotoc-pv5.13')
assert text==(pfile.parent/'app/vectors.blood').read_text() and m==(pfile.parent/'FIXTURES.json').read_text()
def ledger(d):
 lines=[]
 for f in sorted(d.rglob('*')):
  assert not f.is_symlink()
  if f.is_file():lines.append(f'{sha(f.read_bytes())}  {f.relative_to(d).as_posix()}\n')
 return ''.join(lines).encode()
report={}
for mode in ('lab','parity'):
 d=cap/(mode+'-stage');d.mkdir()
 if mode=='lab':l.stage(d,dv,cp,base)
 else:p.stage(d,l,dv,cp,base)
 assert sha((d/'app/protocol.blood').read_bytes())=='a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b'
 assert 'kaspa_coinbase_reward' in (d/'app/package.blood').read_text()
 ld=ledger(d);(cap/(mode+'-stage-sha256.txt')).write_bytes(ld)
 report[mode]=dict(stage_source_sha256=sha(ld),stage_file_count=len(ld.splitlines()),exact_reviewed_dispatch_sha256=sha((d/'app/protocol.blood').read_bytes()))
(cap/'STAGES.json').write_text(json.dumps(report,sort_keys=True)+'\n')
print('PASS exact inherited source provenance and old generated fixture vectors; both candidate stages materialized',flush=True)
