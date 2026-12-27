#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,re
H=Path(__file__).resolve().parent;S,M,T=map(Path,sys.argv[1:4]);h=lambda b:hashlib.sha256(b).hexdigest()
p=json.loads((H/'SOURCE-PINS.json').read_text())
assert h(M.read_bytes())==p['baseline_stage_manifest'] and len(M.read_text().splitlines())==p['baseline_stage_files']
for l in M.read_text().splitlines():
 z,n=l.split('  ');assert h((S/n).read_bytes())==z,n
assert h((S/'complete/full_header_gd_preview.blood').read_bytes())==p['unchanged_verified_preview']
q=(H/'strict_full_records.blood').read_text();assert h(q.encode())==p['new_additive_source_sha']
assert h(T.read_bytes())==p['generated_future_test_sha']
assert all(x in q for x in ('pub fn read_supplied_header211_records(p:Header211RecordPreview','priv report:Supplied211RecordReport','physical_present:false','current_admission:false','actual_status:false','actual_write:false'))
assert not any(x in q for x in ('persist.Row{','append_commit','std.sys.Fs','write_durable','new_key'))
t=T.read_text();assert len(re.findall(r'^test ',t,re.M))==35
print('391 previous stage pins exact; new source and 35 generated unexecuted test groups exact; no stage edited or compiler executed')
