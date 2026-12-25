#!/usr/bin/env python3
"""External compile-only opaque live observation and completion forgery tests."""
import json,os,shutil,subprocess,sys
from pathlib import Path
root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();d=root/'external-ibd-probe';d.mkdir()
m=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);w.write_text('Workspace { members: '+json.dumps(m+['external-ibd-probe'])+', toolchain: "0.0.22" }\n')
(d/'package.blood').write_text('Package{name:"external_ibd_probe",src:".",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler],deps:[Dep{name:"kaspa_peer_pruning_wire_reference",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler]},Dep{name:"kaspa_peer_ibd_session"},Dep{name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]}]}\n')
attempts=[
 ('forged observation','pub fn attempt(c:kaspa.genesis_wire_pruning.Capture,s:kaspa.ibd.Session)->kaspa.reference.GenesisObservation{kaspa.reference.GenesisObservation{wire:c,ordinary:s}}','privacy_violation'),
 ('forged completion','pub fn attempt(r:kaspa.reference.CompletionReport)->kaspa.reference.Completion{kaspa.reference.Completion{receipt:r}}','privacy_violation'),
 ('private shape','pub fn attempt(s:kaspa.ibd.Session,g:[u8])->bool{kaspa.reference.genesis_session_shape(s,g)}','unbound_name: kaspa.reference.genesis_session_shape')]
try:
 for name,code,witness in attempts:
  (d/'probe.blood').write_text('namespace outside.ibd_probe\n'+code+'\n')
  z=subprocess.run([os.getenv('BLOOD','blood'),'check','external-ibd-probe'],cwd=root,capture_output=True,text=True,timeout=180)
  out=z.stdout+z.stderr;print(out,flush=True);assert z.returncode!=0 and witness in out,(name,out)
 print('Three external ordinary observation/completion forgery checks denied (compiler only).',flush=True)
finally:w.write_text(old);shutil.rmtree(d)
