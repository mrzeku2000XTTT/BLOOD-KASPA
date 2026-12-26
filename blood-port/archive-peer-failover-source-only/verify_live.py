#!/usr/bin/env python3
"""Two independently verified native archive services, one private discovery
seed, exact cross-peer failover and refusal. No public or active state."""
from pathlib import Path
import argparse,json,hashlib,os,re,runpy,sys,shutil,subprocess,struct
from failover_oracle import build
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
 depth=v['contextual_depth'];virt=v['archive_virtual'];oracle,j=build();assert json.loads((D/'ORACLE.json').read_text())==oracle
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
  loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha'];results=[];caps=[]
  for k,mode in enumerate(('full','wrong-network','duplicate-identity','stale-range','duplicate-address')):
   home=o.run_root/('peer-'+mode);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin')
   q=subprocess.Popen([str(o.requester),str(seed),str(home/'local-prefix.bin'),mode],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:stdout,err=q.communicate(timeout=180);assert q.returncode==0 and err==b'',(mode,q.returncode,stdout[-5000:],err)
   finally:stop(q)
   ls=stdout.decode().splitlines();assert f'DISCOVERY HANDSHAKE protocol=11 nonce={750+k} remote=11 metadataOnly=true PID {q.pid}'in ls
   disc_ev=[];disc_wire=[]
   for line in ls:
    if line.startswith('DISCOVERY EVENT '):a,w=observed_event(line[len('DISCOVERY '):]);disc_ev.append(a);disc_wire.append(w)
   want=oracle['distinct_discovery_events']if k<4 else oracle['duplicate_discovery_events'];assert len(disc_ev)==4 and all(all(e[z]==v for z,v in x.items())for e,x in zip(disc_ev,want))
   wait_line(ds,dl,rf'DISCOVERY SEED CLOSED {k} protocol=11 nonce={750+k} clientAdvertised=0 PID {ds.pid}',check,60)
   observed=[]
   for line in dl.read_text().splitlines():
    if line.startswith(f'DISCOVERY SERVER EVENT {k} '):_,_,_,_,idx,direction,x=line.split(' ',6);assert int(idx)==len(observed);observed.append((direction,bytes.fromhex(x)))
   assert observed==[('send'if e['direction']=='recv'else'recv',w)for e,w in zip(disc_ev,disc_wire)]
   rec=dict(case=mode,requester_pid=q.pid,discovery_pid=ds.pid,discovered_from_seed_only=True,discovery_response_pin=sha(disc_wire[-1]),exact_discovery_sender_receiver_raw=True,official_protoc_checked=True,archive_connections=0,metadata_authority=False)
   if mode=='duplicate-address':
    assert 'FAILOVER DISCOVERY REFUSED DuplicateAddress archiveDial=false candidateAuthority=false'in ls and not any(x.startswith(('FAILOVER SELECT','FAILOVER REGISTER','FAILOVER ACQUIRED'))for x in ls);rec.update(no_archive_dial=True,candidate_only=False)
    attempts=[]
   else:
    assert f'FAILOVER DISCOVERED seed={seed} candidates=2 response={sha(disc_wire[-1])} candidateAuthority=false'in ls
    cuts=[i for i,x in enumerate(ls)if x.startswith('FAILOVER SELECT ')];assert len(cuts)==2;cuts.append(len(ls));a,b=ls[cuts[0]:cuts[1]],ls[cuts[1]:cuts[2]]
    assert a[0]=='FAILOVER SELECT attempt=1 port=41001 activeCapacity=1 duplicateChooseRefused=true metadataOnly=true'and b[0]=='FAILOVER SELECT attempt=2 port=41002 activeCapacity=1 duplicateChooseRefused=true metadataOnly=true'
    assert f'FAILOVER REGISTER port=41001 id={"e8"*16} nonce={594+k} active=1 duplicateActiveRefused=true'in a and 'FAILOVER RETIRED port=41001 retained=11 nextRoute=804 currentAdmission=false'in a
    first=compare_archive(a,archive[0],k,j['cases'][0]['attempts'][0]['events'],594+k,True,True)
    if mode=='full':
     assert f'FAILOVER REGISTER port=41002 id={"e9"*16} nonce={694+k} active=1 duplicateActiveRefused=true'in b
     z=j['expected'];tokens=' '.join(f'{key}={z[key]}'for key in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'))
     assert f'FAILOVER ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {q.pid}'in ls
     second=compare_archive(b,archive[1],k,j['cases'][0]['attempts'][1]['events'],694+k,True,False);registered=2;failures=1;retired=1;completed=1;rec.update(candidate_only=True,retained=108)
    else:
     assert f'FAILOVER REFUSED mode={mode} retained=11 candidate=false currentAdmission=false PID {q.pid}'in ls and not any(x.startswith('FAILOVER ACQUIRED ')for x in ls)
     if mode=='wrong-network':
      assert 'FAILOVER HANDSHAKE REFUSED port=41002 candidateAuthority=false'in b;second=compare_archive(b,archive[1],k,[],694+k,False,False);registered=1
     elif mode=='duplicate-identity':
      assert 'FAILOVER REGISTRY REFUSED port=41002 reason=DuplicateIdentity candidateAuthority=false'in b;second=compare_archive(b,archive[1],k,[],694+k,True,False);registered=1
     else:
      assert f'FAILOVER REGISTER port=41002 id={"e9"*16} nonce={694+k} active=1 duplicateActiveRefused=true'in b
      assert f'FAILOVER RANGE MISMATCH expected={oracle["original_high"]} actual={oracle["shorter_high"]}'in b
      second=compare_archive(b,archive[1],k,oracle['stale_locator_events'],694+k,True,False);registered=2
     failures=2;retired=2;completed=0;rec.update(candidate_only=False,retained=11)
    assert f'FAILOVER MANAGER attempts=2 failures={failures} retired={retired} completed={completed} registered={registered} active=0 candidateAuthority=false'in ls
    rec.update(archive_connections=2,first_endpoint_retired=True,distinct_peer_endpoint_selected=True,registered=registered,failures=failures,retired=retired,completed=completed,capacity_one=True,duplicate_active_selection_refused=True)
    attempts=[first,second]
   disk_ok();rec.update(proof_files_unchanged_each=8,state_files_unchanged_each=35)
   results.append(dict(rec,attempts=[{n:w for n,w in x.items()if n!='events'}for x in attempts]));caps.append(dict(rec,attempts=attempts,discovery_events=disc_ev))
   print('actual native failover',mode,'archive connections',rec['archive_connections'],'exact original 43 files each unchanged',flush=True)
  assert ds.wait(timeout=45)==0 and de.read_bytes()==b''
  for t in archive:assert t['c'].wait(timeout=45)==0 and t['c_stderr'].read_bytes()==b'' and f'ARCHIVE PEER READER CLOSED PID {t["c"].pid} archivalOnly=true currentAdmission=false'in t['c_stdout'].read_text().splitlines()
  disk_ok();listeners([])
  summary=dict(scope='Actual two independent native archived peer failover with distinct discovered endpoints, registry capacity, stale-range and wrong network/identity refusals; no public/current authority',protocol=11,isolation=isolation,archive_peers=[t['summary']for t in archive],same_exact_original_state=True,discovery_seed_pid=ds.pid,discovery_seed_port=seed,discovery_connections=5,archive_connections=8,original_archival_state=expected,contextual_depth=depth,archive_virtual=virt,independent_oracle_sha256=sha((D/'ORACLE.json').read_bytes()),producer_binary_sha256=sha(o.producer.read_bytes()),archive_reader_binary_sha256=sha(o.server.read_bytes()),requester_binary_sha256=sha(o.requester.read_bytes()),discovery_binary_sha256=sha(o.discovery.read_bytes()),cases=results,current_admission=False,archive_state_applied=False,public_network=False)
  cap=dict(summary,cases=caps,independent_oracle=oracle);o.capture.write_text(json.dumps(cap,indent=2)+'\n');summary.update(actual_capture_sha256=sha(o.capture.read_bytes()));o.receipt.write_text(json.dumps(summary,indent=2)+'\n')
 finally:
  for c in reversed(children):stop(c)
  check()
if __name__=='__main__':main()
