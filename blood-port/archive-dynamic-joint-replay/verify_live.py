#!/usr/bin/env python3
"""One actual upstream459 verified archive reader; eight independent actual
146-frame dynamic receivers. Proof, typed/map durability, real kill/recovery,
all independent physical bytes and same active pointer checked."""
from pathlib import Path
import runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;D=P/'archive-dynamic-admission';sys.dont_write_bytecode=True
s=runpy.run_path(str(D/'verify_live.py'),run_name='prior_actual_dynamic_admission_harness')['s']
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
# Prior source verifies actual upstream459 and unchanged sender objects.
a=s.index('  result=[];all_actual=[]');b=s.index('  assert c.wait(timeout=45)',a)
s=s[:a]+'''  result=[];all_actual=[];loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha']
  J=P/'archive-dynamic-joint-replay';jo=runpy.run_path(str(J/'oracle.py'),run_name='independent_dynamic_joint_oracle');doc,objects=jo['build']();assert doc==json.loads((J/'oracle.json').read_text())
  gen=doc['generations'];keys=('scope','archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','jointGeneration','jointPrevious','stateGeneration','chainSource','pathPin','highest','mapImageDigests','mapRemoved','mapAdded','changedMapPages','removedIdsAbsent','common','removed','added','localExtraRow','localExtraSelected','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed')
  joint_status=[{k:g[k]for k in keys}for g in gen];acc={};states=[]
  for g in gen:
   for n in g['stateObjects']+g['changedMapObjects']+["manifest-"+g['digest'],"joint-manifest-"+g['jointGeneration']]:acc[n]=objects[n]
   states.append(dict(acc,**{'active.manifest':objects['joint-manifest-'+g['jointGeneration']]}))
  assert [len(x)for x in states]==[60,108,156] and len(objects)==155
  g1=gen[1];pending=dict(states[0]);pending.update({n:objects[n]for n in g1['stateObjects']+['manifest-'+g1['digest'],g1['changedMapObjects'][0]]});assert len(pending)==78 and pending['active.manifest']==states[0]['active.manifest']
  own=o.run_root/'dynamic-joint';own.mkdir();prefix=own/'joint';sender_state=tree(sp);assert len(sender_state)==35
  absent=0;consumer_inputs=[o.requester.read_bytes(),loc.read_bytes(),o.supplement.read_bytes()]
  for z in j['cases'][0]['events']:
   if z['direction']!='recv' or z['field'] not in (2,41,5,54) or z['wire_bytes']<=32:continue
   raw=bytes.fromhex(z['wire_hex']);_,_,_,body=envelope(raw)
   assert all(raw not in b and raw.hex().encode()not in b and body not in b for b in consumer_inputs),(z['field'],z['wire_sha256']);absent+=1
  assert absent==119
  def clone(name,rows):
   f=o.run_root/name;f.mkdir();p=f/'joint';forbidden=False
   for n,v in rows.items():(f/(p.name+'-'+n)).write_bytes(v)
   return p
  first_events=None;k=0
  def one(name,action,want,expected_rev=None,old=None,kill=False,negative=None,use_prefix=None):
   nonlocal first_events,k
   p=prefix if use_prefix is None else use_prefix;before=tree(p);assert before==old,(name,len(before),len(old));home=o.run_root/('peer-'+name);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin')
   out=home/'stdout';err=home/'stderr';q=subprocess.Popen([str(o.requester),str(port),str(home/'local-prefix.bin'),'full',str(o.supplement.resolve()),action,str(p),'--archive-skip-pow-only'],cwd=home,env=env,stdin=subprocess.PIPE if kill else subprocess.DEVNULL,stdout=out.open('wb'),stderr=err.open('wb'),start_new_session=True)
   try:
    if kill:
     m=wait_line(q,out,r'DYNAMIC JOINT BARRIER (\\{.*\\})',check,240);assert json.loads(m[1])==joint_status[0];exact_disk(p,want);q.kill();assert q.wait(timeout=20)==-9
    else:assert q.wait(timeout=240)==(1 if negative else 0),(name,q.returncode,err.read_text(),out.read_text()[-1500:])
    ls=out.read_text().splitlines();es=err.read_text();assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls and q.pid not in (s.pid,c.pid)
    z=j['expected'];tokens=' '.join(f'{key}={z[key]}'for key in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'));acquisition=f'DYNAMIC ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {q.pid}';assert acquisition in ls
    gate='DYNAMIC STATE GATE missingComplement=refused mutatedComplement=refused currentAdmission=false';assert gate in ls
    x=ad['checkpoints'];dr=ad['expected_diff'];ar=f'DYNAMIC ARCHIVE STATE identity={ad["identity"]} local={ad["local_prefix_pin"]} complement={ad["supplement_sha256"]} pointRoot={ad["point"]["root"]} localRoot={x["211"]["root"]} highRoot={x["320"]["root"]} highSequence={x["320"]["sequence"]} highCheckpoint={x["320"]["pin"]} diff={dr["digest"]} localCount=203 highCount=422 remoteBodies=108 localPrefixBodies=211 localExtraBodies=1 localExtraRow=319 localExtraInHighPast=false originalOrdinary=109 removed=11 added=230 selectedSteps=40 archiveOnly=true trustedPruningAdoption=false currentAdmission=false activeCurrentWrite=false'
    assert ar in ls and ls.index(acquisition)<ls.index(gate)<ls.index(ar)
    if kill:assert not es and not any(l.startswith('DYNAMIC JOINT STATE ')for l in ls)
    elif negative:assert negative in es and not any(l.startswith('DYNAMIC JOINT STATE ')or l.startswith('DYNAMIC JOINT BARRIER ')for l in ls),(negative,es)
    else:
     assert not es;found=[json.loads(l[len('DYNAMIC JOINT STATE '):])for l in ls if l.startswith('DYNAMIC JOINT STATE {')];assert found==[joint_status[expected_rev]],(name,found,joint_status[expected_rev]);assert ls.index(ar)<next(i for i,l in enumerate(ls)if l.startswith('DYNAMIC JOINT STATE '))
    act=[];wire=[]
    for l in ls:
     if l.startswith('EVENT '):e,raw=observed_event(l);act.append(e);wire.append(raw)
    assert len(act)==146 and act==previous['cases'][0]['events'] and all(all(e[z]==val for z,val in x.items()if z!='count')for e,x in zip(act,j['cases'][0]['events']))
    if first_events is None:first_events=act
    else:assert act==first_events
    req=[raw for e,raw in zip(act,wire)if e['direction']=='send'];res=[raw for e,raw in zip(act,wire)if e['direction']=='recv'];assert len(req)==26 and len(res)==120
    wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} pong=true rejected=false idle=true requests=26 responses=120',check,60)
    sr=[];ss=[]
    for l in cl.read_text().splitlines():
     if l.startswith(f'READ REQUEST {k} '):_,_,_,i,x=l.split(' ',4);assert int(i)==len(sr);sr.append(bytes.fromhex(x))
     if l.startswith(f'READ RESPONSE {k} '):_,_,_,i,x=l.split(' ',4);assert int(i)==len(ss);ss.append(bytes.fromhex(x))
    assert sr==req and ss==res;hashes=exact_disk(p,want);assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check();assert sorted(n.name for n in home.glob('*.bin'))==['local-prefix.bin']
    row=dict(case=name,action=action,requester_pid=q.pid,server_pid=c.pid,actual_sigkill=kill,receiver_code=q.returncode,actual_requests=26,actual_responses=120,actual_application_events=146,exact_native_sender_receiver_raw=True,official_protoc_roundtrip=True,actual_event_digest=sha(json.dumps(act,separators=(',',':')).encode()),same_raw_as_first=True,missing_and_mutated_local_complement_refused=True,archive_identity=ad['identity'],joint_status=joint_status[0]if kill else (None if negative else joint_status[expected_rev]),state_files=len(hashes),state_hashes=hashes,unchanged=before==want,current_admission=False,active_current_state_write=False,stderr=es[:1000]);result.append(row);capture_row=dict(**row)
    if k==0:capture_row['events']=act
    all_actual.append(capture_row);k+=1;print('actual dynamic146 scope6',name,'rc',q.returncode,'exact files',len(hashes),flush=True)
   finally:stop(q)
  one('kill-stage','seed-stage',pending,old={},kill=True)
  one('fresh-resume','run',states[1],1,old=pending)
  one('cold-high','status',states[1],1,old=states[1])
  one('inverse','reverse',states[2],2,old=states[1])
  one('cold-inverse','status',states[2],2,old=states[2])
  one('stale-forward','run',states[2],old=states[2],negative='dynamic joint forward stale')
  damaged=dict(states[2]);n='joint-manifest-'+gen[0]['jointGeneration'];raw=damaged[n];damaged[n]=bytes([raw[0]^1])+raw[1:];bad=clone('corrupt-old-joint-copy',damaged);one('corrupt-old-joint','status',damaged,old=damaged,negative='dynamic joint checkpoint refused',use_prefix=bad)
  legacy=clone('actual-prior-scope3-copy',sender_state);one('valid-prior-scope3','run',sender_state,old=sender_state,negative='dynamic joint checkpoint refused',use_prefix=legacy)
  exact_disk(prefix,states[2]);assert k==8
'''+s[b:]
replace("assert result[0]['archival_state_verified'] and all(x['receiver_refused']for x in result[1:])","assert len(result)==8 and result[0]['actual_sigkill'] and result[1]['state_files']==108 and result[4]['state_files']==156 and all(x['unchanged'] for x in result[5:])")
replace("scope='Actual isolated dynamic native locator/108 remote original blocks then full verified archival state; local prefix211 + independent local-only row319 after acquisition; no current or durable state write'","scope='Actual isolated dynamic native locator/108 remote original blocks then original scope6 joint typed state and selected map, eight actual re-acquisition and recovery processes; no current or public peers'")
replace("archive_state_applied=False,archival_state_verified=True,archive_checkpoint_identity=ad['identity'],local_complement_sha256=ad['supplement_sha256'],local_only_row=319,remote_body_rows=108","archive_state_applied=True,archival_state_verified=True,archive_checkpoint_identity=ad['identity'],local_complement_sha256=ad['supplement_sha256'],local_only_row=319,remote_body_rows=108,original_joint_scope=6,joint_route=doc['route'],actual_sigkills=1,final_exact_files=156")
replace("archive_state_applied=False,archival_state_verified=True,actual_dynamic_reference_capture_sha256", "archive_state_applied=True,archival_state_verified=True,original_joint_scope=6,joint_route=doc['route'],joint_generations=joint_status,joint_oracle_sha256=sha((J/'oracle.json').read_bytes()),actual_sigkills=1,final_exact_files=156,actual_dynamic_reference_capture_sha256")
g={'__name__':'dynamic_joint_replay_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(D/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
