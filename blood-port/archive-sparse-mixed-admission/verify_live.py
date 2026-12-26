#!/usr/bin/env python3
"""Two independently verified native archive services, one private discovery
seed, exact cross-peer failover and refusal. No public or active state."""
from pathlib import Path
import argparse,json,hashlib,os,re,runpy,sys,shutil,subprocess,struct
from physical_oracle import build as physical_build,verify_physical
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
S=P/'archive-sparse-peer-restart';sparse=runpy.run_path(str(S/'sparse_oracle.py'),run_name='prior_sparse_independent');build=sparse['build'];pack_object=sparse['pack_object'];pointer=sparse['pointer'];route_pin=sparse['route_pin']
h=runpy.run_path(str(P/'archive-live-state-rpc-loopback/verify_live.py'),run_name='prior_live_service_harness');iso=h['iso'];wait_line=h['wait_line'];envelope=h['envelope'];stop=h['stop'];independent=h['independent'];exact_disk=h['exact_disk'];tree=h['tree'];STATE_KEYS=h['STATE_KEYS'];sha=lambda b:hashlib.sha256(b).hexdigest()
L=P/'archive-live-smt-ibd-state-loopback';V=P/'archive-live-smt-depth-virtual';C=P/'archive-complete-ibd-loopback';REC=P/'archive-one-stream-checkpoint-recovery'
def listeners(ports):
 exp={f'0100007F:{p:04X}'for p in ports};seen={x.split()[1]for x in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(x.split())>3 and x.split()[3]=='0A'}
 assert seen==exp and not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),(seen,exp)
