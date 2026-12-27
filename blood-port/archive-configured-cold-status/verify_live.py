"""Actual same-process peer-status and archived RPC with exact existing pure daemon port planner."""
from pathlib import Path
import sys,os,json,hashlib,subprocess as sp,socket,argparse,re,time
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--rpc-package',type=Path,required=True);a,rest=p.parse_known_args();Q=a.rpc_package.resolve();sha=lambda b:hashlib.sha256(b).hexdigest();assert sha((Q/'SOURCE-SHA256.txt').read_bytes())=='1d2bb73a9dc86126a4f3c9517f945b78503e2b51b41fb3723d9f9b3a01a4dbbf'
for line in (Q/'SOURCE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha((Q/n).read_bytes())==h,n
# Reuse exact prior source-pinned archived RPC request/response oracle,
# native measured source copies, namespace guard and independent client.
argv=sys.argv;sys.argv=[str(Q/'verify_live.py')]+rest;s=(Q/'verify_live.py').read_text();assert s.count('\nrecords=[];summary=[]\n')==1;s=s.split('\nrecords=[];summary=[]\n')[0];v={'__file__':str(Q/'verify_live.py')};exec(compile(s,str(Q/'verify_live.py'),'exec'),v);sys.argv=argv
W=v['W'];M=v['M'];U=v['U'];args=v['a'];binary=args.binary.resolve();g=v['g'];copies=v['copies'];maps=v['maps'];want=v['want'];local=v['local'];extra=v['extra'];iso=v['iso'];check_all=v['check_all'];query_tape=v['query_tape'];wait_line=v['wait_line'];request=v['request'];response=v['response'];refusal=v['refusal'];custom_req=v['custom_req'];custom_reply=v['custom_reply'];rpc_call=v['rpc_call'];status_codes=v['status_codes'];rows=v['rows'];cg=v['cg'];records=[];preflights=[];scope='--scope=custom450-cold-archive-v11'
def addr(p):return '127.0.0.1:'+str(p)
def cmd(rev,tape,p,r,scope_arg=scope,action='serve-configured-status',extra_args=()):
 return [str(binary),action,str(maps[rev]),str(copies[rev]),str(local),str(extra),str(tape),'2','--archive-skip-pow-read-only-copy',scope_arg,'--listen='+p,'--rpclisten='+r,*extra_args]
def reserved_ports():
 with socket.socket()as p,socket.socket()as r:p.bind(('127.0.0.1',0));r.bind(('127.0.0.1',0));return p.getsockname()[1],r.getsockname()[1]
def listeners(pid):
 return {int(f[1].split(':')[1],16)for l in Path('/proc/self/net/tcp').read_text().splitlines()[1:]if len(f:=l.split())>3 and f[3]=='0A' and f[1].split(':')[0]=='0100007F'}
def available(p):
 with socket.socket()as s:s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('127.0.0.1',p))
for rev in (1,2):
 z=g[rev];h=rows[z['row']]['header'];pin=z['jointGeneration'];home=W/('configured-'+str(rev));home.mkdir();tape=home/'pin.bin';query_tape(tape,rev);out=home/'stdout';err=home/'stderr';env=iso['isolated_env'](home/'env');pp,rp=reserved_ports()if rev==1 else(0,0);official='/blood.archive.v1.ColdChainArchive/MessageStream_'+pin;status='/blood.archive.v1.ColdChainArchive/ReadStatus_'+pin
 if rev==1:
  pairs=[('hello_only',official,[request(v['SINK'],1),request(v['BLUE'],2),request(v['COUNT'],3),request(v['DAG'],4)],0,[response('GetSinkResponse',1,sink=z['id']),response('getSinkBlueScoreResponse',2,blueScore=h['blueScore']),refusal('getBlockCountResponse',3,v['COUNT_ERR']),refusal('getBlockDagInfoResponse',4,v['DAG_ERR'])]),('locator_refused',status,[custom_req(pin,5),custom_req(pin,6)],0,[custom_reply(rev,5),custom_reply(rev,6)])]
 else:
  pairs=[('hello_only',status,[custom_req(pin,5),custom_req(pin,6)],0,[custom_reply(rev,5),custom_reply(rev,6)]),('wrong_network','/protowire.RPC/MessageStream',[request(v['SINK'],1)],12,[])]
 before=check_all()
 with out.open('wb')as so,err.open('wb')as se:
  child=sp.Popen(cmd(rev,tape,addr(pp),addr(rp)),cwd=home,env=env,stdout=so,stderr=se,stdin=sp.DEVNULL,start_new_session=True)
  try:
   ready=wait_line(child,out,rf'^CONFIGURED COLD READY 127\.0\.0\.1 P2P (\d+) RPC (\d+) PID {child.pid} REV {rev} JOINT {pin} SCOPE custom450-cold-archive-v11 archivalOnly=true currentAdmission=false$');p0,r0=map(int,ready.groups());assert p0!=r0 and p0>=1024 and r0>=1024 and (pp==0 or p0==pp)and (rp==0 or r0==rp) and {p0,r0}==listeners(child.pid)
   for k,(case,path,raw,code,expected) in enumerate(pairs,1):
    check_all();pdir=home/('peer-'+str(k));pcmd=[sys.executable,str(H/'peer_client.py'),'--port',str(p0),'--upstream',str(U),'--protoc',str(args.protoc),'--case',case,'--root',str(pdir)]
    if args.grpc_site:pcmd+=['--grpc-site',str(args.grpc_site.resolve())]
    # Independent Python process holds only the P2P official schema; RPC
    # client in this process holds only official RPC schema. No descriptor collision.
    pe=sp.run(pcmd,cwd=home,capture_output=True,text=True,timeout=90,env=dict(os.environ));assert pe.returncode==0 and not pe.stderr,(case,pe.returncode,pe.stdout,pe.stderr,err.read_text());pr=json.loads(pe.stdout);assert pr['client_pid']!=child.pid
    pong='false'if case=='wrong_network'else'true';rejected='false'if case=='hello_only'else'true';wait_line(child,out,rf'^CONFIGURED COLD PEER CLOSED PID {child.pid} pong={pong} rejected={rejected} archivalOnly=true currentAdmission=false$');check_all();assert {p0,r0}==listeners(child.pid)
    st,reply=rpc_call(r0,path,raw);assert st==status_codes[code] and reply==expected,(case,st,code,len(reply),len(expected),out.read_text()[-500:],err.read_text());wait_line(child,out,rf'^CONFIGURED COLD RPC CLOSED PID {child.pid} ROUND {k} archivalOnly=true currentAdmission=false$');check_all()
    records.append(dict(revision=rev,round=k,server_pid=child.pid,p2p_port=p0,rpc_port=r0,requested_p2p=pp,requested_rpc=rp,both_socket_listeners_observed=True,peer=pr,rpc_status=code,rpc_response_hashes=[sha(b)for b in reply],exact_rpc_responses=len(reply),same_process_peer_rpc=True,unchanged_joint_files=len(want[rev]),unchanged_recorded_candidate_files=157));print(rev,'round',k,case,'same native PID',child.pid,'exact RPC',len(reply),'status',code,flush=True)
   assert child.wait(timeout=90)==0 and not err.read_text() and 'readOnly=true currentAdmission=false' in out.read_text()
  finally:
   if child.poll()is None:child.kill();child.wait(timeout=10)
 check_all();assert not ({p0,r0}&listeners(os.getpid()))
