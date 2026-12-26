#!/usr/bin/env python3
"""Actual cross-package compiler denials for private scope3 issuance."""
from pathlib import Path
import os,sys,subprocess,shutil,json
root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();d=root/'external-archive-range-probe';d.mkdir()
m=json.loads(old.split('members: ',1)[1].split(',toolchain:',1)[0]);w.write_text('Workspace {members: '+json.dumps(m+['external-archive-range-probe'])+',toolchain:"0.0.22"}\n')
(d/'package.blood').write_text('Package{name:"archive_range_external",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_ibd_proof_backed_replay"},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]}]}\n')
probes=[
 ('pub fn attempt(r:kaspa.archive_shards.IbdRange)->kaspa.archive_shards.Witness{r.low}','sealed_field_read: low'),
 ('pub fn attempt(p:kaspa.archive_ibd_gate.Proof)->kaspa.archive_ibd_gate.Report{p.report}','sealed_field_read: report'),
 ('pub fn attempt()->kaspa.archive_shards.IbdCurrentAuthority{kaspa.archive_shards.IbdCurrentAuthority{impossible:[]}}','privacy_violation'),
 ('pub fn attempt()->bool{kaspa.archive_shards.seal(3,206,[],[],[],[]).is_ok()}','unbound_name: kaspa.archive_shards'),
 ('pub fn attempt(p:kaspa.archive_shards.Plan)->bool needs {std.sys.Fs}{kaspa.archive_shards.stage("invalid",p,2).is_ok()}','unbound_name: kaspa.archive_shards')]
try:
 for code,expected in probes:
  (d/'probe.blood').write_text('namespace outside.archive_range\n'+code+'\n')
  z=subprocess.run([os.getenv('BLOOD','blood'),'check','external-archive-range-probe'],cwd=root,capture_output=True,text=True,timeout=180)
  out=z.stdout+z.stderr;print(out,flush=True);assert z.returncode!=0 and expected in out
 print('5 external attempted proof field reads, current authority construction and private seal/stage denials.',flush=True)
finally:w.write_text(old);shutil.rmtree(d)
