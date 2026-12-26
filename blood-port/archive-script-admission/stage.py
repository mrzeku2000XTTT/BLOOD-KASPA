"""Compose verified script budget overlay and original archive root reader."""
from pathlib import Path
import runpy,hashlib,shutil,sys
H=Path(__file__).resolve().parent;B=H.parent;P=B/'script-budget-policy';A=B/'historical-transaction-acceptance'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(dest,native=False):
 dest=Path(dest);runpy.run_path(str(P/'stage.py'),run_name='prior_budget')['stage'](dest)
 assert sha(dest/'budget/vm_overlay.blood')=='165697b4624dca9596a5abed7f3993f0fa47c5f62eabb950f5b777d35c92382f'
 assert sha(A/'history.blood')=='7eebaedd71823ce54ad8592bca084e9193be1e7b7f6f02aecf0fff917b7ced49'
 assert sha(A/'public_source_tests.blood')=='94f4ffae90b988995da52a849653f55b38345ca7cff4ee440e70f75399534691'
 packages={'history':('historical-transaction-acceptance','package history archive_roster basic_tests public_source_tests'),
  'body':('core-workspace/body','package parse'),'txcodec':('core-workspace/txcodec','package tx blake2 blake3'),
  'merkle':('core-workspace/merkle','package branch tree'),'blockbody':('block-body-validation','package body_isolation'),
  'utxo':('utxo-state','package state'),'commitment':('utxo-commitment','package commitment')}
 for d,(s,fs) in packages.items():
  target=dest/d;target.mkdir()
  for f in fs.split():shutil.copyfile(B/s/(f+'.blood'),target/(f+'.blood'))
 # The exact same header/parser/hash source already exists in authority.
 for f in ['header','hash','parse']:
  assert sha(dest/'authority'/(f+'.blood'))==sha(B/'core-workspace/header'/(f+'.blood'))
 p=dest/'history/package.blood';p.write_text(one(p.read_text(),'kaspa_header_parser','kaspa_archive_pruning_finality_authority'))
 shutil.copyfile(H/'archive_read.blood',dest/'history/archive_read.blood')
 if native:
  shutil.copyfile(H/'native-fixtures.blood.native',dest/'history/native_fixtures.blood')
 out=dest/'admission';out.mkdir()
 for f in ('package.blood','admission.blood','ordered.blood','tests.blood','vectors.blood'):shutil.copyfile(H/f,out/f)
 if native:shutil.copyfile(H/'native-tests.blood.native',out/'native_tests.blood')
 p=dest/'budget/vm_overlay.blood';(out/'vm_overlay.blood').write_text(one(p.read_text(),'namespace kaspa.script_budget_vm','namespace kaspa.archive_script_admission'))
 (out/'legacy.blood').write_text(one((dest/'budget/legacy.blood').read_text(),'namespace kaspa.script_budget_vm','namespace kaspa.archive_script_admission'))
 w=dest/'workspace.blood';w.write_text(one(w.read_text(),'members:[','members:["admission",'+','.join('"'+s+'"' for s in packages)+','))
if __name__=='__main__':stage(Path(sys.argv[1]),'--native' in sys.argv[2:])