# Invalid profile/address/options refuse before any listener or cold write.
tape=W/'preflight.bin';query_tape(tape,1);fixedp,fixedr=reserved_ports();goodp,goodr=addr(fixedp),addr(fixedr)
scenarios=[('wrong_scope',goodp,goodr,'--scope=testnet-10','serve-configured-status',(),3),('wildcard_peer','0.0.0.0:'+str(fixedp),goodr,scope,'serve-configured-status',(),3),('wildcard_rpc',goodp,'0.0.0.0:'+str(fixedr),scope,'serve-configured-status',(),3),('bare_address','127.0.0.1',goodr,scope,'serve-configured-status',(),3),('ipv6_peer','[::1]:'+str(fixedp),goodr,scope,'serve-configured-status',(),3),('equal_ports',goodp,goodp,scope,'serve-configured-status',(),3),('privileged_rpc',goodp,'127.0.0.1:80',scope,'serve-configured-status',(),3),('leading_zero',goodp,'127.0.0.1:0'+str(fixedr),scope,'serve-configured-status',(),3),('invalid_legacy_action',goodp,goodr,scope,'serve-status',(),3),('unapproved_connect_option',goodp,goodr,scope,'serve-configured-status',('--connect=127.0.0.1:16611',),3)]
for name,p,r,s,act,x,code in scenarios:
 q=sp.run(cmd(1,tape,p,r,s,act,x),cwd=W,capture_output=True,text=True,timeout=180);assert q.returncode==code and not q.stdout,(name,q.returncode,q.stdout,q.stderr);check_all();available(fixedp);available(fixedr);preflights.append(dict(case=name,exit=q.returncode,no_listener=True,unchanged=True));print('preflight',name,'exit',q.returncode,flush=True)
# Wrong archive pin refuses both listeners before publication. Occupied
# RPC port after successful first peer bind must release the first port.
query_tape(tape,1,candidate='11'*32);q=sp.run(cmd(1,tape,goodp,goodr),cwd=W,capture_output=True,text=True,timeout=180);assert q.returncode==2 and not q.stdout;available(fixedp);available(fixedr);check_all();preflights.append(dict(case='wrong_archive_proof',exit=2,no_listener=True,unchanged=True));query_tape(tape,1)
with socket.socket()as occupied:
 occupied.bind(('127.0.0.1',fixedr));occupied.listen(1);q=sp.run(cmd(1,tape,goodp,goodr),cwd=W,capture_output=True,text=True,timeout=180);assert q.returncode==2 and not q.stdout,(q.returncode,q.stdout,q.stderr);available(fixedp);check_all();preflights.append(dict(case='occupied_rpc_released_peer',exit=2,no_ready_listener=True,opened_peer_closed=True,unchanged=True))
available(fixedr);check_all();print('preflight occupied RPC: previously opened peer listener released',flush=True)
r=dict(scope='Configured explicit cold Custom450 skip-PoW private peer keepalive and status RPC, exact actual previously measured reset-derived original archive state; serialized local rounds only',native_binary_sha256=sha(binary.read_bytes()),native_server_count=2,actual_peer_connections=len(records),actual_rpc_connections=len(records),actual_rpc_responses=sum(x['exact_rpc_responses']for x in records),actual_peer_protobuf_frames=sum(x['peer']['sent']+x['peer']['received']for x in records),records=records,preflights=preflights,read_only=True,current_authority=False,peer_dialed=False,public_peer=False,original_state_unchanged=True,both_archive_copies_unchanged=True,configuration_only_original_planner=True,serialized_rounds=True)
(W/'receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('PASS',len(records),'actual peer and',len(records),'RPC connections; all same-process and both actual listeners;',len(preflights),'preflight/occupied-port refusals',flush=True)
