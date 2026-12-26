#!/usr/bin/env python3
"""Actual same running archive peer consumer -> state -> native local RPC.
The independent query oracle and expected source never enter the server."""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess,sys,time,runpy,struct
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
L=P/'archive-live-smt-ibd-state-loopback';R=P/'archive-live-state-reader';C=P/'archive-complete-ibd-loopback';REC=P/'archive-one-stream-checkpoint-recovery'
old=runpy.run_path(str(L/'verify_live.py'),run_name='prior_exact_smt');iso=old['iso'];envelope=old['envelope'];stop=old['stop'];listening=old['listening'];independent=old['independent'];tree=old['tree'];exact_disk=old['exact_disk'];STATE_KEYS=old['STATE_KEYS']
ro=runpy.run_path(str(R/'verify_reader.py'),run_name='prior_exact_reader');native_row,physical_key,row_preimage,tape,lookup,page=[ro[k]for k in ('native_row','physical_key','row_preimage','query_tape','lookup','page')];sha=lambda a:hashlib.sha256(a).hexdigest()
PATH='/blood.archive.v1.StateArchive/QueryBatch'
def wait_line(proc,path,pattern,check,timeout=240):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  check();s=path.read_text(errors='replace')
  for l in s.splitlines():
   m=re.fullmatch(pattern,l)
   if m:return m
  if proc.poll() is not None:raise RuntimeError('native child stopped before marker: '+s[-3000:])
  time.sleep(.1)
 raise TimeoutError(pattern)
def frames(raw):
 out=[];p=0
 while p<len(raw):
  assert len(raw)-p>=5 and raw[p]==0;n=int.from_bytes(raw[p+1:p+5],'big');assert n<=524288 and p+5+n<=len(raw);out.append(raw[p+5:p+5+n]);p+=5+n
 return out
