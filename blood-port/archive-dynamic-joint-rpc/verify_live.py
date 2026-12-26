#!/usr/bin/env python3
from pathlib import Path
import sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-replay'
sys.dont_write_bytecode=True
s=runpy.run_path(str(OLD/'verify_live.py'),run_name='prior_scope6_harness')['s']
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
a=s.index('  def clone(name,rows):');b=s.index('  assert c.wait(timeout=45)',a)
s=s[:a]+'''  Q=P/'archive-dynamic-joint-rpc';qr=runpy.run_path(str(Q/'rpc_oracle.py'),run_name='independent_official_archive_rpc')
  import struct
  rpc_home=o.run_root/'rpc';rpc_env=iso.isolated_env(rpc_home)
  rpc_all=[];first_events=None;k=0
  def query(name,req,code,want,path,rpc_port,q,p,wfiles):
   inp=rpc_home/(name+'.req');hdr=rpc_home/(name+'.hdr');rsp=rpc_home/(name+'.out');inp.write_bytes(b''.join(b'\\0'+struct.pack('>I',len(x))+x for x in req))
   t=subprocess.Popen(['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','45','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(hdr),'--output',str(rsp),f'http://127.0.0.1:{rpc_port}'+path],cwd=rpc_home,env=rpc_env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   try:
    u,v=t.communicate(timeout=50);assert t.returncode==0 and not u and not v,(name,t.returncode,u,v)
   finally:stop(t)
   ht=hdr.read_bytes();assert ht.startswith(b'HTTP/2 200') and re.search(rb'(?im)^grpc-status:\\s*'+str(code).encode()+rb'\\r?$',ht),(name,ht)
   raw=rsp.read_bytes();pos=0;ans=[]
   while pos<len(raw):
    assert pos+5<=len(raw) and raw[pos]==0;sz=int.from_bytes(raw[pos+1:pos+5],'big');assert sz<=524288 and pos+5+sz<=len(raw);ans.append(raw[pos+5:pos+5+sz]);pos+=5+sz
   assert ans==want,(name,len(ans),len(want),[(len(x),len(y),sha(x),sha(y))for x,y in zip(ans,want)if x!=y])
   texts=[qr['roundtrip']('KaspadResponse',x)for x in ans];assert t.pid not in (q.pid,c.pid,s.pid)
   hashes=exact_disk(p,wfiles);assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
   result=dict(case=name,client_pid=t.pid,native_rpc_pid=q.pid,grpc_status=code,path=path,requests=len(req),responses=len(ans),request_sha256=sha(inp.read_bytes()),response_sha256=sha(raw),response_bytes=len(raw),official_exact=True,physical_files=len(hashes),all_physical_unchanged=True,actual_responses_hex=[x.hex()for x in ans],official_decodes=texts)
   rpc_all.append(result);print('actual archive official format',name,'grpc',code,'responses',len(ans),'files',len(hashes),flush=True)
   return result
  def one(name,action,rev,old):
   nonlocal first_events,k
   p=prefix;before=tree(p);assert before==old;home=o.run_root/('peer-'+name);env=iso.isolated_env(home);shutil.copyfile(loc,home/'local-prefix.bin')
   out=home/'stdout';err=home/'stderr';q=subprocess.Popen([str(o.requester),str(port),str(home/'local-prefix.bin'),'full',str(o.supplement.resolve()),action,str(p),'--archive-skip-pow-only'],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=out.open('wb'),stderr=err.open('wb'),start_new_session=True)
   try:
    st=joint_status[rev];m=wait_line(q,out,r'DYNAMIC JOINT RPC READY 127\\.0\\.0\\.1 (\\d+) PID (\\d+) REV (\\d+) ROW (\\d+) ROOT ([0-9a-f]{64}) JOINT ([0-9a-f]{64}) STATE ([0-9a-f]{64}) PATH (\\S+) archivalOnly=true currentAdmission=false',check,240)
    rp=int(m[1]);assert int(m[2])==q.pid and int(m[3])==rev and int(m[4])==st['row'] and m[5]==st['verifiedDiskRoot'] and m[6]==st['jointGeneration'] and m[7]==st['stateGeneration'] and m[8].endswith(st['jointGeneration'])
    # The upstream reader is intentionally still alive during the first query.
    bound=[x.split()[1]for x in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(x.split())>3 and x.split()[3]=='0A'];assert f'0100007F:{rp:04X}' in bound and set(bound)<={f'0100007F:{rp:04X}',f'0100007F:{port:04X}'} and not any(len(x.split())>3 and x.split()[3]=='0A' for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),bound
    assert q.pid not in (s.pid,c.pid);hashes=exact_disk(p,states[rev]);ls=out.read_text().splitlines();assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}'in ls
    assert [json.loads(l[len('DYNAMIC JOINT STATE '):])for l in ls if l.startswith('DYNAMIC JOINT STATE {')]==[st]
    assert next(i for i,l in enumerate(ls)if l.startswith('DYNAMIC ARCHIVE STATE '))<next(i for i,l in enumerate(ls)if l.startswith('DYNAMIC JOINT STATE '))<next(i for i,l in enumerate(ls)if l.startswith('DYNAMIC JOINT RPC READY '))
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
    assert sr==req and ss==res;tests=qr['cases'](rev);local=[]
    for j0,(label,requests,code,ans,path)in enumerate(tests,1):
     local.append(query(label,requests,code,ans,path,rp,q,p,states[rev]));wait_line(q,out,rf'DYNAMIC JOINT RPC CONNECTION {j0} CLOSED PID {q.pid}',check,60)
    assert q.wait(timeout=45)==0 and err.read_bytes()==b'' and f'DYNAMIC JOINT RPC CLOSED PID {q.pid} archivalOnly=true currentAdmission=false' in out.read_text().splitlines()
    assert exact_disk(p,states[rev])==hashes;assert sorted(n.name for n in home.glob('*.bin'))==['local-prefix.bin']
    row=dict(case=name,action=action,requester_pid=q.pid,server_pid=c.pid,native_rpc_pid=q.pid,actual_application_events=146,actual_requests=26,actual_responses=120,exact_native_sender_receiver_raw=True,official_protoc_roundtrip=True,actual_event_digest=sha(json.dumps(act,separators=(',',':')).encode()),same_raw_as_first=True,archive_identity=ad['identity'],joint_status=st,state_files=len(hashes),state_hashes=hashes,all_query_files_unchanged=True,query_cases=[{a:b for a,b in x.items()if a not in ('actual_responses_hex','official_decodes')}for x in local],current_admission=False,active_current_state_write=False)
    result.append(row);all_actual.append(dict(**row,events=act if k==0 else [],actual_rpc=local));k+=1
   finally:stop(q)
  one('forward-query','run-query',1,{})
  one('inverse-query','reverse-query',2,states[1])
  exact_disk(prefix,states[2]);assert k==2 and len(rpc_all)==12 and sum(x['responses']for x in rpc_all)==22
'''+s[b:]
replace("assert len(result)==8 and result[0]['actual_sigkill'] and result[1]['state_files']==108 and result[4]['state_files']==156 and all(x['unchanged'] for x in result[5:])","assert len(result)==2 and result[0]['state_files']==108 and result[1]['state_files']==156 and all(x['all_query_files_unchanged']for x in result)")
replace('eight actual re-acquisition and recovery processes','two actual same-process archival query services')
assert s.count('actual_sigkills=1,final_exact_files=156')==2
s=s.replace('actual_sigkills=1,final_exact_files=156','actual_sigkills=0,final_exact_files=156,official_archival_rpc_cases=12,actual_official_responses=22')
g={'__name__':'dynamic_joint_rpc_harness','__file__':str(P/'archive-live-dynamic-receiver/verify_live.py')};exec(compile(s,str(OLD/'verify_live.py'),'exec'),g)
if __name__=='__main__':g['main']()
