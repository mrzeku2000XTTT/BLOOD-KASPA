"""Actual unified native ordinary header diagnostic against pinned fresh official TN10.
Only a fresh isolated localhost reference and disposable persisted candidate copy.
"""
import argparse,hashlib,importlib.util,json,os,shutil,signal,socket,subprocess,time
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(src,exe,ref,store,outer,w,protoc):
 assert os.getpid()==1 and sha(ref.read_bytes())=='1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899'
 cap=src/'blood-port/peer-sync-checkpoint/fixtures/genesis-capture.json';assert sha(cap.read_bytes())=='6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70'
 captures=json.loads(cap.read_text())['frames'];loc=next(q for q in captures if q['field']==54);done=next(q for q in captures if q['field']==43);assert sha(bytes.fromhex(loc['wire_hex']))==loc['sha256'] and sha(bytes.fromhex(done['wire_hex']))==done['sha256']
 # Configured genesis extracted from actual prior locator wire, not a
 # new synthetic accepted header. Schema encodes our outbound requests.
 g='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370';assert loc['wire_hex'].endswith(g)
 schema=src/'protocol/p2p/proto'
 def pb(text):return subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 q='"'+''.join(chr(92)+'%03o'%b for b in bytes.fromhex(g))+'"';lq=pb('requestIBDChainBlockLocator {}');hq=pb(f'requestHeaders {{lowHash {{bytes:{q}}} highHash {{bytes:{q}}}}}')
 spec=importlib.util.spec_from_file_location('iso',src/'blood-port/peer-rust-reference-loopback/isolation.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);proof,check=m.activate(outer)
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except OSError:pass
 manifest=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text());oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 t=manifest['target_id'];look=manifest['reference_pin'];r=store/'split/consumer/expanded24.roster';rp=manifest['files'][r.name]['sha256'];assert sha(r.read_bytes())==rp
 def tree(directory):return {p.name:sha(p.read_bytes())for p in directory.glob('node-*')if p.is_file()}
 initial=tree(store);assert len(initial)==70
 state=w/'state';state.mkdir()
 for p in store.glob('node-*'):
  if p.is_file():shutil.copy2(p,state/p.name)
 assert tree(state)==initial
 nenv=m.isolated_env(w/'ref-home');cenv=m.isolated_env(w/'client-home')
 with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
 args=[ref,'--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(w/'ref-home/data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
 log=w/'reference.log'
 with log.open('w')as f:
  node=subprocess.Popen(list(map(str,args)),cwd=w/'ref-home',env=nenv,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   ready=False
   for _ in range(200):
    if node.poll()is not None or log.stat().st_size>2*1024*1024:raise RuntimeError('Reference unavailable')
    check()
    if any(q.split()[1]==f'0100007F:{port:04X}'and q.split()[3]=='0A'for q in Path('/proc/net/tcp').read_text().splitlines()[1:]):ready=True;break
    time.sleep(.1)
   assert ready
   cmd=[exe,'--offline-acquire',state/'node',r,rp,'loopback-header-diagnostic',look,port,'--genesis-diagnostic-only']
   start=time.monotonic();x=subprocess.run(list(map(str,cmd)),env=cenv,cwd=w/'client-home',capture_output=True,text=True,timeout=90);elapsed=time.monotonic()-start
   assert x.returncode==0,(x.stdout,x.stderr)
   result=json.loads(x.stdout)
   assert result['event']=='native-localhost-genesis-header-diagnostic'and result['network']=='kaspa-testnet-10'and result['protocol']==11
   assert result['target']==t and result['sourcePin']==look and result['generation']==oracle['generation'] and result['candidateReviewPin']==oracle['review_pin']
   assert all(result[k]==g for k in('localGenesis','highestKnown','locatorSink','locatorPruningPoint','rangeLow','rangeHigh')) and t!=g
   assert result['locatorRequestSha256']==sha(lq) and result['locatorResponseSha256']==loc['sha256'] and result['headerRequestSha256']==sha(hq) and result['doneHeadersSha256']==done['sha256']
   assert result['headers']==result['headerChunks']==result['headerAcknowledgements']==0 and result['wireRangeComplete'] and result['localKnownStatusRows']==1
   assert result['currentBlocker']=='NeedCompletePeerProof'and result['postTransferAuthorityRechecked']
   assert not any(result[k]for k in('currentHeaderAccepted','currentCandidateAuthenticated','ordinaryCurrentSyncAuthorized','archiveAuthoritySubstituted','nextBodyRequestAllowed','nextTrustedRequestAllowed','stateImportAllowed','publicNetworkStarted','synced'))
   assert tree(state)==initial==tree(store) and not [p for p in(w/'client-home').rglob('*')if p.is_file()]
   check()
  finally:
   node.send_signal(signal.SIGINT)
   try:node.wait(timeout=10)
   except subprocess.TimeoutExpired:node.kill();node.wait()
   check()
 lines=log.read_text().splitlines();witness=[x for x in lines if any(y in x for y in('Received RequestHeaders:','Registering p2p flows','Getting block headers','Got 0 header'))]
 assert any('protocol version 11'in x for x in witness)and sum('Received RequestHeaders:'in x for x in witness)==1
 assert not any(q in x for q in('Sent pruning point proof','Got request for pruning point and its anticone','Received RequestIBDBlocks','Received RequestBlockBodies')for x in lines)
 return {'scope':'Actual native persisted current-candidate ordinary genesis locator + equal-known-genesis empty range diagnostic, no current headers or bodies accepted','nativeBinarySha256':sha(exe.read_bytes()),'officialBinarySha256':sha(ref.read_bytes()),'priorCaptureSha256':sha(cap.read_bytes()),'currentStateFilesUnchanged':len(initial),'nativeReceipt':result,'officialReferenceWitnesses':witness,'isolation':proof,'elapsedSeconds':round(elapsed,3)}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','binary','reference','store','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);a=p.parse_args();a.work.mkdir();z=run(a.source,a.binary,a.reference,a.store,a.outer,a.work,a.protoc);a.receipt.write_text(json.dumps(z,indent=2)+'\n');print('PASS actual native ordinary locator/empty genesis header range; sealed local-known status only; 70 current state files unchanged.')
