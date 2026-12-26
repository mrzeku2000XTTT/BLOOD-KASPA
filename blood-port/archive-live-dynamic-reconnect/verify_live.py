#!/usr/bin/env python3
"""Actual native fresh P2P connections, with observed server interruption and
retry. Exact same-process verified archival sender; no response input locally."""
from pathlib import Path
from materialize import load
import sys
D=Path(__file__).resolve().parent;P=D.parent;p=P/'archive-live-on-demand-peer/verify_live.py';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace("json.loads((D/'FIXTURES.json').read_text())","json.loads(fixture_raw)")
replace("sha((D/'FIXTURES.json').read_bytes())","sha(fixture_raw)")
a=s.index('  result=[];all_actual=[]');b=s.index('  assert c.wait(timeout=45)',a)
s=s[:a]+'''  result=[];all_actual=[];loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha'];k=0
  for a in j['cases']:
   name=a['mode'];home=o.run_root/('peer-'+name);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin')
   q=subprocess.Popen([str(o.requester),str(port),str(home/'local-prefix.bin'),name],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:
    stdout,err=q.communicate(timeout=180);assert q.returncode==0 and err==b'',(name,q.returncode,stdout[-4000:],err)
   finally:stop(q)
   ls=stdout.decode().splitlines();assert q.pid not in (s.pid,c.pid)
   locline=f'LOCAL PREFIX count=212 point={j["expected"]["point"]} tip={j["local_tip"]} root={j["local_root"]} sequence={j["local_sequence"]} source={j["source_sha"]} archivalOnly=true currentAdmission=false'
   assert locline in ls
   if name=='full':
    z=j['expected'];tokens=' '.join(f'{key}={z[key]}'for key in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'))
    assert f'RECONNECT ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {q.pid}'in ls,(ls[-3:],tokens)
   else:assert f'RECONNECT REFUSED mode={name} retained={a["retained"]} candidate=false currentAdmission=false PID {q.pid}'in ls and not any(l.startswith('RECONNECT ACQUIRED ')for l in ls)
   cuts=[i for i,line in enumerate(ls)if line.startswith('RECONNECT HANDSHAKE ')];assert len(cuts)==2;cuts.append(len(ls));obs=[]
   for i,x in enumerate(a['attempts']):
    chunk=ls[cuts[i]:cuts[i+1]];retained=0 if i==0 else 11;challenge=594+k
    assert chunk[0]==f'RECONNECT HANDSHAKE attempt={i+1} nonce={challenge} retained={retained} PID {q.pid}'
    assert f'RECONNECT GRAPH attempt={i+1} retained={retained} graph={j["expected"]["graph"]}' in chunk
    if x['status']=='Unavailable':assert f'RECONNECT INTERRUPTED attempt={i+1} retained={x["retained"]} nextRoute={x["next_route"]} currentAdmission=false'in chunk
    else:assert not any(y.startswith('RECONNECT INTERRUPTED ')for y in chunk)
    act=[];wire=[]
    for line in chunk:
     if line.startswith('EVENT '):e,raw=observed_event(line);act.append(e);wire.append(raw)
    assert len(act)==len(x['events'])and all(all(e[z]==v for z,v in w.items()if z!='count')for e,w in zip(act,x['events'])),(name,i,len(act),len(x['events']))
    req=[raw for e,raw in zip(act,wire)if e['direction']=='send'];res=[raw for e,raw in zip(act,wire)if e['direction']=='recv'];interrupted='true'if x['status']=='Unavailable'else'false'
    wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} pong=true challenge={challenge} interrupted={interrupted} rejected=(?:true|false) idle=true requests={len(req)} responses={len(res)}',check,60)
    sr=[];ss=[]
    for line in cl.read_text().splitlines():
     if line.startswith(f'READ REQUEST {k} '):_,_,_,idx,v=line.split(' ',4);assert int(idx)==len(sr);sr.append(bytes.fromhex(v))
     if line.startswith(f'READ RESPONSE {k} '):_,_,_,idx,v=line.split(' ',4);assert int(idx)==len(ss);ss.append(bytes.fromhex(v))
    assert sr==req and ss==res
    assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
    row=dict(connection=k,attempt=i+1,challenge=challenge,status=x['status'],retained_before=retained,retained_after=x['retained'],actual_requests=len(req),actual_responses=len(res),exact_native_sender_receiver_raw=True,official_protoc_checked=True,proof_files_unchanged=len(ph),state_files_unchanged=len(sh));obs.append(dict(**row,events=act));k+=1
   assert sorted(n.name for n in home.glob('*.bin'))==['local-prefix.bin'] and sha((home/'local-prefix.bin').read_bytes())==j['source_sha']
   row=dict(case=name,requester_pid=q.pid,server_pid=c.pid,local_prefix_verified=True,only_transient_candidate_cache=True,same_requester_process_two_fresh_connections=True,candidate_only=name=='full',receiver_refused=name!='full',retained=a['retained'],attempts=[{kk:vv for kk,vv in x.items()if kk!='events'}for x in obs]);result.append(row);all_actual.append(dict(row,attempts=obs));print('actual native reconnect',name,'retained',a['retained'],'two authenticated separate h2c connections; all43 unchanged',flush=True)
  assert k==8
'''+s[b:]
replace("assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])","assert result[0]['candidate_only'] and result[0]['retained']==108 and all(x['receiver_refused']for x in result[1:])")
replace("scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer'","scope='Actual native two-connection bounded archival transient candidate acquisition; re-authenticated identity/keepalive and graph; no current or archival state apply'")
replace('cases=all_actual,current_admission=False','cases=all_actual,local_source_sha256=j["source_sha"],acquisition=j["expected"],known_echo=j["known_echo"],unavailable_nonancestor_row=j["unavailable_nonancestor_row"],current_admission=False,archive_state_applied=False')
replace('cases=result,proof_hashes=ph','cases=result,acquisition=j["expected"],local_source_sha256=j["source_sha"],known_echo=j["known_echo"],unavailable_nonancestor_row=j["unavailable_nonancestor_row"],archive_state_applied=False,proof_hashes=ph')
g={'__name__':'dynamic_reconnect_harness','__file__':str(D/'verify_live.py'),'fixture_raw':load('FIXTURES')};exec(compile(s,str(p),'exec'),g)
if __name__=='__main__':g['main']()
