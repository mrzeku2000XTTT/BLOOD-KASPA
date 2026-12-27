"""Compose an untouched qualified-SMT source tree into a private test workspace."""
from pathlib import Path
import sys,hashlib,runpy,shutil,json
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
def stage(root,w,fixtures):
 p=root/'blood-port'; q=p/'archive-qualified-smt-batch'
 runpy.run_path(str(q/'stage.py'),run_name='qualified')['stage'](w,False)
 prior=p/'archive-processed-virtual-commit'
 runpy.run_path(str(prior/'fixture.py'),run_name='body')['main'](fixtures,False)
 for name in ['headers.bin','bodies.bin',*[f'anchor-{i}.bin' for i in (651,655,656,657)]]:shutil.copyfile(fixtures/name,w/name)
 a=json.loads((p/'archive-utxo-relative-anchor/FIXTURES.json').read_text());first=next(x for x in a['state_witnesses']if x['row']==657)
 b=json.loads((prior/'FIXTURES.json').read_text());second=b['virtual_657']
 st=json.loads((q/'FIXTURES.json').read_text())
 ar=lambda s:'['+','.join(map(str,bytes.fromhex(s)))+']'
 pins='namespace kaspa.archive_virtual_selection\npriv struct JointPin{root:Vec<u8>,seq:Vec<u8>,digest:Vec<u8>,count:u64}\npriv fn joint_evidence(row:u64)->Option<JointPin>{\n'
 for r,item,k in [(657,first,'state'),(660,second,'state_digest')]:
  pins+=f'if row=={r}{{return .Some(JointPin{{root:{ar(st["state"+str(r)])},seq:{ar(st["sequence"+str(r)])},digest:{ar(item[k])},count:{item["count"]}}})}}\n'
 (w/'virtual/joint_pins.blood').write_text(pins+'.None}\n')
 for f in ['joint.blood','joint_tests.blood']:shutil.copyfile(HERE/f,w/'virtual'/f)
 # Previously frozen principal source test: re-use only its state-building preamble.
 source=(q/'tests.blood').read_text(); setup=source[source.index(' let data=std.sys.'):source.index(' let claim=qualified_claim_fixture()')]
 path=w/'virtual/joint_tests.blood';path.write_text(path.read_text().replace('// REAUTHENTICATE FROM FROZEN PLAN',setup))
if __name__=='__main__':stage(*[Path(x).resolve()for x in sys.argv[1:]])
