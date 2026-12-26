#!/usr/bin/env python3
"""Exact prior same-running archive sender harness; independent native receiver
has LOCAL prefix only, actual requests derived from received locators/headers."""
from pathlib import Path
import hashlib,sys
D=Path(__file__).resolve().parent;P=D.parent;p=P/'archive-live-on-demand-peer/verify_live.py';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace(";j=json.loads((D/'FIXTURES.json').read_text());assert j['prior_actual_capture_sha256']==sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes())",";j=json.loads((D/'FIXTURES.json').read_text());assert j['local_count']==211")
a=s.index('  result=[];all_actual=[]');b=s.index('  assert c.wait(timeout=45)',a)
s=s[:a]+'''  result=[];all_actual=[];loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha']
  for k,a in enumerate(j['cases']):
   name=a['mode'];home=o.run_root/('peer-'+name);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin')
   q=subprocess.Popen([str(o.requester),str(port),str(home/'local-prefix.bin'),name],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:
    stdout,err=q.communicate(timeout=120);assert q.returncode==0 and err==b'',(name,q.returncode,stdout[-2500:],err)
   finally:stop(q)
   ls=stdout.decode().splitlines();assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}' in ls and q.pid not in (s.pid,c.pid)
   locline=f'LOCAL PREFIX count=212 point={j["expected"]["point"]} tip={j["local_tip"]} root={j["local_root"]} sequence={j["local_sequence"]} source={j["source_sha"]} archivalOnly=true currentAdmission=false'
   assert locline in ls
   if name=='full':
    z=j['expected'];tokens=' '.join(f'{key}={z[key]}'for key in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'))
    assert f'DYNAMIC ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {q.pid}'in ls,(ls[-3:],tokens)
   else:assert f'DYNAMIC REFUSED mode={name} candidate=false currentAdmission=false PID {q.pid}'in ls and not any(l.startswith('DYNAMIC ACQUIRED ')for l in ls)
   act=[];wire=[]
   for line in ls:
    if line.startswith('EVENT '):e,raw=observed_event(line);act.append(e);wire.append(raw)
   assert len(act)==len(a['events'])and all(all(e[z]==val for z,val in x.items()if z!='count')for e,x in zip(act,a['events'])),(name,len(act),len(a['events']))
   req=[raw for e,raw in zip(act,wire)if e['direction']=='send'];res=[raw for e,raw in zip(act,wire)if e['direction']=='recv']
   wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} pong=true rejected=(?:true|false) idle=(?:true|false) requests={len(req)} responses={len(res)}',check,60)
   sr=[];ss=[]
   for line in cl.read_text().splitlines():
    if line.startswith(f'READ REQUEST {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(sr);sr.append(bytes.fromhex(x))
    if line.startswith(f'READ RESPONSE {k} '):_,_,_,i,x=line.split(' ',4);assert int(i)==len(ss);ss.append(bytes.fromhex(x))
   assert sr==req and ss==res
   assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
   assert sorted(n.name for n in home.glob('*.bin'))==['local-prefix.bin'] and sha((home/'local-prefix.bin').read_bytes())==j['source_sha']
   row=dict(case=name,requester_pid=q.pid,server_pid=c.pid,local_prefix_verified=True,matched_pong=True,actual_requests=len(req),actual_responses=len(res),candidate_only=name=='full',receiver_refused=name!='full',exact_native_sender_receiver_raw=True,official_protoc_checked=True,proof_files_unchanged=len(ph),state_files_unchanged=len(sh));result.append(row);all_actual.append(dict(**row,events=act));print('actual native dynamic archive',name,'requests',len(req),'responses',len(res),'all43 sender files unchanged; receiver historical evidence only',flush=True)
'''+s[b:]
replace("assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])","assert result[0]['candidate_only'] and all(x['receiver_refused']for x in result[1:])")
replace("scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer'","scope='Actual isolated dynamic native locator intersection/ancestry acquisition from same-running verified archive peer; local prefix replay only; structural historical candidate, no current or archive state apply'")
replace('cases=all_actual,current_admission=False','cases=all_actual,local_source_sha256=j["source_sha"],acquisition=j["expected"],known_echo=j["known_echo"],unavailable_nonancestor_row=j["unavailable_nonancestor_row"],current_admission=False,archive_state_applied=False')
replace('cases=result,proof_hashes=ph','cases=result,acquisition=j["expected"],local_source_sha256=j["source_sha"],known_echo=j["known_echo"],unavailable_nonancestor_row=j["unavailable_nonancestor_row"],archive_state_applied=False,proof_hashes=ph')
g={'__name__':'dynamic_archive_harness','__file__':str(D/'verify_live.py')};exec(compile(s,str(p),'exec'),g)
if __name__=='__main__':g['main']()
