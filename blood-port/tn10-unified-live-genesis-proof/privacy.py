#!/usr/bin/env python3
"""External compiler probes; never execute forged calls."""
import os,sys,re,json,subprocess,shutil
from pathlib import Path
root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();d=root/'external-proof-probe';d.mkdir()
m=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);w.write_text('Workspace { members: '+json.dumps(m+['external-proof-probe'])+', toolchain: "0.0.22" }\n')
(d/'package.blood').write_text('Package{name:"external_genesis_proof_probe",src:".",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler],deps:[Dep{name:"kaspa_tn10_unified_native_front",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler]},Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]}]}\n')
attempts=[
 ('joined_wire','pub fn attempt(a:kaspa.tn10_native_acquisition.StateReadiness,r:kaspa.genesis_wire_pruning.Root)->bool{kaspa.tn10_native_node.joined_wire(a,r)}'),
 ('wire_json','pub fn attempt(a:kaspa.tn10_native_acquisition.StateReadiness,r:kaspa.genesis_wire_pruning.Root)->str{kaspa.tn10_native_node.wire_json(a,r)}')]
try:
 for name,code in attempts:
  (d/'probe.blood').write_text('namespace outside.proof_probe\n'+code+'\n')
  z=subprocess.run([os.getenv('BLOOD','blood'),'check','external-proof-probe'],cwd=root,capture_output=True,text=True,timeout=180)
  out=z.stdout+z.stderr;print(out,flush=True);assert z.returncode!=0 and 'unbound_name: kaspa.tn10_native_node.'+name in out
 print('Two external proof join/display bypasses denied (compiler only).',flush=True)
finally:w.write_text(old);shutil.rmtree(d)
