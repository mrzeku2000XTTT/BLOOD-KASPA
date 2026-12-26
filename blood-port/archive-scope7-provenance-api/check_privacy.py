#!/usr/bin/env python3
"""Compile-only external authority refusals; no network or execution of probes."""
from pathlib import Path
import argparse,json,shutil,subprocess
def check(source,dst,blood,db,cold):
 shutil.copytree(source,dst,ignore=shutil.ignore_patterns('.blood','target','__pycache__'))
 w=dst/'workspace.blood';w.write_text(w.read_text().replace('"dynamic-receiver"','"dynamic-receiver","privacy-rogue"'))
 p=dst/'privacy-rogue';p.mkdir()
 caps='.Fs,.Process,.Stdio,.Env' if cold else '.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env'
 (p/'package.blood').write_text('Package{name:"archive_cold_rogue",src:".",caps:['+caps+'],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:['+caps+']}]}\n')
 probes=[
 ('sealed_provenance_view_read','pub fn fake(a:kaspa.archive_dynamic.ColdArchiveProvenance)->u64{a.report.row}','sealed_field_read'),
 ('sealed_provenance_view_write','pub fn fake(mut a:kaspa.archive_dynamic.ColdArchiveProvenance){a.report.row=0}','sealed_field_write'),
 ('request_not_sealed_view','pub fn fake(a:kaspa.archive_dynamic.Scope7Expected)->kaspa.archive_dynamic.ColdArchiveProvenance{a}','type_mismatch'),
 ('report_not_sealed_view','pub fn fake(a:kaspa.archive_dynamic.Scope7Report)->kaspa.archive_dynamic.ColdArchiveProvenance{a}','type_mismatch'),
 ('sealed_archival_not_current','pub fn fake(a:kaspa.archive_dynamic.ColdArchiveProvenance)->kaspa.archive_dynamic.Scope7CurrentAuthority{a}','type_mismatch'),
 ('private_snapshot_issuer','pub fn fake()->bool{kaspa.archive_dynamic.scope7_snapshot(0,0,0,0,0).is_ok()}','unbound_name'),
 ('recorded_view_not_live_acquisition','pub fn fake(a:kaspa.archive_dynamic.ColdArchiveProvenance)->kaspa.archive_dynamic.Acquired{a}','unbound_name'),
 ]
 result=[]
 for label,body,needle in probes:
  (p/'rogue.blood').write_text('namespace external.cold_forgery\n'+body+'\n')
  r=subprocess.run([str(blood),'--db',str(db),'check','privacy-rogue'],cwd=dst,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
  msg=r.stdout.replace(str(dst),'<temporary-test-workspace>').replace(str(source),'<temporary-test-workspace>')
  assert r.returncode!=0 and needle in msg.lower(),(label,msg)
  result.append(dict(probe=label,expected_denial=needle,rc=r.returncode,output=msg.strip()))
  print(label,'refused',flush=True)
 return result
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('source','stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--cold',action='store_true');o=a.parse_args();o.receipt.write_text(json.dumps(check(o.source,o.stage,o.blood,o.db,o.cold),indent=2)+'\n')
