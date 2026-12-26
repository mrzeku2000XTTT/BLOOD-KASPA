#!/usr/bin/env python3
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;f=P/'archive-live-dynamic-reconnect/check_privacy.py';s=f.read_text();a=s.index(' for label,body,needle in [');b=s.index('  (p/',a)
s=s[:a]+''' for label,body,needle in [
   ('sealed_schedule_bodies_read','pub fn fake(a:kaspa.archive_dynamic.ScheduledEvidence)->u64{a.blocks.len()}','sealed_field_read'),
   ('sealed_schedule_bodies_write','pub fn fake(mut a:kaspa.archive_dynamic.ScheduledEvidence){a.blocks=[]}','sealed_field_write'),
   ('private_schedule_issuer','pub fn fake()->bool{kaspa.archive_dynamic.finish_pool(0).is_some()}','unbound_name'),
   ('scheduled_not_other_authority','pub fn fake(a:kaspa.archive_dynamic.ScheduledEvidence)->kaspa.archive_dynamic.Acquired{a}','type_mismatch')]:
'''+s[b:]
g={'__name__':'schedule_privacy','__file__':str(D/'check_privacy.py')};exec(compile(s,str(f),'exec'),g)
if __name__=='__main__':
 import argparse,json
 a=argparse.ArgumentParser()
 for n in ('source','stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(g['check'](o.source,o.stage,o.blood,o.db),indent=2)+'\n')
