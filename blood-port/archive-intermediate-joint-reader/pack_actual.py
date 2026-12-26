#!/usr/bin/env python3
"""Pack exact observed 459 archival envelopes; no generated responses."""
from pathlib import Path
import argparse,hashlib,json,struct,sys
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
CAP=P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json';R=P/'archive-live-intermediate-joint-reorg/VERIFICATION.json'
def pack(log=None):
 c=json.loads(CAP.read_text());r=json.loads(R.read_text());assert sha(CAP.read_bytes())=='55fd30c3c52613ab2cdca5b0e55dea471b7abcc4e22fb3d4bbcb3448a84ff580' and r['actual_capture_sha256']==sha(CAP.read_bytes())
 events=c['events'];assert len(events)==459 and c['wire_smt_and_state_same_running_native_process']and c['actual_smt_crypto_checked']
 if log is not None:
  obs=[]
  for line in log.read_text().splitlines():
   if line.startswith('EVENT '):
    _,d,x=line.split(' ',2);raw=bytes.fromhex(x);obs.append((d,raw))
  assert obs==[(e['direction'],bytes.fromhex(e['wire_hex']))for e in events]
  records=obs
 else:records=[(e['direction'],bytes.fromhex(e['wire_hex']))for e in events]
 for (d,x),e in zip(records,events):assert d in ('send','recv')and len(x)==e['wire_bytes']and sha(x)==e['wire_sha256']
 raw=b'KBAWHSM1'+struct.pack('<I',459)+b''.join(bytes([d=='recv'])+struct.pack('<I',len(x))+x for d,x in records)
 assert len(raw)==342069 and sha(raw)==c['pins']['packed_pin']=='41e4c462ced116738b1bf05a6779923738872dbf2d69796900874317c4c51684'
 full=[x for x in r['cases']if x['case']=='fresh-resume'];assert len(full)==1 and full[0]['whole_bytes_sha256']==sha(raw)and full[0]['actual_events']==459 and full[0]['raw_envelopes_equal_prior_capture']
 return raw
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--actual-log',type=Path);a.add_argument('--out',type=Path,required=True);q=a.parse_args();b=pack(q.actual_log);q.out.write_bytes(b);print('exact independently verified actual native459 raw tape',len(b),sha(b),flush=True)
