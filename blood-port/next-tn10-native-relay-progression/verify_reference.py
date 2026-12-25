"""Actual unified native genesis postbody diagnostic against pinned fresh official TN10.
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
   cmd=[exe,'--offline-acquire',state/'node',r,rp,'loopback-relay-diagnostic',look,port,'--genesis-diagnostic-only']
   start=time.monotonic();x=subprocess.run(list(map(str,cmd)),env=cenv,cwd=w/'client-home',capture_output=True,text=True,timeout=90);elapsed=time.monotonic()-start
   assert x.returncode==0,(x.stdout,x.stderr)
   result=json.loads(x.stdout)
   assert result['event']=='native-localhost-genesis-relay-diagnostic'and result['network']=='kaspa-testnet-10'and result['protocol']==11
   assert result['target']==t and result['sourcePin']==look and result['generation']==oracle['generation'] and result['candidateReviewPin']==oracle['review_pin'] and result['catalog']==oracle['catalogue']
   assert result['localGenesis']==g and t!=g and result['candidateRow']==oracle['row']
   assert result['candidateIsolatedBodyPresent']==oracle['body_isolated']==True
   assert result['candidateBodyDigest']=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473'
   assert result['directParents']==result['missingAuthenticatedOrphanParents']==oracle['missing_authenticated_direct'] and result['orphanParentPreflightBlocked']
   assert result['locatorRequestSha256']==sha(lq) and result['locatorResponseSha256']==loc['sha256']
   assert result['headerRequestSha256']==sha(hq) and result['doneHeadersSha256']==done['sha256']
   full=next(x for x in captures if x['field']==13);split=next(x for x in captures if x['field']==57)
   assert result['fullResponseSha256']==full['sha256']==sha(bytes.fromhex(full['wire_hex']))
   assert result['splitResponseSha256']==split['sha256']==sha(bytes.fromhex(split['wire_hex']))
   assert result['fullRequestSha256']==sha(pb(f'requestIBDBlocks {{hashes {{bytes:{q}}}}} request_id:23'))=='9bc4d8ddec3714a032bbb13902e58b9fa0bc63911e9da26b5de47695a6aae387'
   assert result['splitRequestSha256']==sha(pb(f'requestBlockBodies {{hashes {{bytes:{q}}}}} request_id:24'))=='135b648f5361af8f3e56807214ce0269099be1362a4e4dee47c73606ba32e3fc'
   assert result['transactionId']=='420e71223b832f15d4d4ad36d0530e4a62ef6c4c18682cad27a9f28743f01057'
   assert result['transactionFullHash']==result['bodyMerkleRoot']=='17341408a5724556504df4d6cf515cbfbb220430dc451c743c22d5e911720c2a'
   rel=(src/'blood-port/node-relay-reference-intake/VERIFICATION.json').read_bytes()
   assert sha(rel)=='21c43697ac895f12ede8388229ff9810dca0a2082c3d673d47584a447654acf7'
   rows=next(v['actual_frames']for v in json.loads(rel)['cases']if v['protocol']==11)
   r2=next(v for v in rows if v['field']==2 and v['route']==400)
   assert result['relayRequestField']==10 and result['relayResponseField']==2 and result['relayRoute']==400
   assert result['relayRequestSha256']==sha(pb(f'requestRelayBlocks {{hashes {{bytes:{q}}}}} request_id:400'))=='6a0b535b69d78d8eb340f53b419f881034c0a94fa49fa28acce234d0f6fbbbef'
   assert result['relayResponseSha256']==r2['sha256']==sha(bytes.fromhex(r2['wire_hex']))=='0b960d05059353a3c92714ce4c41900fe6a3f13dd217796c3541b76bc1a996b0'
   assert result['hypotheticalKnownGenesisInvWouldSkip'] and result['hypotheticalKnownGenesisLocatorLocallyRefused']
   assert result['currentMissingBodyQueryRefused'] and result['currentMissingBodyCount'] is None and result['orphanRevalidationResults'] is None
   assert result['currentBlocker']=='NeedCompletePeerProof' and result['postTransferAuthorityRechecked']
   assert not any(result[k]for k in('actualUnsolicitedInvObserved','orphanLocatorIssued','currentRelayRequestAllowed','currentRelayBodyAccepted','independentMissingParentsAuthenticated','peerAncestryAuthenticated','orphanInsertAllowed','triggerIbdAllowed','ibdCompletionAllowed','currentMissingBodyIndexAuthenticated','orphanExecutorAvailable','orphanQueueAuthority','orphanRevalidationAttempted','currentCompleteAllowed','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced'))
   assert tree(state)==initial==tree(store) and not [p for p in(w/'client-home').rglob('*')if p.is_file()]
   check()
  finally:
   node.send_signal(signal.SIGINT)
   try:node.wait(timeout=10)
   except subprocess.TimeoutExpired:node.kill();node.wait()
   check()
 lines=log.read_text().splitlines();witness=[x for x in lines if any(q in x for q in('Received RequestHeaders:','Registering p2p flows','got request for 1 IBD blocks','got request for 1 blocks bodies','relayed block with hash'))]
 assert any('protocol version 11'in x for x in witness)
 assert all(sum(q in x for x in witness)==1 for q in ('Received RequestHeaders:','got request for 1 IBD blocks','got request for 1 blocks bodies','relayed block with hash'))
 assert not any(q in x for q in ('Sent pruning point proof','Got request for pruning point and its anticone')for x in lines)
 return {'scope':'Actual native persisted candidate reference genesis locator/range full+split body then exact known genesis relay full block; local hypothetical INV/locator refusal, no current IBD authority','nativeBinarySha256':sha(exe.read_bytes()),'officialBinarySha256':sha(ref.read_bytes()),'priorCaptureSha256':sha(cap.read_bytes()),'currentStateFilesUnchanged':len(initial),'nativeReceipt':result,'officialReferenceWitnesses':witness,'isolation':proof,'elapsedSeconds':round(elapsed,3)}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','binary','reference','store','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True);a=p.parse_args();a.work.mkdir();z=run(a.source,a.binary,a.reference,a.store,a.outer,a.work,a.protoc);a.receipt.write_text(json.dumps(z,indent=2)+'\n');print('PASS actual native known genesis same-stream relay full block and local hypothetical INV/locator refusal, 70 current state files unchanged.')
