#!/usr/bin/env python3
from pathlib import Path
import argparse,json,subprocess
def verify(root,blood,db):
 w=root/'workspace.blood';before=w.read_text();assert before.count('members:[')==1
 p=root/'probe';p.mkdir();mf=p/'package.blood';src=p/'attempt.blood'
 mf.write_text('Package{name:"external_policy_probe",src:".",caps:[],deps:[Dep{name:"kaspa_tx_relay_policy_reference"}]}\n');w.write_text(before.replace('members:[','members:["probe",'))
 out=[]
 try:
  for name,code,expected in [
   ('sealed_throttle_read','pub fn attempt(a:kaspa.tx_relay_policy.ThrottleState)->u64{a.last_wall_ms}','sealed_field_read'),
   ('sealed_throttle_write','pub fn attempt(mut a:kaspa.tx_relay_policy.ThrottleState){a.throttled=true}','sealed_field_write'),
   ('report_not_throttle_state','pub fn attempt(a:kaspa.tx_relay_policy.ThrottleReport)->kaspa.tx_relay_policy.ThrottleState{a}','type_mismatch'),
   ('sealed_scan_write','pub fn attempt(mut a:kaspa.tx_relay_policy.ScanState){a.jobs=999}','sealed_field_write'),
   ('fanout_plan_not_scan_state','pub fn attempt(a:kaspa.tx_relay_policy.FanoutPlan)->kaspa.tx_relay_policy.ScanState{a}','type_mismatch'),
  ]:
   src.write_text('namespace external_policy_probe\n'+code+'\n');r=subprocess.run([str(blood),'--db',str(db),'check','probe'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=90)
   msg=r.stdout.replace(str(root),'<temporary-test-workspace>');assert r.returncode!=0 and expected in msg.lower(),(name,msg)
   out.append(dict(probe=name,denial=expected,rc=r.returncode,output=msg.strip()));print(name,'refused',flush=True)
 finally:
  w.write_text(before);src.unlink();mf.unlink();p.rmdir()
 return out
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(verify(o.stage,o.blood,o.db),indent=2)+'\n')
