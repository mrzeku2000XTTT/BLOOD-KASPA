#!/usr/bin/env python3
"""First native process records actual prefix, dies or exits; new native
process reopens exact physical evidence before fresh P2P and missing bodies."""
from pathlib import Path
import sys
from restart_oracle import build
D=Path(__file__).resolve().parent;P=D.parent;p=P/'archive-live-on-demand-peer/verify_live.py';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace("j=json.loads((D/'FIXTURES.json').read_text())","o_summary,old_files,anchors,j=build();assert json.loads((D/'ORACLE.json').read_text())==o_summary")
a=s.index('  result=[];all_actual=[]');b=s.index('  assert c.wait(timeout=45)',a)
s=s[:a]+'''  result=[];all_actual=[];loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha'];k=0;local_negative=[]
  generation=o_summary['generation']['digest']
  def journal_tree(prefix):
   return {n.name[len(prefix.name)+1:]:n.read_bytes()for n in sorted(prefix.parent.glob(prefix.name+'-*'))if n.is_file()}
  def verify_wire(lines,attempt,k,challenge,pid):
   act=[];wire=[]
   for line in lines:
    if line.startswith('EVENT '):e,raw=observed_event(line);act.append(e);wire.append(raw)
   assert len(act)==len(attempt['events'])and all(all(e[z]==v for z,v in w.items()if z!='count')for e,w in zip(act,attempt['events'])),(k,len(act),len(attempt['events']))
   req=[raw for e,raw in zip(act,wire)if e['direction']=='send'];res=[raw for e,raw in zip(act,wire)if e['direction']=='recv'];interrupted='true'if attempt['status']=='Unavailable'else'false'
   wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} pong=true challenge={challenge} interrupted={interrupted} rejected=(?:true|false) idle=true requests={len(req)} responses={len(res)}',check,60)
   sr=[];ss=[]
   for line in cl.read_text().splitlines():
    if line.startswith(f'READ REQUEST {k} '):_,_,_,idx,v=line.split(' ',4);assert int(idx)==len(sr);sr.append(bytes.fromhex(v))
    if line.startswith(f'READ RESPONSE {k} '):_,_,_,idx,v=line.split(' ',4);assert int(idx)==len(ss);ss.append(bytes.fromhex(v))
   assert sr==req and ss==res;assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
   return dict(connection=k,process_pid=pid,challenge=challenge,status=attempt['status'],actual_requests=len(req),actual_responses=len(res),retained_after=attempt['retained'],exact_native_sender_receiver_raw=True,official_protoc_checked=True,proof_files_unchanged=len(ph),state_files_unchanged=len(sh),events=act)
  marker='--archive-candidate-only'
  for a in j['cases']:
   name=a['mode'];home=o.run_root/('peer-'+name);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin');local=home/'local-prefix.bin';prefix=home/'record';challenge=594+k;ap=sha(anchors[challenge]);seed_log=home/'seed.out';seed_err=home/'seed.err'
   seed_args=[str(o.requester),'seed-hold'if name=='full'else'seed',str(port),str(local),str(prefix),marker]
   first=subprocess.Popen(seed_args,cwd=home,env=env,stdin=subprocess.PIPE,stdout=seed_log.open('wb'),stderr=seed_err.open('wb'),start_new_session=True)
   try:
    seed_expected=f'RESTART SEED COMMITTED generation={generation} anchor={ap} events=37 retained=11 tx=22 route=803 nonce={challenge} currentAdmission=false PID {first.pid}'
    wait_line(first,seed_log,re.escape(seed_expected),check,160)
    if name=='full':
     assert first.poll()is None;first.kill();assert first.wait(timeout=20)==-9
    else:assert first.wait(timeout=30)==0
   finally:stop(first)
   first_records=seed_log.read_text().splitlines();assert seed_expected in first_records and seed_err.read_bytes()==b''
   assert f'RESTART SEED HANDSHAKE nonce={challenge} PID {first.pid}'in first_records
   first_row=verify_wire(first_records,a['attempts'][0],k,challenge,first.pid);k+=1
   expected_disk=dict(old_files,**{'resume-anchor':anchors[challenge]});assert journal_tree(prefix)==expected_disk and len(expected_disk)==38
   # Separate local negative processes: exact caller pin is required and
   # corrupted bytes or self-consistently rehashed false metadata fail
   # BEFORE any P2P connection, not a negative response from the sender.
   if name=='full':
    for bad in ('wrong-generation','wrong-anchor-pin','corrupt-object','forged-anchor-binding'):
     bh=o.run_root/('negative-'+bad);be=iso.isolated_env(bh);shutil.copyfile(local,bh/'local-prefix.bin');bp=bh/'record';gp=generation;aa=ap
     for n,v in expected_disk.items():(bh/('record-'+n)).write_bytes(v)
     if bad=='wrong-generation':gp='00'*32
     if bad=='wrong-anchor-pin':aa='00'*32
     if bad=='corrupt-object':
      n=next(n for n in sorted(expected_disk)if n.startswith('candidate-object-'));p2=bh/('record-'+n);z=bytearray(p2.read_bytes());z[-1]^=1;p2.write_bytes(z)
     if bad=='forged-anchor-binding':
      p2=bh/'record-resume-anchor';z=bytearray(p2.read_bytes());z[144]^=1;z[-32:]=hashlib.sha256(z[:-32]).digest();p2.write_bytes(z);aa=sha(z)
     before=journal_tree(bp);q=subprocess.run([str(o.requester),'resume',str(port),str(bh/'local-prefix.bin'),str(bp),gp,aa,'full',marker],cwd=bh,env=be,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
     assert q.returncode==2 and q.stderr==b'' and b'RESTART LOCAL REFUSED 'in q.stdout and b'HANDSHAKE'not in q.stdout and b'RESTART RESUMED'not in q.stdout and journal_tree(bp)==before
     local_negative.append(dict(case=bad,rc=q.returncode,local_refusal=q.stdout.decode().strip(),files_unchanged=len(before),no_handshake=True));check()
    assert journal_tree(prefix)==expected_disk
   second=subprocess.Popen([str(o.requester),'resume',str(port),str(local),str(prefix),generation,ap,name,marker],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:
    stdout,err=second.communicate(timeout=150);assert second.returncode==0 and err==b'',(name,second.returncode,stdout[-5000:],err)
   finally:stop(second)
   ls=stdout.decode().splitlines();assert first.pid!=second.pid and first.pid not in(s.pid,c.pid)and second.pid not in(s.pid,c.pid)
   assert f'RESTART PREFIX generation={generation} events=37 retained=11 nextRoute=804 priorNonce={challenge} allLive=false PID {second.pid}'in ls
   assert f'RECONNECT HANDSHAKE attempt=2 nonce={challenge+1} retained=11 PID {second.pid}'in ls
   assert f'RECONNECT GRAPH attempt=2 retained=11 graph={j["expected"]["graph"]}'in ls
   if name=='full':
    z=j['expected'];assert f'RESTART RESUMED generation={generation} recorded=11 new=97 tx=216 batches=15 graph={z["graph"]} body={z["body"]} allLive=false currentAdmission=false archiveStateApplied=false PID {second.pid}'in ls
   else:assert f'RESTART REFUSED mode={name} retained={a["retained"]} candidate=false currentAdmission=false PID {second.pid}'in ls and not any(x.startswith('RESTART RESUMED ')for x in ls)
   second_row=verify_wire(ls,a['attempts'][1],k,challenge+1,second.pid);k+=1
   assert journal_tree(prefix)==expected_disk and sha(local.read_bytes())==j['source_sha']
   row=dict(case=name,seed_pid=first.pid,resume_pid=second.pid,same_sender_pid=c.pid,seed_sigkill_after_stable_commit=name=='full',separate_requester_processes=True,journal_pin=generation,anchor_pin=ap,physical_candidate_files_unchanged=38,independent_physical_bytes=True,recorded_prefix_count=11,newly_received_count=a['retained']-11,mixed_evidence=name=='full',all_live_receive_claim=False,receiver_refused=name!='full',retained=a['retained'],attempts=[{kk:vv for kk,vv in x.items()if kk!='events'}for x in (first_row,second_row)])
   result.append(row);all_actual.append(dict(row,attempts=[first_row,second_row]));print('actual native process restart',name,'seed',first.pid,'resume',second.pid,'retained',a['retained'],'38 candidate + 43 sender files exact',flush=True)
  assert k==8 and len(local_negative)==4
'''+s[b:]
replace("assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])","assert result[0]['mixed_evidence'] and result[0]['newly_received_count']==97 and all(x['receiver_refused']for x in result[1:])")
replace("scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer'","scope='Actual native process restart with exact recorded structural prefix and fresh actual certified graph/body acquisition; mixed archival evidence, not all-live or current'")
replace('cases=all_actual,current_admission=False','cases=all_actual,local_negatives=local_negative,independent_journal=o_summary,acquisition=j["expected"],all_live_receive_claim=False,current_admission=False,archive_state_applied=False')
replace('independent_on_demand_fixture_sha256=sha((D/\'FIXTURES.json\').read_bytes())','independent_restart_oracle_sha256=sha((D/\'ORACLE.json\').read_bytes())')
replace('cases=result,proof_hashes=ph','cases=result,local_negatives=local_negative,independent_journal=o_summary,acquisition=j["expected"],all_live_receive_claim=False,archive_state_applied=False,proof_hashes=ph')
g={'__name__':'dynamic_restart_harness','__file__':str(D/'verify_live.py'),'build':build};exec(compile(s,str(p),'exec'),g)
if __name__=='__main__':g['main']()
