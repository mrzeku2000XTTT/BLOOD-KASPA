"""Actual native current-candidate diagnostic against independently pinned
fresh official TN10 genesis localhost. No public peer or state import.
Requires the verified standalone reference proof+trusted refusal receipt.
"""
import argparse,hashlib,importlib.util,json,os,re,shutil,signal,socket,subprocess,time
from pathlib import Path
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(src,exe,ref,store,outer,w,protoc):
 assert os.getpid()==1 and sha(ref.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 assert sha((H.parent/'next-tn10-trusted-wire-transport/REFERENCE-VERIFICATION.json').read_bytes())=='8799047074697fca497ecb4f7042ca6b258d1c6463cecc27d0d0290444f953c4'
 spec=importlib.util.spec_from_file_location('iso',src/'blood-port/peer-rust-reference-loopback/isolation.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 proof,check=m.activate(outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 manifest=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text());oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 t=manifest['target_id'];d=oracle['declared_pruning'];look=manifest['reference_pin']
 r=store/'split/consumer/expanded24.roster';rp=manifest['files'][r.name]['sha256'];assert sha(r.read_bytes())==rp
 initial={p.name:sha(p.read_bytes())for p in store.glob('node-*')if p.is_file()};assert len(initial)==70
 state=w/'state';state.mkdir()
 for p in store.glob('node-*'):
  if p.is_file():shutil.copy2(p,state/p.name)
 def tree(directory):return {p.name:sha(p.read_bytes())for p in directory.glob('node-*')if p.is_file()}
 assert tree(state)==initial
 def field(h):return 'blockLocatorHashes {bytes:"'+''.join(chr(92)+'%03o'%x for x in bytes.fromhex(h))+'"}'
 raw=subprocess.check_output([protoc,'-I'+str(src/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=('ibdChainBlockLocator {'+field(t)+field(d)+'}').encode())
 l=w/'fixture-locator.pbuf';l.write_bytes(raw)
 nenv=m.isolated_env(w/'ref-home');cenv=m.isolated_env(w/'client-home')
 with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 args=[ref,'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(w/'ref-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
 log=w/'reference.log'
 with log.open('w')as f:
  node=subprocess.Popen(list(map(str,args)),cwd=w/'ref-home',env=nenv,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   ready=False
   for _ in range(200):
    if node.poll() is not None or log.stat().st_size>2*1024*1024:raise RuntimeError('Reference unavailable')
    check()
    if any(q.split()[1]==f'0100007F:{port:04X}'and q.split()[3]=='0A'for q in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
    time.sleep(.1)
   assert ready
   cmd=[exe,'--offline-acquire',state/'node',r,rp,'loopback-trusted-diagnostic',look,l,sha(raw),port,'--genesis-diagnostic-only']
   start=time.monotonic();x=subprocess.run(list(map(str,cmd)),env=cenv,cwd=w/'client-home',capture_output=True,text=True,timeout=90);elapsed=time.monotonic()-start
   assert x.returncode==0,(x.stdout,x.stderr)
   payload=json.loads(x.stdout)
   assert payload['event']=='native-localhost-trusted-genesis-diagnostic'and payload['network']=='kaspa-testnet-10'and payload['protocol']==11
   assert payload['target']==t and payload['declaredPruningPoint']==d and payload['sourcePin']==look and payload['generation']==oracle['generation'] and payload['candidateReviewPin']==oracle['review_pin']
   assert payload['proofPoint']==payload['localPruningPoint']!=d and payload['currentBlocker']=='LocalGenesisCannotAdvance'
   assert payload['proofRefs']==payload['proofChunks']==251 and payload['proofWireReceiptComplete']
   assert payload['trustedDiagnosticRequestField']==40 and payload['trustedDiagnosticRoute']==73 and payload['trustedHistoryRows']==1 and payload['trustedHistoryRouteVerified'] and payload['trustedHistoryExactGenesis'] and payload['trustedRefusalField']==22
   assert payload['trustedHistoryWireSha256']=='c2453eb58704e09cfdeebe0a122d353197a50c9dd7ca98271ff7df909638d1d0' and payload['trustedRefusalWireSha256']=='efa0ffc7f4a363392bb32785cd100d906a3d46d6bba6d78ead611bd58f34d93e'
   assert payload['snapshotProofDigest']=='f2ea9f9a74ba27ae3606f3b41438061bec2da0215f74e8888134a52aa606b720' and payload['snapshotScopePin']=='29017b00b4233dd6c417a55bfafaa72edf486e5d0446e76b8a1bd951ccd4fdff'
   assert payload['snapshotContentSourceMatched'] and payload['snapshotRequestBlocker']=='LocalPointAlreadyKnown' and payload['postTransferAuthorityRechecked']
   assert not any(payload[k]for k in('trustedComplete','trustedStateAuthenticated','snapshotRequestEligible','currentProofAuthenticated','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','publicNetworkStarted','synced'))
   assert tree(state)==initial==tree(store)
   assert not [f for f in(w/'client-home').rglob('*')if f.is_file()]
   check()
  finally:
   node.send_signal(signal.SIGINT)
   try:node.wait(timeout=10)
   except subprocess.TimeoutExpired:node.kill();node.wait()
   check()
 lines=log.read_text().splitlines()
 witnesses=[x for x in lines if any(q in x for q in('Sent pruning point proof','Built headers proof','Registering p2p flows','local pruning point is genesis','Got request for pruning point and its anticone'))]
 assert any('Sent pruning point proof' in x for x in witnesses) and any('Built headers proof with overall 251 headers (1 unique)'in x for x in witnesses)
 assert any('protocol version 11'in x for x in witnesses) and any('local pruning point is genesis'in x for x in witnesses)
 assert sum('Sent pruning point proof'in x for x in witnesses)==1 and sum('Got request for pruning point and its anticone'in x for x in witnesses)==1
 return {'scope':'Actual native current-candidate diagnostic over literal localhost, genuine fresh official TN10 proof+history+genesis refusal; no current trusted history or storage authority','nativeBinarySha256':sha(exe.read_bytes()),'officialBinarySha256':sha(ref.read_bytes()),'current_state_files_unchanged':len(initial),'nativeReceipt':payload,'referenceWitnesses':witnesses,'isolation':proof,'elapsedSeconds':round(elapsed,3)}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','binary','reference','store','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);a=p.parse_args()
 a.work.mkdir();z=run(a.source,a.binary,a.reference,a.store,a.outer,a.work,a.protoc);a.receipt.write_text(json.dumps(z,indent=2)+'\n');print('PASS actual native local proof+trusted diagnostic; exact genesis and official refusal, 70 state files unchanged, no current authority.')
