#!/usr/bin/env python3
"""Actual native scope6 discovery, validated joint state, archive GetBlocks.
Independent continuation requests reconstructed from prior actual reply."""
from pathlib import Path
import sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc';sys.dont_write_bytecode=True
s=runpy.run_path(str(OLD/'verify_live.py'),run_name='prior_actual_query_harness')['s']
def rep(a,b,n=1):
 global s
 assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
# Compute independent exact official request/response witness outside native
# role execution; avoid idle transport deadline during oracle generation.
rep(" producer=o.run_root/'producer';consumer=",''' Q=P/'archive-dynamic-joint-rpc-range';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_original_bounded_range')
 prepared={rev:qr['build'](rev)for rev in (1,2)};doc=json.loads((Q/'RANGE-ORACLE.json').read_text());assert [prepared[rev][1]for rev in (1,2)]==doc['generations']
 producer=o.run_root/'producer';consumer=''')
rep("  Q=P/'archive-dynamic-joint-rpc';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_rpc')","  assert len(prepared)==2")
rep("assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls","assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls;assert 'DYNAMIC ARCHIVE RPC BODY GATE missingBody=refused corruptBody=refused wrongBody=refused originalBody=verified currentAdmission=false' in ls")
rep("assert sr==req and ss==res;tests=qr['cases'](rev);local=[]","""assert sr==req and ss==res;tests,info=prepared[rev];local=[];actual_coverage=[];last=None;page_index=0
    assert f'DYNAMIC ARCHIVE GETBLOCKS COVERAGE sinkRow={info["tip"]} prefixRows={info["coverageRows"]} coverageTips={len(info["coverageTips"])} anticoneRows={len(info["anticone"])} mergeBudget=65 currentVirtualAuthority=false' in ls
    def reply_hashes(case):return re.findall(r'(?m)^\\s*blockHashes: "([0-9a-f]{64})"\\s*$',case['official_decodes'][0])
""")
rep("     local.append(query(label,requests,code,ans,path,rp,q,p,states[rev]));wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)",'''     if label.startswith('page-'):
      page=info['pages'][page_index];assert label==page['name']
      if page_index:
       assert last==page['lowHash'];actual=qr['get_request'](1,last,page['includeBlocks'],page['includeTransactions']);assert requests==[actual];requests=[actual]
      else:assert page['low']==0
      observed=query(label,requests,code,ans,path,rp,q,p,states[rev]);actual_hashes=reply_hashes(observed);assert actual_hashes==page['hashes']
      if page_index:assert actual_hashes[0]==last
      actual_coverage.extend(actual_hashes if page_index==0 else actual_hashes[1:])
      if page['terminal']:
       assert page['highestHash']==info['tipHash'] and actual_hashes[-1-len(page['tail'])]==info['tipHash'];last=None
      else:
       assert not page['tail'] and actual_hashes[-1]==page['highestHash'];last=actual_hashes[-1]
      page_index+=1;local.append(observed)
     else:local.append(query(label,requests,code,ans,path,rp,q,p,states[rev]))
     wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)
    assert page_index==len(info['pages']) and last is None and len(actual_coverage)==info['coverageRows']==len(set(actual_coverage))
    assert set(actual_coverage)=={h for page in info['pages']for h in page['hashes']}''')
rep("all_query_files_unchanged=True,query_cases=","all_query_files_unchanged=True,range_coverage=info,actual_continuation_from_previous_observed_reply=True,actual_original_prefix_hash_coverage=len(actual_coverage),actual_current_virtual_parent_authority=False,query_cases=")
rep("assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==22","assert k==2 and len(rpc_all)==19 and sum(x['responses']for x in rpc_all)==16")
rep("official_archival_rpc_cases=12,actual_official_responses=22","official_archival_rpc_cases=19,actual_official_responses=16,actual_getblocks_complete_prefixes=[321,212],actual_observed_page_continuations=True,actual_current_virtual_parent_authority=False",2)
rep("two actual same-process archival query services","two actual same-process scoped archival GetBlocks page services")
g={'__name__':'dynamic_joint_range_rpc_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(OLD/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
