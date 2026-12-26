#!/usr/bin/env python3
"""Check that observed response bytes and all 108 original BlockMessage
payloads are not bundled into native roles or the requester's source input."""
from pathlib import Path
import argparse,json,runpy,sys
from materialize import load
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
def check(producer,server,requester,inp,local):
 prior=json.loads((P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());remote=[bytes.fromhex(x['wire_hex'])for x in prior['events']if x['direction']=='recv'and x['field']in (25,51,57,66,60,61)];assert len(remote)==171
 j=json.loads(load('FIXTURES'));e=[x for a in j['cases'][0]['attempts']for x in a['events']if x['direction']=='recv'];extra=[bytes.fromhex(x['wire_hex'])for x in e if x['field']in(2,41,5,54)and x['wire_bytes']>32];p=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='parse_exact')['envelope'];body=[p(bytes.fromhex(x['wire_hex']))[-1]for x in e if x['field']==2];assert len(body)==len(set(body))==108
 excluded=[producer.read_bytes(),server.read_bytes(),requester.read_bytes()]+[(inp/n).read_bytes()for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]+[local.read_bytes()]
 for b in remote+extra+body:assert all(b not in x and b.hex().encode() not in x for x in excluded),'response fixture embedded'
 return dict(checked_absent_prior_remote_envelopes=len(remote),checked_absent_on_demand_response_envelopes=len(extra),checked_absent_original_body_payloads=len(body))
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('producer','server','requester','inputs','local'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();print(json.dumps(check(o.producer,o.server,o.requester,o.inputs,o.local)))
