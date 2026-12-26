#!/usr/bin/env python3
"""Encode exact previously observed actual native333 app envelopes, no generator fallback."""
from pathlib import Path
import argparse,hashlib,json
P=Path(__file__).resolve().parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
CAPTURE_SHA='0f8c69c323e2908efef957f8a83dfb27ad3e0fb65af73999039edae67ccbe1bd'
TAPE_SHA='a00c148d8c22abf2e8081b8057be738dd8c6b51e0b86b0583dcb2eba53136018'
def capture():
 p=P/'archive-p602-ordinary-replay';raw=(p/'ACTUAL-P602-ORDINARY.json').read_bytes();assert sha(raw)==CAPTURE_SHA
 x=json.loads(raw);r=json.loads((p/'VERIFICATION.json').read_text());assert r['actual_capture_sha256']==CAPTURE_SHA
 assert x['combined_pin']=='2084c053b1da69d2f82be0901058afbfb1bfc532b3ff48e659ca11397ca061ba'
 assert x['archive_state_identity']==r['identity']=='e9746644b022d0b4067091500a4f26f35850e72bb6fc456daa690d78b34c3ed8'
 ev=x['cases'][0]['actual'];assert len(ev)==333 and sum(d==0 for d,_ in ev)==11
 data=b'KBP6CAP1'+len(ev).to_bytes(4,'little')+b''.join(bytes([d])+len(bytes.fromhex(s)).to_bytes(4,'little')+bytes.fromhex(s)for d,s in ev)
 assert len(data)==300270 and sha(data)==TAPE_SHA
 return data
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);x=a.parse_args();x.out.write_bytes(capture());print(TAPE_SHA)
