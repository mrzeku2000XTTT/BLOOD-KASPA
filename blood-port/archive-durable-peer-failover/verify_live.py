#!/usr/bin/env python3
"""Two independently verified native archive services, one private discovery
seed, exact cross-peer failover and refusal. No public or active state."""
from pathlib import Path
import argparse,json,hashlib,os,re,runpy,sys,shutil,subprocess,struct
from retirement_oracle import build,anchor
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
h=runpy.run_path(str(P/'archive-live-state-rpc-loopback/verify_live.py'),run_name='prior_live_service_harness');iso=h['iso'];wait_line=h['wait_line'];envelope=h['envelope'];stop=h['stop'];independent=h['independent'];exact_disk=h['exact_disk'];tree=h['tree'];STATE_KEYS=h['STATE_KEYS'];sha=lambda b:hashlib.sha256(b).hexdigest()
L=P/'archive-live-smt-ibd-state-loopback';V=P/'archive-live-smt-depth-virtual';C=P/'archive-complete-ibd-loopback';REC=P/'archive-one-stream-checkpoint-recovery'
def listeners(ports):
 exp={f'0100007F:{p:04X}'for p in ports};seen={x.split()[1]for x in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(x.split())>3 and x.split()[3]=='0A'}
 assert seen==exp and not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),(seen,exp)
