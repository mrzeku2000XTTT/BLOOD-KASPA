#!/usr/bin/env python3
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;f=P/'archive-live-dynamic-reconnect/check_privacy.py';s=f.read_text();a=s.index(' for label,body,needle in [');b=s.index('  (p/',a)
s=s[:a]+''' for label,body,needle in [
   ('sealed_mixed_archive_read','pub fn fake(a:kaspa.archive_dynamic.MixedArchiveProof)->u64{a.report.high_count}','sealed_field_read'),
   ('sealed_mixed_archive_write','pub fn fake(mut a:kaspa.archive_dynamic.MixedArchiveProof){a.report.high_count=0}','sealed_field_write'),
   ('private_mixed_source_issuer','pub fn fake()->bool{kaspa.archive_dynamic.verify_mixed_source(0,0,0).is_some()}','unbound_name'),
   ('private_mixed_archive_issuer','pub fn fake()->bool{kaspa.archive_dynamic.bind_mixed_archival(0,0,[],[]).is_ok()}','unbound_name'),
   ('mixed_wire_not_archive_authority','pub fn fake(a:kaspa.archive_dynamic.SparseMixedEvidence)->kaspa.archive_dynamic.MixedArchiveProof{a}','type_mismatch'),
   ('mixed_archive_not_live_acquisition','pub fn fake(a:kaspa.archive_dynamic.MixedArchiveProof)->kaspa.archive_dynamic.Acquired{a}','type_mismatch'),
   ('mixed_wire_not_joint_authority','pub fn fake(a:kaspa.archive_dynamic.SparseMixedEvidence)->bool{kaspa.dynamic_store.joint_milestones(a).is_ok()}','type_mismatch')]:
'''+s[b:]
g={'__name__':'mixed_privacy','__file__':str(D/'check_privacy.py')};exec(compile(s,str(f),'exec'),g)
if __name__=='__main__':
 import argparse,json
 a=argparse.ArgumentParser()
 for n in ('source','stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(g['check'](o.source,o.stage,o.blood,o.db),indent=2)+'\n')
