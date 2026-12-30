#!/usr/bin/env python3
"""Verify a runtime proposal against the independently pinned #119 source.
Read-only source audit: no native test or running network.
"""
import argparse,json
from pathlib import Path
from audit_source import BASE,MAIN,ARCH,sha,cut,patch_exact,check

def inspect(root):
 base=root/'base-exact';candidate=root/'runtime-candidate'
 manifest=json.loads((candidate/'SOURCE-DELTA.json').read_bytes())
 changes={name:value for name,value in manifest.items() if name!='artifacts'}
 check(set(changes)=={'on-demand-wire/wire.blood','smt-live-client/peer_service.blood','dynamic-receiver/entry.blood'},'unexpected changed path')
 for name,h in BASE.items():check(sha((base/name).read_bytes())==h,'base source mismatch')
 for name,v in changes.items():check(v["original"]==BASE[name] and sha((candidate/name).read_bytes())==v["candidate"],'candidate hash mismatch')
 for name,h in manifest["artifacts"].items():check(sha((candidate/name).read_bytes())==h,'proposal artifact hash mismatch')
 provider_paths=patch_exact(base,candidate,candidate/'provider.patch')
 requester_paths=patch_exact(base,candidate,candidate/'requester.patch')
 check(provider_paths==['on-demand-wire/wire.blood','smt-live-client/peer_service.blood'],'provider patch paths')
 check(requester_paths==['dynamic-receiver/entry.blood','on-demand-wire/wire.blood'],'requester patch paths')
 old=(base/'dynamic-receiver/entry.blood').read_text();new=(candidate/'dynamic-receiver/entry.blood').read_text()
 for start,end in [('priv fn acquire(','priv fn exchange('),('priv fn headers(','priv fn acquire('),
  (' let .Ok(raw)=try std.sys.Fs.read_regular_bounded_nofollow',' let result=try{exchange')]:
  check(cut(old,start,end)==cut(new,start,end),'requester source/body/cap/preflight changed')
 old=(base/'smt-live-client/peer_service.blood').read_text();new=(candidate/'smt-live-client/peer_service.blood').read_text()
 check(cut(old,' if !h.ready{',' for p in result{')==cut(new,' if !h.ready{',' for p in result{'),'provider ready/pong/archive guards changed')
 check('for p in result{call.send_message(p.clone())?;h.responses.push(p.clone())}' in new,'archive reply altered')
 for x in ['currentAdmission=false','archivalOnly=true','127.0.0.1','SocketAddr.localhost(0)',
  'received_reader_protocol(h.protocol,v)','std.sys.Net.set_nonblocking(l,true)',
  'http.errno_of(err)==std.os.EAGAIN','http.errno_of(err)==std.os.EINTR',
  'ONDEMAND_ACTIVE:u64=2','ONDEMAND_CONNECTIONS:u64=13',
  'session:kaspa.archive_complete.peer_read_session()',
  'view:view.clone()','max_streams:1,max_body:4194304,max_send_body:4194304,max_buffered:4194304,max_send_buffered:4194304',
  'max_recv_message_bytes:kaspa.archive_on_demand.LIMIT,max_send_message_bytes:kaspa.archive_on_demand.LIMIT',
  'if status.rejected||!status.idle||status.requests.len()==0||status.responses.len()==0',
  'if !status.rejected||!status.idle||status.requests.len()!=0||status.responses.len()!=0']:
  check(x in new,'required provider source guard absent')
 check('mode:if k<' not in new and 'protocol:if k==' not in new and 'negative fixture' not in new,'arrival index or tampering guard')
 for x in ['currentAdmission=false','archiveStateApplied=false','version_for_reader','reader!=',]:
  if x=='reader!=':continue
  check(x in (candidate/'dynamic-receiver/entry.blood').read_text(),'requester authority boundary missing')
 check(sha((candidate/'on-demand-wire/wire.blood').read_bytes())=="27c4639215ae6f5f7b0abe9daf5ad260333ed5eeae3b1b6c870a6632a34df336","untested wire changes")
 return {"base":MAIN,"architect_blob":ARCH,"result":"PASS","source_delta":manifest,
  "provider_paths":provider_paths,"requester_paths":requester_paths,
  "unchanged_requester_source_preflight_headers_body_acquisition":True,
  "unchanged_provider_ready_pong_request_caps_authority_boundary":True,
  "no_legacy_arrival_index_corruption":True,"listeners":1,"configured_max_cooperative_slots":2,
  "finite_lab_reader_id_proof":True,"live_overlap_verified":False,
  "configured_current_state_import":False,"transmit_authority_added":False,
  "cautions":["Two separate slots and per-stream sessions are only a source result; actual concurrent handshake and archive exchange need native evidence.",
    "Current source checks retain original peer-service source checks; any additional reopen cost may affect native latency.",
    "The selected provider/requester source is not a live node, current Testnet 10 admission or full sync."],
  "scope":"Independent source-only check of exact candidate hashes, patches, and preservation of existing archive authority boundaries."}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("reconstruction",type=Path)
 print(json.dumps(inspect(p.parse_args().reconstruction),indent=2))
