#!/usr/bin/env python3
"""Real isolated Blood native original acquisition and scope6 joint state,
then native-generated KIP21 proof RPC for all scoped selected rows."""
from pathlib import Path
import sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc';sys.dont_write_bytecode=True
s=runpy.run_path(str(OLD/'verify_live.py'),run_name='prior_actual_query_harness')['s']
def rep(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
rep(" producer=o.run_root/'producer';consumer=",''' Q=P/'archive-dynamic-joint-rpc-lane-proof';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_original_lane_proof');lane_data=qr['source']();prepared={rev:qr['build'](rev,lane_data)for rev in (1,2)};table=lane_data[2]
 independent_oracle=json.loads((Q/'LANE-ORACLE.json').read_text());assert table==independent_oracle['table'] and [prepared[rev][1]for rev in (1,2)]==independent_oracle['generations']
 rust=json.loads((Q/'RUST-REFERENCE.json').read_text());assert rust['all_exact'] and rust['vector_count']==182 and rust['actual_rust_output_sha256']==rust['independent_expected_sha256']
 producer=o.run_root/'producer';consumer=''')
rep("  Q=P/'archive-dynamic-joint-rpc';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_rpc')","  assert len(prepared)==2")
rep("assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls",'''assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls
    assert f'DYNAMIC ARCHIVE LANE TABLE rows=320 entries={table["entries"]} one={table["one"]} two={table["two"]} pin={table["tablePin"]} archivedFloor206=true currentAuthority=false' in ls''')
rep("assert sr==req and ss==res;tests=qr['cases'](rev);local=[]","assert sr==req and ss==res;tests,info,vectors=prepared[rev];local=[];results=[];errors=0")
rep("     local.append(query(label,requests,code,ans,path,rp,q,p,states[rev]));wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)",'''     observed=query(label,requests,code,ans,path,rp,q,p,states[rev]);local.append(observed)
     for ir in [x for x in info['proofs']if x['case']==label]:
      raw=bytes.fromhex(observed['actual_responses_hex'][ir['id']-1]);r0=qr['actual_proof'](raw,ir,lane_data[1]);results.append(r0)
     if label=='archive-lane-explicit-refusals':
      assert len(observed['official_decodes'])==len(info['typedErrors'])
      for no,txt in zip(info['typedErrors'],observed['official_decodes']):
       assert no['error'] in txt and 'smtProof:' not in txt;errors+=1
     wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)
    assert len(results)==len(info['proofs']) and errors==len(info['typedErrors'])''')
rep("all_query_files_unchanged=True,query_cases=","all_query_files_unchanged=True,original_lane_table_pin=table['tablePin'],selected_floor_rows=info['selectedAtOrAfterArchiveFloor'],actual_proof_results=results,actual_inclusion=sum(x['present']for x in results),actual_non_inclusion=sum(not x['present']for x in results),actual_proofs=len(results),actual_typed_errors=errors,current_pruning_authority=False,query_cases=")
rep("assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==22","assert k==2 and len(rpc_all)==21 and sum(x['responses']for x in rpc_all)==186 and sum(x['actual_proofs']for x in result)==176 and sum(x['actual_inclusion']for x in result)==83 and sum(x['actual_non_inclusion']for x in result)==93")
rep("official_archival_rpc_cases=12,actual_official_responses=22","official_archival_rpc_cases=21,actual_official_responses=186,actual_generated_lane_proofs=176,actual_inclusion=83,actual_non_inclusion=93,original_lane_table_pin=table['tablePin'],original_lane_rows=320,original_active_lane_entries=427,compiled_original_proof_vectors=rust['vector_count'],current_pruning_authority=False",2)
rep("two actual same-process archival query services","two actual same-process archive-only native KIP21 lane proof RPC services")
g={'__name__':'dynamic_joint_archive_lane_rpc_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(OLD/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
