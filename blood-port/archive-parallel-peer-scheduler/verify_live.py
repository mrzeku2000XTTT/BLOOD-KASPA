#!/usr/bin/env python3
"""Two independently verified native archive services, one private discovery
seed, exact cross-peer failover and refusal. No public or active state."""
from pathlib import Path
import argparse,json,hashlib,os,re,runpy,sys,shutil,subprocess,struct
from schedule_oracle import build
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
h=runpy.run_path(str(P/'archive-live-state-rpc-loopback/verify_live.py'),run_name='prior_live_service_harness');iso=h['iso'];wait_line=h['wait_line'];envelope=h['envelope'];stop=h['stop'];independent=h['independent'];exact_disk=h['exact_disk'];tree=h['tree'];STATE_KEYS=h['STATE_KEYS'];sha=lambda b:hashlib.sha256(b).hexdigest()
L=P/'archive-live-smt-ibd-state-loopback';V=P/'archive-live-smt-depth-virtual';C=P/'archive-complete-ibd-loopback';REC=P/'archive-one-stream-checkpoint-recovery'
def listeners(ports):
 exp={f'0100007F:{p:04X}'for p in ports};seen={x.split()[1]for x in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(x.split())>3 and x.split()[3]=='0A'}
 assert seen==exp and not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),(seen,exp)
