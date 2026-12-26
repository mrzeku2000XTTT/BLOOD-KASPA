#!/usr/bin/env python3
"""Actual sparse two-peer crash/restart, original read-only archive queries
from the SAME freshly resumed and state-bound native process."""
from pathlib import Path
import sys,runpy
D=Path(__file__).resolve().parent;P=D.parent;M=P/'archive-sparse-mixed-admission';sys.dont_write_bytecode=True
s=(M/'verify_live.py').read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
rep(' children=[];archive=[];ds=None',''' qr=runpy.run_path(str(P/'archive-sparse-mixed-rpc/rpc_oracle.py'),run_name='mixed_independent_rpc')
 rpc_prepared=qr['prepare']();rpc_actual=[];rpc_public=[]
 children=[];archive=[];ds=None''')
rep('   second=subprocess.Popen([str(o.requester)',"   out=home/'resume.out';err_path=home/'resume.err';second=subprocess.Popen([str(o.requester)")
rep('stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)\n   try:stdout,err=second.communicate(timeout=180);assert second.returncode==0 and err==b\'\',(mode,second.returncode,stdout[-5000:],err)\n   finally:stop(second)', '''stdin=subprocess.DEVNULL,stdout=out.open('wb'),stderr=err_path.open('wb'),start_new_session=True)
   try:
    if mode=='full':
     st=po['generations'][1];bind=po['binding']
     m=wait_line(second,out,r'MIXED JOINT RPC READY 127\\.0\\.0\\.1 (\\d+) PID (\\d+) REV (\\d+) ROW (\\d+) ROOT ([0-9a-f]{64}) JOINT ([0-9a-f]{64}) STATE ([0-9a-f]{64}) PATH (\\S+) archiveScope=7 archivalOnly=true currentAdmission=false',check,240)
     rpcport=int(m[1]);assert int(m[2])==second.pid and int(m[3])==1 and int(m[4])==320 and m[5]==st['root']and m[6]==st['jointGeneration']and m[7]==st['stateGeneration'] and m[8]=='/blood.archive.v1.MixedChainArchive/MessageStream_'+st['jointGeneration']
     listeners([41001,41002,seed,rpcport]);before=verify_physical(joints,po,objects);assert before['file_count']==108
     joint_bytes=disk(joints);assert len(joint_bytes)==108 and disk(prefix)==files
     startlog=out.read_text().splitlines()
     assert 'MIXED RPC REOPEN wrongGeneration=refused wrongScope=refused nativeScope=7 currentAuthority=false' in startlog
     assert next(i for i,x in enumerate(startlog)if x.startswith('MIXED ARCHIVE '))<next(i for i,x in enumerate(startlog)if x.startswith('MIXED JOINT STATE '))<next(i for i,x in enumerate(startlog)if x.startswith('MIXED JOINT RPC READY '))
     assert 'DYNAMIC ARCHIVE ACCEPTANCE TABLE rows=320 groups=936 acceptedIds=616 emptyGroups=427 pin=4dd18e97dedf5a4d318fa6a5fadb8ba5d2b1d5af841d340ecdf96d1a53361633 currentAuthority=false' in startlog
     assert 'DYNAMIC ARCHIVE LANE TABLE rows=320 entries=427 one=213 two=107 pin=516d16a980f2a38de517abb91854ef7061d3fe841a4fbdfb27c99d7ef70d246c archivedFloor206=true currentAuthority=false' in startlog
     rpc_home=home/'independent-rpc';rpc_env=iso.isolated_env(rpc_home);queries,info,lrows=qr['build'](po,rpc_prepared)
     for qi,(name,req,code,want,path)in enumerate(queries,1):
      inp=rpc_home/(name+'.req');hdr=rpc_home/(name+'.hdr');rsp=rpc_home/(name+'.out');inp.write_bytes(b''.join(b'\\0'+struct.pack('>I',len(x))+x for x in req))
      t=subprocess.Popen(['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','60','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(hdr),'--output',str(rsp),f'http://127.0.0.1:{rpcport}'+path],cwd=rpc_home,env=rpc_env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
      try:u,v=t.communicate(timeout=65);assert t.returncode==0 and not u and not v,(name,t.returncode,u,v)
      finally:stop(t)
      ht=hdr.read_bytes();assert ht.startswith(b'HTTP/2 200')and re.search(rb'(?im)^grpc-status:\\s*'+str(code).encode()+rb'\\r?$',ht),(name,ht)
      raw=rsp.read_bytes();pos=0;ans=[]
      while pos<len(raw):
       assert pos+5<=len(raw) and raw[pos]==0;sz=int.from_bytes(raw[pos+1:pos+5],'big');assert sz<=524288 and pos+5+sz<=len(raw);ans.append(raw[pos+5:pos+5+sz]);pos+=5+sz
      assert ans==want,(name,len(ans),len(want),[(len(x),len(y),sha(x),sha(y))for x,y in zip(ans,want)if x!=y])
      texts=[qr['custom_roundtrip']('Response',x)if '/ReadStats_' in path else qr['roundtrip']('KaspadResponse',x) for x in ans]
      lane_results=qr['verify_actual_lane'](ans,info,lrows)if name=='lane-inclusion-noninclusion-and-refusals' else []
      assert t.pid not in (first.pid,second.pid,ds.pid,*[a['c'].pid for a in archive])
      assert disk(joints)==joint_bytes and disk(prefix)==files;disk_ok()
      wait_line(second,out,rf'MIXED JOINT RPC CONNECTION {qi} CLOSED PID {second.pid}',check,60)
      r=dict(case=name,client_pid=t.pid,native_rpc_pid=second.pid,grpc_status=code,path=path,requests=len(req),responses=len(ans),request_sha256=sha(inp.read_bytes()),response_sha256=sha(raw),response_bytes=len(raw),exact_independent_protobuf=True,physical_files_unchanged=108,record_files_unchanged=2,peer_archive_files_unchanged=86,lane_roots_verified=lane_results)
      rpc_public.append(r);rpc_actual.append(dict(r,actual_requests_hex=[x.hex()for x in req],actual_responses_hex=[x.hex()for x in ans],decodes=texts))
      print('actual scope7 mixed native archive query',name,'gRPC',code,'replies',len(ans),'exact files unchanged',flush=True)
     assert len(rpc_public)==14 and sum(x['responses']for x in rpc_public)==21 and sum(len(x['lane_roots_verified'])for x in rpc_public)==5
     assert qstat_ok(info,po)
     assert verify_physical(joints,po,objects)==before
     assert second.wait(timeout=60)==0 and f'MIXED JOINT RPC CLOSED PID {second.pid} archivalOnly=true currentAdmission=false' in out.read_text().splitlines()
     rpc_summary=dict(same_native_pid=second.pid,scope=7,exact_physical_reopen=True,queries=rpc_public,stats=info['stats'],accepted_chain_cases=info['acceptance'],populated=info['populated'],accepting_block=info['accepting_block'],lane_table=info['lane_table'],actual_lane_proofs=5,actual_lane_inclusions=sum(r['present']for q in rpc_public for r in q['lane_roots_verified']),actual_lane_noninclusions=sum(not r['present']for q in rpc_public for r in q['lane_roots_verified']),historical_current_refused=True,same_source_record_files_unchanged=True,archive_files_unchanged=True,current_authority=False)
    assert second.wait(timeout=180)==0;stdout=out.read_bytes();err=err_path.read_bytes();assert err==b'',(mode,second.returncode,stdout[-5000:],err)
   finally:stop(second)''')
