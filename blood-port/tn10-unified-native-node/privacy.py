#!/usr/bin/env python3
from pathlib import Path
import json,sys,subprocess,os,shutil
H=Path(__file__).resolve().parent;root=Path(sys.argv[1]);w=root/'workspace.blood';old=w.read_text();a=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0])
p=root/'unified-probe';p.mkdir()
try:
 w.write_text('Workspace { members: '+json.dumps(a+['unified-probe'])+', toolchain: "0.0.22" }\n')
 (p/'package.blood').write_text('Package{name:"kaspa_unified_probe",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_node_startup",caps:[.Fs]},Dep{name:"kaspa_tn10_sync_progress_store",caps:[.Fs]},Dep{name:"kaspa_tn10_native_node",caps:[.Fs]}]}\n')
 for f,expect in [('private-plan.blood.external-negative','unbound_name: kaspa.tn10_native_acquisition.persist_plan'),('private-source.blood.external-negative','privacy_violation: priv struct literal')]:
  shutil.copyfile(H/'app'/f,p/'probe.blood')
  z=subprocess.run([os.environ.get('BLOOD','blood'),'check','unified-probe'],cwd=root,capture_output=True,text=True,timeout=240)
  assert z.returncode and expect in z.stdout+z.stderr,(f,z.returncode,z.stdout,z.stderr)
  print('PASS compiler refusal',f,(z.stdout+z.stderr).strip(),flush=True)
finally:
 w.write_text(old);shutil.rmtree(p)
