#!/usr/bin/env python3
"""Actual same native readiness process consumes genuine isolated Rust
proof/UTXO and exact refusals; optional same-PID read-only local serving."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,re,shutil,socket,subprocess,sys,time
H=Path(__file__).resolve().parent;P=H.parent;W=P/'peer-pruning-wire-sync';G=P/'genesis-wire-pruning-authority'
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
 a=argparse.ArgumentParser()
 for k in ('binary','reference-bin','workspace','capture24','receipt'):a.add_argument('--'+k,type=Path,required=True)
 a.add_argument('--protoc',required=True);a.add_argument('--outer-namespace',required=True)
 x=a.parse_args();assert os.getpid()==1
 iso=load('isolation',P/'peer-rust-reference-loopback/isolation.py')
 ref=load('reference',P/'peer-rust-reference-loopback/verify_mixed.py')
 oracle=load('genesis_oracle',P/'peer-block-body-transport/verify_block.py')
 dual=load('dual',P/'node-genesis-dual-service/verify_live.py')
 probe=load('probe',P/'peer-grpc-independent-loopback/verify_independent.py')
 old=load('running',P/'tn10-unified-running-witness-node/verify_running.py')
 ready=load('state_ready_verify',P/'tn10-unified-state-readiness/verify_readiness.py')
 sys.path.insert(0,str(W));v=load('wire_live',W/'verify_live.py')
 isolation,check=iso.activate(x.outer_namespace)
 assert x.reference_bin.stat().st_size==ref.BIN_SIZE and ref.h(x.reference_bin)==ref.BIN_SHA
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except (OSError,AttributeError):pass
 x.workspace.mkdir(parents=True,exist_ok=True)
 reference_meta=ref.ref_metadata(x.reference_bin,x.workspace/'reference-metadata')
 m=json.load(open(P/'tn10-public-capture24-adapter/fixture-manifest.json'))
 o=json.load(open(G/'source-receipt.json')); cap=json.load(open(W/'ACTUAL-GENESIS-PROOF.json')); denied=json.load(open(W/'ACTUAL-GENESIS-REFUSALS.json'))
 roster=x.capture24/'split'/'consumer'/'expanded24.roster';rpin=m['files']['expanded24.roster']['sha256'];pin=m['reference_pin'];assert sha(roster.read_bytes())==rpin
 # Prove exact substantial response messages absent from compiled consumer.
 # Very short UTXO/Done wire encodings naturally occur in unrelated code.
 bin=x.binary.read_bytes();long_frames=[bytes.fromhex(z['wire_hex']) for z in cap['frames'] if z['field']==64]
 assert len(long_frames)==251 and not any(b in bin or b.hex().encode() in bin for b in long_frames)
 def tree(pref):return {f.name:sha(f.read_bytes())for f in pref.parent.glob(pref.name+'-*')if f.is_file()}
 def nonmark(t):return {k:v for k,v in t.items()if not k.endswith('-lifecycle')}
 def command(pref,*args):return [str(x.binary),'--offline-acquire',str(pref),str(roster),rpin,*map(str,args)]
 def store(label,local=False):
  d=x.workspace/label;d.mkdir();p=d/'node'
  if local:
   e=iso.isolated_env(d/'home');z=subprocess.run(command(p,'init'),env=e,cwd=d,capture_output=True,text=True,timeout=240);assert z.returncode==0,(z.returncode,z.stderr)
  else:
   for f in x.capture24.glob('node-*'):
    if f.is_file():shutil.copy2(f,d/f.name)
   assert len(tree(p))==70
  return p
 def start_reference(home):
  env=iso.isolated_env(home)
  with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
  flags=['--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(home/'data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
  logfile=home/'reference.log'
  with logfile.open('wb') as log:
   p=subprocess.Popen([str(x.reference_bin),*flags],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  end=time.monotonic()+20
  try:
   while time.monotonic()<end:
    check();assert p.poll() is None and logfile.stat().st_size<ref.MAX_LOG
    if ref.listening_port(port):return p,port,logfile
    time.sleep(.1)
   raise RuntimeError('reference readiness timeout')
  except Exception:ref.stop(p);raise
 def verify_wire(lines,logfile,profile):
  groups=[];jsons=[];marks=[]
  for l in lines:
   if l.startswith('HANDSHAKE PASS '):
    groups.append({'handshake':l,'frames':[]});assert len(groups)<=4
   elif l.startswith('FRAME '):
    _,f,b=l.split(' ',2);groups[-1]['frames'].append((int(f),bytes.fromhex(b)))
   elif l.startswith('{'):jsons.append(json.loads(l))
   else:marks.append(l)
  assert len(groups)==4 and [g['handshake'] for g in groups]==[f'HANDSHAKE PASS protocol={p} pong=271' for p in (11,11,11,10)]
  assert [len(g['frames']) for g in groups]==[258,2,1,1]
  results=[]
  for grp,(protocol,mode) in zip(groups,[(11,'normal'),(11,'trusted-genesis'),(11,'smt-genesis'),(10,'v10-proof')]):
   observed=v.independent(x.protoc,oracle,grp['frames'],protocol,mode)
   if mode=='normal':
    assert [q for q in observed if q['field']in(64,65,25,34)]==cap['frames']
   else:
    expected=next(q for q in denied['cases'] if q['protocol']==protocol and q['mode']==mode)
    assert observed==expected['actual_frames']
   results.append({'protocol':protocol,'mode':mode,'frames':len(observed),'actual_ordered_raw_sha256':sha(b''.join(raw for _,raw in grp['frames'])),'independent_protoc_match':True})
  assert 'PROOF COMPLETE levels=251 refs=251 unique=1 import=false' in marks and 'WRONG POINT UTXO=refused SMT=refused' in marks
  assert len(jsons)==2;state,proof=jsons;ready.verify_report(state,profile)
  assert proof['event']=='live-genesis-proof-readiness'
  for k,j in [('capturePin','capture_pin'),('genesisId','configured_genesis'),('genesisHistoryPin','genesis_authority_pin'),('proofSeal','local_proof_seal'),('emptyRoot','empty_utxo_root')]:assert proof[k]==o[j],(k,proof[k],o[j])
  assert proof['actualNormalFrames']==258 and proof['actualProbeFrames']==4 and proof['proofLevels']==proof['proofRefs']==proof['proofChunks']==251 and proof['uniqueHeaders']==proof['utxoChunks']==1 and proof['utxoRows']==0
  assert all(proof[k]for k in ['locatorGenesisMatched','ordinaryHeaderRangeEndedAtExternalGate','proofCanonicalGenesisMatched','emptySnapshotRootMatched','trustedPruningHistoryIncomplete','genesisSmtRefused','v10ProofRefused'])
  assert not any(proof[k]for k in ['completeTrustedDataStream','ordinarySnapshotSmtVerified','completeCurrentHistoryAuthenticated','activeCurrentStateWriteAllowed','currentImportAllowed','currentSynchronized'])
  assert proof['lifecycleDigest']==state['native']['lifecycleDigest'] and proof['epoch']==state['native']['epoch'] and proof['cleanShutdown']==state['native']['cleanShutdown']
  if profile is None:assert proof['current'] is None
  else:
   c=proof['current'];s=state['current']
   assert c['target']==s['target'] and c['declaredPruning']==s['declaredPruningPoint'] and c['currentReviewPin']==s['reviewPin'] and c['generation']==s['generation'] and c['catalogue']==s['catalogue'] and c['checkpointPin']==s['checkpointPin'] and not c['authenticatedByReference']
  logs=logfile.read_text(errors='replace').splitlines()
  needles=['Registering p2p flows for peer','Received RequestHeaders:','Built headers proof with overall 251 headers (1 unique)','Sent pruning point proof','Retrieved 0 UTXOs for pruning point','local pruning point is genesis','cannot export SMT metadata: pruning point is genesis','pruning-proof IBD requires P2P protocol v11 or later']
  for n in needles:assert any(n in l for l in logs),n
  assert sum('Registering p2p flows for peer' in l for l in logs)==4
  assert sum('got ping request with nonce 271' in l for l in logs)==4
  return dict(actual_wire_groups=results,actual_reference_log_witnesses=[l for l in logs if any(n in l for n in needles)],state=state,proof=proof)
 rec={'scope':'same native readiness process actual isolated official reference configured genesis proof, empty UTXO and exact refusals; no ordinary current authority','binary_sha256':sha(bin),'official_reference_sha256':ref.BIN_SHA,'official_archive_sha256':ref.ZIP_SHA,'reference_metadata':reference_meta,'compiled_consumer_contains_zero_complete_observed_proof_chunk_frames':True,'independent_genesis_wire_authority_receipt_sha256':sha((G/'source-receipt.json').read_bytes()),'cases':[],'isolation':isolation}
 for label,profile in [('actual-current24',24),('configured-genesis-only',None)]:
  pref=store(label,profile is None);env=iso.isolated_env(pref.parent/'operator');before=tree(pref)
  refproc=None
  try:
   check();refproc,port,log=start_reference(pref.parent/'reference')
   z=subprocess.run(command(pref,'proof-readiness',pin,port,'--isolated-loopback-reference'),env=env,cwd=pref.parent,capture_output=True,text=True,timeout=160)
   assert z.returncode==0 and not z.stderr,(z.returncode,z.stdout[-5000:],z.stderr)
   actual=verify_wire(z.stdout.splitlines(),log,profile);assert tree(pref)==before
   actual.update(profile=profile,reference_pid=refproc.pid,files_byte_identical=len(before),consumer_rc=z.returncode)
   print('PASS actual isolated reference proof/UTXO/refusals, read-only unchanged',label,len(before),flush=True)
   rec['cases'].append(actual)
  finally:
   if refproc is not None:assert ref.stop(refproc)==0
   check()
  # Closed local port: no raw response, no captured fallback, no mutation.
  port=0
  with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
  for args in [('proof-readiness',pin,port,'--isolated-loopback-reference'),('proof-readiness','00'*32,port,'--isolated-loopback-reference'),('proof-readiness',pin,port,'--not-isolated')]:
   z=subprocess.run(command(pref,*args),env=env,cwd=pref.parent,capture_output=True,text=True,timeout=80)
   assert z.returncode==2 and tree(pref)==before and 'live-genesis-proof-readiness' not in z.stdout,(z.returncode,z.stdout,z.stderr)
  rec['cases'][-1]['three_scope_or_actual_transport_refusals_unchanged']=True
 # Same actual opened lifecycle receives official proof and all four
 # negative frames before locally serving authenticated genesis P2P/RPC.
 pref=store('running-current24');env=iso.isolated_env(pref.parent/'operator');before=tree(pref);r=node=peer=None
 try:
  check();r,port,log=start_reference(pref.parent/'reference')
  node=subprocess.Popen(command(pref,'serve-proof',pin,port,'--isolated-loopback-reference'),env=env,cwd=pref.parent,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  nl=old.Lines(node);opened=json.loads(nl.line());assert opened['event']=='loopback-proof-lifecycle-open' and not opened['lifecycle']['cleanShutdown']
  lines=[]
  while True:
   l=nl.line(120);lines.append(l)
   if l.startswith('{"event":"live-genesis-proof-readiness"'):break
  # The existing local listener has a six-second accept budget. Preserve
  # raw lines, verify the quick native proof marker and connect immediately;
  # independent protoc replay is deliberately after the actual serving run.
  result_proof=json.loads(lines[-1]);assert result_proof['epoch']==opened['lifecycle']['epoch'] and not result_proof['cleanShutdown'] and result_proof['lifecycleDigest']==opened['lifecycle']['digest']
  assert nonmark(tree(pref))==nonmark(before);assert ref.stop(r)==0;r=None
  z=re.fullmatch(r'READY P2P (\d+) RPC (\d+) PID (\d+) synced=false',nl.line());assert z
  pp,rp,pid=map(int,z.groups());assert pid==node.pid and dual.listening([pp,rp]);check()
  fixture=json.load(open(P/'node-genesis-dual-service/FIXTURES.json'))
  peer=subprocess.Popen([str(x.binary),'client',str(pp),'11','identity'],env=env,cwd=pref.parent,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);cl=old.Lines(peer)
  nl.exact(f'PEER ACTIVE protocol=11 pong=1 PID {pid}',15);cl.exact(f'CLIENT DATA PASS protocol=11 PID {peer.pid}',15)
  _,res,rpcsha=dual.query(env,pref.parent,rp,'active',[q['request']for q in fixture['rpc']]+[fixture['peer_query']],0)
  assert res[:-1]==[bytes.fromhex(q['response'])for q in fixture['rpc']]
  active=dual.inspect_peer(x.protoc,res[-1],'native',11)
  nl.exact(f'RPC FIRST CLOSED PID {pid}');cl.exact(f'CLIENT CLOSED PID {peer.pid}');cl.end(probe);nl.exact(f'PEER CLOSED protocol=11 pong=1 PID {pid}')
  _,post,postsha=dual.query(env,pref.parent,rp,'post',[fixture['peer_query']],0);assert post==[bytes.fromhex(fixture['peer_empty'])]
  nl.exact(f'NODE CLOSED unchanged_checkpoint=true PID {pid}')
  final=json.loads(nl.line());assert final['event']=='loopback-proof-stopped' and final['lifecycle']['cleanShutdown'] and final['lifecycle']['epoch']==opened['lifecycle']['epoch'] and final['currentProgress']['generationDigest']==opened['currentProgress']['generationDigest']
  nl.end(probe);assert dual.listening([]) and nonmark(tree(pref))==nonmark(before)
  result=verify_wire(lines,log,24)
  result.update(same_process_live_reference_then_local_serving=True,node_pid=pid,peer_pid=peer.pid,actual_rpc_replies=len(fixture['rpc']),rpc_sha256=rpcsha,post_empty_sha256=postsha,actual_peer=active,all_non_lifecycle_bytes_unchanged=True,final_lifecycle=final)
  rec['running']=result
  print('PASS same running PID actual official proof/empty UTXO/refusals, then actual local P2P/13 RPC, unchanged current generation',flush=True)
 finally:
  probe.terminate(peer);probe.terminate(node)
  if r is not None:ref.stop(r)
  check()
 rec['reverified_isolation_after_all_processes']=True;rec['current_admission']=False;rec['active_current_utxo']=False;rec['public_network']=False
 x.receipt.write_text(json.dumps(rec,indent=2)+'\n')
if __name__=='__main__':main()
