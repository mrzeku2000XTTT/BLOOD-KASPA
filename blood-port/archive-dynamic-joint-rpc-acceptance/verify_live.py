#!/usr/bin/env python3
"""Actual native dynamic archive proof → joint state → exact accepted-ID
RPC. Source-only publication uses actual capture SHA and private rerun."""
from pathlib import Path
import sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc';sys.dont_write_bytecode=True
s=runpy.run_path(str(OLD/'verify_live.py'),run_name='prior_actual_query_harness')['s']
def rep(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
rep(" producer=o.run_root/'producer';consumer=",''' Q=P/'archive-dynamic-joint-rpc-acceptance';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_original_acceptance');graph,table=qr['table']();prepared={rev:qr['build'](rev,(graph,table))for rev in (1,2)}
 independent_table=json.loads((Q/'ACCEPTANCE-ORACLE.json').read_text());assert dict(table,rpc=[prepared[rev][1]for rev in (1,2)])==independent_table
 producer=o.run_root/'producer';consumer=''')
rep("  Q=P/'archive-dynamic-joint-rpc';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_rpc')","  assert len(prepared)==2")
rep("assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls",'''assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls;assert 'DYNAMIC ARCHIVE RPC BODY GATE missingBody=refused corruptBody=refused wrongBody=refused originalBody=verified currentAdmission=false' in ls
    expected_table=f'DYNAMIC ARCHIVE ACCEPTANCE TABLE rows={table["rows"]} groups={table["sourceGroups"]} acceptedIds={table["acceptedIds"]} emptyGroups={table["emptySourceGroups"]} pin={table["acceptanceTablePin"]} currentAuthority=false';assert expected_table in ls''')
rep("assert sr==req and ss==res;tests=qr['cases'](rev);local=[]","assert sr==req and ss==res;tests,info=prepared[rev];local=[];actual_ids=0;actual_groups=0;actual_paths=0")
rep("     local.append(query(label,requests,code,ans,path,rp,q,p,states[rev]));wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)",'''     observed=query(label,requests,code,ans,path,rp,q,p,states[rev]);local.append(observed)
     for d in [i for i in info['pathResults']if i['case']==label]:
      txt=observed['official_decodes'][d['requestId']-1]
      def values(field):return re.findall(r'(?m)^\\s*'+field+r': "([0-9a-f]{64})"\\s*$',txt)
      assert values('removedChainBlockHashes')==d['removed'] and values('addedChainBlockHashes')==d['added']
      assert values('acceptingBlockHash')==[g['acceptingBlockHash']for g in d['accepted']]
      flat=[i for g in d['accepted']for i in g['acceptedTransactionIds']];assert values('acceptedTransactionIds')==flat
      assert len(flat)==d['acceptedIds'];actual_ids+=len(flat);actual_groups+=len(d['accepted']);actual_paths+=1
     wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)
    assert actual_paths==len(info['pathResults']) and actual_ids==sum(i['acceptedIds']for i in info['pathResults']) and actual_groups==sum(len(i['accepted'])for i in info['pathResults'])''')
rep("all_query_files_unchanged=True,query_cases=","all_query_files_unchanged=True,acceptance_table_pin=table['acceptanceTablePin'],acceptance_table_rows=table['rows'],ordered_path_results=info,actual_accepted_id_occurrences=actual_ids,actual_accepting_block_groups=actual_groups,actual_path_responses=actual_paths,actual_current_notification=False,query_cases=")
rep("assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==22","assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==17 and sum(x['actual_accepted_id_occurrences']for x in result)==896 and sum(x['actual_accepting_block_groups']for x in result)==393")
rep("official_archival_rpc_cases=12,actual_official_responses=22","official_archival_rpc_cases=12,actual_official_responses=17,original_acceptance_table_pin=table['acceptanceTablePin'],original_acceptance_rows=320,original_acceptance_groups=936,original_accepted_ids=616,actual_accepted_id_occurrences=896,actual_accepting_block_groups=393,current_notifications=False",2)
rep("two actual same-process archival query services","two actual same-process archival chain/accepted-ID query services")
g={'__name__':'dynamic_joint_acceptance_rpc_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(OLD/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
