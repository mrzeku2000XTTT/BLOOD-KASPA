"""Real pinned official TN10 proof transport at an isolated synthetic literal.

Only under a fresh user/net/PID namespace with a single lo /32 alias and
no external route. The address is not contacted on the actual Internet.
"""
import argparse,hashlib,json,os,signal,subprocess,time,shutil,importlib.util,socket
from pathlib import Path
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def isolated():
 p=H.parent/'next-tn10-public-proof-transport-regression/isolation.py'
 assert sha(p.read_bytes())=='6f30f9ac1c6132626a988f6ef6b47b39fbec75980d8285034e204200dffc2d59'
 spec=importlib.util.spec_from_file_location('public_test_iso',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def tree(d):return {p.name:sha(p.read_bytes()) for p in d.glob('node-*') if p.is_file()}
def run(src,exe,ref,store,outer,w,protoc):
 assert os.getpid()==1 and sha(ref.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 iso=isolated();host='11.4.5.6';port=16211;assert iso.HOST==host and iso.PORT==port
 isolation=iso.activate(outer,host)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 manifest=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text());oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 t=manifest['target_id'];d=oracle['declared_pruning'];look=manifest['reference_pin'];r=store/'split/consumer/expanded24.roster';rp=manifest['files'][r.name]['sha256'];assert sha(r.read_bytes())==rp
 initial=tree(store);assert len(initial)==70
 state=w/'state';state.mkdir()
 for p in store.glob('node-*'):
  if p.is_file():shutil.copy2(p,state/p.name)
 assert tree(state)==initial
 def field(h):return 'blockLocatorHashes {bytes:"'+''.join(chr(92)+'%03o'%x for x in bytes.fromhex(h))+'"}'
 raw=subprocess.check_output([protoc,'-I'+str(src/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=('ibdChainBlockLocator {'+field(t)+field(d)+'}').encode())
 loc=w/'locator.pbuf';loc.write_bytes(raw);allow=w/'approved-test-only-allowlist.bin'
 allow_raw=b'KBTPAL01'+b'\1\0'+socket.inet_aton(host)+port.to_bytes(2,'little');allow.write_bytes(allow_raw)
 cap=sha(allow_raw)
 def fixture_peer(mode,expect):
  iso.check(outer,host)
  directory=w/mode;directory.mkdir()
  nenv=iso.environment(directory/'reference-home');cenv=iso.environment(directory/'client-home')
  args=[ref,'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',
    f'--listen={host}:{port}','--appdir',str(directory/'reference-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
  log=directory/'reference.log'
  with log.open('w')as f:
   node=subprocess.Popen(list(map(str,args)),cwd=directory/'reference-home',env=nenv,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
   try:
    key=f'{int.from_bytes(socket.inet_aton(host),"little"):08X}:{port:04X}'
    for _ in range(200):
     iso.check(outer,host)
     if node.poll() is not None or log.stat().st_size>2*1024*1024:raise RuntimeError('Reference unavailable')
     if any(q.split()[1]==key and q.split()[3]=='0A'for q in Path('/proc/net/tcp').read_text().splitlines()[1:]):break
     time.sleep(.1)
    else:raise RuntimeError('Reference failed to bind exact controlled endpoint')
    command=[exe,'--offline-acquire',state/'node',r,rp,'public-proof-once',look,loc,sha(raw),allow,cap,host,port,mode,'--approve-one-proof-request']
    start=time.monotonic();x=subprocess.run(list(map(str,command)),env=cenv,cwd=directory/'client-home',capture_output=True,text=True,timeout=90);elapsed=time.monotonic()-start
    assert x.returncode==expect,(mode,x.stdout,x.stderr)
    payload=None
    if expect==0:
     payload=json.loads(x.stdout)
     assert payload['event']=='opt-in-single-proof-review'and payload['mode']==mode and payload['network']=='kaspa-testnet-10'and payload['protocol']==11
     assert payload['numericEndpoint']==host and payload['p2pPort']==port and payload['allowlistPin']==cap and payload['explicitOperatorOptIn']
     assert payload['proofRequestHex']=='820300b00647' and payload['route']==71 and payload['maxElapsedMs']==20000 and payload['maxProofWireBytes']==1048576
     assert payload['target']==t and payload['declaredPruningPoint']==d and payload['sourcePin']==look and payload['generation']==oracle['generation'] and payload['candidateReviewPin']==oracle['review_pin']
     assert payload['blocker']=='LocalGenesisCannotAdvance'and payload['proofPoint']==payload['requestedPoint']==payload['localPruningPoint']!=d
     assert payload['proofReferences']==payload['proofChunks']==251 and payload['wireReceiptComplete'] and payload['wireResponseCorrelatedToRequest'] and payload['postTransferAuthorityRechecked']
     assert payload['snapshotProofDigest']=='f2ea9f9a74ba27ae3606f3b41438061bec2da0215f74e8888134a52aa606b720'
     assert payload['snapshotScopePin']=='29017b00b4233dd6c417a55bfafaa72edf486e5d0446e76b8a1bd951ccd4fdff'
     assert payload['snapshotContentSourceMatched'] and payload['snapshotRequestBlocker']=='LocalPointAlreadyKnown'
     assert not any(payload[k]for k in('snapshotRequestEligible','currentProofAuthenticated','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','synced'))
    else:
     assert not x.stdout and 'Opt-in proof transport refused: Proof' in x.stderr,(x.stdout,x.stderr)
    assert tree(state)==initial==tree(store)and allow.read_bytes()==allow_raw
    assert not [p for p in(directory/'client-home').rglob('*') if p.is_file()]
    iso.check(outer,host)
   finally:
    node.send_signal(signal.SIGINT)
    try:node.wait(timeout=10)
    except subprocess.TimeoutExpired:node.kill();node.wait()
    iso.check(outer,host)
  lines=log.read_text().splitlines();witness=[x for x in lines if any(q in x for q in('Sent pruning point proof','Built headers proof','Registering p2p flows'))]
  assert node.returncode==0 and any('Built headers proof with overall 251 headers (1 unique)'in x for x in witness)and any('protocol version 11'in x for x in witness)
  assert sum('Sent pruning point proof'in x for x in witness)==1,'Expected exactly one proof response'
  return dict(mode=mode,exit=expect,nativeReceipt=payload,stderr=x.stderr,elapsedSeconds=round(elapsed,3),referenceWitness=witness)
 cases=[fixture_peer('reference-genesis-diagnostic',0),fixture_peer('reference-current',2)]
 return {'scope':'Native opt-in numeric endpoint proof transport to a controlled /32 alias on lo, fresh genuine pinned official TN10 daemon, no actual public peer contacted','isolation':isolation,'nativeBinarySha256':sha(exe.read_bytes()),'officialBinarySha256':sha(ref.read_bytes()),'source_allowlist_sha256':cap,'state_files_unchanged':len(initial),'cases':cases}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','binary','reference','store','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);a=p.parse_args()
 a.work.mkdir();result=run(a.source,a.binary,a.reference,a.store,a.outer,a.work,a.protoc);a.receipt.write_text(json.dumps(result,indent=2)+'\n');print('PASS controlled synthetic literal actual official v11 proof: complete local-genesis diagnostic blocked, current mismatch refused; 70 state files unchanged, no external routes.')