def grpc_query(home,env,port,name,req,status,want,path=PATH):
 inp=home/(name+'.req');hdr=home/(name+'.hdr');out=home/(name+'.out');inp.write_bytes(b''.join(b'\0'+struct.pack('>I',len(x))+x for x in req))
 p=subprocess.Popen(['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','20','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(hdr),'--output',str(out),f'http://127.0.0.1:{port}'+path],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  a,b=p.communicate(timeout=24);assert p.returncode==0 and not a and not b,(name,p.returncode,a,b)
 finally:
  if p.poll()is None:p.kill();p.wait(timeout=3)
 headers=hdr.read_bytes();assert headers.startswith(b'HTTP/2 200') and re.search(rb'(?im)^grpc-status:\s*'+str(status).encode()+rb'\r?$',headers),(name,headers)
 raw=out.read_bytes();ans=frames(raw)
 if want is None:assert ans==[],(name,len(ans))
 else:
  assert len(ans)==1
  found=[json.loads(l)for l in ans[0].splitlines()];assert found==want,[(x.get('kind'),y.get('kind'))for x,y in zip(found,want)if x!=y]
  assert all(x['archivalOnly'] and not x['currentAdmissionAllowed'] and not x['currentSpendabilityKnown'] for x in found)
 return dict(case=name,client_pid=p.pid,path=path,status=status,request_count=len(req),response_count=len(ans),result_records=0 if want is None else len(want),request_wire_sha256=sha(inp.read_bytes()),response_wire_sha256=sha(raw),response_bytes=len(raw)),ans

def main():
 a=argparse.ArgumentParser()
 for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 d,whole,physical_proof,states,*_=independent.build(C/'ACTUAL-COMPLETE-IBD.json');physical_state=states[1];assert json.loads((REC/'oracle.json').read_text())==d
 expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k] for k in STATE_KEYS}})
 j=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());assert j['state']==expected
 sr=json.loads((P/'historical-transaction-replay-later/source-receipt.json').read_text())['Custom450']['steps']['320'];rows=sorted([native_row(r)for r in sr['rows']],key=physical_key);assert len(rows)==422==sr['row_count'] and len(set(physical_key(r)for r in rows))==422
 sd=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='original_muhash');assert sd['muhash']([row_preimage(r)for r in rows])==sr['root']==expected['state']['verifiedDiskRoot']
 ctx=dict(identity=expected['identity'],proofGeneration=expected['proofGeneration'],stateGeneration=expected['state']['digest'],row=320,revision=1,blockId=expected['state']['id'],root=expected['state']['root'],sequence=expected['state']['sequence'],totalRows=422,archivalOnly=True,currentAdmissionAllowed=False,currentSpendabilityKnown=False)
 pg,sg=ctx['proofGeneration'],ctx['stateGeneration'];status=dict(kind='status',**ctx,bodyReceipt=expected['bodyReceipt'],wholePin=expected['wholePin'],checkpointPin=expected['state']['checkpointPin'])
 bykey={(r['transactionId'],r['index']):r for r in rows};dup=next((x,y)for x,y in zip(rows,rows[1:])if x['transactionId']==y['transactionId']);ids=[(x['transactionId'],x['index'])for x in (rows[0],rows[-1],rows[211],*dup)]+[(dup[0]['transactionId'],0xffffffff),('ff'*32,0)];assert bykey.get(ids[-2])is None and bykey.get(ids[-1])is None
 qs=[b'\1'];want=[status]
 for id,index in ids:qs.append(lookup(id,index));want.append(dict(kind='lookup',**ctx,requestedTransactionId=id,requestedIndex=index,entry=bykey.get((id,index))))
 start=len(qs);boundary=next(i for i in range(1,422)if physical_key(rows[i])[0]>>4!=physical_key(rows[i-1])[0]>>4)
 for off,lim in [(0,128),(128,128),(256,128),(384,128),(422,1),(boundary-1,3)]:
  qs.append(page(off,lim));v=rows[off:off+lim];end=off+len(v);want.append(dict(kind='page',**ctx,offset=off,returned=len(v),nextOffset=None if end==422 else end,entries=v))
 full=tape(pg,sg,qs);one=tape(pg,sg,[b'\1']);assert len(want)==14
 producer=o.run_root/'producer';consumer=o.run_root/'consumer';rpc=o.run_root/'rpc';stores=o.run_root/'durable';stores.mkdir()
 envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer);envr=iso.isolated_env(rpc)
 for role in (producer,consumer):
  for n in ('archive.bin','plan.bin','headers.bin','metadata.bin'):shutil.copyfile(o.inputs/n,role/n)
 for n in ('producer-trusted.bin','producer-utxo.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin'):shutil.copyfile(o.inputs/n,producer/n)
 shutil.copyfile(o.inputs/'local-complement.bin',consumer/'local-complement.bin');pp,sp=stores/'proof',stores/'state';assert tree(pp)==tree(sp)=={}
 sl=producer/'stdout';se=producer/'stderr';cl=consumer/'stdout';ce=consumer/'stderr';s=c=None
 try:
  check();s=subprocess.Popen([str(o.server),'11','full',*[str(producer/n)for n in ('archive.bin','plan.bin','producer-trusted.bin','producer-utxo.bin','headers.bin','metadata.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=sl.open('wb'),stderr=se.open('wb'),start_new_session=True)
  m=wait_line(s,sl,r'READY ARCHIVE SMT COMPLETE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',check);peer_port=int(m[1]);assert int(m[2])==s.pid and m[3]==j['pins']['whole_pin'] and listening(peer_port)
  c=subprocess.Popen([str(o.client),str(peer_port),'full',*[str(consumer/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')],str(pp),str(sp),'--archive-skip-pow-only'],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=cl.open('wb'),stderr=ce.open('wb'),start_new_session=True)
  m=wait_line(c,cl,r'ARCHIVE STATE RPC READY 127\.0\.0\.1 (\d+) PID (\d+) ROW 320 COUNT 422 ROOT ([0-9a-f]{64}) PROOF ([0-9a-f]{64}) STATE ([0-9a-f]{64}) historicalOnly=true currentAdmission=false',check,300);port=int(m[1]);assert int(m[2])==c.pid and m[3]==ctx['root'] and m[4]==pg and m[5]==sg and listening(port)
  assert s.wait(timeout=45)==0 and se.read_bytes()==b'' and ce.read_bytes()==b'';check()
  lines=cl.read_text().splitlines();sline=sl.read_text().splitlines();assert f'LIVE STATE COMMITTED SAME PID {c.pid}' in lines and any(x==f'LIVE SMT WIRE COMPLETE actual_events=459 raw_bytes=342069 smt_root={j["pins"]["smt_root_pin"]} shortcut={j["pins"]["shortcut_pin"]} PID {c.pid}'for x in lines)
  assert [json.loads(x[len('LIVE STATE '):])for x in lines if x.startswith('LIVE STATE {')]==[expected]
  pro=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert pro
  events=[];sends=[];observed=[]
  for line in lines:
   if not line.startswith('EVENT '):continue
   _,direction,h=line.split(' ',2);raw=bytes.fromhex(h);f,ri,rs,b=envelope(raw)
   subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   events.append(dict(direction=direction,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex()))
   if direction=='send':sends.append(raw)
  for line in sline:
   if line.startswith('ACTUAL REQUEST '):_,_,n,x=line.split(' ',3);assert int(n)==len(observed);observed.append(bytes.fromhex(x))
  assert events==j['events'] and sends==observed and len(events)==459
  assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 smt=2 chunks=5 bodies=115 rejected=false PID {s.pid}' in sline
  ph=exact_disk(pp,physical_proof);sh=exact_disk(sp,physical_state)
  print('actual same native 459 peer+state+RPC ready PID',c.pid,'exact 43 files',flush=True)
  tests=[('all422',[full],0,want,PATH),('status',[one],0,[status],PATH),('wrong-proof',[tape('11'*32,sg,[b'\1'])],9,None,PATH),('wrong-state',[tape(pg,'22'*32,[b'\1'])],9,None,PATH),('atomic-invalid-page',[tape(pg,sg,[b'\1',page(423,1)])],3,None,PATH),('malformed',[full[:-1]],3,None,PATH),('duplicate-message',[one,one],3,None,PATH),('current-official-path',[one],12,None,'/protowire.RPC/MessageStream')]
  cases=[];allraw=None
  for n,(label,req,code,ans,path)in enumerate(tests,1):
   x,data=grpc_query(rpc,envr,port,label,req,code,ans,path);assert x['client_pid'] not in (c.pid,s.pid);x['server_pid']=c.pid;x['proof_files_unchanged']=len(exact_disk(pp,physical_proof));x['state_files_unchanged']=len(exact_disk(sp,physical_state));cases.append(x)
   wait_line(c,cl,rf'ARCHIVE STATE RPC CONNECTION {n} CLOSED PID {c.pid}',check,40)
   if n==1:
    allraw=data[0];f=[json.loads(x)for x in allraw.splitlines()];allrows=[z for q in f[start:start+4]for z in q['entries']];assert allrows==rows and sd['muhash']([row_preimage(r)for r in allrows])==ctx['root'];print('actual curl RPC 14 results, all422 exact archive rows and MuHash',flush=True)
   print('actual isolated archive RPC',label,'gRPC',code,'all43 unchanged',flush=True)
  assert c.wait(timeout=45)==0 and ce.read_bytes()==b'' and f'ARCHIVE STATE RPC CLOSED PID {c.pid} historicalOnly=true currentAdmission=false' in cl.read_text().splitlines();check()
  assert exact_disk(pp,physical_proof)==ph and exact_disk(sp,physical_state)==sh and allraw is not None
  o.capture.write_bytes(allraw)
  # The exact positive prior wire capture matched every actual event again;
  # no duplicate full previous capture needed. Commit actual event bytes pin.
  packed=b'KBAWHSM1'+struct.pack('<I',len(events))+b''.join(bytes([x['direction']=='recv'])+struct.pack('<I',x['wire_bytes'])+bytes.fromhex(x['wire_hex'])for x in events);assert sha(packed)==j['pins']['packed_pin']
  result=dict(scope='Actual SAME native process receives 459 original reconstructed historical messages, validates+durably applies archive and serves exact local historical state RPC. No current node/authority or original historical peer capture.',isolation=isolation,protocol=11,producer_pid=s.pid,native_consumer_rpc_pid=c.pid,one_native_bidi_peer_stream=True,actual_peer_events=459,exact_actual_producer_requests_match=True,independent_original_protoc_decoded_each_peer_event=True,actual_peer_pack_sha256=sha(packed),prior_actual_full_capture_sha256=sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes()),same_process_wire_state_rpc=True,actual_historical_rows=422,verified_root=ctx['root'],verified_sequence=ctx['sequence'],actual_rpc_jsonl_sha256=sha(allraw),independent_original_row_preimage_sha256=sha(b''.join(row_preimage(r)for r in rows)),proof_hashes=ph,state_hashes=sh,proof_files_unchanged=8,state_files_unchanged=35,rpc_cases=cases,historical_only=True,current_admission=False,current_spendability_known=False,current_balance_available=False,public_network=False,active_current_state_write_allowed=False,server_binary_sha256=sha(o.server.read_bytes()),service_binary_sha256=sha(o.client.read_bytes()))
  result['isolation']['pid_namespace_init']=1;result['isolation']['reverified_after_children']=True;o.receipt.write_text(json.dumps(result,indent=2)+'\n')
 finally:stop(c);stop(s);check()
if __name__=='__main__':main()
