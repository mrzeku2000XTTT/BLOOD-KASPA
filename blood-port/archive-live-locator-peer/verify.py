#!/usr/bin/env python3
"""Exact previous native reader harness adapted to the original locator oracle."""
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;p=P/'archive-live-on-demand-peer/verify.py';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace("('complete','scaled','on-demand-wire','on-demand-client','smt-live-client','smt-live-server')","('complete','scaled','on-demand-wire','on-demand-sync','on-demand-client','smt-live-client','smt-live-server')")
assert s.count("('on-demand-wire','on-demand-client','complete')")==2;s=s.replace("('on-demand-wire','on-demand-client','complete')","('on-demand-wire','on-demand-sync','on-demand-client','complete')")
replace("x['field']in (2,41)];assert len(extra)==10","x['field']in (2,41,5,54)and x['wire_bytes']>32];assert len(extra)==13")
g={'__name__':'archived_locator_verify','__file__':str(D/'verify.py')};exec(compile(s,str(p),'exec'),g)
if __name__=='__main__':g['main']()
