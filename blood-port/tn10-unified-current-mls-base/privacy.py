#!/usr/bin/env python3
"""External compiler-only lower current MLS base bridge bypass denial."""
from pathlib import Path
import json,os,shutil,subprocess,sys
root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();d=root/'external-mls-probe';d.mkdir()
m=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);w.write_text('Workspace {members: '+json.dumps(m+['external-mls-probe'])+',toolchain:"0.0.22"}\n')
(d/'package.blood').write_text('Package{name:"external_mls_native_probe",src:".",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler],deps:[Dep{name:"kaspa_tn10_unified_native_front",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler]},Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_peer_pruning_wire_reference",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler]},Dep{name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]}]}\n')
try:
 (d/'probe.blood').write_text('namespace outside.mls_native\npub fn attempt(a:kaspa.reference.GenesisObservation,r:kaspa.genesis_wire_pruning.Root,v:kaspa.tn10_native_acquisition.StateReadiness)->bool{kaspa.tn10_native_node.verified_scaled_base(a,r,v).is_some()}\n')
 z=subprocess.run([os.getenv('BLOOD','blood'),'check','external-mls-probe'],cwd=root,capture_output=True,text=True,timeout=180);out=z.stdout+z.stderr;print(out,flush=True)
 assert z.returncode!=0 and 'unbound_name: kaspa.tn10_native_node.verified_scaled_base' in out
 print('1 external private native MLS base bypass denied (compiler only)',flush=True)
finally:w.write_text(old);shutil.rmtree(d)
