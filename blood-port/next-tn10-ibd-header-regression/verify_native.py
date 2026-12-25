"""Actual reference-only native IBD diagnostic and stale transcript authority QA."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,select,signal,socket,subprocess,time
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
HELPER_PINS={
'next-tn10-trusted-native-regression/wiretap.py':'d01fc3dd296b22c3a9a2d9c6a04d140fd557df380d34cf65db13cafb6964a2b0',
'next-tn10-loopback-authority-regression/verify.py':'42c6927e8b542a4ee0bcf079f72399f2c533b4da84b204617a29b675d4d8bb7d',
'peer-rust-reference-loopback/isolation.py':'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c'}
def load(n,p):
 assert sha(p.read_bytes())==HELPER_PINS[str(p.relative_to(P))],p
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
tap=load('prior_tap',P/'next-tn10-trusted-native-regression/wiretap.py')
def packets():
 row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split()
 return tuple(map(int,(row[0],row[1],row[8],row[9])))
def listening():
 s=socket.socket(socket.AF_INET,socket.SOCK_STREAM);s.bind(('127.0.0.1',0));s.listen(4);s.setblocking(False);return s
def app_records(relay):
 out=[];waiting=0
 for q in relay.events:
  if q['direction']=='in'and q.get('field')==6 and q['raw']==bytes.fromhex('3200'):waiting+=1
  if q['direction']!='out' or q.get('field')in (16,17,19,20,50):continue
  if q.get('field')==1 and q['raw']==bytes.fromhex('0a00')and waiting>0:waiting-=1;continue
  out.append(q)
 return out
class RaceRelay(tap.Relay):
 """Identical local relay; hold exact observed Done43 while swapping test markers."""
 def __init__(self,outer,target_port,hook):
  super().__init__(outer,target_port);self.hook=hook;self.raced=False
 def relay(self):
  a=b=None
  try:
   while not self.stop.is_set():
    try:a,addr=self.listener.accept();break
    except socket.timeout:continue
   if a is None:return
   tap.require(addr[0]=='127.0.0.1','non-loopback source');self.count=1
   b=socket.create_connection(('127.0.0.1',self.target_port),timeout=2)
   for s in (a,b):s.settimeout(2)
   readable=[a,b]
   while readable and not self.stop.is_set():
    rr,_,_=select.select(readable,[],[],.1)
    for s in rr:
     target=b if s is a else a
     data=s.recv(65536)
     if not data:
      readable.remove(s)
      try:target.shutdown(socket.SHUT_WR)
      except OSError:pass
      continue
     obs=self.out if s is a else self.inc
     start=len(obs.records);obs.feed(data)
     if s is b and not self.raced and any(q.get('field')==43 for q in obs.records[start:]):
      # The bytes are already genuinely received from the reference, but
      # not forwarded to the Blood client until copied state is replaced.
      self.hook();self.raced=True
     try:target.sendall(data)
     except (BrokenPipeError,ConnectionResetError):return
  except (OSError,RuntimeError,AssertionError)as e:self.error=f'{type(e).__name__}: {e}'
  finally:
   for s in (a,b):
    if s:s.close()
def run(a):
 prior=load('prior_qa',P/'next-tn10-loopback-authority-regression/verify.py')
 iso=load('isolation',P/'peer-rust-reference-loopback/isolation.py')
 assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 old_tree=prior.tree(a.old);latest_tree=prior.tree(a.latest);assert len(old_tree)==29 and len(latest_tree)==70
 manifest=json.loads((P/'tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 target=manifest['target_id'];look=manifest['reference_pin'];generation=manifest['generations'][7]['generation'];older=manifest['generations'][1]['generation']
 assert (a.old/'node-sync-active').read_bytes()[8:40].hex()==older and (a.latest/'node-sync-active').read_bytes()[8:40].hex()==generation
 roster=a.latest/'split/consumer/expanded24.roster';rp=manifest['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
 cap=(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json').read_bytes();assert sha(cap)=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 g=json.loads(cap)['configured_genesis'];gbytes=bytes.fromhex(g)
 proto=a.source/'protocol/p2p/proto/messages.proto';assert sha(proto.read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
 def enc(txt):return subprocess.check_output([a.protoc,'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=txt.encode())
 octets='"'+''.join(chr(92)+f'{b:03o}'for b in gbytes)+'"'
 req53=enc('requestIBDChainBlockLocator {}');resp54=enc('ibdChainBlockLocator { blockLocatorHashes { bytes:'+octets+' } }')
 req45=enc('requestHeaders { lowHash { bytes:'+octets+' } highHash { bytes:'+octets+' } }');done43=enc('DoneHeaders {}')
 assert done43.hex()=='da0200' and req53.hex()=='aa0300'
 # Exact real archived old header empty-range behavior; not current state.
 oracle=json.loads((H/'fixture-receipt.json').read_text());assert oracle['vectors']['request_genesis0']['sha256']==sha(req45)
 assert sha(a.reference.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 a.work.mkdir();cases=[]
 def new_state(d):
  d.mkdir();s=prior.copy(a.latest,d/'state');home=d/'client-home';home.mkdir()
  return s,home
 def check_state(s,expected):
  assert prior.tree(s)==expected and prior.tree(a.old)==old_tree and prior.tree(a.latest)==latest_tree
  assert {str(p.relative_to(s))for p in s.rglob('*')}==set(expected)
  assert sha(roster.read_bytes())==rp;check()
 def argv(s,port):return [str(a.client),'--offline-acquire',str(s/'node'),str(roster),rp,'loopback-header-diagnostic',look,str(port),'--genesis-diagnostic-only']
 def invoke(cmd,s,home):
  t=time.monotonic();p=subprocess.run(cmd,cwd=s,env=iso.isolated_env(home),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=25)
  assert not [p for p in home.rglob('*')if p.is_file()]
  return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'elapsed_ms':round((time.monotonic()-t)*1000)}
 def preflight(name,mutate,msg,stale=False):
  s,home=new_state(a.work/name)
  if stale:prior.replace(s,{'node-sync-active':(a.old/'node-sync-active').read_bytes()})
  expected=prior.tree(s)
  with listening()as listener:
   cmd=argv(s,listener.getsockname()[1]);mutate(cmd)
   traffic=packets();r=invoke(cmd,s,home)
   assert packets()==traffic and not select.select([listener],[],[],0)[0],'pre-socket traffic'
  assert r['exit']==2 and msg in r['stderr'] and not any(l.startswith('{')for l in r['stdout'].splitlines()),r
  check_state(s,expected)
  if stale:prior.replace(s,prior.marker_snapshot(a.latest));check_state(s,latest_tree)
  cases.append({'case':name,'result':r,'packets_unchanged':True,'connections':0})
  print('PASS',name,'pre-socket',flush=True)
 def setarg(i,value):return lambda c:c.__setitem__(i,value)
 preflight('missing-diagnostic-flag',lambda c:c.pop(),'Expected loopback-header-diagnostic')
 preflight('wrong-diagnostic-flag',setarg(8,'--current'),'Expected loopback-header-diagnostic')
 preflight('wrong-port',setarg(7,'n-testnet-10.kaspa.ws'),'Invalid literal localhost port')
 preflight('wrong-roster-pin',setarg(4,'00'*32),'Runtime source refused')
 preflight('wrong-lookahead-pin',setarg(6,'00'*32),'Current candidate terminal authority refused')
 preflight('stale-local-generation',lambda c:None,'Local authority unavailable',stale=True)
 def actual(name,race):
  d=a.work/name;s,home=new_state(d)
  with listening()as local:port=local.getsockname()[1]
  env=iso.isolated_env(d/'ref-home')
  args=[str(a.reference),'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(d/'ref-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
  log=d/'reference.log'
  with log.open('w')as out:
   proc=subprocess.Popen(args,cwd=d/'ref-home',env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT)
   try:
    ready=False
    for _ in range(200):
     check();assert proc.poll()is None and log.stat().st_size<2*1024*1024
     if any(line.split()[1]==f'0100007F:{port:04X}'and line.split()[3]=='0A'for line in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
     time.sleep(.1)
    assert ready
    expected=latest_tree.copy()
    swapped={}
    def hook():
     check_state(s,latest_tree)
     prior.replace(s,prior.marker_snapshot(a.old))
     swapped.update(prior.tree(s))
     assert (s/'node-sync-active').read_bytes()[8:40].hex()==older
    relay=RaceRelay(a.outer,port,hook)if race else tap.Relay(a.outer,port)
    with relay:
     r=invoke(argv(s,relay.port),s,home);time.sleep(.1)
    assert not relay.out.errors and not relay.inc.errors and relay.count==1,relay.report()
    out_app=app_records(relay);assert [q['raw']for q in out_app]==[req53,req45]
    inc=[q for q in relay.events if q['direction']=='in'and q.get('field')not in (1,6,16,17,19,20,50)]
    assert [q['raw']for q in inc]==[resp54,done43]
    assert all(q['h2_stream_id']==1 for q in out_app+inc)
    assert relay.events.index(out_app[0])<relay.events.index(inc[0])<relay.events.index(out_app[1])<relay.events.index(inc[1])
    if race:
     assert relay.raced and swapped and not relay.error
     assert r['exit']==2 and not any(l.startswith('{')for l in r['stdout'].splitlines()),r
     assert any(k in r['stderr']for k in ('Runtime source changed during header diagnostic','Local authority changed during header diagnostic','Current source changed during header diagnostic','Terminal authority changed during header diagnostic','Stale or changed authority after header diagnostic')),r
     check_state(s,swapped);prior.replace(s,prior.marker_snapshot(a.latest));check_state(s,latest_tree)
    else:
     assert r['exit']==0,r
     j=[json.loads(l)for l in r['stdout'].splitlines()if l.startswith('{')];assert len(j)==1
     t=j[0];assert t['event']=='native-localhost-genesis-header-diagnostic' and t['currentBlocker']=='NeedCompletePeerProof'
     assert t['target']==target and t['generation']==generation and t['protocol']==11
     for k in ('localGenesis','highestKnown','locatorSink','locatorPruningPoint','rangeLow','rangeHigh'):assert t[k]==g,(k,t)
     for k,v in [('locatorRequestSha256',req53),('locatorResponseSha256',resp54),('headerRequestSha256',req45),('doneHeadersSha256',done43)]:assert t[k]==sha(v),(k,t)
     assert t['headerChunks']==t['headers']==t['headerAcknowledgements']==0 and t['localKnownStatusRows']==1
     for k in ('currentHeaderAccepted','currentCandidateAuthenticated','ordinaryCurrentSyncAuthorized','archiveAuthoritySubstituted','nextBodyRequestAllowed','nextTrustedRequestAllowed','stateImportAllowed','publicNetworkStarted','synced'):assert t[k] is False,k
     assert t['postTransferAuthorityRechecked'] is True and t['wireRangeComplete'] is True
     check_state(s,latest_tree)
   finally:
    proc.send_signal(signal.SIGINT)
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
  assert proc.returncode==0
  cases.append({'case':name,'result':r,'wiretap':relay.report(),'old_markers_restored':race,'race_after_observed_done_before_forwarding':race})
  print('PASS',name,'same-stream locator+empty headers with no advancement',flush=True)
 actual('actual-reference-equal-genesis',False)
 actual('coherent-old-generation-during-reference-done',True)
 a.receipt.write_text(json.dumps({'scope':'actual fresh isolated reference-only known-genesis locator/empty-header diagnostic; no current ordinary sync, state or authority','isolation':isolation,'native_sha256':sha(a.client.read_bytes()),'ref_sha256':sha(a.reference.read_bytes()),'exact_messages_hex':[x.hex()for x in (req53,resp54,req45,done43)],'original_older_files_unchanged':29,'original_latest_files_unchanged':70,'each_copied_state_files_unchanged':70,'cases':cases},indent=2)+'\n')
 print('PASS',len(cases),'actual integrated native cases',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('client','reference','source','old','latest','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True)
 run(p.parse_args())
