#!/usr/bin/env python3
"""Same real native acquisition, physical joint verification and populated
V2 RPC/accepting-block query; independent original reference protobuf."""
from pathlib import Path
import sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc';sys.dont_write_bytecode=True
s=runpy.run_path(str(OLD/'verify_live.py'),run_name='prior_actual_query_harness')['s']
def rep(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
rep(" producer=o.run_root/'producer';consumer=",''' Q=P/'archive-dynamic-joint-rpc-populated';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_original_populated');reference=qr['source']();prepared={rev:qr['build'](rev,reference)for rev in (1,2)};table=reference[3]
 independent_oracle=json.loads((Q/'POPULATED-ORACLE.json').read_text());assert table==independent_oracle['table'] and [prepared[rev][1]for rev in (1,2)]==independent_oracle['generations']
 producer=o.run_root/'producer';consumer=''')
rep("  Q=P/'archive-dynamic-joint-rpc';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_rpc')","  assert len(prepared)==2")
rep("assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls",'''assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls
    assert f'DYNAMIC ARCHIVE POPULATED TABLE rows=320 groups={table["groups"]} accepted={table["accepted"]} inputs={table["inputs"]} pin={table["populatedTablePin"]} currentAuthority=false' in ls
    assert f'DYNAMIC ARCHIVE ACCEPTANCE TABLE rows=320 groups=936 acceptedIds=616 emptyGroups=427 pin={table["originalAcceptanceTablePin"]} currentAuthority=false' in ls''')
rep("assert sr==req and ss==res;tests=qr['cases'](rev);local=[]","assert sr==req and ss==res;tests,info=prepared[rev];local=[];tx_count=0;input_count=0;typed_errors=0;path_records=0")
rep("     local.append(query(label,requests,code,ans,path,rp,q,p,states[rev]));wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)",'''     observed=query(label,requests,code,ans,path,rp,q,p,states[rev]);local.append(observed)
     for ir in [x for x in info['results']if x['case']==label]:
      txt=observed['official_decodes'][ir['id']-1]
      if 'error' in ir:
       assert 'error {' in txt and not re.search(r'(?m)^\\s*(?:acceptedTransactions|transactions|utxoEntry) \\{',txt);typed_errors+=1;continue
      field='acceptedTransactions' if ir['method']=='V2' else 'transactions'
      count=len(re.findall(r'(?m)^\\s*'+field+r' \\{',txt));entries=len(re.findall(r'(?m)^\\s*utxoEntry \\{',txt))
      assert count==ir['acceptedIds'] and entries==ir['populatedInputs'],(label,ir['id'],count,entries)
      if ir['method']=='V2':
       paths=len(re.findall(r'(?m)^\\s*chainBlockAcceptedTransactions \\{',txt));assert paths==len(ir['added']);path_records+=paths
       removed_hashes=re.findall(r'(?m)^\\s*removedChainBlockHashes: "([0-9a-f]{64})"',txt);added_hashes=re.findall(r'(?m)^\\s*addedChainBlockHashes: "([0-9a-f]{64})"',txt)
       assert removed_hashes==[reference[0]['ids'][i]for i in ir['removed']] and added_hashes==[reference[0]['ids'][i]for i in ir['added']]
       if ir['effectiveVerbosity']>=1:assert txt.count('transactionId:')>=count
      else:assert ir['returnedIds']==ir['requestedIds']
      tx_count+=count;input_count+=entries
     wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)
    assert tx_count==sum(x['acceptedIds']for x in info['results']) and input_count==sum(x['populatedInputs']for x in info['results'])''')
rep("all_query_files_unchanged=True,query_cases=","all_query_files_unchanged=True,populated_source_pin=table['populatedTablePin'],original_acceptance_pin=table['originalAcceptanceTablePin'],ordered_populated_results=info,actual_transaction_projections=tx_count,actual_populated_input_projections=input_count,actual_chain_records=path_records,actual_typed_rpc_errors=typed_errors,current_virtual_authority=False,query_cases=")
rep("assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==22","assert k==2 and len(rpc_all)==16 and sum(x['responses']for x in rpc_all)==31 and sum(x['actual_transaction_projections']for x in result)==633 and sum(x['actual_populated_input_projections']for x in result)==313")
rep("official_archival_rpc_cases=12,actual_official_responses=22","official_archival_rpc_cases=16,actual_official_responses=31,populated_table_pin=table['populatedTablePin'],original_acceptance_pin=table['originalAcceptanceTablePin'],original_populated_inputs=296,actual_transaction_projections=633,actual_populated_input_projections=313,current_virtual_authority=False",2)
rep("two actual same-process archival query services","two actual same-process archival populated-transaction query services")
g={'__name__':'dynamic_joint_populated_rpc_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(OLD/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
