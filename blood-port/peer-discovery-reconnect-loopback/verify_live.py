#!/usr/bin/env python3
"""Actual separately launched native discovery seed and requester, plus
exact same-running archived native reader and its retained original proof."""
from pathlib import Path
import sys,base64,gzip,json,hashlib
from discovery_oracle import build
D=Path(__file__).resolve().parent;P=D.parent;p=P/'archive-live-on-demand-peer/verify_live.py';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace("('producer','server','requester','inputs','plans','run-root','receipt','capture')","('producer','server','requester','discovery','inputs','plans','run-root','receipt','capture')")
replace("j=json.loads((D/'FIXTURES.json').read_text())","j=archive_fixture")
replace("s=c=None","s=c=ds=None")
a=s.index('  result=[];all_actual=[]');b=s.index('  assert c.wait(timeout=45)',a)
s=s[:a]+'''  oracle,comparison=build(port);assert comparison==j
  dseed=o.run_root/'discovery';denv=iso.isolated_env(dseed);dl=dseed/'stdout';de=dseed/'stderr'
  ds=subprocess.Popen([str(o.discovery),str(port)],cwd=dseed,env=denv,stdin=subprocess.DEVNULL,stdout=dl.open('wb'),stderr=de.open('wb'),start_new_session=True)
  v=wait_line(ds,dl,r'DISCOVERY SEED READY 127\\.0\\.0\\.1 (\\d+) target=(\\d+) PID (\\d+) labOnly=true',check,45);seed=int(v[1]);assert seed!=port and int(v[2])==port and int(v[3])==ds.pid and ds.pid not in (s.pid,c.pid)and two_loopback_listeners(seed,port)
  result=[];all_actual=[];loc=o.plans/'local-prefix.bin';assert sha(loc.read_bytes())==j['source_sha'];k=0
  for di,a in enumerate(oracle['plans']):
   name=a['mode'];protocol=a['protocol'];home=o.run_root/('peer-'+name);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin')
   # Only seed port, protocol and original local prefix provided. Target port
   # is discovered from actual addresses, never supplied to requester.
   q=subprocess.Popen([str(o.requester),str(seed),str(protocol),str(home/'local-prefix.bin'),name],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   try:
    stdout,err=q.communicate(timeout=180);assert q.returncode==0 and err==b'',(name,q.returncode,stdout[-5000:],err)
   finally:stop(q)
   ls=stdout.decode().splitlines();assert q.pid not in (s.pid,c.pid,ds.pid) and f'DISCOVERY HANDSHAKE protocol={protocol} nonce={750+di} remote=11 metadataOnly=true PID {q.pid}'in ls
   devents=[];dw=[]
   for line in ls:
    if line.startswith('DISCOVERY EVENT '):e,raw=observed_event(line[len('DISCOVERY '):]);devents.append(e);dw.append(raw)
   assert len(devents)==4 and all(all(e[z]==v for z,v in w.items())for e,w in zip(devents,a['events'])),(name,devents,a['events'])
   wait_line(ds,dl,rf'DISCOVERY SEED CLOSED {di} protocol={protocol} nonce={750+di} clientAdvertised=0 PID {ds.pid}',check,60)
   sevt=[]
   for line in dl.read_text().splitlines():
    if line.startswith(f'DISCOVERY SERVER EVENT {di} '):
     _,_,_,_,idx,direction,x=line.split(' ',6);assert int(idx)==len(sevt);sevt.append((direction,bytes.fromhex(x)))
   assert sevt==[('send'if e['direction']=='recv'else'recv',w)for e,w in zip(devents,dw)]
   row=dict(case=name,requester_pid=q.pid,discovery_pid=ds.pid,protocol=protocol,actual_discovery_accepted=a['status']=='Ok',status=a['status'],no_address_credential_or_authority=True,client_advertised_addresses=0,exact_native_discovery_sender_receiver=True,official_protoc_checked=True)
   if a['status']!='Ok':
    assert f'DISCOVERY REFUSED mode={name} error={a["status"]} dialed=false candidateAuthority=false PID {q.pid}'in ls and not any(x.startswith(('ADDRESS SELECT ','RECONNECT ','LOCAL PREFIX '))for x in ls);row.update(archive_connections=0,candidate_only=False,no_archive_dial=True)
   else:
    ar=j['cases'][di];assert ar['mode']==name and f'DISCOVERY IMPORTED protocol={protocol} seed={seed} candidates=1 response={sha(dw[-1])} candidateAuthority=false PID {q.pid}'in ls
    assert [x for x in ls if x.startswith('ADDRESS SELECT ')]==[f'ADDRESS SELECT attempt={i} port={port} metadataOnly=true'for i in (1,2)]
    res=[x for x in ls if x.startswith('ADDRESS RESULT ')];assert res==['ADDRESS RESULT attempts=1 failures=1 retired=0 completed=0 candidateAuthority=false','ADDRESS RESULT attempts=2 failures=1 retired=0 completed=1 candidateAuthority=false'if name=='full'else'ADDRESS RESULT attempts=2 failures=2 retired=1 completed=0 candidateAuthority=false']
    if name=='full':
     z=j['expected'];tokens=' '.join(f'{key}={z[key]}'for key in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'))
     assert f'RECONNECT ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {q.pid}'in ls
    else:assert f'RECONNECT REFUSED mode={name} retained={ar["retained"]} candidate=false currentAdmission=false PID {q.pid}'in ls and not any(l.startswith('RECONNECT ACQUIRED ')for l in ls)
    cuts=[i for i,line in enumerate(ls)if line.startswith('RECONNECT HANDSHAKE ')];assert len(cuts)==2;cuts.append(len(ls));old=[]
    for i,x in enumerate(ar['attempts']):
     chunk=ls[cuts[i]:cuts[i+1]];retained=0 if i==0 else 11;challenge=594+k
     assert chunk[0]==f'RECONNECT HANDSHAKE attempt={i+1} nonce={challenge} retained={retained} PID {q.pid}'and f'RECONNECT GRAPH attempt={i+1} retained={retained} graph={j["expected"]["graph"]}'in chunk
     act=[];wire=[]
     for line in chunk:
      if line.startswith('EVENT '):e,raw=observed_event(line);act.append(e);wire.append(raw)
     assert len(act)==len(x['events'])and all(all(e[z]==v for z,v in w.items()if z!='count')for e,w in zip(act,x['events']))
     req=[raw for e,raw in zip(act,wire)if e['direction']=='send'];res=[raw for e,raw in zip(act,wire)if e['direction']=='recv'];interrupted='true'if x['status']=='Unavailable'else'false'
     wait_line(c,cl,rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} pong=true challenge={challenge} interrupted={interrupted} rejected=(?:true|false) idle=true requests={len(req)} responses={len(res)}',check,60)
     sr=[];ss=[]
     for line in cl.read_text().splitlines():
      if line.startswith(f'READ REQUEST {k} '):_,_,_,idx,v=line.split(' ',4);assert int(idx)==len(sr);sr.append(bytes.fromhex(v))
      if line.startswith(f'READ RESPONSE {k} '):_,_,_,idx,v=line.split(' ',4);assert int(idx)==len(ss);ss.append(bytes.fromhex(v))
     assert sr==req and ss==res and exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
     old.append(dict(connection=k,attempt=i+1,challenge=challenge,status=x['status'],retained=x['retained'],actual_requests=len(req),actual_responses=len(res),exact_native_sender_receiver_raw=True,official_protoc_checked=True,events=act));k+=1
    row.update(archive_connections=2,archive_reader_pid=c.pid,discovered_target=port,manager_attempts=2,candidate_only=name=='full',retained=ar['retained'],attempts=[{kk:vv for kk,vv in x.items()if kk!='events'}for x in old])
   assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
   row.update(proof_files_unchanged=len(ph),state_files_unchanged=len(sh));result.append(row)
   cap=dict(row,discovery_events=devents)
   if a['status']=='Ok':cap['attempts']=old
   all_actual.append(cap);print('actual native discovery',name,'protocol',protocol,'result',a['status'],'archive connections',row['archive_connections'],'all 43 sender files unchanged',flush=True)
  assert k==8 and len(result)==13 and ds.wait(timeout=45)==0 and de.read_bytes()==b''
'''+s[b:]
replace("assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])","assert result[0]['candidate_only'] and all(x['no_archive_dial']for x in result[4:])")
replace("scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer'","scope='Actual isolated native v10/v11 address exchange and bounded metadata-only target selection integrated with verified archival reconnect; no public/current authority'")
replace('cases=all_actual,current_admission=False','cases=all_actual,local_seed_port=seed,local_discovered_target=port,discovery_server_pid=ds.pid,independent_discovery_oracle=oracle,acquisition=j["expected"],current_admission=False,archive_state_applied=False')
replace("independent_on_demand_fixture_sha256=sha((D/'FIXTURES.json').read_bytes())","independent_archive_fixture_sha256=oracle['archive_prior_fixture_sha256'],independent_discovery_oracle_sha256=sha(json.dumps(oracle,sort_keys=True,separators=(',',':')).encode())")
replace('cases=result,proof_hashes=ph','cases=result,local_seed_port=seed,local_discovered_target=port,discovery_server_pid=ds.pid,independent_discovery_oracle=oracle,acquisition=j["expected"],archive_state_applied=False,proof_hashes=ph')
replace('finally:stop(c);stop(s);check()','finally:stop(ds);stop(c);stop(s);check()')
R=P/'archive-live-dynamic-reconnect';raw=gzip.decompress(base64.b64decode((R/'FIXTURES.json.gz.b64').read_bytes()));assert hashlib.sha256(raw).hexdigest()=='a1df69473baad90bd95a582415e9cfadbbbe9cbd4bd6bb14c57b3f93a00145ae'
def two_loopback_listeners(a,b):
 expected={f'0100007F:{a:04X}',f'0100007F:{b:04X}'}
 seen={x.split()[1]for x in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(x.split())>3 and x.split()[3]=='0A'}
 assert seen==expected and not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),seen
 return True
g={'__name__':'discovery_archive_harness','__file__':str(D/'verify_live.py'),'build':build,'archive_fixture':json.loads(raw),'two_loopback_listeners':two_loopback_listeners};exec(compile(s,str(p),'exec'),g)
if __name__=='__main__':g['main']()
