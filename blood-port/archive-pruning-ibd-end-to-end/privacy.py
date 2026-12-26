#!/usr/bin/env python3
"""Compiler-only external authority issuance and private cross-check probes."""
from pathlib import Path
import os,sys,subprocess,shutil,json
root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();d=root/'external-complete-probe';d.mkdir()
m=json.loads(old.split('members: ',1)[1].split(',toolchain:',1)[0]);w.write_text('Workspace {members: '+json.dumps(m+['external-complete-probe'])+',toolchain:"0.0.22"}\n')
(d/'package.blood').write_text('Package{name:"archive_complete_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_archive_bundle_durable",caps:[.Fs]},Dep{name:"kaspa_archive_pruning_bundle"},Dep{name:"kaspa_archive_ibd_proof_backed_replay"}]}\n')
probes=[
 ('pub fn attempt(c:kaspa.archive_complete.Complete)->kaspa.archive_shards.IbdRange{c.range}','sealed_field_read: range'),
 ('pub fn attempt(x:kaspa.archive_complete.Report,r:kaspa.archive_shards.IbdRange)->kaspa.archive_complete.Complete{kaspa.archive_complete.Complete{range:r,report:x}}','privacy_violation'),
 ('pub fn attempt()->kaspa.archive_complete.Current{kaspa.archive_complete.Current{impossible:[]}}','privacy_violation'),
 ('pub fn attempt(v:kaspa.archive_bundle_durable.View,r:kaspa.archive_pruning_bundle.Review)->bool{kaspa.archive_complete.actual_trusted(v,r).is_some()}','unbound_name'),
 ('pub fn attempt(p:kaspa.archive_ibd_gate.Proof)->bool{kaspa.archive_complete.trusted_bodies(p,[]).is_some()}','unbound_name')]
try:
 for code,expected in probes:
  (d/'probe.blood').write_text('namespace outside.archive_complete\n'+code+'\n')
  z=subprocess.run([os.getenv('BLOOD','blood'),'check','external-complete-probe'],cwd=root,capture_output=True,text=True,timeout=180)
  out=z.stdout+z.stderr;print(out,flush=True);assert z.returncode!=0 and expected in out
 print('5 external compiler authority/complete proof/private cross-check denials.',flush=True)
finally:w.write_text(old);shutil.rmtree(d)
