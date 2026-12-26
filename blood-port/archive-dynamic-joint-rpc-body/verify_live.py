#!/usr/bin/env python3
"""Reuse actual isolated original proof/downstream acquisition and physical
scope6 oracle harness, expanding only official body projection cases."""
from pathlib import Path
import sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc';sys.dont_write_bytecode=True
s=runpy.run_path(str(OLD/'verify_live.py'),run_name='prior_actual_header_chain_rpc')['s']
def rep(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
rep("Q=P/'archive-dynamic-joint-rpc';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_rpc')","Q=P/'archive-dynamic-joint-rpc-body';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_body_rpc');corpus=qr['corpus']();assert corpus==json.loads((Q/'SOURCE-BODY-ORACLE.json').read_text())")
rep("assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls","assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls;assert 'DYNAMIC ARCHIVE RPC BODY GATE missingBody=refused corruptBody=refused wrongBody=refused originalBody=verified currentAdmission=false' in ls")
rep("all_query_files_unchanged=True,query_cases=","all_query_files_unchanged=True,body_gate_missing_corrupt_wrong_refused=True,query_cases=")
rep("assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==22", "assert k==2 and len(rpc_all)==33 and sum(x['responses']for x in rpc_all)==343;assert sum(x['responses']for x in rpc_all if x['case'].startswith('body-'))==321")
rep("official_archival_rpc_cases=12,actual_official_responses=22","official_archival_rpc_cases=33,actual_official_responses=343,original_full_bodies=321,original_full_transactions=430,original_body_provenance=corpus['provenance'],actual_inverse_body_projections=3,body_gate_missing_corrupt_wrong_refused=True",2)
rep("two actual same-process archival query services","two actual same-process archival header/chain/full-body query services")
g={'__name__':'dynamic_joint_body_rpc_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(OLD/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
