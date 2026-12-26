#!/usr/bin/env python3
"""Actual native dynamic proof and joint state → generation-scoped stats.
Oracle separately checks official and custom protobuf; raw private only."""
from pathlib import Path
import sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc';sys.dont_write_bytecode=True
s=runpy.run_path(str(OLD/'verify_live.py'),run_name='prior_actual_query_harness')['s']
def rep(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
rep(" producer=o.run_root/'producer';consumer=",''' Q=P/'archive-dynamic-joint-rpc-stats';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_original_archive_statistics');graph=qr['topology']();prepared={rev:qr['build'](rev,graph)for rev in (1,2)}
 independent_stats=json.loads((Q/'STATS-ORACLE.json').read_text())['generations'];assert [x['statistics']for x in independent_stats]==[prepared[rev][1]for rev in (1,2)]
 producer=o.run_root/'producer';consumer=''')
rep("  Q=P/'archive-dynamic-joint-rpc';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_rpc')","  assert len(prepared)==2")
rep("texts=[qr['roundtrip']('KaspadResponse',x)for x in ans];assert t.pid not in (q.pid,c.pid,s.pid)","texts=[qr['custom_roundtrip']('ArchiveStatsResponse',x)if '/ReadStats_' in path else qr['roundtrip']('KaspadResponse',x)for x in ans];assert t.pid not in (q.pid,c.pid,s.pid)")
rep("official_exact=True,physical_files=","official_exact='/ReadStats_' not in path,archive_scoped_schema='/ReadStats_' in path,physical_files=")
rep("assert sr==req and ss==res;tests=qr['cases'](rev);local=[]","assert sr==req and ss==res;tests,info=prepared[rev];local=[]")
rep("     local.append(query(label,requests,code,ans,path,rp,q,p,states[rev]));wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)",'''     observed=query(label,requests,code,ans,path,rp,q,p,states[rev]);local.append(observed)
     if label=='official-historical-sink-and-unsupported-virtual':
      assert len(observed['official_decodes'])==4
      assert info['sink_hash'] in observed['official_decodes'][0] and str(info['sink_blue_score']) in observed['official_decodes'][1]
      assert qr['COUNT_REFUSAL'] in observed['official_decodes'][2] and qr['DAG_REFUSAL'] in observed['official_decodes'][3]
     if label.endswith('scoped-archive-stats'):
      for txt in observed['official_decodes']:
       assert 'archival_only: true' in txt and 'skip_pow: true' in txt
       assert 'current_admission_allowed: true' not in txt and 'actual_virtual_authority: true' not in txt
       for field in ('coverage_headers','coverage_complete_bodies','coverage_body_transaction_occurrences','retained_headers','retained_complete_bodies','retained_body_transaction_occurrences','selected_hashes_including_genesis','verified_checkpoint_utxo_rows','selected_prefix_accepted_id_occurrences'):
        assert f'{field}: {info[field]}' in txt,(field,txt)
     wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)''')
rep("all_query_files_unchanged=True,query_cases=","all_query_files_unchanged=True,archive_statistics=info,actual_current_virtual_authority=False,query_cases=")
rep("assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==22","assert k==2 and len(rpc_all)==14 and sum(x['responses']for x in rpc_all)==11 and sum(x['responses']for x in rpc_all if x['official_exact'])==8 and sum(x['responses']for x in rpc_all if x['archive_scoped_schema'])==3")
rep("official_archival_rpc_cases=12,actual_official_responses=22","archival_rpc_cases=14,actual_official_responses=8,actual_custom_stats_responses=3,actual_historical_sink_responses=4,actual_typed_virtual_authority_refusals=4,zero_payload_refusal_streams=10,current_virtual_authority=False",2)
rep("two actual same-process archival query services","two actual same-process generation-scoped archival stats listeners")
g={'__name__':'dynamic_joint_archive_stats_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(OLD/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
