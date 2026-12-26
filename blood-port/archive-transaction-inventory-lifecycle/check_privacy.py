#!/usr/bin/env python3
"""External compile-only probes in the same disposable build workspace.
Only our temporary probe files are removed; previous evidence untouched."""
from pathlib import Path
import argparse,json,subprocess
def verify(root,blood,db):
 w=root/'workspace.blood';original=w.read_text();assert original.count('members:[')==1
 p=root/'inv-probe';p.mkdir();manifest=p/'package.blood';code=p/'attempt.blood'
 caps='.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env'
 manifest.write_text('Package{name:"inv_lifecycle_external",src:".",caps:['+caps+'],deps:[Dep{name:"kaspa_mempool_validation",caps:['+caps+']}]}\n');w.write_text(original.replace('members:[','members:["inv-probe",'))
 out=[]
 try:
  for name,body,needle in [
   ('queue_pending_sealed','pub fn probe(a:kaspa.mempool_validation.InvQueue)->u64{a.pending.len()}','sealed_field_read'),
   ('flush_ids_sealed','pub fn probe(mut a:kaspa.mempool_validation.InvFlush){a.ids=[]}','sealed_field_write'),
   ('known_role_sealed','pub fn probe(a:kaspa.mempool_validation.KnownInvFixture)->u64{a.ready.len()}','sealed_field_read'),
   ('filter_report_not_membership','pub fn probe(a:kaspa.mempool_validation.InvFilterReport)->kaspa.mempool_validation.KnownInvFixture{a}','type_mismatch'),
   ('queue_report_not_queue','pub fn probe(a:kaspa.mempool_validation.InvQueueReport)->kaspa.mempool_validation.InvQueue{a}','type_mismatch'),
   ('flush_not_request_lease','pub fn probe(a:kaspa.mempool_validation.InvFlush)->kaspa.mempool_validation.TxLease{a}','type_mismatch'),
   ('inventory_report_not_mempool','pub fn probe(a:kaspa.mempool_validation.InvFilterReport)->kaspa.mempool_validation.ArchiveMemSession{a}','type_mismatch'),
  ]:
   code.write_text('namespace inv_lifecycle_external\n'+body+'\n')
   r=subprocess.run([str(blood),'--db',str(db),'check','inv-probe'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
   msg=r.stdout.replace(str(root),'<temporary-test-workspace>');assert r.returncode!=0 and needle in msg.lower(),(name,msg)
   out.append(dict(probe=name,expected_denial=needle,rc=r.returncode,output=msg.strip()));print(name,'refused',flush=True)
 finally:
  w.write_text(original)
  if code.exists():code.unlink()
  manifest.unlink();p.rmdir()
 return out
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(verify(o.stage,o.blood,o.db),indent=2)+'\n')
