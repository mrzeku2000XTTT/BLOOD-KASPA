#!/usr/bin/env python3
"""External compiler-only authority issuance and private gate probes."""
from pathlib import Path
import os,sys,subprocess,shutil,json
root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();d=root/'external-ibd-probe';d.mkdir()
m=json.loads(old.split('members: ',1)[1].split(',toolchain:',1)[0]);w.write_text('Workspace {members: '+json.dumps(m+['external-ibd-probe'])+',toolchain:"0.0.22"}\n')
(d/'package.blood').write_text('Package{name:"archive_ibd_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_ibd_proof_backed_replay",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_pruning_finality_authority"}]}\n')
probes=[
 ('pub fn attempt(r:kaspa.archive_ibd_gate.Report)->kaspa.archive_ibd_gate.Proof{kaspa.archive_ibd_gate.Proof{report:r}}','privacy_violation'),
 ('pub fn attempt()->kaspa.archive_ibd_gate.CurrentAuthority{kaspa.archive_ibd_gate.CurrentAuthority{impossible:[]}}','privacy_violation'),
 ('pub fn attempt(a:kaspa.archive_pruning.Authority)->bool{kaspa.archive_ibd_gate.range(a).is_ok()}','unbound_name: kaspa.archive_ibd_gate.range')]
try:
 for code,expected in probes:
  (d/'probe.blood').write_text('namespace outside.archive_ibd\n'+code+'\n')
  z=subprocess.run([os.getenv('BLOOD','blood'),'check','external-ibd-probe'],cwd=root,capture_output=True,text=True,timeout=180)
  out=z.stdout+z.stderr;print(out,flush=True);assert z.returncode!=0 and expected in out
 print('3 external proof/current authority/private range forgery attempts denied (compiler only).',flush=True)
finally:w.write_text(old);shutil.rmtree(d)
