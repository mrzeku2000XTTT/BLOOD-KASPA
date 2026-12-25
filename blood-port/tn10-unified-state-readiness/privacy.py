#!/usr/bin/env python3
from pathlib import Path
import sys,subprocess,json,shutil,os
H=Path(__file__).resolve().parent;r=Path(sys.argv[1]);w=r/'workspace.blood';old=w.read_text();m=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);p=r/'state-privacy';p.mkdir()
try:
 w.write_text('Workspace { members: '+json.dumps(m+['state-privacy'])+', toolchain: "0.0.22" }\n')
 (p/'package.blood').write_text('Package{name:"kaspa_state_readiness_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_node_startup",caps:[.Fs]}]}\n')
 shutil.copyfile(H/'app/private-state-view.blood.external-negative',p/'probe.blood')
 z=subprocess.run([os.environ.get('BLOOD','blood'),'check','state-privacy'],cwd=r,capture_output=True,text=True,timeout=240)
 assert z.returncode and 'unbound_name: kaspa.tn10_native_acquisition.state_view' in z.stdout+z.stderr,(z.returncode,z.stdout,z.stderr)
 print('PASS external lower state-review invocation refused',z.stdout+z.stderr,flush=True)
finally:w.write_text(old);shutil.rmtree(p)
