#!/usr/bin/env python3
"""Compile-only external refusal of scope7 mixed proof/reader issuance."""
from pathlib import Path
import argparse,json,shutil,subprocess
p=argparse.ArgumentParser()
for n in ('workspace','db','blood','receipt'):p.add_argument('--'+n,required=True,type=Path)
o=p.parse_args();w=o.workspace;rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"dynamic-receiver"','"dynamic-receiver","probe"'))
caps='[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]';(rogue/'package.blood').write_text('Package{name:"kaspa_mixed_rpc_probe",src:".",caps:'+caps+',deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:'+caps+'},Dep{name:"kaspa_archive_history_bridge"},Dep{name:"kaspa_archive_ordinary_replay_later"}]}\n')
probes=[
 ('forged_mixed_query_view','pub fn fake()->kaspa.archive_dynamic.QView{kaspa.archive_dynamic.QView{}}'),
 ('private_mixed_query_view_issuer','pub fn fake()->bool{kaspa.archive_dynamic.qview(0,0,"x",0,0).is_some()}'),
 ('private_mixed_query_server','pub fn fake()->u8{kaspa.archive_dynamic.qserve(0,0,"x",0,0)}'),
 ('forged_mixed_proof_report','pub fn fake(mut p:kaspa.archive_dynamic.MixedArchiveProof){p.report.recorded_count=108}'),
 ('private_mixed_lane_rpc','pub fn fake()->bool{kaspa.archive_dynamic.lane_rpc(0,0,0).is_ok()}')]
out=[]
try:
 for name,code in probes:
  (rogue/'probe.blood').write_text('namespace external.forgery\n'+code+'\n')
  r=subprocess.run([str(o.blood),'--db',str(o.db),'check','probe'],cwd=w,capture_output=True,text=True,timeout=180);s=(r.stdout+r.stderr).replace(str(w),'<scratch>')
  assert r.returncode!=0 and any(x in s for x in ('unbound_name','privacy_violation','sealed_field_write','private')),(name,s)
  out.append(dict(probe=name,rc=r.returncode,denial=s.strip()));print('external privacy refused',name,flush=True)
finally:manifest.write_text(old);shutil.rmtree(rogue)
o.receipt.write_text(json.dumps(out,indent=2)+'\n')
