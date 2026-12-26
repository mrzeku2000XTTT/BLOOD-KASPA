#!/usr/bin/env python3
"""Compile-only external authority refusal. No execution or network."""
from pathlib import Path
import argparse,json,shutil,subprocess
def check(source:Path,dst:Path,blood:Path,db:Path):
 shutil.copytree(source,dst,ignore=shutil.ignore_patterns('.blood','target','__pycache__'))
 w=dst/'workspace.blood';w.write_text(w.read_text().replace('"dynamic-receiver"','"dynamic-receiver","privacy-rogue"'))
 p=dst/'privacy-rogue';p.mkdir()
 (p/'package.blood').write_text('Package{name:"archive_reconnect_rogue",src:".",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]}]}\n')
 result=[]
 for label,body,needle in [
   ('sealed_acquired_payload_read','pub fn fake(a:kaspa.archive_dynamic.Acquired)->Vec<Vec<u8>>{a.blocks.clone()}','sealed_field_read'),
   ('sealed_acquired_payload_write','pub fn fake(mut a:kaspa.archive_dynamic.Acquired){a.blocks=[]}','sealed_field_write'),
   ('private_transient_issuer','pub fn fake()->bool{kaspa.archive_dynamic.finish_transient(0).is_ok()}','unbound_name')]:
  (p/'rogue.blood').write_text('namespace external.archive_forgery\n'+body+'\n')
  r=subprocess.run([str(blood),'--db',str(db),'check','privacy-rogue'],cwd=dst,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
  msg=r.stdout.replace(str(dst),'<temporary-test-workspace>').replace(str(source),'<temporary-test-workspace>')
  assert r.returncode!=0 and needle in msg.lower(),(label,msg)
  result.append(dict(probe=label,expected_denial=needle,rc=r.returncode,output=msg.strip()))
  print(label,'refused',flush=True)
 return result
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('source','stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(check(o.source,o.stage,o.blood,o.db),indent=2)+'\n')
