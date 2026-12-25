#!/usr/bin/env python3
"""Real local witness intake and actual local P2P/RPC in one open native
node epoch/process, with explicit recovery of interrupted running capture."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,selectors,subprocess,sys,time
H=Path(__file__).resolve().parent;P=H.parent;A=P/'tn10-public-capture24-adapter';W=P/'tn10-unified-witness-intake'
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
class Lines:
 def __init__(self,p):self.p=p;self.buf=b''
 def line(self,secs=180):
  end=time.monotonic()+secs
  with selectors.DefaultSelector() as sel:
   sel.register(self.p.stdout,selectors.EVENT_READ)
   while b'\n' not in self.buf:
    t=end-time.monotonic();assert t>0 and sel.select(t),'line timeout'
    b=os.read(self.p.stdout.fileno(),4096)
    if not b:raise RuntimeError(f'process ended rc={self.p.poll()} stderr={self.p.stderr.read(2048)!r}')
    self.buf+=b;assert len(self.buf)<=131072
  x,self.buf=self.buf.split(b'\n',1);return x.decode()
 def exact(self,x,secs=180):a=self.line(secs);assert a==x,a
 def end(self,probe):
  out,err,rc=probe.checked_output(self.p,15);assert rc==0 and not out and not err and not self.buf,(rc,out,err,self.buf);return rc
def main():
 assert len(sys.argv)==7 and os.getpid()==1
 exe,producer,work,protoc,outer,receipt=sys.argv[1:];exe=Path(exe);producer=Path(producer);work=Path(work);receipt=Path(receipt)
 iso=load('iso',P/'peer-rust-reference-loopback/isolation.py');dual=load('dual',P/'node-genesis-dual-service/verify_live.py');probe=load('probe',P/'peer-grpc-independent-loopback/verify_independent.py')
 isolation,check=iso.activate(outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 sha=lambda b:hashlib.sha256(b).hexdigest()
 m=json.load(open(A/'fixture-manifest.json'));plan=json.load(open(W/'plan-manifest.json'));ref=m['reference_pin'];target=m['target_id']
 consumer=work/'split'/'consumer';plans=work/'plans';home=work/'operator';env=iso.isolated_env(home)
 assert not any(x.name.startswith('reply')for x in consumer.iterdir())
 roster=consumer/'expanded24.roster';pin=m['files']['expanded24.roster']['sha256']
 def tree(prefix):return {x.name:sha(x.read_bytes())for x in work.glob(prefix.name+'-*')if x.is_file()}
 def nonmarker(v):return {k:x for k,x in v.items()if not k.endswith('-lifecycle')}
 def cmd(prefix,*args):return [str(exe),'--offline-acquire',str(prefix),str(roster),pin,*map(str,args)]
 def invoke(prefix,*args,bad=False):
  before=tree(prefix);z=subprocess.run(cmd(prefix,*args),env=env,cwd=home,capture_output=True,text=True,timeout=240)
  if bad:assert z.returncode==2 and tree(prefix)==before,(z.returncode,z.stdout,z.stderr);return z
  assert z.returncode==0,(z.returncode,z.stdout,z.stderr);return json.loads(z.stdout)
 def setup(prefix):
  invoke(prefix,'init');invoke(prefix,'batch-seed',ref,m['pools'][0]['pin'],target,1,m['first_route'])
  return invoke(prefix,'batch-body',ref,target,consumer/'body23.bin',m['files']['body23.bin']['sha256'])
 def exact(x,rev,epoch,clean):
  n=x['native'];a=n['progress'];b=x['multiroute'];e=m['generations'][rev];f=e['multiroute']
  assert n['genesisVerified'] and n['localKnownStatusRows']==1 and n['epoch']==epoch and n['cleanShutdown']==clean and not any(n[k]for k in ['synced','currentAdmissionAllowed','currentActiveUtxo','networkStarted'])
  assert a['generationRevision']==rev and a['generationDigest']==e['generation'] and a['catalogDigest']==e['catalog'] and a['checkpointPin']==e['checkpoint_pin'] and a['sourcePin']==e['source_pin'] and a['stagedCount']==e['staged']
  assert b['closurePin']==f['closure_pin'] and b['phasePin']==f['phase_pin'] and b['visibleCount']==e['source_count'] and b['nextRoute']==f['next_route'] and b['nextId']==f['next_id']
  assert not any(b[k]for k in ['actualHistoryAuthorized','currentAdmission','activeUtxo','transmissionAllowed'])
  return n['lifecycleDigest']
 def start_producer():
  p=subprocess.Popen([str(producer),'11','all'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  try:
   l=Lines(p);z=re.fullmatch(r'READY ARCHIVE 127\.0\.0\.1 (\d+) PID (\d+) evidence_only=true',l.line());assert z
   port,pid=map(int,z.groups());assert pid==p.pid;return p,l,port
  except Exception:probe.terminate(p);raise
 def run_args(port,name='witness-plan.bin'):
  return ('run-witness-service',ref,port,plans/name,plan['files'][name]['sha256'],m['pools'][1]['pin'],m['next_expansion_route'],'--isolated-loopback-witness')
 def complete_producer(p,l):
  for i,pair in enumerate(m['pairs']):l.exact(f'ACTUAL REQUEST {i} '+(consumer/f'request{pair["row"]}.wire').read_bytes().hex())
  l.exact(f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true accepted_requests=5 rejected=false PID {p.pid}');l.end(probe)
 prefix=work/'running-complete'
 prior=setup(prefix);epoch=prior['native']['epoch']+1
 # Wrong order preflight should neither open lifecycle nor socket.
 z=invoke(prefix,*run_args(65000,'wrong-order.bin'),bad=True);assert 'no lifecycle or socket opened' in z.stderr
 p=node=peer=None;events=[];wire=json.load(open(P/'node-genesis-dual-service/FIXTURES.json'))
 try:
  check();p,pl,port=start_producer()
  node=subprocess.Popen(cmd(prefix,*run_args(port)),env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  nl=Lines(node);start=json.loads(nl.line());assert start=={'event':'witness-lifecycle-open','pid':node.pid}
  opened=json.loads(nl.line());d=exact(opened,1,epoch,False);events.append((1,d))
  hs=json.loads(nl.line());assert hs['event']=='running-witness-handshake' and hs['pid']==node.pid and not hs['transmissionAllowed']
  for rev in range(2,8):
   x=json.loads(nl.line());digest=exact(x,rev,epoch,False);assert digest!=events[-1][1];events.append((rev,digest))
  complete_producer(p,pl);producer_pid=p.pid
  serving=json.loads(nl.line());assert serving['event']=='witness-expanded-serving' and serving['lifecycle']['epoch']==epoch and not serving['lifecycle']['cleanShutdown']
  assert serving['currentProgress']['generationDigest']==m['generations'][7]['generation'] and serving['currentProgress']['inputReferences']==150
  z=re.fullmatch(r'READY P2P (\d+) RPC (\d+) PID (\d+) synced=false',nl.line());assert z
  pp,rp,pid=map(int,z.groups());assert pid==node.pid and dual.listening([pp,rp]);check()
  prior_service=tree(prefix)
  peer=subprocess.Popen([str(exe),'client',str(pp),'11','identity'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);cl=Lines(peer)
  nl.exact(f'PEER ACTIVE protocol=11 pong=1 PID {pid}',15);cl.exact(f'CLIENT DATA PASS protocol=11 PID {peer.pid}',15)
  rpcpid,res,rpcsha=dual.query(env,home,rp,'active',[x['request']for x in wire['rpc']]+[wire['peer_query']],0)
  assert res[:-1]==[bytes.fromhex(x['response'])for x in wire['rpc']]
  active=dual.inspect_peer(protoc,res[-1],'native',11)
  nl.exact(f'RPC FIRST CLOSED PID {pid}');cl.exact(f'CLIENT CLOSED PID {peer.pid}');cl.end(probe)
  nl.exact(f'PEER CLOSED protocol=11 pong=1 PID {pid}')
  postpid,post,postsha=dual.query(env,home,rp,'post',[wire['peer_query']],0);assert post==[bytes.fromhex(wire['peer_empty'])]
  nl.exact(f'NODE CLOSED unchanged_checkpoint=true PID {pid}')
  event=json.loads(nl.line());assert event=={'event':'witness-service-closed','pid':pid}
  final=json.loads(nl.line());end=exact(final,7,epoch,True);nl.end(probe)
  assert dual.listening([]) and nonmarker(tree(prefix))==nonmarker(prior_service)
  before=tree(prefix);assert exact(invoke(prefix,'batch-status',ref),7,epoch,True)==end and tree(prefix)==before
 finally:probe.terminate(peer);probe.terminate(node);probe.terminate(p);check()
 # Real interrupted same-lifecycle acquisition. Kill after first durable
 # refreshed evidence receipt; any later committed exact generation
 # observed by kernel scheduling must still be exact/recoverable.
 crash=work/'running-interrupted';prior=setup(crash);crash_epoch=prior['native']['epoch']+1
 p=node=None
 try:
  p,pl,port=start_producer()
  node=subprocess.Popen(cmd(crash,*run_args(port)),env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);nl=Lines(node)
  assert json.loads(nl.line())['event']=='witness-lifecycle-open';exact(json.loads(nl.line()),1,crash_epoch,False)
  assert json.loads(nl.line())['event']=='running-witness-handshake'
  exact(json.loads(nl.line()),2,crash_epoch,False)
  node.kill();assert node.wait(timeout=20)==-9
 finally:probe.terminate(node);probe.terminate(p);check()
 assert dual.listening([])
 z=invoke(crash,*run_args(65000),bad=True)
 recovered=invoke(crash,'recover','--prior-process-stopped')
 assert recovered['cleanShutdown'] and recovered['epoch']==crash_epoch+1
 rev=recovered['progress']['generationRevision'];assert 2<=rev<=7 and recovered['progress']['generationDigest']==m['generations'][rev]['generation']
 after=invoke(crash,'batch-status',ref);d=exact(after,rev,crash_epoch+1,True)
 receipt.write_text(json.dumps(dict(scope='same open native lifecycle and process actual isolated witness acquisition then local P2P/RPC serving, no publicly synced state',node_pid=pid,producer_pid=producer_pid,epoch=epoch,open_generation_events=[{'revision':r,'lifecycle_digest':s}for r,s in events],
  final=final,final_lifecycle=end,actual_witness_replies=5,actual_local_matching_pong=True,actual_rpc_replies=len(wire['rpc']),actual_peer=active,rpc_sha256=rpcsha,post_empty_sha256=postsha,
  same_process_actual_local_service=True,non_lifecycle_files_unchanged_while_serving=True,real_crash_recovered_generation=rev,recovered_lifecycle=d,consumer_sha256=sha(exe.read_bytes()),producer_sha256=sha(producer.read_bytes()),
  isolation=isolation,source_manifest_sha256=sha((A/'fixture-manifest.json').read_bytes()),plan_manifest_sha256=sha((W/'plan-manifest.json').read_bytes())),indent=2)+'\n')
 print('PASS one open lifecycle same epoch/PID: actual five witness replies + exact expansion + actual local P2P/13 RPC + real interrupted acquisition recovery',flush=True)
if __name__=='__main__':main()
