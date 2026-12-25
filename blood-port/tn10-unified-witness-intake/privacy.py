#!/usr/bin/env python3
from pathlib import Path
import sys,subprocess,json,shutil,os
H=Path(__file__).resolve().parent;r=Path(sys.argv[1]);w=r/'workspace.blood';old=w.read_text();m=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);p=r/'witness-privacy';p.mkdir()
try:
 w.write_text('Workspace { members: '+json.dumps(m+['witness-privacy'])+', toolchain: "0.0.22" }\n')
 (p/'package.blood').write_text('Package{name:"kaspa_witness_intake_probe",src:".",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler],deps:[Dep{name:"kaspa_tn10_unified_native_front",caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]}]}\n')
 shutil.copyfile(H/'app/private-fetch.blood.external-negative',p/'probe.blood')
 z=subprocess.run([os.environ.get('BLOOD','blood'),'check','witness-privacy'],cwd=r,capture_output=True,text=True,timeout=240)
 assert z.returncode and 'unbound_name: kaspa.tn10_native_node.isolated_fetch_command' in z.stdout+z.stderr,(z.returncode,z.stdout,z.stderr)
 print('PASS private native fetch issuer compiler denial',z.stdout+z.stderr,flush=True)
finally:w.write_text(old);shutil.rmtree(p)
