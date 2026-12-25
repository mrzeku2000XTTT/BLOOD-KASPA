#!/usr/bin/env python3
"""Separate ACTUAL native producer + integrated Blood-native node consumer
in fresh loopback-only namespace. Python never reads/copies response bytes
into the node; only request plan and source pins reach the consumer."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;A=P/'tn10-public-capture24-adapter'
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def main():
 assert len(sys.argv)==6 and os.getpid()==1
 exe,producer,work,outer,receipt=sys.argv[1:];exe=Path(exe);producer=Path(producer);work=Path(work);receipt=Path(receipt)
 iso=load('iso',P/'peer-rust-reference-loopback/isolation.py');dual=load('dual',P/'node-genesis-dual-service/verify_live.py');probe=load('probe',P/'peer-grpc-independent-loopback/verify_independent.py')
 isolation,check=iso.activate(outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 sha=lambda b:hashlib.sha256(b).hexdigest()
 m=json.load(open(A/'fixture-manifest.json'));ref=m['reference_pin'];target=m['target_id']
 # Source directories prepared independently before namespace entry. Node
 # never receives producer file paths or environment containing reply bytes.
 consumer=work/'split'/'consumer';plans=work/'plans';home=work/'node-home';env=iso.isolated_env(home)
 assert not any(x.name.startswith('reply') for x in consumer.iterdir())
 plan=json.load(open(plans/'plan-manifest.json'));assert plan==json.load(open(H/'plan-manifest.json'))
 roster=consumer/'expanded24.roster';pin=m['files']['expanded24.roster']['sha256'];prefix=work/'native-network-node'
 def tree():return {x.name:sha(x.read_bytes())for x in work.glob(prefix.name+'-*')if x.is_file()}
 def cmd(*args):
  return [str(exe),'--offline-acquire',str(prefix),str(roster),pin,*map(str,args)]
 def invoke(*args,bad=False):
  before=tree();p=subprocess.run(cmd(*args),env=env,cwd=home,capture_output=True,text=True,timeout=240)
  if bad:assert p.returncode==2 and tree()==before,(p.returncode,p.stdout,p.stderr);return p
  assert p.returncode==0,(args,p.returncode,p.stdout,p.stderr);return json.loads(p.stdout)
 actual=[]
 def exact(x,rev):
  n=x['native'];a=n['progress'];b=x['multiroute'];e=m['generations'][rev];f=e['multiroute']
  assert n['genesisVerified'] and n['localKnownStatusRows']==1 and n['cleanShutdown'] and not any(n[k] for k in ['synced','currentAdmissionAllowed','currentActiveUtxo','networkStarted'])
  assert a['generationRevision']==rev and a['generationDigest']==e['generation'] and a['catalogDigest']==e['catalog'] and a['checkpointPin']==e['checkpoint_pin'] and a['sourcePin']==e['source_pin'] and a['stagedCount']==e['staged']
  assert b['closurePin']==f['closure_pin'] and b['phasePin']==f['phase_pin'] and b['visibleCount']==e['source_count'] and b['nextRoute']==f['next_route'] and b['nextId']==f['next_id']
  assert b['externalDirect']==f['direct'] and b['externalHigher']==f['higher'] and b['capturedMissingDirect']==f['captured'] and b['uncapturedMissingDirect']==f['uncaptured']
  assert not any(b[k]for k in ['actualHistoryAuthorized','currentAdmission','activeUtxo','transmissionAllowed'])
  actual.append(dict(revision=rev,generation=a['generationDigest'],catalog=a['catalogDigest'],checkpoint=a['checkpointPin'],phase=b['phasePin']))
 def start():
  p=subprocess.Popen([str(producer),'11','all'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  try:
   l=dual.Lines(p);v=l.line(180);z=re.fullmatch(r'READY ARCHIVE 127\.0\.0\.1 (\d+) PID (\d+) evidence_only=true',v);assert z,v
   port,pid=map(int,z.groups());assert pid==p.pid and dual.listening([port]);return p,l,port
  except Exception:probe.terminate(p);raise
 def fetch(port,name):
  f=plans/name;return cmd('batch-fetch',ref,port,f,plan['files'][name]['sha256'],'--isolated-loopback-witness')
 invoke('init');exact(invoke('batch-seed',ref,m['pools'][0]['pin'],target,1,m['first_route']),0)
 exact(invoke('batch-body',ref,target,consumer/'body23.bin',m['files']['body23.bin']['sha256']),1)
 before=tree()
 # Wrong first requested route must refuse before even opening a socket.
 z=invoke('batch-fetch',ref,65000,plans/'wrong-order.bin',plan['files']['wrong-order.bin']['sha256'],'--isolated-loopback-witness',bad=True)
 assert 'no socket opened' in z.stderr and dual.listening([])
 # Correct received first witness but wrong independently expected SHA:
 # genuine handshake and actual response, then refuse before any durable
 # mutation. Producer is bounded and stopped after client refuses.
 p=None
 try:
  p,l,port=start();z=subprocess.run(fetch(port,'wrong-first-response-sha.bin'),env=env,cwd=home,capture_output=True,text=True,timeout=180)
  assert z.returncode==2 and tree()==before,(z.returncode,z.stdout,z.stderr)
  q=[json.loads(x)for x in z.stdout.splitlines()];assert len(q)==1 and q[0]['event']=='isolated-witness-handshake'
  print('PASS actual local response wrong expected SHA: no durable mutation',flush=True)
 finally:probe.terminate(p);check()
 assert dual.listening([])
 # Correct actual five raw replies delivered via one h2c P2P stream directly
 # into same native consumer process and actual durable stages; not files.
 p=None
 try:
  p,l,port=start()
  z=subprocess.Popen(fetch(port,'witness-plan.bin'),env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  consumer_pid=z.pid;out,err=z.communicate(timeout=240)
  assert z.returncode==0 and not err,(z.returncode,out,err)
  q=[json.loads(x)for x in out.splitlines()];assert len(q)==6 and q[0]['event']=='isolated-witness-handshake'
  for rev,x in enumerate(q[1:],2):exact(x,rev)
  for i,pair in enumerate(m['pairs']):
   l.exact(f'ACTUAL REQUEST {i} '+(consumer/f'request{pair["row"]}.wire').read_bytes().hex(),180)
  l.exact(f'ARCHIVE SERVER CLOSED protocol=11 matched_pong=true accepted_requests=5 rejected=false PID {p.pid}',180);l.end(probe)
  producer_pid=p.pid;assert producer_pid!=consumer_pid and dual.listening([]);check()
 finally:probe.terminate(p)
 # Only independently complete staged source can expand, via same executable.
 final=invoke('batch-expand',ref,m['pools'][1]['pin'],m['next_expansion_route']);exact(final,7)
 snapshot=tree();x=invoke('batch-status',ref);exact(x,7);assert tree()==snapshot and x['multiroute']['awaitingUncaptured']==5 and x['multiroute']['nextRoute'] is None
 check();assert dual.listening([])
 receipt.write_text(json.dumps(dict(scope='actual isolated native P2P witness producer to same native dynamic acquisition process, no public peers/current authority',
   source_manifest_sha256=sha((A/'fixture-manifest.json').read_bytes()),plan_manifest_sha256=sha((H/'plan-manifest.json').read_bytes()),consumer_binary_sha256=sha(exe.read_bytes()),producer_binary_sha256=sha(producer.read_bytes()),
   actual_native_producer_pid=producer_pid,actual_native_consumer_pid=consumer_pid,actual_matching_pong=True,actual_raw_network_replies=5,producer_exact_request_count=5,consumer_expected_response_sha_required=True,
   wrong_order_no_socket=True,wrong_response_sha_no_durable_mutation=True,read_only_unchanged=True,actual_generations=actual,final=final,files=tree(),isolation=isolation),indent=2)+'\n')
 print('PASS actual five network-delivered witnesses, same native node durable source19→24, 8 exact receipts, no current admission',flush=True)
if __name__=='__main__':main()
