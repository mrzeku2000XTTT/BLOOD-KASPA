"""Actual fixed-port, read-only configured archive process death/restart and scope selection.
Reuses the exact native dual-service and official wire clients, actual prior high/inverse bytes, no new store/peer authority.
"""
from pathlib import Path
import argparse,sys,os,json,hashlib,subprocess as sp,signal,time,re,socket
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--configured-package',type=Path,required=True);a,rest=p.parse_known_args();C=a.configured_package.resolve();sha=lambda b:hashlib.sha256(b).hexdigest();assert sha((C/'SOURCE-SHA256.txt').read_bytes())=='71aa3138efcd383cb346257e6781588eb0c1f160eb257ec32b3f4e326352ca2a'
for line in (C/'SOURCE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha((C/n).read_bytes())==h,n
# Setup only: fresh namespace guard, actual prior source/candidate and exact
# high/inverse copies; previously independent status/sink response oracle.
argv=sys.argv;sys.argv=[str(C/'verify_live.py')]+rest;src=(C/'verify_live.py').read_text();assert src.count('\nfor rev in (1,2):\n')==1;src=src.split('\nfor rev in (1,2):\n')[0];j={'__file__':str(C/'verify_live.py')};exec(compile(src,str(C/'verify_live.py'),'exec'),j);sys.argv=argv
v=j['v'];W=j['W'];U=j['U'];args=j['args'];binary=j['binary'];g=j['g'];maps=j['maps'];copies=j['copies'];want=j['want'];iso=j['iso'];check_all=j['check_all'];query_tape=j['query_tape'];wait_line=j['wait_line'];request=j['request'];response=j['response'];refusal=j['refusal'];custom_req=j['custom_req'];custom_reply=j['custom_reply'];rpc_call=j['rpc_call'];status_codes=j['status_codes'];rows=j['rows'];cmd=j['cmd'];addr=j['addr'];listeners=j['listeners'];fixedp,fixedr=j['reserved_ports']();ports={fixedp,fixedr};records=[];processes=[];scope='custom450-cold-archive-v11'

def tcp_snapshot():
 # /proc/self/net/tcp is the verified fresh network namespace. Inspect
 # LISTEN/TIME_WAIT for only the two configured literal local ports.
 out=[]
 for line in Path('/proc/self/net/tcp').read_text().splitlines()[1:]:
  f=line.split();host,port=f[1].split(':');n=int(port,16)
  if host=='0100007F' and n in ports:out.append(dict(port=n,state=f[3]))
 return sorted(out,key=lambda r:(r['port'],r['state']))

def no_listener():assert not (ports & listeners(os.getpid()));check_all()
def launch(label,rev,rounds,may_fail=False):
 z=g[rev];home=W/label;home.mkdir();tape=home/'pin.bin';query_tape(tape,rev);out=home/'stdout';err=home/'stderr';env=iso['isolated_env'](home/'env');command=cmd(rev,tape,addr(fixedp),addr(fixedr));command[7] if False else None
 # command layout is binary, action, candidate, joint, local, extra,tape,count...
 assert command[7]=='2';command[7]=str(rounds)
 so=out.open('wb');se=err.open('wb');child=sp.Popen(command,cwd=home,env=env,stdin=sp.DEVNULL,stdout=so,stderr=se,start_new_session=True);so.close();se.close();processes.append(child)
 regex=rf'^CONFIGURED COLD READY 127\.0\.0\.1 P2P {fixedp} RPC {fixedr} PID {child.pid} REV {rev} JOINT {z["jointGeneration"]} SCOPE {scope} archivalOnly=true currentAdmission=false$'
 end=time.monotonic()+120
 while time.monotonic()<end:
  if re.search(regex,out.read_text(),re.M):assert listeners(child.pid)==ports;check_all();return child,home,out,err,tape
  if child.poll()is not None:
   if may_fail:return child,home,out,err,tape
   raise AssertionError((label,'configured rebind failed',child.returncode,out.read_text(),err.read_text(),tcp_snapshot()))
  time.sleep(.025)
 raise AssertionError((label,'readiness timeout',out.read_text(),err.read_text()))

def exchange(child,home,out,rev,k,peer_case,kind):
 z=g[rev];pin=z['jointGeneration'];official='/blood.archive.v1.ColdChainArchive/MessageStream_'+pin;status='/blood.archive.v1.ColdChainArchive/ReadStatus_'+pin;check_all();assert listeners(child.pid)==ports
 # Separate official independent P2P client; RPC client is current Python
 # process, not Blood server or a fake native chain response.
 pc=[sys.executable,str(C/'peer_client.py'),'--port',str(fixedp),'--upstream',str(U),'--protoc',str(args.protoc),'--case',peer_case,'--root',str(home/('peer-'+str(k)))]
 if args.grpc_site:pc+=['--grpc-site',str(args.grpc_site.resolve())]
 q=sp.run(pc,cwd=home,capture_output=True,text=True,timeout=90,env=dict(os.environ));assert q.returncode==0 and not q.stderr,(peer_case,q.returncode,q.stdout,q.stderr);pr=json.loads(q.stdout);assert pr['client_pid']!=child.pid
 pong='false'if peer_case=='wrong_network'else'true';rejected='false'if peer_case=='hello_only'else'true';wait_line(child,out,rf'^CONFIGURED COLD PEER CLOSED PID {child.pid} pong={pong} rejected={rejected} archivalOnly=true currentAdmission=false$');assert listeners(child.pid)==ports;check_all()
 if kind=='status':path=status;raw=[custom_req(pin,5),custom_req(pin,6)];expected=[custom_reply(rev,5),custom_reply(rev,6)];code=0
 elif kind=='official':
  h=rows[z['row']]['header'];path=official;raw=[request(v['SINK'],1),request(v['BLUE'],2),request(v['COUNT'],3),request(v['DAG'],4)];expected=[response('GetSinkResponse',1,sink=z['id']),response('getSinkBlueScoreResponse',2,blueScore=h['blueScore']),refusal('getBlockCountResponse',3,v['COUNT_ERR']),refusal('getBlockDagInfoResponse',4,v['DAG_ERR'])];code=0
 elif kind=='stale':path='/blood.archive.v1.ColdChainArchive/ReadStatus_'+g[1]['jointGeneration'];raw=[custom_req(g[1]['jointGeneration'],5)];expected=[];code=12
 else:raise AssertionError(kind)
 actual_code,actual=rpc_call(fixedr,path,raw);assert actual_code==status_codes[code] and actual==expected,(kind,actual_code,code,len(actual),len(expected));wait_line(child,out,rf'^CONFIGURED COLD RPC CLOSED PID {child.pid} ROUND {k} archivalOnly=true currentAdmission=false$');check_all()
 rr=dict(case=home.name,revision=rev,round=k,server_pid=child.pid,actual_peer=pr,rpc_status=code,exact_rpc_responses=len(actual),response_hashes=[sha(x)for x in actual],fixed_p2p=fixedp,fixed_rpc=fixedr,unchanged_joint_files=len(want[rev]),unchanged_candidate_files=157);records.append(rr);print(home.name,'round',k,'peer',peer_case,'RPC',code,len(actual),'PID',child.pid,flush=True)

try:
 # A real process owns both fixed local listeners; one actual complete
 # archived status round, then a competing exact bind refuses unchanged.
 child,home,out,err,tape=launch('initial-high',1,2);initial_pid=child.pid
 exchange(child,home,out,1,1,'hello_only','status');assert child.poll()is None and listeners(child.pid)==ports
 competitor,_,co,ce,_=launch('competing-owner',1,1,True);assert competitor.wait(timeout=20)==2 and not co.read_text() and 'ConfiguredColdIo' in ce.read_text();assert child.poll()is None and listeners(child.pid)==ports;check_all();print('competing same-port process refused while original remains ready',flush=True)
 # Actual death after valid peer + RPC connection, native read-only owner.
 child.kill();assert child.wait(timeout=20)==-signal.SIGKILL;assert not err.read_text();no_listener();after_kill=tcp_snapshot();print('actual SIGKILL left no listening sockets; namespace TCP rows',after_kill,flush=True)
 # Fresh process, exact same port pair, exact same cold active generation.
 t=time.monotonic();child,home,out,err,tape=launch('same-high-restart',1,1);assert child.pid!=initial_pid;rebind_after_kill=round(time.monotonic()-t,3)
 exchange(child,home,out,1,1,'hello_only','official');assert child.wait(timeout=60)==0 and not err.read_text() and 'CONFIGURED COLD CLOSED PID' in out.read_text();no_listener();after_clean=tcp_snapshot();print('normal bounded exit released both listening sockets',after_clean,flush=True)
 # After a fresh bounded stop the exact same pair opens again, but inverse
 # is an explicitly chosen **separate** previously persisted copy, not a
 # write/rollback performed by this daemon. Old high route refuses.
 t=time.monotonic();child,home,out,err,tape=launch('same-ports-inverse',2,2);rebind_after_clean=round(time.monotonic()-t,3)
 exchange(child,home,out,2,1,'hello_only','status');exchange(child,home,out,2,2,'locator_refused','stale');assert child.wait(timeout=60)==0 and not err.read_text();no_listener()
 # Explicit signal stop before accepting peer/RPC traffic. Actual listener
 # closure and another exact same-port active proof startup, no file writes.
 child,home,out,err,tape=launch('explicit-stop-before-accept',2,1);child.send_signal(signal.SIGTERM);assert child.wait(timeout=20)==-signal.SIGTERM;no_listener();after_term=tcp_snapshot()
 t=time.monotonic();child,home,out,err,tape=launch('post-signal-inverse',2,1);rebind_after_term=round(time.monotonic()-t,3)
 exchange(child,home,out,2,1,'hello_only','official');assert child.wait(timeout=60)==0 and not err.read_text();no_listener()
finally:
 for child in processes:
  if child.poll()is None:child.kill();child.wait(timeout=20)
check_all();r=dict(scope='Configured private read-only original cold archival status; actual fixed-port process-death and graceful restart/rebind; no public/current',native_binary_sha256=sha(binary.read_bytes()),configured_source_manifest_sha256=sha((C/'SOURCE-SHA256.txt').read_bytes()),fixed_p2p=fixedp,fixed_rpc=fixedr,actual_native_processes=len(processes),actual_sigkill_count=1,actual_sigterm_count=1,actual_bound_port_competitor_refused=True,all_listeners_released=True,rebind_after_sigkill_seconds=rebind_after_kill,rebind_after_normal_stop_seconds=rebind_after_clean,rebind_after_sigterm_seconds=rebind_after_term,after_sigkill_tcp_rows=after_kill,after_clean_tcp_rows=after_clean,after_sigterm_tcp_rows=after_term,actual_peer_connections=len(records),actual_rpc_connections=len(records),actual_rpc_responses=sum(x['exact_rpc_responses']for x in records),actual_wire_frames=sum(x['actual_peer']['sent']+x['actual_peer']['received']for x in records),records=records,archive_and_candidate_unchanged=True,public_peer=False,current_authority=False,current_state_write=False,read_only=True)
(W/'restart-receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('PASS',len(processes),'native processes,',len(records),'peer/RPC rounds; actual SIGKILL/SIGTERM and normal fixed-port restart; all archived bytes unchanged',flush=True)
