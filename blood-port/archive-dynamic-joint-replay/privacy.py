#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=Path);p.add_argument('--db',required=True,type=Path);p.add_argument('--blood',required=True,type=Path);o=p.parse_args();w=o.workspace;rogue=w/'probe';rogue.mkdir(exist_ok=True);manifest=w/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"dynamic-receiver"','"dynamic-receiver","probe"'))
caps='[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]';(rogue/'package.blood').write_text('Package{name:"kaspa_dynamic_joint_probe",src:".",caps:'+caps+',deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:'+caps+'},Dep{name:"kaspa_utxo_state"}]}\n')
probes=[('joint_plan','pub fn fake()->kaspa.dynamic_store.JointMilestones{kaspa.dynamic_store.JointMilestones{}}','privacy_violation'),('current','pub fn fake()->kaspa.dynamic_store.JointCurrent{kaspa.dynamic_store.JointCurrent{impossible:[]}}','privacy_violation'),('private_view','pub fn fake(v:kaspa.dynamic_store.JointArchiveView)->Vec<u8>{v.bytes.clone()}','sealed_field_read'),('private_seal','pub fn fake(r:Vec<kaspa.utxostate.Record>)->Result<kaspa.dynamic_store.Witness,kaspa.dynamic_store.Error>{kaspa.dynamic_store.seal(6,211,[],[],[],r)}','unbound_name'),('state_only_commit','pub fn fake(p:kaspa.dynamic_store.Plan,w:kaspa.dynamic_store.Witness)->bool{kaspa.dynamic_store.initialize("x",p,w).is_ok()}','unbound_name')]
try:
 for name,code,reason in probes:
  (rogue/'probe.blood').write_text('namespace external.forgery\n'+code+'\n');r=subprocess.run([str(o.blood),'--db',str(o.db),'check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr;assert r.returncode!=0 and reason in out,(name,out);print('external privacy refused',name,out.splitlines()[0],flush=True)
finally:manifest.write_text(old)
