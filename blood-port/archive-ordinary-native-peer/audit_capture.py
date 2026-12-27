#!/usr/bin/env python3
"""Independent post-run match of all recorded real peer frames to pinned archive.
This audits new native evidence; it does not rerun peer exchange or duplicate
protocol implementation. It refuses to call historical baseline a new run."""
from pathlib import Path
import argparse,json,hashlib
p=argparse.ArgumentParser()
for n in ('fixture','actual-capture','actual-receipt','requester','server','producer','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();assert __debug__
sha=lambda x:hashlib.sha256(x).hexdigest()
assert not a.output.exists()
assert sha(a.fixture.read_bytes())=='21fa33b9491441eed01d374dc5b3c28c1d92f02b6f8f5188cc67a7c7e044a72c'
f=json.loads(a.fixture.read_text());cap=json.loads(a.actual_capture.read_text());rec=json.loads(a.actual_receipt.read_text())
assert sha(a.actual_capture.read_bytes())==rec['actual_on_demand_capture_sha256']
expected_bin={k:sha(getattr(a,v).read_bytes())for k,v in [('requester_binary_sha256','requester'),('reader_binary_sha256','server'),('producer_binary_sha256','producer')]}
assert all(rec[k]==v for k,v in expected_bin.items())
assert cap['same_process_wire_depth_virtual_state_and_reader'] and rec['same_running_wire_depth_virtual_state_reader'] and rec['actual_upstream_events']==459
assert rec['actual_upstream_producer_requests_match'] and rec['proof_files_unchanged']==8 and rec['state_files_unchanged']==35
assert rec['local_source_sha256']==f['source_sha']==cap['local_source_sha256']
assert rec['acquisition']==cap['acquisition']==f['expected']
assert not cap['current_admission'] and not cap['archive_state_applied'] and not rec['public_network'] and not rec['current_state_write']
assert len(cap['cases'])==len(rec['cases'])==6
modes=[f['cases'][0],*f['cases']]
assert rec['requester_protocols']==cap['requester_protocols']==[10,11]
out=[];pids=set()
for i,(expect,actual,summary)in enumerate(zip(modes,cap['cases'],rec['cases'])):
 protocol=10 if i==0 else 11
 assert actual['requester_protocol']==summary['requester_protocol']==protocol
 assert actual['case']==summary['case']==expect['mode']
 assert actual['requester_pid']==summary['requester_pid'] not in pids
 pids.add(actual['requester_pid']);assert actual['server_pid']==rec['native_receiver_state_reader_pid']
 assert actual['local_prefix_verified'] and actual['matched_pong'] and actual['exact_native_sender_receiver_raw'] and actual['official_protoc_checked']
 assert actual['proof_files_unchanged']==8 and actual['state_files_unchanged']==35
 assert len(actual['events'])==len(expect['events'])
 for x,y in zip(actual['events'],expect['events']):
  raw=bytes.fromhex(x['wire_hex']);assert len(raw)==x['wire_bytes'] and sha(raw)==x['wire_sha256']
  assert all(x[k]==v for k,v in y.items() if k!='count')
 observed=actual['events']
 assert sum(e['direction']=='send' for e in observed)==actual['actual_requests']
 assert len(observed)-actual['actual_requests']==actual['actual_responses']
 if expect['mode']=='full':
  assert actual['candidate_only'] and not actual['receiver_refused']
  done=next(idx for idx,e in enumerate(observed)if e['field']==43 and e['direction']=='recv')
  assert all(observed[j]['direction']=='recv' and observed[j]['field']==41 and observed[j+1]['direction']=='send' and observed[j+1]['field']==42 for j in range(13,done,2))
  chunks=[e['count'] for e in expect['events']if e['direction']=='recv' and e['field']==41]
  assert chunks==[24,24,24,24,16] and sum(chunks)==112
  assert len(observed[:done+1])==24 and all(not(e['direction']=='send'and e['field'] in (10,58))for e in observed[:done+1])
  assert len([e for e in observed if e['direction']=='recv'and e['field']==2])==108
 else:
  assert not actual['candidate_only'] and actual['receiver_refused']
  if expect['mode']=='header-route':assert observed[-1]['field']==41 and observed[-1]['response_id']==901 and observed[-1]['direction']=='recv' and not any(e['field']==42 for e in observed)
  if expect['mode'] in ('unknown-intersection','locator-route'):assert len(observed)==2
  chunks=[]
 out.append(dict(protocol=protocol,mode=expect['mode'],exact_native_wire_records=len(observed),candidate_only=actual['candidate_only'],refused=actual['receiver_refused'],header_chunk_counts=chunks))
a.output.write_text(json.dumps(dict(scope='independent audit of actual isolated native retained archive roundtrip capture, not sync or another socket run',capture_sha256=sha(a.actual_capture.read_bytes()),receipt_sha256=sha(a.actual_receipt.read_bytes()),exact_binary_pins=expected_bin,all_app_frames_verified=sum(x['exact_native_wire_records']for x in out),cases=out,sender_proof_state_files_unchanged=43,public_network=False,current_admission=False),indent=2)+'\n')
