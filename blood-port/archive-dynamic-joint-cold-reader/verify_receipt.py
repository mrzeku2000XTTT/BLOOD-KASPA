#!/usr/bin/env python3
"""Bind cold actual files/queries to prior actual native scope6 writer receipt."""
from pathlib import Path
import json,argparse
from physical_oracle import candidate,rawtree,sha,P
def main():
 a=argparse.ArgumentParser();a.add_argument('--receipt',type=Path,required=True);a.add_argument('--candidate-prefix',type=Path,required=True);a.add_argument('--joint-prefix',type=Path,required=True);a.add_argument('--out',type=Path,required=True);o=a.parse_args()
 rraw=o.receipt.read_bytes();r=json.loads(rraw);c,C,ev=candidate(o.candidate_prefix);J=rawtree(o.joint_prefix)
 p=P/'archive-dynamic-joint-replay';prior=(p/'VERIFICATION.json').read_bytes();actual=(p/'ACTUAL-DYNAMIC-JOINT.json').read_bytes();physical=(p/'PHYSICAL-VERIFICATION.json').read_bytes()
 assert sha(prior)=='321c093cf6c2cb957d5a32db370aa6c8d4e66d6f05d6f5ab2b7e3b776f94ed53'
 assert sha(actual)=='55e2214f6ce26e661c0aa03dfa25093a66128f009ad85cf3fd1942291d4c64fe'
 assert sha(physical)=='5c3bfb135a81dce612b1ff6559c12237c546c2a1f44d1ea44e8d53a9330077a5'
 d=json.loads(prior);a=json.loads(actual);q=a['cases'][0]
 assert q['actual_sigkill'] and q['exact_native_sender_receiver_raw']and q['official_protoc_roundtrip']and len(q['events'])==146
 assert ev==[(int(x['direction']=='recv'),x['wire_hex'])for x in q['events']]
 assert len(C)==157 and {k:sha(v)for k,v in C.items()}==r['candidate_file_hashes']
 assert len(J)==156 and {k:sha(v)for k,v in J.items()}==r['joint_file_hashes'] and d['final_exact_files']==156
 for label in ('inverse','cold-inverse'):
  z=next(x for x in d['cases']if x['case']==label);assert z['state_hashes']==r['joint_file_hashes'] and z['state_files']==156 and z['actual_application_events']==146 and z['receiver_code']==0 and z['same_raw_as_first']
  assert z['joint_status']['jointGeneration']==r['joint_generation']
 assert d['actual_sigkills']==1 and d['inverse_full_typed_rows_identical']and d['inverse_selected_maps_identical']
 assert r['positive_cases']==6 and r['negative_cases']==23 and r['native_cases']==29
 assert r['complete_canonical_rows_and_selected_chain_queries_match'] and r['inverse_utxo_exact']and r['inverse_map_exact']and r['actual_stores_unchanged']
 assert [(x['utxoRemoved'],x['utxoAdded'])for x in r['history']]==[(0,0),(11,230),(230,11)]
 assert not r['actual_live_receive_claim']and not r['current_admission']and not r['active_current_write']
 result=dict(scope='cross-checked actual scope6 native146 writer capture, persisted recorded candidate146, and separate read-only cold proof',native_cold_receipt_sha256=sha(rraw),prior_actual_writer_receipt_sha256=sha(prior),prior_actual_writer_capture_sha256=sha(actual),prior_actual_writer_physical_receipt_sha256=sha(physical),recorded_raw_envelope_count=146,recorded_candidate_files=157,actual_scope6_files=156,actual_writer_cases=['inverse','cold-inverse'],all_raw_envelopes_exact_across_three_actual_native_sources=True,all_physical_hashes_exact=True,all_current_flags_false=True)
 o.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
