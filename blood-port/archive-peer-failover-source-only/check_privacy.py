#!/usr/bin/env python3
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;f=P/'archive-live-dynamic-reconnect/check_privacy.py';s=f.read_text()
a=s.index(' for label,body,needle in [');b=s.index('  (p/',a)
s=s[:a]+''' for label,body,needle in [
   ('sealed_address_entries_read','pub fn fake(a:kaspa.peer_addresses.Manager)->u64{a.entries.len()}','sealed_field_read'),
   ('sealed_address_entries_write','pub fn fake(mut a:kaspa.peer_addresses.Manager){a.entries=[]}','sealed_field_write'),
   ('address_metadata_not_acquisition','pub fn fake(a:kaspa.peer_addresses.Manager)->kaspa.archive_dynamic.Acquired{a}','type_mismatch'),
   ('private_live_registration','pub fn fake()->bool{kaspa.archive_dynamic.register(0,41001,[],594).is_ok()}','unbound_name')]:
'''+s[b:]
g={'__name__':'failover_privacy','__file__':str(D/'check_privacy.py')};exec(compile(s,str(f),'exec'),g)
if __name__=='__main__':
 import argparse,json
 a=argparse.ArgumentParser()
 for n in ('source','stage','blood','db','receipt'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();o.receipt.write_text(json.dumps(g['check'](o.source,o.stage,o.blood,o.db),indent=2)+'\n')
