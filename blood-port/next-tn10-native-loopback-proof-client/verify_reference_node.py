"""Genuine fresh official v2.3.0 loopback proof to the combined persisted-state Blood node.

Run only under isolated network+PID namespace (PID 1, lo only). No
outside networking, mining, signer, transaction, or durable client writes.
"""
import argparse,hashlib,json,os,sys,signal,socket,subprocess,time,shutil,importlib.util
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(src,exe,ref,store,outer,w,protoc):
 assert os.getpid()==1 and sha(ref.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 assert sha((src/'blood-port/peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json').read_bytes())=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 spec=importlib.util.spec_from_file_location('iso',src/'blood-port/peer-rust-reference-loopback/isolation.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 proof,check=m.activate(outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 manifest=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 t=manifest['target_id'];d=oracle['declared_pruning'];look=manifest['reference_pin']
 r=store/'split/consumer/expanded24.roster';rp=manifest['files'][r.name]['sha256'];assert sha(r.read_bytes())==rp
 def tree(directory):return {p.name:sha(p.read_bytes())for p in directory.glob('node-*')if p.is_file()}
 state=w/'candidate-state';state.mkdir();before=tree(store)
 for f in store.glob('node-*'):
  if f.is_file():shutil.copy2(f,state/f.name)
 assert tree(state)==before and len(before)==70
 def field(h):return 'blockLocatorHashes {bytes:"'+''.join(chr(92)+'%03o'%x for x in bytes.fromhex(h))+'"}'
 raw=subprocess.check_output([protoc,'-I'+str(src/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=('ibdChainBlockLocator {'+field(t)+field(d)+'}').encode())
 l=w/'fixture-locator.pbuf';l.write_bytes(raw)
 nenv=m.isolated_env(w/'ref-home');cenv=m.isolated_env(w/'client-home')
 with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 cmd=[ref,'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(w/'ref-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
 log=w/'reference.log'
 with log.open('w')as f:
  node=subprocess.Popen(list(map(str,cmd)),cwd=w/'ref-home',env=nenv,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   ready=False
   for _ in range(200):
    if node.poll() is not None:raise RuntimeError('Reference exited')
    if log.stat().st_size>2*1024*1024:raise RuntimeError('Reference log budget')
    check()
    if any(q.split()[1]==f'0100007F:{port:04X}'and q.split()[3]=='0A'for q in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
    time.sleep(.1)
   assert ready
   start=time.monotonic();x=subprocess.run(list(map(str,[exe,'--offline-acquire',state/'node',r,rp,'loopback-proof-progression',look,l,sha(raw),port,'reference-genesis-diagnostic'])),env=cenv,cwd=w/'client-home',capture_output=True,text=True,timeout=90);duration=time.monotonic()-start
   assert x.returncode==0,(x.stdout,x.stderr);result=json.loads(x.stdout)
   assert result['event']=='isolated-loopback-proof-progression'and result['mode']=='reference-genesis-diagnostic'
   assert result['target']==t and result['declaredPruningPoint']==d and result['sourcePin']==look and result['generation']==oracle['generation']
   assert result['blocker']=='LocalGenesisCannotAdvance'and result['localPruningPoint']==result['proofPoint']==result['requestedPoint']!=d
   assert result['proofChunks']==result['proofReferences']==251 and result['candidateReviewPin']==oracle['review_pin']
   assert result['wireReceiptComplete']and result['wireResponseCorrelatedToLoopbackRequest']and result['postTransferGenerationRechecked']
   assert not any(result[k]for k in('explicitReplayFixture','proofPointMatchesRequestedCurrent','currentProofAuthenticated','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','publicNetworkStarted','synced'))
   assert tree(state)==before==tree(store)
   assert not [p for p in (w/'client-home').rglob('*')if p.is_file()]
   check()
  finally:
   node.send_signal(signal.SIGINT)
   try:node.wait(timeout=10)
   except subprocess.TimeoutExpired:node.kill();node.wait()
   check()
 lines=log.read_text().splitlines();witness=[x for x in lines if any(q in x for q in ('Sent pruning point proof','Built headers proof','Registering p2p flows'))]
 assert node.returncode==0 and any('Sent pruning point proof' in x for x in witness) and any('Built headers proof with overall 251 headers (1 unique)' in x for x in witness)and any('protocol version 11'in x for x in witness)
 return {'scope':'Native combined persisted candidate node against independently launched fresh official TN10 genesis daemon; isolated loopback only, historical current mismatch refused','state_files_unchanged':len(before),'native_receipt':result,'reference_witness':witness,'elapsedSeconds':round(duration,3),'isolation':proof,'nativeBinarySha256':sha(exe.read_bytes()),'referenceBinSha256':sha(ref.read_bytes())}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in('source','binary','reference','store','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);a=p.parse_args()
 a.work.mkdir();result=run(a.source,a.binary,a.reference,a.store,a.outer,a.work,a.protoc);a.receipt.write_text(json.dumps(result,indent=2)+'\n');print('PASS actual official reference -> native Blood current-candidate loopback; historical genesis blocked; 70 state files unchanged.')
