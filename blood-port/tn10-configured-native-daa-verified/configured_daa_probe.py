"""UNRUN exact local configured DAA extension probe; one approved isolated lane only.

Invoke after the complete unchanged PR140 verifier passes on the SAME fresh
candidate binary, using a second fresh authenticated historical fixture copy.
No public routes, no extra RPC slots, no current authority.
"""
from pathlib import Path as P
import hashlib,importlib.util,json,os,re,subprocess,sys
SHA=lambda b:hashlib.sha256(b).hexdigest()
H=P(__file__).resolve().parent
def pin(p,z):
 assert p.is_file() and not p.is_symlink(),p
 b=p.read_bytes();assert SHA(b)==z,p;return b
def load(name,path,z):
 pin(path,z);s=importlib.util.spec_from_file_location(name,path)
 m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def readonly(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
def main():
 # W, R, binary, expected actual candidate binary SHA, runtime copied fixture,
 # outer namespace, new absent receipt. Runner already authenticated stage.
 assert len(sys.argv)==8 and os.getpid()==1
 W,R,exe,expected,root,outer,receipt=sys.argv[1:]
 W,R,exe,root,receipt=map(lambda p:P(p).resolve(),[W,R,exe,root,receipt])
 assert os.readlink('/proc/self/ns/net')!=outer and readonly(W) and readonly('/tmp') and readonly('/workspace/shared')
 assert R.parent==P('/tmp') and R.name.startswith('configured-daa35-')
 assert os.statvfs(R).f_blocks*os.statvfs(R).f_frsize==700*1024**2
 assert R in exe.parents and R in root.parents and R in receipt.parents and not receipt.exists()
 assert readonly(exe) and SHA(exe.read_bytes())==expected
 BP=W/'node-wave8-6a08c87/blood-port';RUST=W/'rusty-kaspa-reference-resume';protoc=P('/usr/bin/vtkprotoc-pv5.13')
 pin(protoc,'5f21f503333c338145290bbe40b68fe02e596ea847edab1f148e56c00ec96dd7')
 pin(P('/usr/bin/curl'),'52e9ceef96bd7c7dd4c2c9d8ac4c5f466c563dc0d16817720518b430da7a94b7')
 pin(RUST/'rpc/grpc/core/proto/messages.proto','d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e')
 pin(RUST/'rpc/grpc/core/proto/rpc.proto','0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06')
 iso=load('daa_iso',BP/'peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c')
 dual=load('daa_dual',BP/'node-genesis-dual-service/verify_live.py','6dc2211dbcca04e2b3b5b9f66c3f845ff5ed5e08041d94061ac765f7386842d4')
 probe=load('daa_probe',BP/'peer-grpc-independent-loopback/verify_independent.py','48f4e5a12452c39116c35819e38a2c05488514d2f6bc62fc4f94aa91813b3e0c')
 dual.ROOT=RUST
 isolation,check=iso.activate(outer)
 assert isolation['bind_verified'] and dual.listening([])
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 manifest=json.loads(pin(BP/'tn10-native-catalog-extension/fixture-manifest.json','6a898795b4abde56d9e63880693a40c2b187a6ec9580961a11c7e5cae5ebc034'))
 wire=json.loads(pin(BP/'node-genesis-dual-service/FIXTURES.json','a92bf824160d8f80e26f460189cb2b06000c9bd6f7dcb492b245f3a09c918c1e'))
 oracle=json.loads(pin(H/'DAA-ORACLE.json','7dc0a8b50519cbb0ec2e5fe31c303eff240025736c864c7f06927317c42295a1'))
 assert len(oracle['valid'])==13 and len(oracle['invalid'])==8
 prior=json.loads(pin(W/'configured-native-hardcap-20261227/VERIFICATION.json','131e41dae60a7e85c856190957e825865866f7524d9d84b66f42247af43683fc'))
 f=manifest['generations'][-1];ref=manifest['pools'][-1]['pin'];prefix=root/'private-node';roster=root/'fixtures'/'expanded.roster';rpin=manifest['files']['expanded.roster']['sha256']
 pin(roster,rpin);home=root/'configured-daa-operator';env=iso.isolated_env(home)
 def tree():
  return {x.name:SHA(x.read_bytes())for x in prefix.parent.glob(prefix.name+'-*') if x.is_file() and not x.is_symlink()}
 def nonmarker(t):return {k:v for k,v in t.items() if not k.endswith('-lifecycle')}
 def command(*args):return [str(exe),'--offline-acquire',str(prefix),str(roster),rpin,*args]
 def call(*args):return subprocess.run(command(*args),env=env,cwd=home,capture_output=True,text=True,timeout=180)
 def status():
  r=call('batch-status',ref);assert r.returncode==0
  x=json.loads(r.stdout);n=x['native'];g=n['progress']
  assert g['generationRevision']==15 and g['generationDigest']==f['generation'] and g['catalogDigest']==f['catalog'] and g['checkpointPin']==f['checkpoint_pin']
  assert not n['currentAdmissionAllowed'] and not n['currentActiveUtxo'] and not n['synced']
  return x
 def lifecycle(report,clean):
  q=report['currentProgress'];assert report['lifecycle']['cleanShutdown']==clean
  assert not report['synced'] and not report['currentAdmissionAllowed'] and not report['currentActiveUtxo']
  assert q['generationRevision']==15 and q['generationDigest']==f['generation'] and q['catalogDigest']==f['catalog'] and q['checkpointPin']==f['checkpoint_pin']
  assert report['lifecycle']['digest']==SHA(P(str(prefix)+'-lifecycle').read_bytes())
 before=tree();assert before==prior['configured_listener_fixture_sha256'] and len(before)==73
 initial=status();assert initial['native']['cleanShutdown'] and tree()==before and dual.listening([])
 def start(version):
  s=subprocess.Popen(command('serve-configured',version,'--listen=127.0.0.1:0','--rpclisten=127.0.0.1:0'),
      env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  try:
   lines=dual.Lines(s);opened=json.loads(lines.line(180));lifecycle(opened,False)
   m=re.fullmatch(r'READY P2P (\d+) RPC (\d+) PID (\d+) synced=false',lines.line(180));assert m
   pp,rp,pid=map(int,m.groups());assert pid==s.pid and pp!=rp and pp>=1024 and rp>=1024 and dual.listening([pp,rp])
   return s,lines,pp,rp
  except Exception:probe.terminate(s);raise
 def exchange(version,valid,case=None):
  s=peer=None;label=f'v{version}-'+('valid13' if valid else case['label'])
  check()
  try:
   s,lines,pp,rp=start(version);pid=s.pid
   prepeer=False;peer_decoded=False;post_empty=False;responses=0;status_code=None
   if valid:
    # The exact same DAA request later accepted on the active genesis lane
    # MUST be unsupported before accepting any peer. No fake roster.
    prior_tree=tree();assert s.poll() is None and dual.listening([pp,rp])
    _,idle,_=dual.query(env,home,rp,label+'-prepeer',[oracle['valid'][0]['request_hex']],12)
    assert idle==[]
    lines.exact(f'RPC PREPEER CLOSED PID {pid}');assert tree()==prior_tree and s.poll() is None and dual.listening([pp,rp]);check()
    prepeer=True
   peer=subprocess.Popen([str(exe),'client',str(pp),version,'identity'],env=env,cwd=home,
      stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);pl=dual.Lines(peer)
   lines.exact(f'PEER ACTIVE protocol={version} pong=1 PID {pid}',15);pl.exact(f'CLIENT DATA PASS protocol={version} PID {peer.pid}',15);check()
   if valid:
    req=[v['request_hex'] for v in oracle['valid']]+[wire['peer_query']]
    assert len(req)==14 and len(req)<=16
    _,reply,digest=dual.query(env,home,rp,label+'-active',req,0)
    assert reply[:-1]==[bytes.fromhex(v['response_hex']) for v in oracle['valid']]
    assert len(reply)==14
    peer_decoded=dual.inspect_peer(str(protoc),reply[-1],'native',int(version))['decoded_with_independent_protoc']
    assert peer_decoded
    responses=13;status_code=0
   else:
    # Independent malformed case terminates stream; no previous success
    # or local process state may mask it. Keep second slot for old empty roster.
    assert case['grpc_status']==3 and case['response_hex']==''
    _,reply,digest=dual.query(env,home,rp,label+'-active',[case['request_hex']],3)
    assert reply==[];status_code=3
   lines.exact(f'RPC ACTIVE CLOSED PID {pid}' if prepeer else f'RPC FIRST CLOSED PID {pid}')
   pl.exact(f'CLIENT CLOSED PID {peer.pid}');pl.end(probe);lines.exact(f'PEER CLOSED protocol={version} pong=1 PID {pid}')
   if not prepeer:
    _,post,_=dual.query(env,home,rp,label+'-post',[wire['peer_query']],0)
    assert post==[bytes.fromhex(wire['peer_empty'])];post_empty=True
   # No third RPC. Preserve exact old non-lifecycle data and shutdown.
   lines.exact(f'NODE CLOSED unchanged_checkpoint=true PID {pid}');closed=json.loads(lines.line(180));lifecycle(closed,True)
   lines.end(probe);assert dual.listening([]) and nonmarker(tree())==nonmarker(before);check()
   return dict(version=version,label=label,pong=True,prepeer_daa_refused=prepeer,
      active_exact_daa_replies=responses,active_status=status_code,active_peer_independent_decode=bool(peer_decoded),
      active_response_frame_sha256=digest,post_empty_verified=post_empty,
      rpc_slots_used=2,third_rpc_opened=False,clean_shutdown=True)
  finally:probe.terminate(peer);probe.terminate(s)
 rows=[]
 for v in ('10','11'):
  rows.append(exchange(v,True));print('DAA_VALID_CONFIGURED',v,flush=True)
  for case in oracle['invalid']:
   rows.append(exchange(v,False,case));print('DAA_MALFORMED_CONFIGURED',v,case['label'],flush=True)
 assert len(rows)==18 and sum(x['active_exact_daa_replies']for x in rows)==26 and sum(x['prepeer_daa_refused']for x in rows)==2
 assert sum(x['active_status']==3 for x in rows)==16 and sum(x['post_empty_verified']for x in rows)==16
 assert all(x['clean_shutdown'] and x['rpc_slots_used']==2 and not x['third_rpc_opened'] for x in rows)
 final=status();assert final['native']['cleanShutdown'] and final['native']['progress']==initial['native']['progress'] and final['multiroute']==initial['multiroute']
 assert nonmarker(tree())==nonmarker(before);check();assert SHA(exe.read_bytes())==expected
 report=dict(scope='actual local configured genesis DAA scope on archival owner; no current sync or Rust live response capture',
  candidate_binary_sha256=expected,rows=rows,service_runs=18,exact_active_daa_replies=26,prepeer_daa_refusals=2,
  malformed_active_refusals=16,post_empty_rosters_preserved=16,non_lifecycle_files_unchanged=True,actual_loopback_only=True,
  current_adoption=False,public_network=False,active_current_utxo=False,third_rpc_opened=False)
 with receipt.open('x') as f:f.write(json.dumps(report,sort_keys=True,indent=2)+'\n')
 print('PASS configured DAA: 18 separate native services, 26 exact active replies, 2 prepeer and 16 malformed refusals',flush=True)
if __name__=='__main__':main()
