#!/usr/bin/env python3
"""Scope check of actual original receiver; no compilation/network/state edits."""
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser()
for n in ('baseline','candidate','receipt'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();assert __debug__ and not a.receipt.exists()
H=lambda b:hashlib.sha256(b).hexdigest()
read=lambda d,p:(d/p).read_bytes()
old=read(a.baseline,'dynamic-receiver/entry.blood');fresh=read(a.candidate,'dynamic-receiver/entry.blood')
old_graph=read(a.baseline,'dynamic-receiver/graph.blood');fresh_graph=read(a.candidate,'dynamic-receiver/graph.blood')
old_local=read(a.baseline,'dynamic-receiver/local.blood');fresh_local=read(a.candidate,'dynamic-receiver/local.blood')
assert old_local==fresh_local
lo=old_graph.index(b'priv struct Intersection');hi=old_graph.index(b'priv fn ancestors',lo)
assert old_graph[:lo]+old_graph[hi:]==fresh_graph
def cut(raw,start,end):
 x=raw.index(start);y=raw.index(end,x);return raw[x:y]
old_headers=cut(old,b'priv fn headers(',b'priv fn acquire(')
new_headers=cut(fresh,b'priv fn headers(',b'priv fn acquire(')
assert old_headers.count(b'kaspa.peerheader.decode_headers_chunk(m.payload)')==1
assert old_headers.replace(b'kaspa.peerheader.decode_headers_chunk(m.payload)',b'kaspa.peerheader.decode_ordinary_headers_chunk(m.payload)')==new_headers
old_body=cut(old,b' let pos:u64=0;let batches:u64=0;',b'priv fn exchange(')
new_body=cut(fresh,b' let pos:u64=0;let batches:u64=0;',b'priv fn exchange(')
assert old_body==new_body
assert b'currentAdmission=false archiveStateApplied=false' in fresh
assert b'current_admission:false,archival_state_applied:false' in fresh_graph
assert b'kaspa.archive_locator_resume.open_source(' in fresh and b'kaspa.archive_locator_resume' in fresh
a.receipt.write_text(json.dumps(dict(scope='static source boundary against the prior actual independent native receiver (not execution)',original_entry_sha256=H(old),candidate_entry_sha256=H(fresh),unchanged_local_source_sha256=H(old_local),graph_only_removed_original_independent_intersection=True,header_body_only_scoped_decoder_change=True,original_canonical_ancestry_and_current_guard_preserved=True,body_acquisition_code_byte_identical_sha256=H(old_body),actual_network_run=False),indent=2)+'\n')
