#!/usr/bin/env python3
"""Actual configured native socket use, same persisted acquired generation, only loopback."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,signal,socket,subprocess,sys,time
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-native-node'
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def sha(x):return hashlib.sha256(x).hexdigest()
def strict_single_status3(raw):
 # curl's dump-header includes both response headers and trailers.
 # Count all grpc-status field names, including malformed whitespace,
 # and require one canonical field line with numeric status exactly 3.
 status_rows=[]
 for line in raw.splitlines():
  key,sep,_=line.partition(b':')
  if sep and key.strip(b' \t').lower()==b'grpc-status':status_rows.append(line)
 return len(status_rows)==1 and re.fullmatch(rb'(?i)grpc-status:[ \t]*3[ \t]*',status_rows[0]) is not None
def main():
 assert len(sys.argv)==6 and os.getpid()==1
 exe,root,protoc,outer,receipt=sys.argv[1:];exe=Path(exe).resolve();root=Path(root).resolve();receipt=Path(receipt).resolve()
 iso=load('iso',P/'peer-rust-reference-loopback/isolation.py');dual=load('dual',P/'node-genesis-dual-service/verify_live.py');probe=load('probe',P/'peer-grpc-independent-loopback/verify_independent.py')
 isolation,check=iso.activate(outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 m=json.load(open(P/'tn10-native-catalog-extension/fixture-manifest.json'));f=m['generations'][-1];ref=m['pools'][-1]['pin'];prefix=root/'private-node';roster=root/'fixtures'/'expanded.roster';pin=m['files']['expanded.roster']['sha256'];home=root/'configured-operator';env=iso.isolated_env(home)
 wire=json.load(open(P/'node-genesis-dual-service/FIXTURES.json'))
 def tree():return {x.name:sha(x.read_bytes())for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()}
 def nonmarker(t):return {k:v for k,v in t.items()if not k.endswith('-lifecycle')}
 def command(*args):return [str(exe),'--offline-acquire',str(prefix),str(roster),pin,*args]
 def call(*args):return subprocess.run(command(*args),env=env,cwd=home,capture_output=True,text=True,timeout=180)
 def status():
  r=call('batch-status',ref);assert r.returncode==0,(r.returncode,r.stderr);x=json.loads(r.stdout);n=x['native'];g=n['progress'];assert g['generationRevision']==15 and g['generationDigest']==f['generation'] and g['catalogDigest']==f['catalog'] and g['checkpointPin']==f['checkpoint_pin'] and not n['currentAdmissionAllowed'] and not n['currentActiveUtxo'] and not n['synced']
  return x
 def configure(p,r):return ['--listen=127.0.0.1:'+str(p),'--rpclisten=127.0.0.1:'+str(r)]
 def free_pair():
  a=socket.socket();b=socket.socket()
  try:a.bind(('127.0.0.1',0));b.bind(('127.0.0.1',0));return a.getsockname()[1],b.getsockname()[1]
  finally:a.close();b.close()
 initial=status();assert initial['native']['cleanShutdown'];before=tree();neg=[]
 for name,mode,args in [
  ('missing','serve-configured',[]),('missing-rpc','serve-configured',['--listen=127.0.0.1:0']),('wildcard','serve-configured',['--listen=0.0.0.0:0','--rpclisten=127.0.0.1:0']),('public-rpc','serve-configured',['--listen=127.0.0.1:0','--rpclisten=192.0.2.1:0']),('ipv6','serve-configured',['--listen=[::1]:0','--rpclisten=127.0.0.1:0']),('localhost','serve-configured',['--listen=localhost:0','--rpclisten=127.0.0.1:0']),('privileged','serve-configured',configure(1,0)),('same-port','serve-configured',configure(16211,16211)),('overflow','serve-configured',configure(65536,0)),('extra-option','serve-configured',configure(0,0)+['--unsafe-rpc']),('swapped-options','serve-configured',list(reversed(configure(0,0)))),('no-stop-authorization','serve-configured-recover',configure(0,0))]:
  r=call(mode,'11',*args);assert r.returncode==2 and tree()==before and dual.listening([]) and not r.stdout,(name,r.returncode,r.stdout,r.stderr);neg.append(name);check()
 def lifecycle(report,clean):
  q=report['currentProgress'];assert report['lifecycle']['cleanShutdown']==clean and not report['synced'] and not report['currentAdmissionAllowed'] and not report['currentActiveUtxo'] and q['generationRevision']==15 and q['generationDigest']==f['generation'] and q['catalogDigest']==f['catalog'] and q['checkpointPin']==f['checkpoint_pin']
  assert report['lifecycle']['digest']==sha(Path(str(prefix)+'-lifecycle').read_bytes())
 def start(version,requested,recover=False):
  args=command('serve-configured-recover' if recover else 'serve-configured',version,*configure(*requested))
  if recover:args.append('--prior-process-stopped')
  s=subprocess.Popen(args,env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  try:
   lines=dual.Lines(s);opened=json.loads(lines.line(180));lifecycle(opened,False)
   r=re.fullmatch(r'READY P2P (\d+) RPC (\d+) PID (\d+) synced=false',lines.line(180));assert r
   pp,rp,pid=map(int,r.groups());assert pid==s.pid and pp!=rp and dual.listening([pp,rp]);assert all(a==0 or a==b for a,b in zip(requested,[pp,rp]))
   return s,lines,pp,rp,opened
  except Exception:probe.terminate(s);raise
 # Only outer request ids; no actual RPC payload/method field.
 missing_envelopes={'missing-id-nonzero':'a80601','missing-id-zero':'a80600'}
 def missing_method_query(rp,name,payload):
  assert payload in missing_envelopes.values()
  h=home/(name+'.headers');o=home/(name+'.response');q=home/(name+'.request')
  assert all(not x.exists() and not x.is_symlink()for x in (h,o,q))
  _,reply,digest=dual.query(env,home,rp,name,[payload],3)
  # Preserve pinned original query checks, and independently refuse duplicate
  # or contradictory status rows and anything in the decoded response body.
  assert all(x.is_file() and not x.is_symlink()for x in (h,o,q))
  assert 0<h.stat().st_size<=8192 and strict_single_status3(h.read_bytes())
  assert reply==[] and digest==sha(b'') and o.stat().st_size==0
  return reply,digest
 def exchange(version,requested,recover=False,client_version=None,prepeer=None,active_missing=None):
  assert active_missing is None or (active_missing in missing_envelopes and prepeer is None)
  assert prepeer is None or prepeer in ('probe','deny') or prepeer in missing_envelopes
  client_version=client_version or version;negotiated=str(min(int(version),int(client_version)))
  s=peer=None
  try:
   s,lines,pp,rp,opened=start(version,requested,recover);pid=s.pid
   if prepeer is not None:
    # No P2P client has been launched: an empty roster is an observable, not a claimed peer.
    prior=tree();assert not opened['synced'] and s.poll() is None and dual.listening([pp,rp])
    sync=next(x for x in wire['rpc'] if x['name']=='sync_status')
    if prepeer=='probe':
     assert sync['request']=='a80604b24400' and sync['response']=='a80604ba4400'
     _,idle,_=dual.query(env,home,rp,'prepeer-status',[sync['request'],wire['peer_query']],0)
     assert idle==[bytes.fromhex(sync['response']),bytes.fromhex(wire['peer_empty'])]
    elif prepeer=='deny':
     block=next(x for x in wire['rpc'] if x['name']=='genesis_header')
     _,idle,_=dual.query(env,home,rp,'prepeer-denied',[block['request']],12)
     assert idle==[]
    else:
     # Exact malformed status3, no framed message. This terminal RPC
     # consumes the existing idle slot; only one active slot remains.
     idle,_=missing_method_query(rp,'prepeer-'+version+'-'+prepeer,missing_envelopes[prepeer])
     assert idle==[]
    lines.exact(f'RPC PREPEER CLOSED PID {pid}');assert tree()==prior and s.poll() is None and dual.listening([pp,rp]);check()
   peer=subprocess.Popen([str(exe),'client',str(pp),client_version,'identity'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);pl=dual.Lines(peer)
   lines.exact(f'PEER ACTIVE protocol={negotiated} pong=1 PID {pid}',15);pl.exact(f'CLIENT DATA PASS protocol={client_version} PID {peer.pid}',15)
   if active_missing is None:
    _,reply,digest=dual.query(env,home,rp,'active-'+version,[x['request']for x in wire['rpc']]+[wire['peer_query']],0);assert reply[:-1]==[bytes.fromhex(x['response'])for x in wire['rpc']];active=dual.inspect_peer(protoc,reply[-1],'native',int(client_version))
    fixed_replies=len(wire['rpc']);peer_decoded=active['decoded_with_independent_protoc']
   else:
    # Peer-first, already matched Pong. This terminal malformed active
    # request consumes slot 1. The ordinary post-peer empty roster is slot 2.
    reply,digest=missing_method_query(rp,'active-'+version+'-'+active_missing,missing_envelopes[active_missing])
    assert reply==[]
    fixed_replies=0;peer_decoded=False
   lines.exact(f'RPC ACTIVE CLOSED PID {pid}' if prepeer is not None else f'RPC FIRST CLOSED PID {pid}');pl.exact(f'CLIENT CLOSED PID {peer.pid}');pl.end(probe);lines.exact(f'PEER CLOSED protocol={negotiated} pong=1 PID {pid}')
   postdigest=None
   if prepeer is None:
    _,post,postdigest=dual.query(env,home,rp,'post-'+version,[wire['peer_query']],0);assert post==[bytes.fromhex(wire['peer_empty'])]
   # If the pre-peer probe used slot 1, active RPC used slot 2. The server must now
   # close immediately after the peer disconnects WITHOUT awaiting a third RPC.
   lines.exact(f'NODE CLOSED unchanged_checkpoint=true PID {pid}');closed=json.loads(lines.line(180));lifecycle(closed,True);lines.end(probe);assert dual.listening([]) and nonmarker(tree())==nonmarker(before);check()
   return dict(server_protocol=version,client_protocol=client_version,negotiated_protocol=negotiated,requested=list(requested),observed=[pp,rp],matched_explicit_ports=all(a==0 or a==b for a,b in zip(requested,[pp,rp])),pong=True,exact_rpc_replies=fixed_replies,rpc_sha256=digest,post_empty_sha256=postdigest,peer_decoded=peer_decoded,clean_shutdown=True)
  finally:
   try:probe.terminate(peer)
   finally:probe.terminate(s)
 # Strictly local bounded reads: first HTTP/2 SETTINGS proves actual
 # idle service acceptance. A successful TCP connect alone does not.
 def exactly(sock,count,deadline):
  assert 0<=count<=256
  out=bytearray()
  while len(out)<count:
   remaining=deadline-time.monotonic();assert remaining>0,'settings witness deadline'
   sock.settimeout(remaining)
   piece=sock.recv(count-len(out))
   assert piece, 'server closed before settings witness'
   out.extend(piece)
  return bytes(out)
 def first_server_settings(sock):
  deadline=time.monotonic()+2
  header=exactly(sock,9,deadline);n=int.from_bytes(header[:3],'big')
  assert header[3]==4 and header[4]==0 and int.from_bytes(header[5:9],'big')==0 and n in (12,18)
  body=exactly(sock,n,deadline);settings={}
  for at in range(0,n,6):
   kind=int.from_bytes(body[at:at+2],'big');assert kind not in settings
   settings[kind]=int.from_bytes(body[at+2:at+6],'big')
  # Existing one-stream configured H2 cap, no app request is sent.
  assert settings.get(3)==1 and 6 in settings
 def no_peer_http2(sock):
  sock.settimeout(2)
  try:assert sock.recv(1)==b'', 'late peer received protocol data'
  except ConnectionResetError:pass
 def wait_stopped(proc):
  until=time.monotonic()+3
  while True:
   assert proc.poll() is None
   # Observe exact own child without reaping it. Numeric /proc PID may
   # refer to an outer PID namespace mount, so do not use that path.
   event=os.waitid(os.P_PID,proc.pid,os.WSTOPPED|os.WEXITED|os.WNOHANG|os.WNOWAIT)
   if event is not None:
    assert event.si_pid==proc.pid and event.si_code==os.CLD_STOPPED and event.si_status==signal.SIGSTOP
    return
   assert time.monotonic()<until,'child SIGSTOP not observed'
   time.sleep(.02)
 def hold_monotonic(seconds):
  until=time.monotonic()+seconds
  while True:
   rem=until-time.monotonic()
   if rem<=0:return
   time.sleep(min(.2,rem))
 def timing_case(kind,version):
  assert kind in ('partial-preface-stall','paused-late-peer')
  s=idle=queued=None;paused=False
  try:
   s,lines,pp,rp,opened=start(version,(0,0));pid=s.pid
   prior=tree()
   idle=socket.socket(socket.AF_INET,socket.SOCK_STREAM);idle.settimeout(2);idle.connect(('127.0.0.1',rp))
   first_server_settings(idle)
   assert s.poll() is None and dual.listening([pp,rp]) and not opened['synced']
   # Prefix of the valid HTTP/2 client magic; incomplete, no app message.
   idle.sendall(b'PRI ')
   if kind=='paused-late-peer':
    # Deliberately pause only our exact fresh child after observable acceptance.
    s.send_signal(signal.SIGSTOP);paused=True;wait_stopped(s)
   queued=socket.socket(socket.AF_INET,socket.SOCK_STREAM);queued.settimeout(2);queued.connect(('127.0.0.1',pp))
   if kind=='partial-preface-stall':
    # Two additional short valid-prefix fragments. Keep both sockets open.
    hold_monotonic(.2);idle.sendall(b'* HT');hold_monotonic(.2);idle.sendall(b'TP')
    assert s.poll() is None and tree()==prior
   else:
    # EOF is waiting while server is stopped; its original startup base
    # preceded SETTINGS and pause. On resume the queued peer cannot become
    # a new budget or admitted protocol session.
    idle.close();idle=None
    hold_monotonic(6.25)
    assert s.poll() is None and tree()==prior
    s.send_signal(signal.SIGCONT);paused=False
   # Outer watchdog only, not an asserted exact six-second wall deadline.
   stdout,stderr,code=probe.checked_output(s,20)
   assert code==2 and not stderr
   output=(lines.data+stdout).splitlines()
   # Only ordinary clean failed-stopped lifecycle JSON. No active peer,
   # RPC completion marker or successful NODE CLOSED claim.
   assert len(output)==1
   closed=json.loads(output[0]);assert closed['event']=='loopback-failed-stopped';lifecycle(closed,True)
   no_peer_http2(queued)
   assert dual.listening([]) and nonmarker(tree())==nonmarker(before) and status()['native']['cleanShutdown'];check()
   return dict(case=kind,protocol=version,observed_server_settings=True,queued_local_peer=True,peer_protocol_bytes=0,
     failed_stopped_clean=True,nonmarker_unchanged=True,cooperative_only=True,third_rpc_opened=False,
     confirmed_child_pause=kind=='paused-late-peer',deliberate_hold_over_budget=kind=='paused-late-peer')
  finally:
   # Even an unexpected resume/close failure must not skip cleanup of
   # the exact child we own. Keep original helper's terminate/wait/kill.
   try:
    if paused and s is not None and s.poll() is None:
     try:s.send_signal(signal.SIGCONT)
     except ProcessLookupError:pass
   finally:
    try:
     if queued is not None:queued.close()
    finally:
     try:
      if idle is not None:idle.close()
     finally:probe.terminate(s)
 slow=timing_case('partial-preface-stall','11')
 late=timing_case('paused-late-peer','10')
 first=exchange('11',free_pair())
 # Occupied RPC after P2P bind must close the P2P socket, seal lifecycle clean,
 # and preserve the catalog, checkpoint, genesis and every non-marker byte.
 occupied=socket.socket();occupied.bind(('127.0.0.1',0));occupied.listen(1);occupied_port=occupied.getsockname()[1];p2p,_=free_pair()
 try:
  r=call('serve-configured','11',*configure(p2p,occupied_port));assert r.returncode==2 and 'Local dual service I/O failed' in r.stderr and dual.listening([occupied_port]);assert nonmarker(tree())==nonmarker(before) and status()['native']['cleanShutdown'];check()
 finally:occupied.close()
 assert dual.listening([])
 # Kill an actually bound fixed pair and use the same explicit configuration
 # to recover only after verifying the actual old process stopped.
 crash_ports=free_pair();s=None
 try:
  s,lines,pp,rp,dirty=start('10',crash_ports);s.kill();assert s.wait(timeout=20)==-9 and dual.listening([])
 finally:probe.terminate(s)
 mid=tree();assert nonmarker(mid)==nonmarker(before)
 r=call('serve-configured','10',*configure(*crash_ports));assert r.returncode==2 and tree()==mid and dual.listening([])
 second=exchange('10',crash_ports,True)
 third=exchange('11',(0,0))
 cross_a=exchange('11',free_pair(),client_version='10')
 cross_b=exchange('10',free_pair(),client_version='11')
 # Separate from the historical five cases. No third RPC or extended listener deadline.
 idle_ok=exchange('11',(0,0),prepeer='probe')
 idle_deny=exchange('10',(0,0),prepeer='deny')
 assert idle_ok['post_empty_sha256'] is None and idle_deny['post_empty_sha256'] is None
 # Full explicit-zero/nonzero matrix in both protocol versions and phases.
 # Every malformed terminal request gets its own service; never retry on
 # that stream or open a third RPC connection.
 missing_rows=[]
 for version in ('10','11'):
  for label,payload in missing_envelopes.items():
   pre=exchange(version,(0,0),prepeer=label)
   assert pre['pong'] and pre['peer_decoded'] and pre['exact_rpc_replies']==13 and pre['post_empty_sha256'] is None and pre['clean_shutdown']
   missing_rows.append(dict(protocol=version,phase='prepeer',label=label,payload=payload,grpc_status=3,grpc_status_line_count=1,response_messages=0,response_bytes=0,pong=True,subsequent_fixed_replies=13,active_roster_decoded=True,post_empty_verified=False,rpc_slots_used=2,third_rpc_opened=False,clean_shutdown=True))
   active=exchange(version,(0,0),active_missing=label)
   assert active['pong'] and not active['peer_decoded'] and active['exact_rpc_replies']==0 and active['post_empty_sha256'] is not None and active['clean_shutdown']
   missing_rows.append(dict(protocol=version,phase='active',label=label,payload=payload,grpc_status=3,grpc_status_line_count=1,response_messages=0,response_bytes=0,pong=True,subsequent_fixed_replies=0,active_roster_decoded=False,post_empty_verified=True,rpc_slots_used=2,third_rpc_opened=False,clean_shutdown=True))
 assert len(missing_rows)==8
 final=status();assert final['native']['cleanShutdown'] and final['native']['progress']==initial['native']['progress'] and final['multiroute']==initial['multiroute'] and nonmarker(tree())==nonmarker(before);check()
 # Evidence records only public protocol relations and hashes, not private
 # operator paths, raw packet captures, actual peer identity or credentials.
 receipt.write_text(json.dumps(dict(timing_cases=[slow,late],missing_method_cases=missing_rows,prepeer_groups={'valid_exact':2,'unsupported_refusals':1,'subsequent_active_runs':2,'active_fixed_replies':idle_ok['exact_rpc_replies']+idle_deny['exact_rpc_replies'],'third_rpc_opened':False},scope='actual native configured local P2P/RPC on exact dynamically acquired generation15, no public network or current admission',generation=f['generation'],catalog=f['catalog'],checkpoint=f['checkpoint_pin'],fixed_and_ephemeral_runs=[first,second,third,cross_a,cross_b],preflight_refusals=neg,occupied_rpc_clean_refusal=True,real_sigkill_and_explicit_recovery=True,normal_dirty_refusal=True,non_lifecycle_files_unchanged=True,exact_total_rpc_replies=sum(x['exact_rpc_replies'] for x in [first,second,third,cross_a,cross_b]),loopback_only=True,current_admission=False,active_current_utxo=False),indent=2)+'\n')
 print('PASS configured native loopback: 5 original service runs, 2 extra pre-peer orderings, 12 preflight refusals, occupied RPC cleanup, fixed-port SIGKILL/recovery, exact independent RPC replies, 2 new cooperative timing refusals, 8 missing-method refusals',flush=True)
if __name__=='__main__':main()