rep('def main():','''def qstat_ok(info,physical):
 d=info['stats'];b=physical['binding'];return d['archive_scope']==7 and d['mixed_proof_identity']==b['mixed_identity'] and d['original_content_identity']==b['original_identity'] and d['recorded_source_digest']==b['recorded_pin'] and d['fresh_route_pin']==b['route_pin'] and d['mixed_source_receipt']==b['source_receipt'] and d['chain_source_pin']==b['source_pin'] and d['recorded_bodies']==11 and d['newly_received_bodies']==97 and d['verified_checkpoint_utxo_rows']==422 and d['selected_prefix_accepted_id_occurrences']==215 and not any(d[x]for x in ('current_admission_allowed','actual_virtual_authority','active_current_state_write_allowed','current_pruning_authority'))

def main():''')
rep("  cap=dict(summary,cases=caps,duplicate_discovery=dup);","  summary['scope']='Actual sparse mixed scope7 archival acquisition/commit and same-native-process read-only official-format RPC queries';summary['mixed_rpc']=rpc_summary;cap=dict(summary,cases=caps,duplicate_discovery=dup,actual_rpc=rpc_actual);")
sys.path.insert(0,str(M));g={'__file__':str(M/'verify_live.py'),'__name__':'independent_mixed_rpc_native_harness'};exec(compile(s,str(M/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
