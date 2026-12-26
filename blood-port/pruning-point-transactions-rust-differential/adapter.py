#!/usr/bin/env python3
from pathlib import Path
import argparse,json,hashlib
H=Path(__file__).resolve().parent;P=H.parent
f=P/'historical-indexed-state-replay/replay.blood';sha=lambda b:hashlib.sha256(b).hexdigest()
raw=f.read_bytes();assert sha(raw)=='ed157c98c19e2439a5c398e77596542dab94c2fc01f1adb23e1b7a572867c587'
s=raw.decode();check=s[s.index('priv fn check('):s.index('priv fn first_parent(')]
bind=s[s.index('pub fn bind_source('):s.index('// Bounded current normalized archive')]
check=check.replace('priv fn check(','priv fn point_check(',1).replace('expected_hash(c,b.row)','point_expected_hash(c,b.row)',1)
bind=bind.replace('pub fn bind_source(','priv fn point_bind(',1).replace('let h=check(c,b)?','let h=point_check(c,b)?',1)
c=json.loads((H/'FIXTURES.json').read_text())['cases'];assert [x['row']for x in c]==[206,602]
roster='priv fn point_expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{\n    if c!=Corpus.Custom450{return .None}\n'
for x in c:roster+=f'    if row=={x["row"]}{{return .Some({list(bytes.fromhex(x["point"]))})}}\n'
roster+='    .None\n}\n'
v='namespace kaspa.historical_indexed\n// Exact staged private check/bind from pinned prior source, only two new original point IDs.\n'+roster+check+bind
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');x=a.parse_args()
p=H/'point_adapter.blood'
if x.write:p.write_text(v)
else:assert p.read_text()==v
print('exact prior checked-body and UTXO binding logic staged for two source-pinned original points',sha(v.encode()))
