#!/usr/bin/env python3
"""Native same-running 459 receiver joint UTXO/map crash/restart oracle.
Real kills after partially and fully staged successor; one joint marker.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,signal,struct,subprocess,sys,time,runpy
H=Path(__file__).resolve().parent;P=H.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
from oracle import build
L=P/'archive-live-smt-ibd-state-loopback';V=P/'archive-live-smt-depth-virtual';REC=P/'archive-one-stream-checkpoint-recovery';C=P/'archive-complete-ibd-loopback'
helpers=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='live_virtual_milestone_isolation')
iso=helpers['iso'];envelope=helpers['envelope'];listening=helpers['listening'];stop=helpers['stop']
STATE_KEYS=('archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed')
JOINT_KEYS=('jointGeneration','jointPrevious','stateGeneration','chainSource','pathPin','highest','mapImageDigests','mapRemoved','mapAdded','changedMapPages','removedIdsAbsent')
MILESTONE_KEYS=STATE_KEYS+JOINT_KEYS+('common','removed','added','localComplement')
SCOPE='archival skip-PoW joint virtual milestone journal only'
def tree(prefix):
 result={}
 for x in prefix.parent.glob(prefix.name+'-*'):
  assert x.is_file() and not x.is_symlink();result[x.name[len(prefix.name)+1:]]=x.read_bytes()
 return result
def exact(prefix,want):
 got=tree(prefix);assert got==want,(set(got)-set(want),set(want)-set(got),[(n,sha(got[n]),sha(b))for n,b in want.items()if n in got and got[n]!=b][:6]);return {n:sha(v)for n,v in sorted(got.items())}
def expected_summary(doc):return dict(scope=SCOPE,route=doc['route'],statuses=[{k:g[k]for k in MILESTONE_KEYS}for g in doc['generations']],activeJoint=doc['generations'][-1]['jointGeneration'],currentAdmissionAllowed=False)
def capture_protocol(lines,server_lines,prior,do_protoc=True):
 actual=[];sent=[];requested=[];pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
 for l in lines:
  if not l.startswith('EVENT '):continue
  _,d,x=l.split(' ',2);assert d in ('send','recv');raw=bytes.fromhex(x);f,ri,rs,b=envelope(raw)
  if do_protoc:subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
  actual.append(dict(direction=d,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex()))
  if d=='send':sent.append(raw)
 for l in server_lines:
  if l.startswith('ACTUAL REQUEST '):
   _,_,i,x=l.split(' ',3);assert int(i)==len(requested);requested.append(bytes.fromhex(x))
 assert actual==prior['events'] and len(actual)==459 and sent==requested
 packed=b'KBAWHSM1'+struct.pack('<I',len(actual))+b''.join(bytes([x['direction']=='recv'])+struct.pack('<I',x['wire_bytes'])+bytes.fromhex(x['wire_hex'])for x in actual)
 assert len(packed)==342069 and sha(packed)==prior['pins']['packed_pin']
 drains=[int(l.split()[-1])for l in server_lines if l.startswith('ACTUAL DRAIN ')];assert drains==[32]*7+[24,32,32,3]
 return dict(actual_events=459,whole_bytes_sha256=sha(packed),actual_producer_requests_match=True,raw_envelopes_equal_prior_capture=True,drains=drains)
def main():
 p=argparse.ArgumentParser()
 for n in ('server','client','legacy-client','inputs','run-root','receipt'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--outer-namespace',required=True);a=p.parse_args();assert os.getpid()==1
 isolation,check=iso.activate(a.outer_namespace)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 doc,objects=build();assert json.loads((H/'oracle.json').read_text())==doc;gen=doc['generations'];expected_ms=expected_summary(doc)
 old=runpy.run_path(str(REC/'oracle.py'),run_name='independent_prior_proof_physical');d,whole,proof,previous_states,*_=old['build'](C/'ACTUAL-COMPLETE-IBD.json')
 assert json.loads((REC/'oracle.json').read_text())==d and len(proof)==8
 prior=json.loads((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());assert sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes())==doc['actual_capture']
 assert len(prior['events'])==459 and prior['wire_smt_and_state_same_running_native_process'] and prior['actual_smt_crypto_checked']
 # Existing independently pinned original source and body-complement inputs,
 # not a transcript file nor expected raw remote bytes on native consumer.
 for n,k in [('archive.bin','source_pin'),('plan.bin','trust_plan_pin'),('local-complement.bin','local_pin')]:assert sha((a.inputs/n).read_bytes())==d[k]
 remote=[bytes.fromhex(e['wire_hex'])for e in prior['events']if e['direction']=='recv'and e['field']in(25,51,57,60,61,66)]
 excluded=[a.server.read_bytes(),a.client.read_bytes(),a.legacy_client.read_bytes()]+[(a.inputs/n).read_bytes()for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')]
 assert len(remote)==171 and all(x not in y and x.hex().encode()not in y for x in remote for y in excluded)
 a.run_root.mkdir();sroot=a.run_root/'durable';sroot.mkdir();pp,sp=sroot/'proof',sroot/'state'
 states=[];acc={}
 for g in gen:
  for n in g['objects']+g['changedMapObjects']:acc[n]=objects[n]
  n='manifest-'+g['digest'];acc[n]=objects[n];z='joint-manifest-'+g['jointGeneration'];acc[z]=objects[z]
  states.append(dict(acc,**{'active.manifest':acc[z]}))
 assert len(states[4])==len(objects)+1==178
 g2=gen[2];pending=dict(states[1]);pending.update({n:objects[n]for n in g2['objects']+['manifest-'+g2['digest'],g2['changedMapObjects'][0]]})
 pending_full=dict(states[2],**{'active.manifest':states[1]['active.manifest']})
 assert len(pending)<len(pending_full) and pending['active.manifest']==pending_full['active.manifest']==states[1]['active.manifest']
 expected_final=dict(d['unified_receipt'],barrier='none',state={'scope':SCOPE,**{k:gen[4][k]for k in STATE_KEYS+JOINT_KEYS}})
 # Existing prior exact depth/virtual reports must remain unchanged; source
 # report identity generation is domain separated and independently pinned.
 core=json.loads((P/'archive-live-contextual-depth/source-receipt.json').read_text());v=json.loads((V/'virtual-source-receipt.json').read_text())
 depthid=sha(b'KBLDEP01'+bytes.fromhex(expected_final['identity'])+bytes.fromhex('1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249')+bytes.fromhex(core['digest']))
 virtualid=sha(b'KBVJOIN1'+b''.join(bytes.fromhex(x)for x in (expected_final['identity'],core['digest'],v['digest'],v['forward_diff']['digest'],v['reverse_diff']['digest'])))
 expected_depth=dict(scope='archive skip-PoW retained context only',identity=depthid,rangeDepthPin=core['digest'],originalContextPin=core['original_context'],point=206,high=320,received=115,trustedOverlap=6,newContextRows=109,selectedPathLength=42,selectedExcludesPoint=5,originMerge=109,originFinality=109,actualDagFutureSelectedMiss212=True,actualSelectedPath206To320=True,historicalOriginalSupplement=True,proofAndBodyStateBoundBeforeWrite=True,actualValidStatus=False,currentAdmissionAllowed=False)
 expected_virtual=dict(scope='archival reference sink path only',identity=virtualid,virtualPin=v['digest'],prefixes=110,selectedSinkChanges=79,sameSink=31,reorgs=54,finalityFallbacks=5,filteredTips=4,localComplementSinks=1,finalityPoint=206,finalSink=320,largeForkCommon=241,largeForkRemoved=5,largeForkAdded=5,stateRemove=26,stateAdd=29,forwardDiff=v['forward_diff']['digest'],reverseDiff=v['reverse_diff']['digest'],rootBoundArchiveStates=True,actualRuntimeVirtualStatus=False,currentAdmissionAllowed=False)
 cases=[];start=time.monotonic()
 def one(label,pause=0,stores=(pp,sp),negative=False,expected_before=None,legacy=False):
  case_dir=a.run_root/label;case_dir.mkdir();producer,consumer=case_dir/'producer',case_dir/'consumer';envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
  for role in producer,consumer:
   for n in ('archive.bin','plan.bin','headers.bin','metadata.bin'):shutil.copyfile(a.inputs/n,role/n)
  for n in ('producer-trusted.bin','producer-utxo.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin'):shutil.copyfile(a.inputs/n,producer/n)
  shutil.copyfile(a.inputs/'local-complement.bin',consumer/'local-complement.bin');p0,s0=stores;before=(tree(p0),tree(s0))
  if expected_before is not None:assert before==expected_before
  s=c=None;head=out=serr=cerr=serverout=b'';t=time.monotonic()
  try:
   check();s=subprocess.Popen([str(a.server),'11','full',*[str(producer/n)for n in ('archive.bin','plan.bin','producer-trusted.bin','producer-utxo.bin','headers.bin','metadata.bin','producer-bodies.bin','prior-proof-state.bin','producer-smt.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   with selectors.DefaultSelector()as sel:
    sel.register(s.stdout,selectors.EVENT_READ);deadline=time.monotonic()+300
    while b'\n'not in head and time.monotonic()<deadline:
     check();assert s.poll() is None
     if sel.select(.2):head+=os.read(s.stdout.fileno(),4096);assert len(head)<8192
   line=head.split(b'\n',1)[0].decode();m=re.fullmatch(r'READY ARCHIVE SMT COMPLETE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',line);assert m,(line,head);port=int(m[1]);assert int(m[2])==s.pid and m[3]==prior['pins']['whole_pin'] and listening(port)
   args=[str(a.legacy_client if legacy else a.client),str(port),'full',*[str(consumer/n)for n in ('archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin')],str(p0),str(s0),'--archive-skip-pow-only']+(['--pause-reorg']if pause==1 else['--pause-reorg-complete']if pause==2 else[])
   check();c=subprocess.Popen(args,cwd=consumer,env=envc,stdin=subprocess.PIPE if pause else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   if pause:
    with selectors.DefaultSelector()as sel:
     sel.register(c.stdout,selectors.EVENT_READ);deadline=time.monotonic()+660
     while b'\nLIVE JOINT DURABLE BARRIER 'not in out or not out.endswith(b'\n'):
      check();assert time.monotonic()<deadline and c.poll() is None
      if sel.select(.2):out+=os.read(c.stdout.fileno(),65536);assert len(out)<4*1024*1024
    cl=out.decode().splitlines();bar=[l[len('LIVE JOINT DURABLE BARRIER '):]for l in cl if l.startswith('LIVE JOINT DURABLE BARRIER {')];assert len(bar)==1 and json.loads(bar[0])==expected_ms['statuses'][1],bar
    assert c.poll()is None;exact(p0,proof);exact(s0,pending if pause==1 else pending_full)
    c.kill();tail,cerr=c.communicate(timeout=30);out+=tail;assert c.returncode==-signal.SIGKILL and not cerr
   else:out,cerr=c.communicate(timeout=660)
   tail,serr=s.communicate(timeout=45);serverout=head+tail;check();assert s.returncode==0 and not serr,(s.returncode,serr)
   assert len(out)+len(serverout)<4*1024*1024 and s.pid!=c.pid
   cl=out.decode().splitlines();sl=serverout.decode().splitlines();assert 'ARCHIVE HANDSHAKE protocol=11 matched_pong=true' in cl
   assert f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true proof=256 trusted=56 utxo=2 smt=2 chunks=5 bodies=115 rejected=false PID {s.pid}'in sl
   assert f'LIVE SMT WIRE COMPLETE actual_events=459 raw_bytes=342069 smt_root={prior["pins"]["smt_root_pin"]} shortcut={prior["pins"]["shortcut_pin"]} PID {c.pid}'in cl
   transport=capture_protocol(cl,sl,prior)
   depths=[json.loads(l[len('LIVE DEPTH '):])for l in cl if l.startswith('LIVE DEPTH {')];virtuals=[json.loads(l[len('LIVE VIRTUAL '):])for l in cl if l.startswith('LIVE VIRTUAL {')]
   statesout=[json.loads(l[len('LIVE STATE '):])for l in cl if l.startswith('LIVE STATE {')];ms=[json.loads(l[len('LIVE MILESTONES '):])for l in cl if l.startswith('LIVE MILESTONES {')]
   smt_at=next(i for i,l in enumerate(cl)if l.startswith('LIVE SMT WIRE COMPLETE'))
   if pause or negative:assert not depths and not virtuals
   else:
    assert depths==[expected_depth]and virtuals==[expected_virtual],(depths,virtuals)
    depth_at=next(i for i,l in enumerate(cl)if l.startswith('LIVE DEPTH {'));virt_at=next(i for i,l in enumerate(cl)if l.startswith('LIVE VIRTUAL {'));assert smt_at<depth_at<virt_at
   if pause:
    assert not statesout and not ms and not any(l.startswith('LIVE STATE COMMITTED')for l in cl) and smt_at<next(i for i,l in enumerate(cl)if l.startswith('LIVE JOINT DURABLE BARRIER {'));ph=exact(p0,proof);sh=exact(s0,pending if pause==1 else pending_full)
   elif negative:
    assert c.returncode==2 and cerr==b'native live archive state handoff refused\n' and not statesout and not ms and not any(l.startswith('LIVE STATE COMMITTED')for l in cl);assert (tree(p0),tree(s0))==before;ph={n:sha(v)for n,v in sorted(before[0].items())};sh={n:sha(v)for n,v in sorted(before[1].items())}
   else:
    assert c.returncode==0 and not cerr and ms==[expected_ms]and statesout==[expected_final],(c.returncode,cerr,ms,statesout)
    assert f'LIVE STATE COMMITTED SAME PID {c.pid}'in cl and virt_at<next(i for i,l in enumerate(cl)if l.startswith('LIVE MILESTONES {'))<next(i for i,l in enumerate(cl)if l.startswith('LIVE STATE {'))
    ph=exact(p0,proof);sh=exact(s0,states[-1]);
    if label=='cold-repeat':assert before==(tree(p0),tree(s0))
   assert sorted(x.name for x in consumer.glob('*.bin'))==['archive.bin','headers.bin','local-complement.bin','metadata.bin','plan.bin']
   (case_dir/'client.log').write_bytes(out);(case_dir/'server.log').write_bytes(serverout)
   result=dict(case=label,consumer_pid=c.pid,producer_pid=s.pid,consumer_code=c.returncode,actual_sigkill=bool(pause),pause_phase=pause,negative=negative,legacy_scope4_client=legacy,proof_files=len(ph),state_files=len(sh),proof_hashes=ph,state_hashes=sh,milestones=ms,barrier_status=expected_ms['statuses'][1]if pause else None,archive_state=statesout[0]if statesout else None,stderr=cerr.decode(errors='replace')[:1024],elapsed_seconds=round(time.monotonic()-t,3),current_admission_allowed=False,active_current_state_write_allowed=False,**transport);cases.append(result);print('PASS',label,transport['actual_events'],len(ph),len(sh),c.returncode,flush=True)
  except BaseException:
   (case_dir/'client-debug.txt').write_bytes(out+b'\n'+cerr);(case_dir/'server-debug.txt').write_bytes(serverout+b'\n'+serr);print('FAIL',label,out[-3000:].decode(errors='replace'),cerr,serverout[-1200:].decode(errors='replace'),serr,file=sys.stderr,flush=True);raise
  finally:stop(c);stop(s);check()
 one('kill-partial-map',pause=1,expected_before=({},{}))
 one('kill-complete-joint',pause=2,expected_before=(proof,pending))
 one('fresh-resume',expected_before=(proof,pending_full));one('cold-repeat',expected_before=(proof,states[-1]))
 damaged=a.run_root/'damaged';damaged.mkdir();dp,ds=damaged/'proof',damaged/'state'
 for pre,data in ((dp,proof),(ds,states[-1])):
  for n,b in data.items():(pre.parent/(pre.name+'-'+n)).write_bytes(b)
 f=ds.parent/(ds.name+'-chain-page-'+gen[0]['mapPages'][0]['digest']);b=f.read_bytes();f.write_bytes(bytes([b[0]^1])+b[1:])
 corrupted=(tree(dp),tree(ds));one('corrupt-old-map-page',stores=(dp,ds),negative=True,expected_before=corrupted)
 # Both prior scopes refuse new joint writer and prior actual scope4 writer refuses joint.
 scope4={n:b for n,b in objects.items()if n.startswith('shard-')or n.startswith('manifest-')};scope4['active.manifest']=objects['manifest-'+gen[4]['digest']];assert len(scope4)==86 and len(previous_states[1])==35
 for label,data,old_client in [('valid-prior-scope3-refused',previous_states[1],False),('valid-prior-scope4-refused',scope4,False),('old-scope4-writer-refuses-joint',states[-1],True)]:
  legacy=a.run_root/(label+'-copy');legacy.mkdir();lp,ls=legacy/'proof',legacy/'state'
  for pre,vv in ((lp,proof),(ls,data)):
   for n,b in vv.items():(pre.parent/(pre.name+'-'+n)).write_bytes(b)
  one(label,stores=(lp,ls),negative=True,expected_before=(proof,data),legacy=old_client)
 exact(pp,proof);exact(sp,states[-1]);check();isolation['pid_namespace_init']=1;isolation['reverified_after_children']=True
 report=dict(scope='same-running 459 archival original joint map+UTXO milestone journal controlled actual PID crash/resume, no current',actual_sigkill_count=2,actual_complete_native_streams=len(cases),cases=cases,expected_generations=gen,final_proof_files=8,final_state_files=len(states[-1]),legacy_client_binary_sha256=sha(a.legacy_client.read_bytes()),source_oracle_sha256=sha((H/'oracle.json').read_bytes()),actual_capture_sha256=doc['actual_capture'],producer_binary_sha256=sha(a.server.read_bytes()),consumer_binary_sha256=sha(a.client.read_bytes()),compared_remote_envelope_absence=len(remote),state_recovery_exact=True,current_admission_allowed=False,active_current_state_write_allowed=False,public_network=False,isolation=isolation,elapsed_seconds=round(time.monotonic()-start,3))
 a.receipt.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print('PASS actual native459 scope4 joint milestones two kills/resume/cold/corrupt/legacy scope refusals',len(cases),flush=True)
if __name__=='__main__':main()
