#!/usr/bin/env python3
"""Actual same-running verified archive peer consumer/state/depth/virtual ->
separate independently connected native on-demand P2P requester."""
from pathlib import Path
import argparse,json,hashlib,os,re,runpy,sys,shutil,subprocess,time,struct
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
h=runpy.run_path(str(P/'archive-live-state-rpc-loopback/verify_live.py'),run_name='prior_live_service_harness');iso=h['iso'];wait_line=h['wait_line'];envelope=h['envelope'];stop=h['stop'];listening=h['listening'];independent=h['independent'];exact_disk=h['exact_disk'];tree=h['tree'];STATE_KEYS=h['STATE_KEYS'];sha=lambda b:hashlib.sha256(b).hexdigest()
L=P/'archive-live-smt-ibd-state-loopback';V=P/'archive-live-smt-depth-virtual';C=P/'archive-complete-ibd-loopback';REC=P/'archive-one-stream-checkpoint-recovery'
def main():
 a=argparse.ArgumentParser()
 for n in ('producer','server','requester','inputs','plans','run-root','receipt','capture'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 d,whole,proof,states,*_=independent.build(C/'ACTUAL-COMPLETE-IBD.json');state=states[1];assert json.loads((REC/'oracle.json').read_text())==d
 prior=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());v=json.loads((V/'VERIFICATION.json').read_text());expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in STATE_KEYS}});assert v['archival_state']==prior['state']==expected
 depth=v['contextual_depth'];virt=v['archive_virtual'];j=json.loads((D/'FIXTURES.json').read_text());assert j['prior_actual_capture_sha256']==sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes())
 pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
 producer=o.run_root/'producer';consumer=o.run_root/'consumer';stores=o.run_root/'durable';stores.mkdir();envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
 for role in (producer,consumer):
  for n in ('archive.bin','plan.bin','headers.bin','metadata.bin'):shutil.copyfile(o.inputs/n,role/n)
 for n in ('producer-trusted.bin','producer-utxo.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin'):shutil.copyfile(o.inputs/n,producer/n)
 shutil.copyfile(o.inputs/'local-complement.bin',consumer/'local-complement.bin');pp,sp=stores/'proof',stores/'state';assert tree(pp)==tree(sp)=={}
 sl=producer/'stdout';se=producer/'stderr';cl=consumer/'stdout';ce=consumer/'stderr';s=c=None
 try:
  check();s=subprocess.Popen([str(o.producer),'11','full',*[str(producer/n)for n in ('archive.bin','plan.bin','producer-trusted.bin','producer-utxo.bin','headers.bin','metadata.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=sl.open('wb'),stderr=se.open('wb'),start_new_session=True)
  m=wait_line(s,sl,r'READY ARCHIVE SMT COMPLETE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',check);peer_port=int(m[1]);assert int(m[2])==s.pid and m[3]==prior['pins']['whole_pin'] and listening(peer_port)
  c=subprocess.Popen([str(o.server),str(peer_port),'full',*[str(consumer/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')],str(pp),str(sp),'--archive-skip-pow-only'],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=cl.open('wb'),stderr=ce.open('wb'),start_new_session=True)
  m=wait_line(c,cl,r'ARCHIVE PEER READER READY 127\.0\.0\.1 (\d+) PID (\d+) rows=116 root=([0-9a-f]{64}) proof=([0-9a-f]{64}) state=([0-9a-f]{64}) depth=([0-9a-f]{64}) archivalOnly=true currentAdmission=false',check,300);port=int(m[1]);assert int(m[2])==c.pid and m[3]==expected['state']['root'] and m[4]==expected['proofGeneration'] and m[5]==expected['state']['digest'] and m[6]==depth['rangeDepthPin'] and listening(port)
  assert s.wait(timeout=45)==0 and se.read_bytes()==ce.read_bytes()==b'';check();lines=cl.read_text().splitlines();sline=sl.read_text().splitlines()
  assert f'LIVE STATE COMMITTED SAME PID {c.pid}' in lines and any(x==f'LIVE SMT WIRE COMPLETE actual_events=459 raw_bytes=342069 smt_root={prior["pins"]["smt_root_pin"]} shortcut={prior["pins"]["shortcut_pin"]} PID {c.pid}'for x in lines)
  for label,ex in [('LIVE DEPTH ',depth),('LIVE VIRTUAL ',virt),('LIVE STATE ',expected)]:assert [json.loads(l[len(label):])for l in lines if l.startswith(label+'{')]==[ex]
  events=[];sent=[];observed=[]
  def observed_event(line,expected_count=None):
   _,direction,x=line.split(' ',2);raw=bytes.fromhex(x);f,ri,rs,b=envelope(raw);subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   e=dict(direction=direction,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex());return e,raw
  for line in lines:
   if line.startswith('EVENT '):
    e,raw=observed_event(line);events.append(e)
    if e['direction']=='send':sent.append(raw)
  for line in sline:
   if line.startswith('ACTUAL REQUEST '):_,_,i,x=line.split(' ',3);assert int(i)==len(observed);observed.append(bytes.fromhex(x))
  assert events==prior['events'] and sent==observed and len(events)==459
  assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 smt=2 chunks=5 bodies=115 rejected=false PID {s.pid}' in sline
  ph=exact_disk(pp,proof);sh=exact_disk(sp,state);print('actual same PID',c.pid,'459 + depth/virtual + durable + on-demand reader ready',flush=True)
  result=[];all_actual=[]
  for k,a in enumerate(j['cases']):
   name=a['name'];home=o.run_root/('peer-'+name);env=iso.isolated_env(home);plan=o.plans/(name+'.plan');assert sha(plan.read_bytes())==a['plan_sha256'];shutil.copyfile(plan,home/'request.plan')
   q=subprocess.Popen([str(o.requester),str(port),str(home/'request.plan')],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:
    stdout,err=q.communicate(timeout=30);assert q.returncode==0 and err==b'',(name,q.returncode,stdout[-1500:],err)
   finally:stop(q)
   ls=stdout.decode().splitlines();assert f'ONDEMAND HANDSHAKE 11 matched_pong=true PID {q.pid}' in ls and f'ONDEMAND CLOSED status={a["status"]} PID {q.pid}' in ls and q.pid not in (s.pid,c.pid)
   act=[];wire=[]
   for line in ls:
    if line.startswith('EVENT '):e,raw=observed_event(line);act.append(e);wire.append(raw)
   assert len(act)==len(a['events']) and all(all(e[z]==val for z,val in x.items()if z!='count')for e,x in zip(act,a['events'])),(name,len(act),len(a['events']))
   req=[raw for e,raw in zip(act,wire)if e['direction']=='send'];res=[raw for e,raw in zip(act,wire)if e['direction']=='recv'];rejected='true'if a['status']else'false'
   wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} pong=true rejected={rejected} idle=true requests={len(req)} responses={len(res)}',check,45)
   sr=[];ss=[]
   for line in cl.read_text().splitlines():
    if line.startswith(f'READ REQUEST {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(sr);sr.append(bytes.fromhex(x))
    if line.startswith(f'READ RESPONSE {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(ss);ss.append(bytes.fromhex(x))
   assert sr==req and ss==res and (not a['status']or res==[])
   assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
   nheaders=sum(x['count']for x in a['events']if x['direction']=='recv'and x['field']==41);nblocks=sum(1 for x in a['events']if x['direction']=='recv'and x['field']==2);ntxs=sum(x['count']for x in a['events']if x['direction']=='recv'and x['field']==2)
   row=dict(case=name,status=a['status'],requester_pid=q.pid,server_pid=c.pid,matched_pong=True,actual_requests=len(req),actual_responses=len(res),actual_header_rows=nheaders,actual_blocks=nblocks,actual_transactions=ntxs,exact_native_sender_receiver_raw=True,official_protoc_checked=True,proof_files_unchanged=len(ph),state_files_unchanged=len(sh));result.append(row);all_actual.append(dict(**row,events=act));print('actual independent native on-demand',name,'status',a['status'],'headers',nheaders,'blocks',nblocks,'all43 unchanged',flush=True)
  assert c.wait(timeout=45)==0 and ce.read_bytes()==b'' and f'ARCHIVE PEER READER CLOSED PID {c.pid} archivalOnly=true currentAdmission=false'in cl.read_text().splitlines();check();assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh
  assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])
  packed=b'KBAWHSM1'+struct.pack('<I',len(events))+b''.join(bytes([x['direction']=='recv'])+struct.pack('<I',x['wire_bytes'])+bytes.fromhex(x['wire_hex'])for x in events);assert sha(packed)==prior['pins']['packed_pin']
  capture=dict(scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer',protocol=11,same_process_wire_depth_virtual_state_and_reader=True,original_peer_pack_sha256=sha(packed),archive_identity=expected['identity'],proof_generation=expected['proofGeneration'],state_generation=expected['state']['digest'],depth_pin=depth['rangeDepthPin'],root=expected['state']['root'],cases=all_actual,current_admission=False);o.capture.write_text(json.dumps(capture,indent=2)+'\n')
  rec=dict(scope=capture['scope'],isolation=isolation,protocol=11,upstream_producer_pid=s.pid,native_receiver_state_reader_pid=c.pid,actual_upstream_events=459,actual_upstream_producer_requests_match=True,original_actual_peer_pack_sha256=sha(packed),exact_original_retained_and_virtual_gates=True,same_running_wire_depth_virtual_state_reader=True,archival_state=expected,contextual_depth=depth,archive_virtual=virt,independent_on_demand_fixture_sha256=sha((D/'FIXTURES.json').read_bytes()),actual_on_demand_capture_sha256=sha(o.capture.read_bytes()),cases=result,proof_hashes=ph,state_hashes=sh,proof_files_unchanged=8,state_files_unchanged=35,producer_binary_sha256=sha(o.producer.read_bytes()),reader_binary_sha256=sha(o.server.read_bytes()),requester_binary_sha256=sha(o.requester.read_bytes()),historical_only=True,current_admission=False,public_network=False,current_state_write=False);rec['isolation']['pid_namespace_init']=1;rec['isolation']['reverified_after_children']=True;o.receipt.write_text(json.dumps(rec,indent=2)+'\n')
 finally:stop(c);stop(s);check()
if __name__=='__main__':main()