def main():
 a=argparse.ArgumentParser()
 for n in ('producer','server','requester','discovery','inputs','plans','run-root','receipt','capture'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 d,whole,proof,states,*_=independent.build(C/'ACTUAL-COMPLETE-IBD.json');state=states[1];assert json.loads((REC/'oracle.json').read_text())==d
 prior=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());v=json.loads((V/'VERIFICATION.json').read_text());expected=dict(d['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:d['state_generations'][1][k]for k in STATE_KEYS}});assert v['archival_state']==prior['state']==expected
 depth=v['contextual_depth'];virt=v['archive_virtual'];journal,old_files,j,oracle=build();assert json.loads((D/'ORACLE.json').read_text())==journal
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
 def compare_archive(ls,t,k,expect,nonce,pong,interrupted):
  ev=[];wire=[]
  for line in ls:
   if line.startswith('EVENT '):e,w=observed_event(line);ev.append(e);wire.append(w)
  assert len(ev)==len(expect)and all(all(e[z]==v for z,v in x.items()if z!='count')for e,x in zip(ev,expect)),(t['role'],k,len(ev),len(expect))
  req=[w for e,w in zip(ev,wire)if e['direction']=='send'];res=[w for e,w in zip(ev,wire)if e['direction']=='recv'];role=t['role'];c=t['c'];cl=t['c_stdout']
  wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} role={role} pong={str(pong).lower()} challenge={nonce} interrupted={str(interrupted).lower()} rejected=(?:true|false) idle=true requests={len(req)} responses={len(res)}',check,60)
  sr=[];ss=[]
  for line in cl.read_text().splitlines():
   if line.startswith(f'READ REQUEST {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(sr);sr.append(bytes.fromhex(x))
   if line.startswith(f'READ RESPONSE {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(ss);ss.append(bytes.fromhex(x))
  assert req==sr and res==ss;disk_ok()
  return dict(role=role,reader_pid=c.pid,port=41001+role,pong=pong,challenge=nonce if pong else None,configured_challenge=nonce,interrupted=interrupted,actual_requests=len(req),actual_responses=len(res),exact_native_sender_receiver_raw=True,official_protoc_checked=True,events=ev)
 try:
  archive.append(start_pair(0,[]));archive.append(start_pair(1,[41001]))
  assert archive[0]['proof_hashes']==archive[1]['proof_hashes']and archive[0]['state_hashes']==archive[1]['state_hashes']
  dseed=o.run_root/'discovery';denv=iso.isolated_env(dseed);dl=dseed/'stdout';de=dseed/'stderr'
  ds=subprocess.Popen([str(o.discovery),'41001','41002'],cwd=dseed,env=denv,stdin=subprocess.DEVNULL,stdout=dl.open('wb'),stderr=de.open('wb'),start_new_session=True);children.append(ds)
  z=wait_line(ds,dl,r'DISCOVERY SEED READY 127\.0\.0\.1 (\d+) targets=41001,41002 PID (\d+) labOnly=true',check,45);seed=int(z[1]);assert int(z[2])==ds.pid and seed not in(41001,41002);listeners([41001,41002,seed])
  loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha'];results=[];caps=[];bad_cases=[];generation=journal['generation']['digest'];di=0;marker='--archive-candidate-only'
  def journal_tree(prefix):return {n.name[len(prefix.name)+1:]:n.read_bytes()for n in sorted(prefix.parent.glob(prefix.name+'-*'))if n.is_file()}
  def verify_discovery(ls,idx,pid,proto,duplicate=False):
   assert f'DISCOVERY HANDSHAKE protocol={proto} nonce={750+idx} remote=11 metadataOnly=true PID {pid}'in ls
   ev=[];wire=[]
   for line in ls:
    if line.startswith('DISCOVERY EVENT '):e,w=observed_event(line[len('DISCOVERY '):]);ev.append(e);wire.append(w)
   want=oracle['duplicate_discovery_events']if duplicate else oracle['distinct_discovery_events'];assert len(ev)==4 and all(all(e[z]==v for z,v in x.items())for e,x in zip(ev,want))
   wait_line(ds,dl,rf'DISCOVERY SEED CLOSED {idx} protocol={proto} nonce={750+idx} clientAdvertised=0 PID {ds.pid}',check,60)
   observed=[]
   for line in dl.read_text().splitlines():
    if line.startswith(f'DISCOVERY SERVER EVENT {idx} '):_,_,_,_,i,direction,x=line.split(' ',6);assert int(i)==len(observed);observed.append((direction,bytes.fromhex(x)))
   assert observed==[('send'if e['direction']=='recv'else'recv',w)for e,w in zip(ev,wire)];disk_ok()
   return dict(connection=idx,protocol=proto,nonce=750+idx,process_pid=pid,discovery_pid=ds.pid,actual_response_pin=sha(wire[-1]),metadata_authority=False,exact_native_sender_receiver_raw=True,official_protoc_checked=True,events=ev)
  def without_events(x):return {k:v for k,v in x.items()if k!='events'}
  for k,mode in enumerate(('full','wrong-network','duplicate-identity','stale-range')):
   home=o.run_root/('peer-'+mode);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin');local=home/'local-prefix.bin';prefix=home/'record';seed_log=home/'seed.out';seed_err=home/'seed.err';nonce=594+k;disc=750+di
   oldbytes=anchor(journal,nonce,seed,disc,bytes.fromhex(oracle['distinct_discovery_events'][-1]['wire_hex']));ap=sha(oldbytes);expected_disk=dict(old_files,**{'resume-anchor':oldbytes});assert len(expected_disk)==38
   first=subprocess.Popen([str(o.requester),'seed-hold',str(seed),'10',str(local),str(prefix),marker],cwd=home,env=env,stdin=subprocess.PIPE,stdout=seed_log.open('wb'),stderr=seed_err.open('wb'),start_new_session=True)
   try:
    expected_seed=f'AB SEED COMMITTED generation={generation} anchor={ap} events=37 retained=11 tx=22 route=803 nonce={nonce} port=41001 id={"e8"*16} retired=true discoveryNonce={disc} currentAdmission=false PID {first.pid}'
    wait_line(first,seed_log,re.escape(expected_seed),check,180);assert journal_tree(prefix)==expected_disk;assert first.poll()is None;first.kill();assert first.wait(timeout=20)==-9
   finally:stop(first)
   ls=seed_log.read_text().splitlines();assert expected_seed in ls and seed_err.read_bytes()==b'' and f'RESTART SEED HANDSHAKE nonce={nonce} PID {first.pid}'in ls
   assert f'AB DISCOVER SELECT first port=41001 response={journal["discovery_response_sha256"]} nonce={disc} activeCapacity=1 metadataOnly=true'in ls
   first_disc=verify_discovery(ls,di,first.pid,10);di+=1
   first_row=compare_archive(ls,archive[0],k,j['cases'][0]['attempts'][0]['events'],nonce,True,True)
   assert journal_tree(prefix)==expected_disk and sha(local.read_bytes())==j['source_sha']
   if k==0:
    positive_disk=expected_disk;positive_pin=ap
    for bad in ('wrong-generation','wrong-anchor-pin','corrupt-object','forged-old-route','forged-retired-port','forged-retired-identity'):
     bh=o.run_root/('negative-'+bad);be=iso.isolated_env(bh);shutil.copyfile(local,bh/'local-prefix.bin');bp=bh/'record';gp=generation;aa=ap
     for n,v in expected_disk.items():(bh/('record-'+n)).write_bytes(v)
     if bad=='wrong-generation':gp='00'*32
     if bad=='wrong-anchor-pin':aa='00'*32
     if bad=='corrupt-object':
      n=next(n for n in sorted(expected_disk)if n.startswith('candidate-object-'));p2=bh/('record-'+n);z=bytearray(p2.read_bytes());z[-1]^=1;p2.write_bytes(z)
     if bad.startswith('forged-'):
      p2=bh/'record-resume-anchor';z=bytearray(p2.read_bytes())
      if bad=='forged-old-route':z[152]^=1;z[164:196]=hashlib.sha256(z[8:164]).digest()
      if bad=='forged-retired-port':z[202:204]=(41002).to_bytes(2,'little')
      if bad=='forged-retired-identity':z[204:220]=bytes([233])*16
      z[-32:]=hashlib.sha256(z[:-32]).digest();p2.write_bytes(z);aa=sha(z)
     before=journal_tree(bp);q=subprocess.run([str(o.requester),'resume',str(seed),'11',str(bh/'local-prefix.bin'),str(bp),gp,aa,'full',marker],cwd=bh,env=be,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
     assert q.returncode==2 and q.stderr==b'' and b'AB LOCAL REFUSED 'in q.stdout and b'HANDSHAKE'not in q.stdout and b'AB RESUMED'not in q.stdout and journal_tree(bp)==before,(bad,q.returncode,q.stdout,q.stderr)
     bad_cases.append(dict(case=bad,process_refused_before_discovery=True,archive_dials=0,actual_process_exit=q.returncode,files_unchanged=len(before),reason=q.stdout.decode().strip()));disk_ok()
   second=subprocess.Popen([str(o.requester),'resume',str(seed),'11',str(local),str(prefix),generation,ap,mode,marker],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:stdout,err=second.communicate(timeout=180);assert second.returncode==0 and err==b'',(mode,second.returncode,stdout[-5000:],err)
   finally:stop(second)
   ls=stdout.decode().splitlines();assert first.pid!=second.pid and first.pid not in {a['c'].pid for a in archive} and second.pid not in {a['c'].pid for a in archive}
   assert f'AB PREFIX generation={generation} events=37 retained=11 nextRoute=804 retiredPort=41001 retiredId={"e8"*16} priorNonce={nonce} priorDiscovery={disc} allLive=false PID {second.pid}'in ls
   assert next(i for i,x in enumerate(ls)if x.startswith('AB PREFIX '))<next(i for i,x in enumerate(ls)if x.startswith('DISCOVERY HANDSHAKE '))
   assert f'AB DISCOVER SELECT resume port=41002 response={journal["discovery_response_sha256"]} nonce={750+di} retiredPort=41001 activeCapacity=1 metadataOnly=true'in ls
   second_disc=verify_discovery(ls,di,second.pid,11);di+=1
   if mode=='full':
    z=j['expected'];assert f'AB RESUMED generation={generation} recorded=11 new=97 tx=216 batches=15 graph={z["graph"]} body={z["body"]} allLive=false currentAdmission=false archiveStateApplied=false PID {second.pid}'in ls
    assert f'FAILOVER REGISTER port=41002 id={"e9"*16} nonce={694+k} active=1 duplicateActiveRefused=true'in ls
    second_row=compare_archive(ls,archive[1],k,j['cases'][0]['attempts'][1]['events'],694+k,True,False);registered=2;failures=1;retired=1;completed=1
   else:
    assert f'AB REFUSED mode={mode} retained=11 candidate=false currentAdmission=false PID {second.pid}'in ls and not any(x.startswith('AB RESUMED ')for x in ls)
    if mode=='wrong-network':
     assert 'FAILOVER HANDSHAKE REFUSED port=41002 candidateAuthority=false'in ls;second_row=compare_archive(ls,archive[1],k,[],694+k,False,False);registered=1
    elif mode=='duplicate-identity':
     assert 'FAILOVER REGISTRY REFUSED port=41002 reason=DuplicateIdentity candidateAuthority=false'in ls;second_row=compare_archive(ls,archive[1],k,[],694+k,True,False);registered=1
    else:
     assert f'FAILOVER REGISTER port=41002 id={"e9"*16} nonce={694+k} active=1 duplicateActiveRefused=true'in ls
     assert f'FAILOVER RANGE MISMATCH expected={oracle["original_high"]} actual={oracle["shorter_high"]}'in ls
     second_row=compare_archive(ls,archive[1],k,oracle['stale_locator_events'],694+k,True,False);registered=2
    failures=2;retired=2;completed=0
   assert f'AB MANAGER attempts=2 failures={failures} retired={retired} completed={completed} registered={registered} active=0 candidateAuthority=false'in ls
   assert journal_tree(prefix)==expected_disk and sha(local.read_bytes())==j['source_sha'];disk_ok()
   row=dict(case=mode,first_pid=first.pid,second_pid=second.pid,first_sigkill=True,retired_endpoint=41001,fresh_endpoint=41002,physical_candidate_files_unchanged=38,archive_files_unchanged_each=43,journal_pin=generation,anchor_pin=ap,anchor_bytes=len(oldbytes),recorded_count=11,new_count=97 if mode=='full'else 0,mixed_evidence=mode=='full',all_live_receive_claim=False,metadata_authority=False,admission=False,first_discovery=without_events(first_disc),second_discovery=without_events(second_disc),attempts=[without_events(first_row),without_events(second_row)])
   results.append(row);caps.append(dict(row,first_discovery=first_disc,second_discovery=second_disc,attempts=[first_row,second_row]));print('actual durable independent A/B',mode,'SIGKILL',first.pid,'resume',second.pid,'38+86 exact files unchanged',flush=True)
  assert di==8 and len(bad_cases)==6
  # Valid cold original A prefix; duplicate actual fresh address metadata must
  # not dial either archive endpoint or modify the sealed recorded anchor.
  home=o.run_root/'negative-duplicate-address';env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin');prefix=home/'record'
  for n,v in positive_disk.items():(home/('record-'+n)).write_bytes(v)
  q=subprocess.run([str(o.requester),'resume',str(seed),'11',str(home/'local-prefix.bin'),str(prefix),generation,positive_pin,'duplicate-address',marker],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
  ls=q.stdout.decode().splitlines();assert q.returncode==0 and q.stderr==b''and 'AB DISCOVERY REFUSED DuplicateAddress archiveDial=false candidateAuthority=false'in ls and not any(x.startswith(('AB DISCOVER SELECT','FAILOVER REGISTER','AB RESUMED'))for x in ls)
  dup=verify_discovery(ls,di,int(next(x for x in ls if x.startswith('DISCOVERY HANDSHAKE ')).split()[-1]),11,True);di+=1
  assert journal_tree(prefix)==positive_disk;disk_ok();bad_cases.append(dict(case='duplicate-address',actual_discovery=True,archive_dials=0,files_unchanged=38,discovery=without_events(dup)))
  assert di==9 and ds.wait(timeout=45)==0 and de.read_bytes()==b''
  for t in archive:assert t['c'].wait(timeout=45)==0 and t['c_stderr'].read_bytes()==b'' and f'ARCHIVE PEER READER CLOSED PID {t["c"].pid} archivalOnly=true currentAdmission=false'in t['c_stdout'].read_text().splitlines()
  disk_ok();listeners([])
  summary=dict(scope='Actual same original verified two-peer durable A/B process-restart failover; no current/public authority',isolation=isolation,archive_peers=[t['summary']for t in archive],same_exact_original_state=True,discovery_seed_pid=ds.pid,discovery_seed_port=seed,discovery_connections=9,archive_connections=8,actual_sigkills=4,original_archival_state=expected,contextual_depth=depth,archive_virtual=virt,independent_oracle_sha256=sha((D/'ORACLE.json').read_bytes()),producer_binary_sha256=sha(o.producer.read_bytes()),archive_reader_binary_sha256=sha(o.server.read_bytes()),requester_binary_sha256=sha(o.requester.read_bytes()),discovery_binary_sha256=sha(o.discovery.read_bytes()),cases=results,negatives=bad_cases,current_admission=False,archive_state_applied=False,public_network=False,all_live_receive_claim=False)
  cap=dict(summary,cases=caps,duplicate_discovery=dup);o.capture.write_text(json.dumps(cap,indent=2)+'\n');summary.update(withheld_local_capture_sha256=sha(o.capture.read_bytes()),withheld_local_capture_published=False);o.receipt.write_text(json.dumps(summary,indent=2)+'\n')
 finally:
  for c in reversed(children):stop(c)
  check()
if __name__=='__main__':main()
