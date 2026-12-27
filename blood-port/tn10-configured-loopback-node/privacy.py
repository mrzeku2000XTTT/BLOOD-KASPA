#!/usr/bin/env python3
"""Compile-only refusal of direct configured port capability forgery."""
from pathlib import Path
import json,os,shutil,subprocess,sys
root=Path(sys.argv[1]);blood=sys.argv[2];db=sys.argv[3]
w=root/'workspace.blood';old=w.read_text();members=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);p=root/'configured-probe';p.mkdir()
try:
 w.write_text('Workspace { members: '+json.dumps(members+['configured-probe'])+', toolchain: "0.0.22" }\n')
 (p/'package.blood').write_text('Package{name:"kaspa_configured_probe",src:".",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env],deps:[Dep{name:"kaspa_node_genesis_dual_service",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]}]}\n')
 (p/'probe.blood').write_text('namespace kaspa.configured_probe\npub fn forge()->kaspa.dual_node.LocalBinding{kaspa.dual_node.LocalBinding{p2p:1,rpc:2}}\n')
 q=subprocess.run([blood,'--db',db,'check','configured-probe'],cwd=root,capture_output=True,text=True,timeout=240);out=q.stdout+q.stderr
 assert q.returncode!=0 and 'privacy_violation' in out,(q.returncode,out)
 print('PASS compiler refused external LocalBinding construction; not executed',flush=True)
finally:w.write_text(old);shutil.rmtree(p)
