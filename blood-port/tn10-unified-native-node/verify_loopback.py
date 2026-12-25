#!/usr/bin/env python3
"""Run only in new isolated loopback-only net/PID namespace. This unified
process opens the exact 9-row acquired durable generation (not static roster),
serves actual local peer and RPC, closes/rechecks same durable state."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def main():
 assert len(sys.argv)==6 and os.getpid()==1
 exe,root,protoc,outer,receipt=sys.argv[1:];exe=Path(exe);root=Path(root);receipt=Path(receipt)
 iso=load('iso',P/'peer-rust-reference-loopback/isolation.py')
 dual=load('dual',P/'node-genesis-dual-service/verify_live.py')
 probe=load('probe',P/'peer-grpc-independent-loopback/verify_independent.py')
 isolation,check=iso.activate(outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 m=json.load(open(P/'tn10-native-catalog-extension/fixture-manifest.json'));f=m['generations'][-1];ref=m['pools'][-1]['pin']
 prefix=root/'private-node';roster=root/'fixtures'/'expanded.roster';pin=m['files']['expanded.roster']['sha256']
 home=root/'isolated-operator';env=iso.isolated_env(home)
 sha=lambda b:hashlib.sha256(b).hexdigest()
 def tree():return {x.name:sha(x.read_bytes())for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()}
 def nonmarker(v):return {k:x for k,x in v.items()if not k.endswith('-lifecycle')}
 def status():
  z=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster),pin,'batch-status',ref],env=env,cwd=home,capture_output=True,text=True,timeout=180)
  assert z.returncode==0,(z.returncode,z.stderr)
  x=json.loads(z.stdout);g=x['native']['progress']
  assert g['generationRevision']==15 and g['generationDigest']==f['generation'] and g['catalogDigest']==f['catalog'] and g['checkpointPin']==f['checkpoint_pin']
  assert x['multiroute']['visibleCount']==9 and x['multiroute']['awaitingUncaptured']==4 and not x['native']['currentAdmissionAllowed']
  return x
 def check_life(s,clean):
  p=s['currentProgress'];assert s['lifecycle']['cleanShutdown']==clean and not s['synced'] and not s['currentAdmissionAllowed'] and not s['currentActiveUtxo']
  assert p['generationRevision']==15 and p['generationDigest']==f['generation'] and p['catalogDigest']==f['catalog'] and p['checkpointPin']==f['checkpoint_pin']
  assert s['genesis']['localKnownStatusRows']==1
  assert s['lifecycle']['digest']==sha(Path(str(prefix)+'-lifecycle').read_bytes())
 def start(recover=False,protocol='11'):
  args=[str(exe),'--offline-acquire',str(prefix),str(roster),pin,'serve-recover' if recover else 'serve',protocol]
  if recover:args+=['--prior-process-stopped']
  s=subprocess.Popen(args,env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  try:
   lines=dual.Lines(s);opened=json.loads(lines.line(180));check_life(opened,False)
   assert opened['event']=='loopback-lifecycle-open';r=re.fullmatch(r'READY P2P (\d+) RPC (\d+) PID (\d+) synced=false',lines.line(180));assert r
   pp,rp,pid=map(int,r.groups());assert pid==s.pid and pp!=rp and dual.listening([pp,rp]);return s,lines,pp,rp,opened
  except Exception:probe.terminate(s);raise
 before=tree();initial=status();assert initial['native']['cleanShutdown'] and tree()==before
 wire=json.load(open(P/'node-genesis-dual-service/FIXTURES.json'))
 s=peer=None
 try:
  check();s,lines,pp,rp,opened=start();pid=s.pid
  peer=subprocess.Popen([str(exe),'client',str(pp),'11','identity'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);pl=dual.Lines(peer)
  lines.exact(f'PEER ACTIVE protocol=11 pong=1 PID {pid}',15);pl.exact(f'CLIENT DATA PASS protocol=11 PID {peer.pid}',15)
  rpcpid,reply,digest=dual.query(env,home,rp,'active',[x['request']for x in wire['rpc']]+[wire['peer_query']],0)
  assert reply[:-1]==[bytes.fromhex(x['response'])for x in wire['rpc']]
  active=dual.inspect_peer(protoc,reply[-1],'native',11)
  lines.exact(f'RPC FIRST CLOSED PID {pid}');pl.exact(f'CLIENT CLOSED PID {peer.pid}');pl.end(probe)
  lines.exact(f'PEER CLOSED protocol=11 pong=1 PID {pid}')
  postpid,post,postdigest=dual.query(env,home,rp,'post',[wire['peer_query']],0);assert post==[bytes.fromhex(wire['peer_empty'])]
  lines.exact(f'NODE CLOSED unchanged_checkpoint=true PID {pid}')
  closed=json.loads(lines.line(180));check_life(closed,True);lines.end(probe)
  assert dual.listening([]) and nonmarker(tree())==nonmarker(before);check()
 finally:probe.terminate(peer);probe.terminate(s)
 after=status();assert after['native']['cleanShutdown'] and after['native']['progress']==initial['native']['progress'] and after['multiroute']==initial['multiroute']
 # Real dynamic process crash; explicit prior-process-stopped recovery on
 # same external roster, no fixture-only source fallback or route reuse.
 s=None
 try:
  s,lines,pp,rp,dirty=start(protocol='10')
  s.kill();assert s.wait(timeout=20)==-9 and dual.listening([]);check()
 finally:probe.terminate(s)
 mid=tree();assert nonmarker(mid)==nonmarker(before)
 refused=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster),pin,'serve','10'],env=env,cwd=home,capture_output=True,text=True,timeout=180)
 assert refused.returncode==2 and tree()==mid and dual.listening([])
 repaired=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster),pin,'recover','--prior-process-stopped'],env=env,cwd=home,capture_output=True,text=True,timeout=180)
 assert repaired.returncode==0,(repaired.returncode,repaired.stderr);assert json.loads(repaired.stdout)['cleanShutdown']
 final=status();assert final['native']['progress']==initial['native']['progress'] and final['multiroute']==initial['multiroute'] and nonmarker(tree())==nonmarker(before)
 check()
 receipt.write_text(json.dumps(dict(scope='actual dynamic acquired checkpoint local dual role, no public network/admission',generation=f['generation'],catalog=f['catalog'],reference=ref,visible_rows=9,
   initial=initial['native']['lifecycleDigest'],opened=opened['lifecycle']['digest'],closed=closed['lifecycle']['digest'],active_peer=active,
   exact_rpc_replies=len(wire['rpc']),actual_pong=True,active_rpc_sha256=digest,post_empty_sha256=postdigest,processes=[pid,rpcpid,postpid],
   unclean=dirty['lifecycle']['digest'],final=final['native']['lifecycleDigest'],non_lifecycle_files_unchanged=True,prior_process_explicit_recovery=True,isolation=isolation),indent=2)+'\n')
 print('PASS one dynamic unified acquired generation15, actual local P2P/Pong, independent 13 RPC, SIGKILL and exact recovery, no network/current write',flush=True)
if __name__=='__main__':main()