def main():
 a=argparse.ArgumentParser()
 for n in ('producer','server','requester','inputs','plans','run-root','receipt','capture'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 d,whole,proof,states,*_=independent.build(C/'ACTUAL-COMPLETE-IBD.json');state=states[1];assert json.loads((REC/'oracle.json').read_text())==d
 prior=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());v=json.loads((V/'VERIFICATION.json').read_text());expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in STATE_KEYS}});assert v['archival_state']==prior['state']==expected
 depth=v['contextual_depth'];virt=v['archive_virtual'];oracle,qualification,plans=build();assert json.loads((D/'ORACLE.json').read_text())==oracle
 pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
 children=[];archive=[];ds=None
 def observed_event(line):
  _,direction,x=line.split(' ',2);raw=bytes.fromhex(x);f,ri,rs,b=envelope(raw);subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
  return dict(direction=direction,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex()),raw
 def start_pair(role,previous_ports):
  home=o.run_root/f'archive-{role}';home.mkdir();producer=home/'producer';consumer=home/'consumer';stores=home/'durable';stores.mkdir();envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
  for r in (producer,consumer):
   for n in ('archive.bin','plan.bin','headers.bin','metadata.bin'):shutil.copyfile(o.inputs/n,r/n)
  for n in ('producer-trusted.bin','producer-utxo.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin'):shutil.copyfile(o.inputs/n,producer/n)
  shutil.copyfile(o.inputs/'local-complement.bin',consumer/'local-complement.bin');pp,sp=stores/'proof',stores/'state';assert tree(pp)==tree(sp)=={}
  sl=producer/'stdout';se=producer/'stderr';cl=consumer/'stdout';ce=consumer/'stderr';check()
  s=subprocess.Popen([str(o.producer),'11','full',*[str(producer/n)for n in ('archive.bin','plan.bin','producer-trusted.bin','producer-utxo.bin','headers.bin','metadata.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=sl.open('wb'),stderr=se.open('wb'),start_new_session=True);children.append(s)
  m=wait_line(s,sl,r'READY ARCHIVE SMT COMPLETE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',check,60);peer_port=int(m[1]);assert int(m[2])==s.pid and m[3]==prior['pins']['whole_pin'];listeners(previous_ports+[peer_port])
  c=subprocess.Popen([str(o.server),str(peer_port),'full',*[str(consumer/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')],str(pp),str(sp),'--archive-skip-pow-only',f'--peer-{"a"if role==0 else "b"}'],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=cl.open('wb'),stderr=ce.open('wb'),start_new_session=True);children.append(c)
  m=wait_line(c,cl,r'ARCHIVE PEER READER READY 127\.0\.0\.1 (\d+) PID (\d+) rows=116 role=(\d+) root=([0-9a-f]{64}) proof=([0-9a-f]{64}) state=([0-9a-f]{64}) depth=([0-9a-f]{64}) archivalOnly=true currentAdmission=false',check,300);port=int(m[1]);assert port==41001+role and int(m[2])==c.pid and int(m[3])==role and m[4]==expected['state']['root'] and m[5]==expected['proofGeneration'] and m[6]==expected['state']['digest'] and m[7]==depth['rangeDepthPin']
  assert s.wait(timeout=45)==0 and se.read_bytes()==ce.read_bytes()==b'';listeners(previous_ports+[port]);check();lines=cl.read_text().splitlines();sline=sl.read_text().splitlines()
  assert f'LIVE STATE COMMITTED SAME PID {c.pid}' in lines and any(x==f'LIVE SMT WIRE COMPLETE actual_events=459 raw_bytes=342069 smt_root={prior["pins"]["smt_root_pin"]} shortcut={prior["pins"]["shortcut_pin"]} PID {c.pid}'for x in lines)
  for label,ex in [('LIVE DEPTH ',depth),('LIVE VIRTUAL ',virt),('LIVE STATE ',expected)]:assert [json.loads(l[len(label):])for l in lines if l.startswith(label+'{')]==[ex]
  events=[];sent=[];observed=[]
  for line in lines:
   if line.startswith('EVENT '):
    e,raw=observed_event(line);events.append(e)
    if e['direction']=='send':sent.append(raw)
  for line in sline:
   if line.startswith('ACTUAL REQUEST '):_,_,i,x=line.split(' ',3);assert int(i)==len(observed);observed.append(bytes.fromhex(x))
  assert events==prior['events'] and sent==observed and len(events)==459
  assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 smt=2 chunks=5 bodies=115 rejected=false PID {s.pid}'in sline
  ph=exact_disk(pp,proof);sh=exact_disk(sp,state)
  packed=b'KBAWHSM1'+struct.pack('<I',len(events))+b''.join(bytes([x['direction']=='recv'])+struct.pack('<I',x['wire_bytes'])+bytes.fromhex(x['wire_hex'])for x in events);assert sha(packed)==prior['pins']['packed_pin']
  print('independently verified native archive',role,'PID',c.pid,'same original proof/state/virtual root',flush=True)
  return dict(role=role,c=c,c_stdout=cl,c_stderr=ce,pp=pp,sp=sp,proof_hashes=ph,state_hashes=sh,summary=dict(role=role,producer_pid=s.pid,reader_pid=c.pid,port=port,events=459,exact_original_source=True,actual_producer_requests_match=True,packed=sha(packed),identity=expected['identity'],root=expected['state']['root'],proof=expected['proofGeneration'],state=expected['state']['digest'],depth=depth['rangeDepthPin'],proof_hashes=ph,state_hashes=sh))
 def disk_ok():
  for t in archive:assert exact_disk(t['pp'],proof)==t['proof_hashes']and exact_disk(t['sp'],state)==t['state_hashes']
  check()
 def compare_source(ls,t,k,actual,allowed,nonce,interrupted,complete):
  req=[bytes.fromhex(e['wire_hex'])for e in actual if e['direction']=='send'];res=[bytes.fromhex(e['wire_hex'])for e in actual if e['direction']=='recv'];role=t['role'];c=t['c'];cl=t['c_stdout']
  m=wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} role={role} pong=true challenge={nonce} interrupted={str(interrupted).lower()} rejected=(?:true|false) idle=true requests=(\d+) responses=(\d+)',check,60)
  sr=[];ss=[]
  for line in cl.read_text().splitlines():
   if line.startswith(f'READ REQUEST {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(sr);sr.append(bytes.fromhex(x))
   if line.startswith(f'READ RESPONSE {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(ss);ss.append(bytes.fromhex(x))
  exp_req=[bytes.fromhex(e['wire_hex'])for e in allowed if e['direction']=='send'];exp_res=[bytes.fromhex(e['wire_hex'])for e in allowed if e['direction']=='recv']
  assert int(m[1])==len(sr)and int(m[2])==len(ss)and req==sr==exp_req and ss==exp_res[:len(ss)] and res==ss[:len(res)],(role,k,len(req),len(res),len(sr),len(ss),len(exp_req),len(exp_res))
  if complete:assert len(ss)==len(res)==len(exp_res)
  for w in ss:subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=w)
  disk_ok();return dict(role=role,reader_pid=c.pid,port=41001+role,nonce=nonce,actual_requests=len(sr),actual_sender_responses=len(ss),actual_client_consumed=len(res),unconsumed_sender_responses=len(ss)-len(res),sender_received_requests_equal=True,client_consumed_exact_sender_prefix=True,independent_protoc_checked=True,interrupted=interrupted,events=actual)
 try:
  archive.append(start_pair(0,[]));archive.append(start_pair(1,[41001]));assert archive[0]['proof_hashes']==archive[1]['proof_hashes']and archive[0]['state_hashes']==archive[1]['state_hashes'];listeners([41001,41002])
  loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==oracle['source_sha'];results=[];caps=[]
  duplicate_home=o.run_root/'duplicate-endpoint';denv=iso.isolated_env(duplicate_home);shutil.copyfile(loc,duplicate_home/'local-prefix.bin')
  q=subprocess.run([str(o.requester),'41001','41001',str(duplicate_home/'local-prefix.bin'),'full','--archive-candidate-only'],cwd=duplicate_home,env=denv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
  assert q.returncode==3 and q.stdout==q.stderr==b'';disk_ok();listeners([41001,41002])
  for k,plan in enumerate(plans):
   mode=plan['mode'];home=o.run_root/('peer-'+mode);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin')
   proc=subprocess.Popen([str(o.requester),'41001','41002',str(home/'local-prefix.bin'),mode,'--archive-candidate-only'],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:stdout,err=proc.communicate(timeout=180);assert proc.returncode==0 and err==b'',(mode,proc.returncode,stdout[-5000:],err)
   finally:stop(proc)
   ls=stdout.decode().splitlines();qevents=[[],[]];sched=[];transitions=[];peer=None
   for line in ls:
    if line.startswith('PAIR QUALIFY source='):peer=int(line.split('=')[-1])
    if line.startswith('EVENT '):assert peer in (0,1);e,_=observed_event(line);e['peer']=peer;qevents[peer].append(e)
    if line.startswith('SCHED EVENT '):_,_,p,d,w=line.split(' ',4);e,_=observed_event('EVENT '+d+' '+w);e['peer']=int(p);sched.append(e)
    if line.startswith(('SCHED ISSUE ','SCHED COMPLETE ','SCHED RETIRE ','SCHED REFUSE ')):transitions.append(line)
   assert qevents==qualification,(mode,'qualification differs');assert sched==plan['events'],(mode,'schedule wire differs',len(sched),len(plan['events']));assert transitions==plan['transition_logs'],(mode,'transition differs',transitions,plan['transition_logs'])
   for p in range(2):assert f'PAIR QUALIFIED source={p} id={("e8"if p==0 else"e9")*16} nonce={(594 if p==0 else 694)+k} graph={oracle["expected"]["graph"]} currentAdmission=false PID {proc.pid}'in ls
   if plan['complete']:
    expected_summary=f'PAIR ACQUIRED bodies=108 transactions=216 routes={plan["route_count"]} retries={1 if mode=="retry"else 0} peakOutstanding=2 graph={oracle["expected"]["graph"]} body={oracle["expected"]["body"]} routePin={plan["route_pin"]} currentAdmission=false stateApplied=false PID {proc.pid}'
    assert expected_summary in ls
   else:assert f'PAIR REFUSED mode={mode} reason={plan["error"]} accepted={plan["accepted"]} ordered={plan["ordered"]} candidate=false currentAdmission=false PID {proc.pid}'in ls and not any(x.startswith('PAIR ACQUIRED ')for x in ls)
   attempts=[]
   for p in range(2):
    actual=qevents[p]+[e for e in sched if e['peer']==p];allowed=qualification[p]+plan['server'][p]
    attempts.append(compare_source(ls,archive[p],k,actual,allowed,(594 if p==0 else 694)+k,mode=='retry'and p==0,plan['complete']))
   assert sha((home/'local-prefix.bin').read_bytes())==oracle['source_sha'];disk_ok();row=dict(case=mode,requester_pid=proc.pid,independent_qualified_sources=2,concurrently_outstanding=2,ordered_received=plan['ordered'],accepted_unique=plan['accepted'],complete=plan['complete'],error=plan['error'],route_pin=plan['route_pin'],route_count=plan['route_count'],retired_tickets=plan['retired_tickets'],transitions=transitions,current_admission=False,archival_state_applied=False,attempts=[{n:v for n,v in a.items()if n!='events'}for a in attempts]);results.append(row);caps.append(dict(row,attempts=attempts,actual_scheduled_events=sched));print('actual concurrent native pair',mode,'accepted',plan['accepted'],'ordered',plan['ordered'],'86 original files exact',flush=True)
  for t in archive:assert t['c'].wait(timeout=45)==0 and t['c_stderr'].read_bytes()==b'' and f'ARCHIVE PEER READER CLOSED PID {t["c"].pid} archivalOnly=true currentAdmission=false'in t['c_stdout'].read_text().splitlines()
  disk_ok();listeners([])
  summary=dict(scope='Actual independently verified archive two-source concurrently outstanding route/body scheduling, ordered completion, bounded suffix retry, exact refusal, no current/public authority',isolation=isolation,archive_peers=[t['summary']for t in archive],same_exact_original_state=True,archive_connections=10,duplicate_endpoint_refusal_before_dial=True,original_archival_state=expected,contextual_depth=depth,archive_virtual=virt,independent_oracle_sha256=sha((D/'ORACLE.json').read_bytes()),producer_binary_sha256=sha(o.producer.read_bytes()),archive_reader_binary_sha256=sha(o.server.read_bytes()),requester_binary_sha256=sha(o.requester.read_bytes()),cases=results,current_admission=False,archive_state_applied=False,public_network=False)
  cap=dict(summary,cases=caps);o.capture.write_text(json.dumps(cap,indent=2)+'\n');summary.update(withheld_local_capture_sha256=sha(o.capture.read_bytes()),withheld_local_capture_published=False);o.receipt.write_text(json.dumps(summary,indent=2)+'\n')
 finally:
  for c in reversed(children):stop(c)
  check()
if __name__=='__main__':main()
