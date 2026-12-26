#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess,json
p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=Path);p.add_argument('--blood',required=True,type=Path);p.add_argument('--db',required=True,type=Path);o=p.parse_args();w=o.workspace;rogue=w/'probe';rogue.mkdir(exist_ok=True);manifest=w/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"p602-join"','"p602-join","probe"'))
(rogue/'package.blood').write_text('Package{name:"kaspa_p602_ordinary_probe",src:".",caps:[],deps:[Dep{name:"kaspa_archive_p602_complete"},Dep{name:"kaspa_archive_p602_ordinary"}]}\n')
probes=[('complete_report','pub fn fake(r:kaspa.archive_p602_complete.Report)->kaspa.archive_p602_complete.Review{kaspa.archive_p602_complete.Review{report:r}}','privacy_violation'),('state_report','pub fn fake(r:kaspa.archive_p602_ordinary.StateReport)->kaspa.archive_p602_ordinary.StateProof{kaspa.archive_p602_ordinary.StateProof{report:r}}','privacy_violation'),('current','pub fn fake()->kaspa.archive_p602_ordinary.CurrentAuthority{kaspa.archive_p602_ordinary.CurrentAuthority{impossible:[]}}','privacy_violation'),('raw_bodies','pub fn fake(r:kaspa.archive_p602_ordinary.Review)->Vec<Vec<u8>>{r.raw_bodies.clone()}','sealed_field_read'),('internal_local','pub fn fake(r:[u8])->Option<Vec<Vec<u8>>>{kaspa.archive_p602_ordinary.local602(r)}','unbound_name')]
try:
 for name,body,reason in probes:
  (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n');r=subprocess.run([str(o.blood),'--db',str(o.db),'check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr;assert r.returncode!=0 and reason in out,(name,out);print('external privacy refused',name,out.splitlines()[0],flush=True)
finally:manifest.write_text(old)
