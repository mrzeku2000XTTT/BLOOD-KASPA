#!/usr/bin/env python3
"""External compiler negative proof: private cold issuer and no writer/live
entry exist in the new read-only staged root package."""
from pathlib import Path
import argparse,json,shutil,subprocess
p=argparse.ArgumentParser()
for n in ('workspace','db','blood','receipt'):p.add_argument('--'+n,required=True,type=Path)
o=p.parse_args();w=o.workspace;rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"dynamic-receiver"','"dynamic-receiver","probe"'))
caps='[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]';(rogue/'package.blood').write_text('Package{name:"kaspa_cold_rpc_probe",src:".",caps:'+caps+',deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:'+caps+'}]}\n')
probes=[
 ('forged_cold_query_audit','pub fn fake()->kaspa.archive_dynamic.ColdQueryAudit{kaspa.archive_dynamic.ColdQueryAudit{}}'),
 ('private_cold_query_view','pub fn fake()->bool{kaspa.archive_dynamic.qview(0,0,"x",0,0,0).is_some()}'),
 ('private_cold_mixed_issuer','pub fn fake()->bool{kaspa.archive_dynamic.cold_open(0,0,[],[]).is_some()}'),
 ('removed_joint_writer','pub fn fake()->bool{kaspa.dynamic_store.joint_commit("x",0,2).is_ok()}'),
 ('removed_candidate_writer','pub fn fake()->bool{kaspa.archive_dynamic.candidate_commit("x",0,0).is_ok()}'),
 ('removed_live_acquired','pub fn fake(a:kaspa.archive_dynamic.Acquired)->bool{true}')]
out=[]
try:
 for name,code in probes:
  (rogue/'probe.blood').write_text('namespace external.forgery\n'+code+'\n')
  r=subprocess.run([str(o.blood),'--db',str(o.db),'check','probe'],cwd=w,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180);s=r.stdout.replace(str(w),'<scratch>')
  assert r.returncode!=0 and any(x in s for x in ('unbound_name','privacy_violation','unknown_type','private')),(name,s)
  out.append(dict(probe=name,rc=r.returncode,denial=s.strip()));print('external cold reader privacy refused',name,flush=True)
finally:manifest.write_text(old);shutil.rmtree(rogue)
o.receipt.write_text(json.dumps(out,indent=2)+'\n')