def main():
 a=argparse.ArgumentParser()
 for n in ('producer','server','requester','discovery','inputs','plans','supplement','run-root','receipt','capture'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 d,whole,proof,states,*_=independent.build(C/'ACTUAL-COMPLETE-IBD.json');state=states[1];assert json.loads((REC/'oracle.json').read_text())==d
 prior=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());v=json.loads((V/'VERIFICATION.json').read_text());expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in STATE_KEYS}});assert v['archival_state']==prior['state']==expected
 depth=v['contextual_depth'];virt=v['archive_virtual'];oracle,qualification,seed_events,plans,addr,env_wire,seed_allowed,parse=build();assert json.loads((S/'ORACLE.json').read_text())==oracle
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
  archive.append(start_pair(0,[]));archive.append(start_pair(1,[41001]));assert archive[0]['proof_hashes']==archive[1]['proof_hashes']and archive[0]['state_hashes']==archive[1]['state_hashes']
  dseed=o.run_root/'discovery';denv=iso.isolated_env(dseed);dl=dseed/'stdout';de=dseed/'stderr'
  ds=subprocess.Popen([str(o.discovery),'41001','41002'],cwd=dseed,env=denv,stdin=subprocess.DEVNULL,stdout=dl.open('wb'),stderr=de.open('wb'),start_new_session=True);children.append(ds)
  m=wait_line(ds,dl,r'DISCOVERY SEED READY 127\.0\.0\.1 (\d+) targets=41001,41002 PID (\d+) labOnly=true',check,45);seed=int(m[1]);assert int(m[2])==ds.pid and seed not in (41001,41002);listeners([41001,41002,seed])
  loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==oracle['source_sha'];results=[];caps=[];negatives=[];di=0;marker='--archive-candidate-only';response=bytes.fromhex(addr['distinct_discovery_events'][-1]['wire_hex'])
  ad=json.loads((P/'archive-dynamic-admission/FIXTURES.json').read_text());comp=o.supplement.read_bytes();assert sha(comp)==ad['supplement_sha256'] and len(comp)==11219
  prior_dynamic=json.loads((P/'archive-live-dynamic-receiver/FIXTURES.json').read_text());remote=[bytes.fromhex(e['wire_hex'])for e in prior_dynamic['cases'][0]['events']if e['field']==2];assert len(remote)==108
  for w in remote:
   b=parse(w)[-1]
   assert w not in comp and w.hex().encode()not in comp and b not in comp and b.hex().encode()not in comp
  physical_receipts=[]
  def disk(prefix):return {p.name[len(prefix.name)+1:]:p.read_bytes()for p in sorted(prefix.parent.glob(prefix.name+'-*'))if p.is_file()}
  def physical(raw):
   d=sha(raw);return d,{'sparse-active':pointer(d),'sparse-object-'+d:raw}
  def summary_attempt(x):return {k:v for k,v in x.items()if k!='events'}
  def discovery(ls,idx,pid,proto,dup=False):
   assert f'DISCOVERY HANDSHAKE protocol={proto} nonce={750+idx} remote=11 metadataOnly=true PID {pid}'in ls;ev=[];wire=[]
   for line in ls:
    if line.startswith('DISCOVERY EVENT '):e,w=observed_event(line[len('DISCOVERY '):]);ev.append(e);wire.append(w)
   want=addr['duplicate_discovery_events']if dup else addr['distinct_discovery_events'];assert len(ev)==4 and all(all(e[k]==v for k,v in x.items())for e,x in zip(ev,want))
   wait_line(ds,dl,rf'DISCOVERY SEED CLOSED {idx} protocol={proto} nonce={750+idx} clientAdvertised=0 PID {ds.pid}',check,60);seen=[]
   for line in dl.read_text().splitlines():
    if line.startswith(f'DISCOVERY SERVER EVENT {idx} '):_,_,_,_,i,direction,x=line.split(' ',6);assert int(i)==len(seen);seen.append((direction,bytes.fromhex(x)))
   assert seen==[('send'if e['direction']=='recv'else'recv',w)for e,w in zip(ev,wire)];disk_ok();return dict(nonce=750+idx,protocol=proto,process_pid=pid,response_pin=sha(wire[-1]),sender_receiver_exact=True,metadata_authority=False,events=ev)
  for case,plan in enumerate(plans):
   mode=plan['mode'];k=case*2;home=o.run_root/('peer-'+mode);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin');local=home/'local-prefix.bin';prefix=home/'record';sl=home/'seed.out';se=home/'seed.err';old_nonces=[594+k,694+k];raw=pack_object(oracle,seed,750+di,old_nonces,response,seed_events);pin,files=physical(raw)
   first=subprocess.Popen([str(o.requester),'seed-hold',str(seed),'10',str(local),str(prefix),marker],cwd=home,env=env,stdin=subprocess.PIPE,stdout=sl.open('wb'),stderr=se.open('wb'),start_new_session=True)
   try:
    expected_seed=f'SPARSE COMMITTED digest={pin} events=61 retained=11 ordered=3 tx=22 oldRoute=802 oldNext=3 oldEnd=8 active=1 currentAdmission=false PID {first.pid}'
    wait_line(first,sl,re.escape(expected_seed),check,180);assert first.poll()is None and disk(prefix)==files;first.kill();assert first.wait(timeout=20)==-9
   finally:stop(first)
   ls=sl.read_text().splitlines();assert se.read_bytes()==b'' and expected_seed in ls
   assert f'SPARSE DISCOVER phase=seed ports=41001,41002 nonce={750+di} metadataOnly=true'in ls
   d1=discovery(ls,di,first.pid,10);di+=1;actual=[]
   for line in ls:
    if line.startswith('SPARSE EVENT '):_,_,p,d,w=line.split(' ',4);e,_=observed_event('EVENT '+d+' '+w);e['peer']=int(p);actual.append(e)
   assert actual==seed_events
   for p in range(2):assert f'SPARSE QUALIFIED peer={p} id={("e8"if p==0 else"e9")*16} nonce={old_nonces[p]} graph={oracle["expected"]["graph"]} PID {first.pid}'in ls
   seed_rows=[compare_source(ls,archive[p],k,[e for e in actual if e['peer']==p],seed_allowed[p],old_nonces[p],False,p==1)for p in range(2)]
   assert seed_rows[0]['unconsumed_sender_responses']==5 and seed_rows[1]['unconsumed_sender_responses']==0 and disk(prefix)==files
   if case==0:
    positive=files;positive_pin=pin
    for bad in ('wrong-pin','bad-pointer','corrupt-object','forged-old-route','forged-source','forged-duplicate-body','forged-addresses'):
     bh=o.run_root/('negative-'+bad);be=iso.isolated_env(bh);shutil.copyfile(local,bh/'local-prefix.bin');bp=bh/'record';badpin=pin;contents=dict(files)
     if bad=='wrong-pin':badpin='00'*32
     if bad=='bad-pointer':x=bytearray(contents['sparse-active']);x[-1]^=1;contents['sparse-active']=bytes(x)
     if bad=='corrupt-object':name='sparse-object-'+pin;x=bytearray(contents[name]);x[-1]^=1;contents[name]=bytes(x)
     if bad.startswith('forged-'):
      e=[dict(x)for x in seed_events];resp=response
      if bad=='forged-old-route':v=parse(bytes.fromhex(e[-1]['wire_hex']))[-1];e[-1]['wire_hex']=env_wire(2,v,res=803).hex()
      if bad=='forged-source':e[-1]['peer']=1
      if bad=='forged-duplicate-body':e[-1]['wire_hex']=e[-2]['wire_hex']
      if bad=='forged-addresses':resp=bytes.fromhex(addr['duplicate_discovery_events'][-1]['wire_hex'])
      badpin,contents=physical(pack_object(oracle,seed,750,old_nonces,resp,e))
     for n,v in contents.items():(bh/('record-'+n)).write_bytes(v)
     q=subprocess.run([str(o.requester),'resume',str(seed),'11',str(bh/'local-prefix.bin'),str(bp),badpin,'full',str(bh/'missing-companion'),str(bh/'joint'),marker],cwd=bh,env=be,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
     assert q.returncode==2 and q.stderr==b''and b'SPARSE LOCAL REFUSED'in q.stdout and b'DISCOVERY HANDSHAKE'not in q.stdout and disk(bp)==contents and not list(bh.glob('joint-*')),(bad,q.returncode,q.stdout,q.stderr)
     negatives.append(dict(case=bad,actual_local_process_refused=True,archive_dials=0,discovery_dials=0,physical_files_unchanged=2));disk_ok()
   joints=home/'joint';comp_path=o.supplement if mode=='full'else home/'missing-companion';expected_rp=route_pin(oracle,plan,pin,[595+k,695+k])if mode=='full'else None
   if mode=='full':po,objects=physical_build(pin,expected_rp);assert len(po['generations'])==2 and len(objects)==107
   second=subprocess.Popen([str(o.requester),'resume',str(seed),'11',str(local),str(prefix),pin,mode,str(comp_path),str(joints),marker],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:stdout,err=second.communicate(timeout=180);assert second.returncode==0 and err==b'',(mode,second.returncode,stdout[-5000:],err)
   finally:stop(second)
   ls=stdout.decode().splitlines();assert first.pid!=second.pid;assert f'SPARSE COLD digest={pin} retained=11 ordered=3 epochRetired=true allLive=false PID {second.pid}'in ls
   assert next(i for i,x in enumerate(ls)if x.startswith('SPARSE COLD '))<next(i for i,x in enumerate(ls)if x.startswith('DISCOVERY HANDSHAKE '))
   assert f'SPARSE DISCOVER phase=resume ports=41001,41002 nonce={750+di} metadataOnly=true'in ls;d2=discovery(ls,di,second.pid,11);di+=1
   assert 'SPARSE REBOUND oldRoutes=802,803 newEpoch=850 retained=11 ordered=3 currentAdmission=false'in ls
   qevents=[[],[]];sched=[];transitions=[];peer=None
   for line in ls:
    if line.startswith('PAIR QUALIFY source='):peer=int(line.split('=')[-1])
    if line.startswith('EVENT '):assert peer in(0,1);e,_=observed_event(line);e['peer']=peer;qevents[peer].append(e)
    if line.startswith('SCHED EVENT '):_,_,p,d,w=line.split(' ',4);e,_=observed_event('EVENT '+d+' '+w);e['peer']=int(p);sched.append(e)
    if line.startswith(('SCHED ISSUE ','SCHED COMPLETE ','SCHED RETIRE ','SCHED REFUSE ')):transitions.append(line)
   assert qevents==qualification and sched==plan['events'] and transitions==plan['transition_logs']
   nonces=[595+k,695+k]
   for p in range(2):assert f'PAIR QUALIFIED source={p} id={("e8"if p==0 else"e9")*16} nonce={nonces[p]} graph={oracle["expected"]["graph"]} currentAdmission=false PID {second.pid}'in ls
   rp=None
   if mode=='full':
    rp=route_pin(oracle,plan,pin,nonces);assert f'SPARSE RESUMED digest={pin} recorded=11 new=97 tx=216 routes=15 peakOutstanding=2 graph={oracle["expected"]["graph"]} body={oracle["expected"]["body"]} routePin={rp} allLive=false currentAdmission=false stateApplied=false PID {second.pid}'in ls
    assert rp==expected_rp;bind=po['binding'];cp=ad['checkpoints'];dr=ad['expected_diff']
    assert f'MIXED SOURCE RECEIPT digest={bind["source_receipt"]} recorded=11 new=97 bodies=108 transactions=216 graph={ad["graph_pin"]} body={ad["body_pin"]} tamperedRoute=refused staleRoute=refused tamperedBody=refused recordedBody=refused missingComplement=refused mutatedComplement=refused currentAdmission=false'in ls
    assert f'MIXED ARCHIVE identity={bind["mixed_identity"]} originalIdentity={bind["original_identity"]} sourceReceipt={bind["source_receipt"]} recordedPin={pin} routePin={rp} highRoot={cp["320"]["root"]} highSequence={cp["320"]["sequence"]} highCheckpoint={cp["320"]["pin"]} diff={dr["digest"]} localCount=203 highCount=422 remoteBodies=108 localExtraRow=319 selectedSteps=40 removed=11 added=230 archiveOnly=true currentAdmission=false PID {second.pid}'in ls
    assert next(i for i,x in enumerate(ls)if x.startswith('SPARSE RESUMED '))<next(i for i,x in enumerate(ls)if x.startswith('MIXED SOURCE RECEIPT '))<next(i for i,x in enumerate(ls)if x.startswith('MIXED ARCHIVE '))<next(i for i,x in enumerate(ls)if x.startswith('MIXED JOINT STATE '))
    states=[json.loads(x[len('MIXED JOINT STATE '):])for x in ls if x.startswith('MIXED JOINT STATE ')]
    expected_high={k:v for k,v in po['generations'][1].items()if k not in ('stateObjects','stateDiffCounts','mapPages','changedMapObjects','changedMapSlots','selectedPath','selectedIDs')};assert states==[expected_high,expected_high],(states,expected_high)
    disk_receipt=verify_physical(joints,po,objects);assert disk_receipt['file_count']==108 and disk_receipt['generations'][-1]['canonical_rows']==422
    physical_receipts.append(dict(binding=bind,physical=disk_receipt,high=expected_high,expected_object_hashes=po['immutable_objects'],all_actual_controls_refused=True,same_native_pid=second.pid))
    print('actual sparse mixed receipt -> original validated320 -> distinct scope7 joint203/422',bind['mixed_identity'],disk_receipt['file_count'],'exact physical files',flush=True)
   else:assert f'SPARSE REFUSED stale-epoch retained=11 ordered=3 candidate=false currentAdmission=false PID {second.pid}'in ls and not any(x.startswith(('SPARSE RESUMED ','MIXED SOURCE RECEIPT ','MIXED ARCHIVE ','MIXED JOINT STATE '))for x in ls)and not list(home.glob('joint-*'))
   fresh_rows=[compare_source(ls,archive[p],k+1,qevents[p]+[e for e in sched if e['peer']==p],qualification[p]+plan['server'][p],nonces[p],False,mode=='full')for p in range(2)]
   if mode!='full':assert fresh_rows[0]['unconsumed_sender_responses']==5 and fresh_rows[1]['unconsumed_sender_responses']==0
   assert disk(prefix)==files and sha(local.read_bytes())==oracle['source_sha'];disk_ok();row=dict(case=mode,seed_pid=first.pid,resume_pid=second.pid,actual_sigkill=True,physical_files_unchanged=2,object_bytes=len(raw),object_sha256=pin,recorded=11,recorded_ordered=3,newly_received=97 if mode=='full'else 0,final_ordered=plan['ordered'],mixed_evidence=mode=='full',archival_joint_applied=mode=='full',all_live_receive_claim=False,current_admission=False,route_pin=rp,seed_discovery=summary_attempt(d1),resume_discovery=summary_attempt(d2),seed_attempts=[summary_attempt(x)for x in seed_rows],fresh_attempts=[summary_attempt(x)for x in fresh_rows],transitions=transitions);results.append(row);caps.append(dict(row,seed_discovery=d1,resume_discovery=d2,seed_attempts=seed_rows,fresh_attempts=fresh_rows,sparse_seed_events=actual,fresh_schedule=sched));print('actual sparse concurrent SIGKILL/cold route epoch',mode,'recorded11 new',row['newly_received'],'two physical prefix files +86 archive files unchanged',flush=True)
  home=o.run_root/'negative-duplicate-address';env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin');prefix=home/'record'
  for n,v in positive.items():(home/('record-'+n)).write_bytes(v)
  q=subprocess.run([str(o.requester),'resume',str(seed),'11',str(home/'local-prefix.bin'),str(prefix),positive_pin,'duplicate-address',str(home/'missing-companion'),str(home/'joint'),marker],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
  ls=q.stdout.decode().splitlines();assert q.returncode==0 and q.stderr==b''and 'SPARSE DISCOVERY REFUSED DuplicateAddress archiveDial=false'in ls and not any(x.startswith(('PAIR QUALIFIED','SPARSE RESUMED'))for x in ls)
  dup=discovery(ls,di,int(next(x for x in ls if x.startswith('DISCOVERY HANDSHAKE ')).split()[-1]),11,True);di+=1;assert disk(prefix)==positive and not list(home.glob('joint-*'));negatives.append(dict(case='duplicate-address',actual_discovery=True,archive_dials=0,physical_files_unchanged=2,discovery=summary_attempt(dup)))
  assert di==5 and ds.wait(timeout=45)==0 and de.read_bytes()==b''
  for t in archive:assert t['c'].wait(timeout=45)==0 and t['c_stderr'].read_bytes()==b'' and f'ARCHIVE PEER READER CLOSED PID {t["c"].pid} archivalOnly=true currentAdmission=false'in t['c_stdout'].read_text().splitlines()
  disk_ok();listeners([])
  summary=dict(scope='Actual sparse crash/restart mixed source receipt and original archive validation to distinct scope7 durable state and selected-chain map',isolation=isolation,archive_peers=[t['summary']for t in archive],same_exact_original_state=True,discovery_seed_pid=ds.pid,discovery_seed_port=seed,discovery_connections=5,archive_connections=8,actual_sigkills=2,original_archival_state=expected,contextual_depth=depth,archive_virtual=virt,independent_oracle_sha256=sha((S/'ORACLE.json').read_bytes()),producer_binary_sha256=sha(o.producer.read_bytes()),archive_reader_binary_sha256=sha(o.server.read_bytes()),requester_binary_sha256=sha(o.requester.read_bytes()),discovery_binary_sha256=sha(o.discovery.read_bytes()),cases=results,negatives=negatives,mixed_archive_joint=physical_receipts[0],companion_sha256=ad['supplement_sha256'],complete_remote_bodies_absent_companion=108,companion_read_only_after_actual_received_gate=True,current_admission=False,archival_only_state_applied=True,active_current_write=False,public_network=False,all_live_receive_claim=False)
  cap=dict(summary,cases=caps,duplicate_discovery=dup);o.capture.write_text(json.dumps(cap,indent=2)+'\n');summary.update(withheld_local_capture_sha256=sha(o.capture.read_bytes()),withheld_local_capture_published=False);o.receipt.write_text(json.dumps(summary,indent=2)+'\n')
 finally:
  for c in reversed(children):stop(c)
  check()
if __name__=='__main__':main()
