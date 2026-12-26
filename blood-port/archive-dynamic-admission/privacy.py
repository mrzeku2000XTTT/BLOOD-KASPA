#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=Path);p.add_argument('--db',required=True,type=Path);p.add_argument('--blood',required=True,type=Path);o=p.parse_args();w=o.workspace;rogue=w/'probe';rogue.mkdir(exist_ok=True);manifest=w/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"dynamic-receiver"','"dynamic-receiver","probe"'))
caps='[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]';(rogue/'package.blood').write_text('Package{name:"kaspa_dynamic_admission_probe",src:".",caps:'+caps+',deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:'+caps+'},Dep{name:"kaspa_archive_history_bridge"}]}\n')
probes=[('archive_proof','pub fn fake()->kaspa.archive_dynamic.ArchiveProof{kaspa.archive_dynamic.ArchiveProof{}}','privacy_violation'),('current','pub fn fake()->kaspa.archive_dynamic.DynamicCurrentAuthority{kaspa.archive_dynamic.DynamicCurrentAuthority{impossible:[]}}','privacy_violation'),('history','pub fn fake(p:kaspa.archive_dynamic.ArchiveProof)->kaspa.archive_history.History{p.history.clone()}','sealed_field_read'),('acquired','pub fn fake()->kaspa.archive_dynamic.Acquired{kaspa.archive_dynamic.Acquired{}}','privacy_violation'),('private_complement','pub fn fake(x:[u8])->bool{kaspa.archive_dynamic.arc_complement(x).is_ok()}','unbound_name')]
try:
 for name,code,reason in probes:
  (rogue/'probe.blood').write_text('namespace external.forgery\n'+code+'\n');r=subprocess.run([str(o.blood),'--db',str(o.db),'check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr;assert r.returncode!=0 and reason in out,(name,out);print('external privacy refused',name,out.splitlines()[0],flush=True)
finally:manifest.write_text(old)
