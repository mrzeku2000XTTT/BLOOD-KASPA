"""Regenerate only digest/size table from prior public official receipt, not raw fixtures."""
import hashlib,json
PIN='9c87df172f50738039f97125819e6edc2b10aa9b9dd5cf04d4913e0172e2dc27'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def derive(raw):
 require(hashlib.sha256(raw).hexdigest()==PIN,'prior receipt mismatch')
 o=json.loads(raw)
 require(o['actual_native_processes']==34 and o['exact_chain_v2_responses']==120 and o['exact_out_of_coverage_path_refusals']==60 and len(o['chain_receipts'])==180,'receipt scope')
 rows=[x for x in o['checks'] if x['case'].startswith('original v2 NONE paths at tip')]
 require(len(rows)==18,'prior batch count')
 vals=[]
 for i,x in enumerate(rows):
  anchor=[220,222,221][i//6];slot=i%6
  require(x['case'].startswith(f'original v2 NONE paths at tip {anchor},') and x['messages']==10 and x['files_unchanged'] and x['official_roundtrip'],'prior batch')
  vals.append({'anchor':anchor,'slot':slot,**{k:x[k]for k in ('case','request_sha','response_sha','response_bytes','messages')}})
 ctrl=next(x for x in o['checks']if x['case']=='default/richer verbosity, prior row and unknown hash refuse precisely')
 require(ctrl['messages']==6 and ctrl['files_unchanged'] and ctrl['official_roundtrip'],'prior controls')
 control={k:ctrl[k]for k in ('case','request_sha','response_sha','response_bytes','messages')}
 doc={'qualification':'prior actual official protobuf frame receipt, new lease tests UNRUN','public_receipt_sha256':PIN,'batches':vals,'control':control}
 arr=lambda h:'['+','.join(str(x)+'u8'for x in bytes.fromhex(h))+']'
 lines=['// Prior actual official protobuf framed request/reply digests from the','// pinned receipt-qualified-chain-v2-rpc/VERIFICATION.json. New tests UNRUN.','namespace kaspa.archiveindex','priv struct LeaseChainV2Golden{request_digest:Vec<u8>,response_digest:Vec<u8>,response_size:u64}','priv fn lease_chain_v2_golden(anchor:u64,slot:u64)->Option<LeaseChainV2Golden>{']
 for x in vals:
  lines.append(f' if anchor=={x["anchor"]}&&slot=={x["slot"]}{{return .Some(LeaseChainV2Golden{{request_digest:{arr(x["request_sha"])},response_digest:{arr(x["response_sha"])},response_size:{x["response_bytes"]}}})}}')
 lines+=[' .None','}','priv fn lease_chain_v2_golden_controls()->LeaseChainV2Golden{',f' LeaseChainV2Golden{{request_digest:{arr(control["request_sha"])},response_digest:{arr(control["response_sha"])},response_size:{control["response_bytes"]}}}','}']
 return {'EXPECTED-BATCHES.json':(json.dumps(doc,indent=2)+'\n').encode(),'native-only/qualified-index/lease_chain_v2_expected.blood':('\n'.join(lines)+'\n').encode()}
