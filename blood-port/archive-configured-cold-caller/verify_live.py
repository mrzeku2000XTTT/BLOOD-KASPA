"""Actual native cold startup and independent Blood read-only caller; no public/current authority."""
from pathlib import Path
import os,sys,json,hashlib,subprocess as sp,argparse,time,re,socket,concurrent.futures,copy
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--boot-package',type=Path,required=True);p.add_argument('--client',type=Path,required=True);a,rest=p.parse_known_args();B=a.boot_package.resolve();client=a.client.resolve();sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha((B/'SOURCE-SHA256.txt').read_bytes())=='1ef7e678057583b2f9ea43776350cb77f6bde7e2fe044f591261852b89b47e8a'
for line in (B/'SOURCE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha((B/n).read_bytes())==h,n
# Exact prior independent physical, candidate and protocol oracles; no old
# boot result used as expected status. Previous setup activates fresh isolated
# user+net+PID namespace and checks every original and scratch-copy byte.
argv=sys.argv;sys.argv=[str(B/'verify_boot.py')]+rest;src=(B/'verify_boot.py').read_text();mark='# Valid independently pinned active high and inverse.';assert src.count(mark)==1;ns={'__file__':str(B/'verify_boot.py')};exec(compile(src.split(mark)[0],str(B/'verify_boot.py'),'exec'),ns);sys.argv=argv
globals().update({k:ns[k]for k in ['W','U','args','binary','g','D','copies','maps','local','extra','iso','check_all','wait_line','rows','cg','scope','snapshot','command','expected_status','no_listeners','processes','C','j','v']})
grpc=v['grpc'];cs=v['cs'];ms=v['ms'];request=v['request'];response=v['response'];refusal=v['refusal'];custom_req=v['custom_req'];custom_reply=v['custom_reply'];ser=v['ser'];COUNT_ERR=v['COUNT_ERR'];DAG_ERR=v['DAG_ERR'];actual=[];preflight=[];negative=[]
assert client.is_file() and os.access(client,os.X_OK)
def caller_cmd(mode,path,pid,pp,rp,sc=scope,more=()):
 return [str(client),mode,str(path),'--pid='+str(pid),'--listen=127.0.0.1:'+str(pp),'--rpclisten=127.0.0.1:'+str(rp),'--scope='+sc,*more]
def marker(rev,pid,pp,rp):return f'CONFIGURED COLD READY 127.0.0.1 P2P {pp} RPC {rp} PID {pid} REV {rev} JOINT {g[rev]["jointGeneration"]} SCOPE {scope} archivalOnly=true currentAdmission=false'
def ready_bytes(doc,line):return (json.dumps(doc,separators=(',',':'))+'\n'+line+'\n').encode()
def report(rev,mode,pid,pp,rp):
 z=g[rev]
 return dict(event='archive-read-only-client-verification',scope=scope,mode=mode,expectedServerPid=pid,configuredPeerPort=pp,configuredRpcPort=rp,generationDigest=z['jointGeneration'],revision=rev,targetRow=z['row'],target=z['id'],utxoRoot=z['root'],recordedCandidateGeneration=cg['digest'],verifiedArchiveReply=True,currentStatRefusalsVerified=mode=='read-official',authenticatedPeer=False,archiveScope=6,archivalOnly=True,skipPow=True,synced=False,currentAdmissionAllowed=False,currentActiveUtxo=False,currentSpendabilityKnown=False,networkStarted=False)
def invoke(name,cmd,path,code,expected=None,allow_changed=False,diagnostic=None):
 base=W/('caller-'+name);base.mkdir();env=iso['isolated_env'](base/'env');before=path.read_bytes() if path.is_file() else None
 q=sp.run(cmd,cwd=base,env=env,capture_output=True,text=True,timeout=45)
 assert q.returncode==code,(name,q.returncode,q.stdout,q.stderr)
 if code==0:assert not q.stderr and json.loads(q.stdout)==expected,(name,q.stdout,q.stderr,expected)
 else:
  assert not q.stdout,(name,q.stdout,q.stderr)
  if diagnostic:assert diagnostic in q.stderr,(name,q.stdout,q.stderr)
 if not allow_changed and before is not None:assert path.read_bytes()==before
 check_all();return dict(case=name,exit=q.returncode,stderr=q.stderr.strip(),exact_read_only_report=expected if code==0 else None,unchanged_readiness=not allow_changed)
def peer_client(pp,home,k):
 cmd=[sys.executable,str(C/'peer_client.py'),'--port',str(pp),'--upstream',str(U),'--protoc',str(args.protoc),'--case','hello_only','--root',str(home/('peer-'+str(k)))]
 if args.grpc_site:cmd+=['--grpc-site',str(args.grpc_site.resolve())]
 q=sp.run(cmd,cwd=home,capture_output=True,text=True,timeout=90,env=dict(os.environ));assert q.returncode==0 and not q.stderr,(q.returncode,q.stdout,q.stderr);pr=json.loads(q.stdout);assert pr['matched_pong'];return pr
def launch(rev):
 no_listeners();home=W/('server-'+str(rev));home.mkdir();out=home/'stdout';err=home/'stderr';env=iso['isolated_env'](home/'env')
 cmd=command('serve-stored-archive',maps[rev],copies[rev],more=('2','--listen=127.0.0.1:0','--rpclisten=127.0.0.1:0'))
 with out.open('wb')as so,err.open('wb')as se:child=sp.Popen(cmd,cwd=home,env=env,stdout=so,stderr=se,stdin=sp.DEVNULL,start_new_session=True)
 processes.append(child);pin=g[rev]['jointGeneration'];m=wait_line(child,out,rf'^CONFIGURED COLD READY 127\.0\.0\.1 P2P (\d+) RPC (\d+) PID {child.pid} REV {rev} JOINT {pin} SCOPE {scope} archivalOnly=true currentAdmission=false$')
 pp,rp=map(int,m.groups());assert pp!=rp and min(pp,rp)>1023
 raw=out.read_bytes();lines=raw.splitlines(keepends=True);assert len(lines)==2 and json.loads(lines[0])==expected_status(rev) and lines[1].decode().strip()==marker(rev,child.pid,pp,rp)
 path=home/'boot-ready.txt';path.write_bytes(raw)
 return child,home,out,err,pp,rp,path
try:
 for rev in (1,2):
  child,home,out,err,pp,rp,path=launch(rev)
  for k,mode in enumerate(('read-status','read-official'),1):
   pr=peer_client(pp,home,k);assert pr['client_pid']!=child.pid
   wait_line(child,out,rf'^CONFIGURED COLD PEER CLOSED PID {child.pid} pong=true rejected=false archivalOnly=true currentAdmission=false$')
   result=invoke(f'actual-{rev}-{mode}',caller_cmd(mode,path,child.pid,pp,rp),path,0,report(rev,mode,child.pid,pp,rp))
   wait_line(child,out,rf'^CONFIGURED COLD RPC CLOSED PID {child.pid} ROUND {k} archivalOnly=true currentAdmission=false$')
   actual.append(dict(**result,server_pid=child.pid,revision=rev,peer_keepalive=pr,expected_rpc_replies=1 if mode=='read-status' else 4))
   print('actual native caller',rev,mode,'exact scope6 report',flush=True)
  assert child.wait(timeout=60)==0 and not err.read_text();no_listeners()
finally:
 for child in processes:
  if child.poll()is None:child.kill();child.wait(timeout=10)
no_listeners()
# Actual loopback sentinel proves each malformed readiness/argument is refused
# before any connect. Its marker is deliberately constructed from independent
# original expected status, not from a running Blood service.
def listener():
 s=socket.socket(socket.AF_INET,socket.SOCK_STREAM);s.bind(('127.0.0.1',0));s.listen(8);s.setblocking(False);return s
with listener()as ps,listener()as rs:
 pp,rp=ps.getsockname()[1],rs.getsockname()[1];pid=os.getpid();doc=expected_status(1);line=marker(1,pid,pp,rp);raw=ready_bytes(doc,line)
 def nodial():
  for s in (ps,rs):
   try:c,_=s.accept()
   except BlockingIOError:continue
   c.close();raise AssertionError('preflight unexpectedly dialed')
 def pf(name,data=None,changed=None,code=2,link=False):
  path=W/('preflight-'+name+'.txt')
  if link:
   target=W/'preflight-regular-original.txt';target.write_bytes(raw);path.symlink_to(target)
  else:path.write_bytes(raw if data is None else data)
  cmd=caller_cmd('read-status',path,pid,pp,rp)
  if changed:changed(cmd)
  q=invoke('preflight-'+name,cmd,path,code,diagnostic='ColdCallerReadiness'if code==2 else None);nodial();preflight.append(dict(**q,zero_socket_dial=True));print('preflight',name,'no dial',flush=True)
 def tweak(k,value,nested=False):
  x=copy.deepcopy(doc);(x['archive']if nested else x)[k]=value;return ready_bytes(x,line)
 for k in ('synced','currentAdmissionAllowed','currentActiveUtxo','networkStarted','localListenersOpened','intentReconciled'):pf('true-'+k,tweak(k,True))
 for k,v0 in [('currentAdmissionAllowed','false'),('epoch',0),('phase','ArchiveBlocked'),('scope','testnet-10'),('archiveReady',False),('unexpectedCurrentState',False),('genesisVerified',False)]:pf('bad-'+k,tweak(k,v0))
 for k,value in [('archiveScope',7),('generationRevision',2),('utxoRoot','11'*32),('selectedHeight',109),('unknownCurrentFlag',False)]:pf('archive-'+k,tweak(k,value,True))
 pf('duplicate-top',raw.replace(b'"synced":false',b'"synced":true,"synced":false'))
 pf('duplicate-nested',raw.replace(b'"archiveScope":6',b'"archiveScope":7,"archiveScope":6'))
 pf('missing-marker',raw.splitlines(keepends=True)[0]);pf('wrong-pid',ready_bytes(doc,marker(1,pid+1,pp,rp)));pf('wrong-port',ready_bytes(doc,marker(1,pid,pp+1,rp)));pf('wrong-ready-generation',ready_bytes(doc,marker(2,pid,pp,rp)));pf('trailing-line',raw+b'extra\n');pf('oversize',raw+b' '*8193);pf('symlink',link=True)
 pf('nonloopback-argument',changed=lambda c:c.__setitem__(5,'--rpclisten=0.0.0.0:'+str(rp)),code=3);pf('same-binding-port',changed=lambda c:c.__setitem__(5,'--rpclisten=127.0.0.1:'+str(pp)),code=3);pf('scope-argument',changed=lambda c:c.__setitem__(6,'--scope=testnet-10'),code=3);pf('arbitrary-mode',changed=lambda c:c.__setitem__(1,'submit-block'),code=3)
no_listeners()
# Independent real isolated h2c responders send valid protobuf envelopes with
# altered content. A matching public fixture is not an authentication proof:
# even a byte-exact simulated response stays authenticatedPeer=false.
rev=1;pin=g[1]['jointGeneration'];want_status=custom_reply(1,1)
status_path='/blood.archive.v1.ColdChainArchive/ReadStatus_'+pin;official_path='/blood.archive.v1.ColdChainArchive/MessageStream_'+pin
official_req=[request(v['SINK'],1),request(v['BLUE'],2),request(v['COUNT'],3),request(v['DAG'],4)]
official_reply=[response('GetSinkResponse',1,sink=g[1]['id']),response('getSinkBlueScoreResponse',2,blueScore=rows[g[1]['row']]['header']['blueScore']),refusal('getBlockCountResponse',3,COUNT_ERR),refusal('getBlockDagInfoResponse',4,DAG_ERR)]
def altered(field,value):
 z=cs.ColdArchiveStatusResponse.FromString(want_status);setattr(z,field,value);z.ClearField('summary_pin');z.ClearField('id');z.summary_pin=hashlib.sha256(b'KBCSTATUS1'+ser(z)).digest();z.id=1;return ser(z)
def simulate(name,messages,mode='read-status',success=False,grpc_error=False,mutate=False):
 with listener()as ps:
  pp=ps.getsockname()[1];pid=os.getpid();path=W/('wire-'+name+'.txt');seen=[];requests0=[custom_req(pin,1)]if mode=='read-status'else official_req
  class Handler(grpc.GenericRpcHandler):
   def service(self,details):
    assert details.method==(status_path if mode=='read-status'else official_path),details.method
    def stream(iterator,context):
     seen.extend(iterator);assert seen==requests0,(name,seen,requests0)
     if mutate:path.write_bytes(path.read_bytes()+b'\n')
     for payload in messages:yield payload
     if grpc_error:context.abort(grpc.StatusCode.FAILED_PRECONDITION,'synthetic local test-only terminal error')
    return grpc.stream_stream_rpc_method_handler(stream,request_deserializer=lambda b:b,response_serializer=lambda b:b)
  s=grpc.server(concurrent.futures.ThreadPoolExecutor(max_workers=1),options=[('grpc.max_send_message_length',8192),('grpc.max_receive_message_length',4096)])
  s.add_generic_rpc_handlers([Handler()]);rp=s.add_insecure_port('127.0.0.1:0');assert rp>1023 and rp!=pp;path.write_bytes(ready_bytes(expected_status(1),marker(1,pid,pp,rp)));s.start()
  try:
   q=invoke('wire-'+name,caller_cmd(mode,path,pid,pp,rp),path,0 if success else 2,report(1,mode,pid,pp,rp)if success else None,allow_changed=mutate,diagnostic=('ColdCallerStaleReadiness'if mutate else 'ColdCallerResponse')if not success else None)
   assert seen==requests0,(name,seen,requests0)
   negative.append(dict(**q,exact_actual_request_count=len(seen),sent_reply_count=len(messages),terminal_grpc_error=grpc_error,synthetic_same_byte_control=success))
   print('independent wire',name,'exit',q['exit'],flush=True)
  finally:s.stop(0).wait(5)
 no_listeners()
simulate('matching-public-fixture-not-authentication',[want_status],success=True)
for k in ('current_admission_allowed','active_current_state_write_allowed','current_spendability_known','actual_live_receive_claim','current_virtual_authority'):
 simulate('forged-'+k,[altered(k,True)])
simulate('wrong-root-with-recomputed-summary',[altered('disk_verified_utxo_root',b'\x11'*32)])
simulate('wrong-provenance-with-recomputed-summary',[altered('recorded_transcript_pin',b'\x22'*32)])
simulate('wrong-generation-with-recomputed-summary',[altered('joint_generation',bytes.fromhex(g[2]['jointGeneration']))])
wrong=cs.ColdArchiveStatusResponse.FromString(want_status);wrong.summary_pin=b'\x55'*32;simulate('wrong-summary',[ser(wrong)])
simulate('duplicate-field',[want_status+b'\xa8\x06\x01'])
simulate('wrong-id',[custom_reply(1,2)])
simulate('extra-message',[want_status,want_status])
simulate('empty-stream',[])
simulate('oversized-response',[b'x'*4097])
simulate('terminal-grpc-refusal',[want_status],grpc_error=True)
simulate('readiness-changed-in-flight',[want_status],mutate=True)
wrong=official_reply.copy();wrong[0]=response('GetSinkResponse',1,sink=g[2]['id']);simulate('official-wrong-archive-sink',wrong,mode='read-official')
wrong=official_reply.copy();wrong[2]=response('getBlockCountResponse',3,headerCount=321);simulate('official-false-current-count-success',wrong,mode='read-official')
no_listeners()
# The actual prior state and candidate files/copies remain exact and all
# ephemeral sockets have closed. Public data fixture matches aren't identity.
receipt=dict(scope='exact original scope6 native read-only caller; current authority unavailable',client_binary_sha256=sha(client.read_bytes()),server_binary_sha256=sha(binary.read_bytes()),actual_native_clients=actual,preflight_refusals=preflight,independent_h2c_response_controls=negative,actual_servers=2,official_replies=sum(r['expected_rpc_replies']for r in actual if r['exact_read_only_report']['mode']=='read-official'),custom_replies=sum(r['expected_rpc_replies']for r in actual if r['exact_read_only_report']['mode']=='read-status'),current_admission=False,public_peer=False,authenticated_peer_claim=False,original_and_copy_state_unchanged=True,readiness_race_refused=True)
(W/'caller-receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print('PASS',len(actual),'actual native clients;',len(preflight),'pre-dial refusals;',len(negative),'real independent h2c controls',flush=True)
