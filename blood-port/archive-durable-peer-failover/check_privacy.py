#!/usr/bin/env python3
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;f=P/'archive-live-dynamic-reconnect/check_privacy.py';s=f.read_text()
a=s.index(' for label,body,needle in [');b=s.index('  (p/',a)
s=s[:a]+''' for label,body,needle in [
   ('sealed_mixed_report_read','pub fn fake(a:kaspa.archive_dynamic.ResumedEvidence)->u64{a.recorded_count}','sealed_field_read'),
   ('sealed_mixed_report_write','pub fn fake(mut a:kaspa.archive_dynamic.ResumedEvidence){a.recorded_count=0}','sealed_field_write'),
   ('private_mixed_issuer','pub fn fake()->bool{kaspa.archive_dynamic.finish_recorded_resume(0,0,0).is_some()}','unbound_name'),
   ('recorded_candidate_not_all_live','pub fn fake(a:kaspa.archive_dynamic.CandidatePrefix)->kaspa.archive_dynamic.Acquired{a}','type_mismatch'),
   ('address_metadata_not_acquisition','pub fn fake(a:kaspa.peer_addresses.Manager)->kaspa.archive_dynamic.Acquired{a}','type_mismatch'),
   ('private_retirement_verifier','pub fn fake()->bool{kaspa.archive_dynamic.verify_retirement(0,[],[],0).is_some()}','unbound_name')]:
'''+s[b:]
g={'__name__':'durable_failover_privacy','__file__':str(D/'check_privacy.py')};exec(compile(s,str(f),'exec'),g)
if __name__=='__main__':
 import argparse,json
 a=argparse.ArgumentParser()
 for n in ('source','stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(g['check'](o.source,o.stage,o.blood,o.db),indent=2)+'\n')
