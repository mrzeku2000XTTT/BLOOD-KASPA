#!/usr/bin/env python3
from pathlib import Path
from materialize import load
from check_absence import check as check_absence
import sys
D=Path(__file__).resolve().parent;P=D.parent;p=P/'archive-live-on-demand-peer/verify.py';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace("('complete','scaled','on-demand-wire','on-demand-client','smt-live-client','smt-live-server')","('complete','scaled','on-demand-wire','dynamic-receiver','smt-live-client','smt-live-server')")
assert s.count("('on-demand-wire','on-demand-client','complete')")==2;s=s.replace("('on-demand-wire','on-demand-client','complete')","('on-demand-wire','dynamic-receiver','complete')")
replace("('kaspa.archive_on_demand_requester.main',requester)","('kaspa.archive_dynamic.main',requester)")
replace("json.loads((D/'FIXTURES.json').read_text())","json.loads(fixture_raw)")
replace("extra=[bytes.fromhex(x['wire_hex'])for x in j['cases'][0]['events']if x['direction']=='recv'and x['field']in (2,41)];assert len(extra)==10","extra=[bytes.fromhex(x['wire_hex'])for a in j['cases'][0]['attempts']for x in a['events']if x['direction']=='recv'and x['field']in (2,41,5,54)and x['wire_bytes']>32];assert len(extra)>108")
replace("[x.read_bytes()for x in sorted(plans.glob('*.plan'))]","[(plans/'local-prefix.bin').read_bytes()]")
replace("  assert o.receipt and o.capture and o.retain_runtime","  absence=check_absence(producer,server,requester,inp,plans/'local-prefix.bin')\n  assert o.receipt and o.capture and o.retain_runtime")
replace("o.receipt.write_text(json.dumps(r,indent=2)+'\\n')","r.update(absence);o.receipt.write_text(json.dumps(r,indent=2)+'\\n')")
g={'__name__':'dynamic_reconnect_verify','__file__':str(D/'verify.py'),'fixture_raw':load('FIXTURES'),'check_absence':check_absence};exec(compile(s,str(p),'exec'),g)
if __name__=='__main__':g['main']()
