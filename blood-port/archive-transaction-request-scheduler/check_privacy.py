#!/usr/bin/env python3
from pathlib import Path
import argparse,json,shutil,subprocess
def verify(source,dst,blood,db):
 shutil.copytree(source,dst,ignore=shutil.ignore_patterns('.blood','target','__pycache__'))
 w=dst/'workspace.blood';s=w.read_text();assert s.count('members:[')==1;w.write_text(s.replace('members:[','members:["txscope-probe",'))
 p=dst/'txscope-probe';p.mkdir();caps='.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env'
 (p/'package.blood').write_text('Package{name:"tx_scope_external",src:".",caps:['+caps+'],deps:[Dep{name:"kaspa_mempool_validation",caps:['+caps+']}]}\n')
 out=[]
 for name,body,needle in [
  ('lease_peer_private','pub fn probe(a:kaspa.mempool_validation.TxLease)->u8{a.peer}','sealed_field_read'),
  ('lease_epoch_private','pub fn probe(mut a:kaspa.mempool_validation.TxLease){a.epoch=0}','sealed_field_write'),
  ('schedule_reservation_private','pub fn probe(a:kaspa.mempool_validation.TxRequestSchedule)->u64{a.active.len()}','sealed_field_read'),
  ('private_reservation_lookup','pub fn probe()->bool{kaspa.mempool_validation.tx_lease_index(0,0).is_some()}','unbound_name'),
  ('report_not_request_schedule','pub fn probe(a:kaspa.mempool_validation.TxScheduleReport)->kaspa.mempool_validation.TxRequestSchedule{a}','type_mismatch'),
  ('batch_observation_not_mempool_session','pub fn probe(a:kaspa.mempool_validation.TxBatchReceipt)->kaspa.mempool_validation.ArchiveMemSession{a}','type_mismatch'),
  ('wire_observation_not_candidate','pub fn probe(a:kaspa.mempool_validation.RelayTx)->kaspa.mempool_validation.Candidate{a}','type_mismatch'),
 ]:
  (p/'attempt.blood').write_text('namespace tx_scope_external\n'+body+'\n')
  r=subprocess.run([str(blood),'--db',str(db),'check','txscope-probe'],cwd=dst,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
  msg=r.stdout.replace(str(dst),'<temporary-test-workspace>').replace(str(source),'<temporary-test-workspace>');assert r.returncode!=0 and needle in msg.lower(),(name,msg)
  out.append(dict(probe=name,expected_denial=needle,rc=r.returncode,output=msg.strip()));print(name,'refused',flush=True)
 return out
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('source','stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(verify(o.source,o.stage,o.blood,o.db),indent=2)+'\n')
