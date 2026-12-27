#!/usr/bin/env python3
"""Read-only source check; never invokes Blood compiler, network or CLI."""
import hashlib, json, pathlib, re, sys
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
here=pathlib.Path(__file__).resolve().parent
plan,path=map(pathlib.Path,sys.argv[1:])
pins=json.loads((plan/'SOURCE-PINS.json').read_text())
contract=json.loads((plan/'REQUEST-CONTRACT.json').read_text())
files=['peer-pruning-wire-sync/app/client.blood','peer-rust-reference-loopback/app/client.blood',
       'peer-ibd-session/session/session.blood','peer-header-transport/transport/wire.blood',
       'peer-pruning-wire-sync/core/wire.blood']
for f in files:
    assert digest(path/f)==pins['existing_blood_port_source'][f],f
blood=(here/'capture_entry.blood').read_text()
pkg=(here/'package.blood').read_text()
code=re.sub(r'//[^\n]*','',blood)
assert 'pub fn main()->u8{DISABLED_EXIT}' in code
assert 'const DISABLED_EXIT:u8=3' in code
assert len(re.findall(r'\bpub\s+fn\b',code))==1
assert 'caps:[]' in pkg and 'deps:[]' in pkg
assert not re.search(r'\b(needs|provide|grpc|http|Net|Fs|Env|open|connect|send|recv|std\.sys)\b',code)
outbound=set(map(int,re.findall(r'field==(\d+)',code)))
assert outbound==set(map(int,contract['outbound_application_allowlist']))
assert f"const LIMIT_BYTES:u64={contract['limits']['entire_transport_bytes_including_h2_and_grpc_overhead_sent_and_received']}" in code
assert f"const TESTED_MAX_MESSAGE:u64={contract['limits']['previously_executed_client_max_message_bytes']}" in code
assert f"const LIMIT_MS:u64={contract['limits']['total_wall_seconds']*1000}" in code
assert 'append_hash(mut payload,10,locator[range+1])' in code
assert 'append_hash(mut payload,18,locator[range])' in code
assert 'used>LIMIT_BYTES' in code and 'now<start' in code
assert digest(plan/'REQUEST-CONTRACT.json')=='573200d5ca0dbed8d3f9d8dcd1e44b63ba81b780f53021c99344c7b3e7c7900b'
print(json.dumps({'scope':'static scaffold only, not compiler or runtime proof',
 'five_pinned_existing_blood_sources':len(files),'source_sha256':digest(here/'capture_entry.blood'),
 'package_descriptor_sha256':digest(here/'package.blood'),'prior_contract_sha256':digest(plan/'REQUEST-CONTRACT.json'),
 'outbound_tags_shape_only':sorted(outbound),'source_public_entry_unconditional_refusal':True,
 'source_caps_and_deps_empty':True,'network_connected':False,'compile':False,
 'runtime_test':False,'actual_capture':False,'authority':False,'writes':False},indent=2,sort_keys=True))
