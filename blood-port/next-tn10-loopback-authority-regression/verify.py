"""Run actual shared native loopback client/server in an isolated namespace.

All state mutations are intentional fixture pointer replacements on private
copies, never node-state writes. The old/new original stores remain read only.
No public network transport or new executable build.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,selectors,shutil,socket,struct,subprocess,time
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
MARKERS=('node-sync-active','node-catalog-active.manifest','node-lifecycle')
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def tree(d):return {p.name:sha(p.read_bytes())for p in d.glob('node-*')if p.is_file()}
def copy(d,q):
 q.mkdir()
 for f in d.glob('node-*'):
  if f.is_file():shutil.copy2(f,q/f.name)
 return q
def marker_snapshot(d):return {n:(d/n).read_bytes() for n in MARKERS}
def replace(d,m):
 for n,b in m.items():
  # Fixture injection with atomic per-marker rename. This is not a state
  # commit implementation or a way to enter any live node's filesystem.
  q=d/(n+'.test-swap');q.write_bytes(b);os.replace(q,d/n)
def parse_server_log(s):
 m=re.search(r'REPLAY END connections=(\d+) requests=(\d+)',s)
 assert m,(s,'fixture did not emit measured connection/request counts')
 return {'connections':int(m[1]),'requests':int(m[2])}
def wait_line(proc,selector,buffer,pattern,timeout):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  if re.search(pattern,buffer.decode('utf-8','replace')):return buffer
  events=selector.select(max(0,min(.1,end-time.monotonic())))
  if events:
   b=os.read(proc.stdout.fileno(),65536)
   if not b:break
   buffer+=b
  elif proc.poll() is not None:break
 assert re.search(pattern,buffer.decode('utf-8','replace')),(pattern,buffer.decode('utf-8','replace'))
 return buffer
def finish_server(proc,buffer,timeout=18):
 try:
  b,_=proc.communicate(timeout=timeout);buffer+=b
 except subprocess.TimeoutExpired:
  proc.terminate();b,_=proc.communicate(timeout=5);buffer+=b
 return buffer.decode('utf-8','replace')
def run(x):
 src=x.src;P=src/'blood-port';iso=load('isolation',P/'peer-rust-reference-loopback/isolation.py')
 assert os.getpid()==1,'must run as PID 1 in isolated fresh PID namespace'
 isolation,check=iso.activate(x.outer)
 old=x.old;latest=x.latest;old_tree=tree(old);latest_tree=tree(latest)
 assert len(old_tree)==29 and len(latest_tree)==70
 m=json.loads((P/'tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 g1=m['generations'][1];g7=m['generations'][7];look=m['reference_pin'];target=m['target_id']
 assert (old/'node-sync-active').read_bytes()[8:40].hex()==g1['generation']
 assert (latest/'node-sync-active').read_bytes()[8:40].hex()==g7['generation']
 r=latest/'split/consumer/expanded24.roster';rp=m['files'][r.name]['sha256'];assert sha(r.read_bytes())==rp
 oracle=json.loads((P/'tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0];declared=oracle['declared_pruning']
 capfile=P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json'
 assert sha(capfile.read_bytes())=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 cap=json.loads(capfile.read_text());genesis=cap['configured_genesis'];assert declared!=genesis
 wire=[bytes.fromhex(q['wire_hex'])for q in cap['frames'][:252]]
 assert len(wire)==252 and all(sha(w)==q['wire_sha256']for w,q in zip(wire,cap['frames']))
 client_bytes=x.client.read_bytes()
 assert not any(w in client_bytes or w.hex().encode() in client_bytes for w in wire[:-1]),'captured response bytes linked into consumer'
 x.work.mkdir();data=x.work/'data';data.mkdir()
 def f(z):return 'blockLocatorHashes {bytes:"'+''.join(chr(92)+'%03o'%b for b in bytes.fromhex(z))+'"}'
 loc=subprocess.check_output([x.protoc,'-I'+str(src/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=('ibdChainBlockLocator {'+f(target)+f(declared)+'}').encode())
 locator=x.work/'locator.pbuf';locator.write_bytes(loc);lp=sha(loc)
 reports=[]
 def case(name,mode,diagnostic,expected,*,stale=False,race=False,reference=False):
  check()
  case_dir=copy(latest,data/name)
  # Every invocation begins with the same exact generation. For preflight
  # stale case, change just one valid older marker before opening transport.
  if stale:replace(case_dir,{'node-sync-active':(old/'node-sync-active').read_bytes()})
  before=tree(case_dir)
  server_env=iso.isolated_env(case_dir/'server-home');client_env=iso.isolated_env(case_dir/'client-home')
  proc=subprocess.Popen([str(x.server),'serve-fixture',mode],env=server_env,cwd=case_dir,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
  selector=selectors.DefaultSelector();selector.register(proc.stdout,selectors.EVENT_READ);buf=b'';cli=None
  try:
   buf=wait_line(proc,selector,buf,r'READY \d+',15)
   port=int(re.search(r'READY (\d+)',buf.decode())[1]);assert 1024<=port<=65535
   # No other endpoint can be reached in the isolated namespace.
   args=[str(x.client),'--offline-acquire',str(case_dir/'node'),str(r),rp,
      'loopback-proof-progression',look,str(locator),lp,str(port)]
   args.append(('reference-' if reference else 'fixture-')+('genesis-diagnostic' if diagnostic else 'current'))
   cli=subprocess.Popen(args,env=client_env,cwd=case_dir,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   if race:
    buf=wait_line(proc,selector,buf,r'HANDSHAKE COMPLETE BEFORE PROOF RESPONSE',15)
    # Exact older coherent marker triple; the opaque current view should
    # become stale after transfer. Avoid synthesizing an admitted state.
    assert tree(case_dir)==before
    replace(case_dir,marker_snapshot(old));before=tree(case_dir)
    assert (case_dir/'node-sync-active').read_bytes()[8:40].hex()==g1['generation']
   out,err=cli.communicate(timeout=40)
   assert tree(case_dir)==before and tree(old)==old_tree and tree(latest)==latest_tree
   assert sha(r.read_bytes())==rp and sha(locator.read_bytes())==lp and sha(capfile.read_bytes())=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
   log=finish_server(proc,buf);assert proc.returncode==0,(name,proc.returncode,log);stats=parse_server_log(log)
   stdout=out.decode();stderr=err.decode()
   case={'name':name,'mode':mode,'genesis_diagnostic':diagnostic,'reference_requested':reference,'exit':cli.returncode,'server':stats,'server_log':log,'client_stderr':stderr}
   if expected=='success':
    assert cli.returncode==0,(name,stdout,stderr,log)
    result=[json.loads(line)for line in stdout.splitlines()if line.startswith('{')]
    assert len(result)==1,(name,stdout);t=result[0]
    # Require explicit proof coverage + no claim of a public synced node.
    assert t['target']==target and t['declaredPruningPoint']==declared and t['generation']==g7['generation']
    assert t['proofPoint']==genesis and t['proofChunks']==t['proofReferences']==251
    assert t['blocker']=='LocalGenesisCannotAdvance'
    # Fields exist in the proof progression report; if runtime deliberately
    # extends the schema, the original safety fields still cannot be true.
    for k in ('stateImportAllowed','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','synced'):
     assert t.get(k) is False,(k,t)
    assert t['currentProofAuthenticated'] is False and t['publicNetworkStarted'] is False and t['explicitReplayFixture'] is True and t['postTransferGenerationRechecked'] is True and t['wireResponseCorrelatedToLoopbackRequest'] is True
    assert t['requestedPoint']==genesis and t['localGenesisDiagnostic'] is True and not t['proofPointMatchesRequestedCurrent']
    assert stats=={'connections':1,'requests':1},stats;case['result']=t
   else:
    assert cli.returncode!=0 and not any(line.startswith('{')for line in stdout.splitlines()),(name,stdout,stderr,log)
    # Distinguish early handshake rejection from terminal identity rejection.
    if expected=='network':
     assert stats=={'connections':1,'requests':0} and 'Loopback proof transport refused: Handshake' in stderr,(stats,stderr)
    elif expected=='proof':
     assert stats=={'connections':1,'requests':1} and 'Loopback proof transport refused: Proof' in stderr,(stats,stderr)
    elif expected=='stale':
     assert stats=={'connections':0,'requests':0} and 'Local authority unavailable' in stderr,(stats,stderr)
    elif expected=='race':
     assert stats=={'connections':1,'requests':1} and any(msg in stderr for msg in ('Stale generation after loopback','Runtime source changed during loopback','Local authority changed during loopback','Request plan changed during loopback','Terminal authority changed during loopback','Loopback terminal binding disagrees')),(stats,stderr)
    assert cli.returncode==2,(name,cli.returncode,stderr)
   if stale or race:
    replace(case_dir,marker_snapshot(latest));assert tree(case_dir)==latest_tree
    case['original_active_markers_restored']=True
   reports.append(case)
   print('PASS',name,stats,'client-exit',cli.returncode,flush=True)
  finally:
   selector.close()
   for p in (cli,proc):
    if p is not None and p.poll() is None:p.terminate();p.wait(timeout=5)
  check()
 case('correct-network-explicit-genesis-diagnostic','normal',True,'success')
 case('real-genesis-stream-cannot-satisfy-current-pruning-point','normal',False,'proof')
 case('wrong-network-before-proof-request','network',True,'network')
 case('wrong-version-before-proof-request','version',True,'network')
 case('replay-fixture-cannot-masquerade-as-reference','normal',True,'network',reference=True)
 case('mixed-stale-generation-refuses-before-transport','normal',True,'stale',stale=True)
 if x.delayed:case('coherent-older-generation-during-proof-transfer','delayed',True,'race',race=True)
 case('restored-current-generation-repeat-diagnostic','normal',True,'success')
 assert tree(old)==old_tree and tree(latest)==latest_tree
 x.receipt.write_text(json.dumps({'scope':'isolated fixture replay of exact prior official genesis frames, no public peers and no ordinary proof adoption','network_namespace':isolation,'client_binary_sha256':sha(x.client.read_bytes()),'server_binary_sha256':sha(x.server.read_bytes()),'official_capture_sha256':sha(capfile.read_bytes()),'captured_long_responses_absent_from_client_binary':True,'old_store_unchanged':len(old_tree),'latest_store_unchanged':len(latest_tree),'cases':reports,'during_transfer_race_tested':x.delayed},indent=2)+'\n')
 print('PASS',len(reports),'actual native isolated loopback cases;',len(old_tree)+len(latest_tree),'original state files unchanged',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('client','server','src','old','latest','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);p.add_argument('--delayed',action='store_true')
 run(p.parse_args())
