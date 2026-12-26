#!/usr/bin/env python3
"""Compiler-only external denials of raw transcript, GD and state authority."""
from pathlib import Path
import os,sys,subprocess,shutil,json
root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();d=root/'external-whole-probe';d.mkdir()
m=json.loads(old.split('members: ',1)[1].split(',toolchain:',1)[0]);w.write_text('Workspace {members: '+json.dumps(m+['external-whole-probe'])+',toolchain:"0.0.22"}\n')
(d/'package.blood').write_text('Package{name:"archive_whole_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_archive_bundle_durable",caps:[.Fs]},Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
probes=[
 ('pub fn attempt()->kaspa.archive_complete.Whole{kaspa.archive_complete.Whole{pin:[],stages:[],ordinary:[],headers:[],count:456,raw_bytes:339510}}','privacy_violation'),
 ('pub fn attempt(w:kaspa.archive_complete.Whole)->Vec<Vec<u8>>{w.stages}','sealed_field_read: stages'),
 ('pub fn attempt(c:kaspa.archive_complete.Complete)->kaspa.archive_shards.IbdRange{c.range}','sealed_field_read: range'),
 ('pub fn attempt()->kaspa.archive_complete.Current{kaspa.archive_complete.Current{impossible:[]}}','privacy_violation'),
 ('pub fn attempt(v:kaspa.archive_bundle_durable.View,w:kaspa.archive_complete.Whole)->bool{kaspa.archive_complete.match_whole(v,w)}','unbound_name'),
 ('pub fn attempt(g:kaspa.scalable_proof.GdReport,o:kaspa.scalable_proof.ObservedReport)->bool{kaspa.archive_complete.exact_gd(g,o)}','unbound_name')]
try:
 for code,expected in probes:
  (d/'probe.blood').write_text('namespace outside.archive_whole\n'+code+'\n')
  z=subprocess.run([os.getenv('BLOOD','blood'),'check','external-whole-probe'],cwd=root,capture_output=True,text=True,timeout=180)
  out=z.stdout+z.stderr;print(out,flush=True);assert z.returncode!=0 and expected in out
 print('6 external compiler whole transcript/authority/private validation denials.',flush=True)
finally:w.write_text(old);shutil.rmtree(d)
