#!/usr/bin/env python3
"""Actual unified current-node mining RPC refusal + separate offline archive
CLI, in a new sole-loopback net/PID namespace. No live mining or submit."""
from pathlib import Path
import hashlib,importlib.util,json,os,re,subprocess,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
iso=load('mining_iso',P/'peer-rust-reference-loopback/isolation.py')
dual=load('mining_dual',P/'node-genesis-dual-service/verify_live.py')
prior=load('mining_prior',P/'tn10-native-loopback-node/verify_live.py')
probe=load('mining_probe',P/'peer-grpc-independent-loopback/verify_independent.py')
node,offline=map(lambda s:Path(s).resolve(),sys.argv[1:3]);outer=sys.argv[3];base=Path(sys.argv[4]).resolve();protoc=sys.argv[5]
assert os.getpid()==1,'fresh PID namespace required'
isolation,check=iso.activate(outer)
wire=json.loads((P/'node-genesis-dual-service/FIXTURES.json').read_text());m=json.loads((P/'tn10-native-node/fixture-manifest.json').read_text());f=json.loads((H/'fixture-manifest.json').read_text())
archive=json.loads((P/'archive-mining-template-review/fixture-manifest.json').read_text())
q=f['cases'];old=[wire['rpc'][i]for i in [1,2,3,4,6,11]]
result=[]
def text_decode(raw):
 return subprocess.check_output([protoc,f'-I{R}/rpc/grpc/core/proto','--decode=protowire.KaspadResponse','messages.proto'],input=raw).decode()
def inspect_response(raw,expected):
 assert raw.hex()==expected
 txt=text_decode(raw)
 assert 'getBlockTemplateResponse {' in txt and 'error {' in txt and 'block {' not in txt and 'isSynced:' not in txt,txt
 return dict(wire_hex=raw.hex(),sha256=hashlib.sha256(raw).hexdigest(),official_protoc_decoded=True,error_only=True,block_absent=True,is_synced_default_false=True)
for progress in (False,True):
 name='partial'if progress else 'genesis';root=base/name;root.mkdir();home=root/'home';env=iso.isolated_env(home);prefix=root/'state'/'node';server=peer=None
 try:
  check();initial=prior.prepare(node,env,home,prefix,m,progress);before=prior.checkpoint_files(prefix)
  server,sl,pp,rp,opened=prior.start(node,env,home,prefix,11,False,dual,m,progress)
  assert opened['epoch']==initial['epoch']+1
  peer=subprocess.Popen([str(node),'client',str(pp),'11','identity'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  pl=dual.Lines(peer);sl.exact(f'PEER ACTIVE protocol=11 pong=1 PID {server.pid}',15);pl.exact(f'CLIENT DATA PASS protocol=11 PID {peer.pid}',12)
  check();assert dual.listening([pp,rp]);during=prior.checkpoint_files(prefix)
  # Eight exact independent protoc mining cases plus six unchanged prior reads,
  # all safely below existing 16 request cap. Only GetBlockTemplate; no submit.
  pid,answers,_=dual.query(env,home,rp,'active',[x['request']for x in q]+[x['request']for x in old],0)
  assert pid not in (server.pid,peer.pid) and len(answers)==len(q)+len(old)
  rows=[dict(case=x['name'],**inspect_response(a,x[name]))for a,x in zip(answers,q)]
  assert answers[len(q):]==[bytes.fromhex(x['response'])for x in old]
  assert prior.checkpoint_files(prefix)==during
  sl.exact(f'RPC FIRST CLOSED PID {server.pid}');pl.exact(f'CLIENT CLOSED PID {peer.pid}');pl.end(probe)
  sl.exact(f'PEER CLOSED protocol=11 pong=1 PID {server.pid}')
  # The second connection is physically peer-empty. One valid structured
  # refusal followed by malformed duplicate-pay payload; error transport is
  # correct and not confused with a valid response or a template.
  pid2,post,_=dual.query(env,home,rp,'after',[q[0]['request'],f['malformed_envelope']],3)
  assert pid2 not in (pid,server.pid,peer.pid) and len(post)==1
  after_row=inspect_response(post[0],q[0][name])
  # The second stream closes the owned service and can race the expected
  # clean lifecycle marker write; all non-lifecycle bytes must still match.
  assert prior.same_non_lifecycle(during,prior.checkpoint_files(prefix))
  sl.exact(f'NODE CLOSED unchanged_checkpoint=true PID {server.pid}');stopped=json.loads(sl.line(180));assert stopped['event']=='loopback-stopped';sl.end(probe)
  closed=prior.check_state(stopped,m,prefix,True,progress);assert closed['epoch']==opened['epoch']
  after=prior.checkpoint_files(prefix);assert prior.same_non_lifecycle(before,after)
  assert dual.listening([]);check()
  step=prior.command(node,env,home,['--offline-node','status',prefix])[0];assert prior.check_state(step,m,prefix,True,progress)==closed
  assert prior.checkpoint_files(prefix)==after
  result.append(dict(actual_unified_node_state=name,configured_genesis=m['genesis'],generation=m['generation6']if progress else None,epoch=closed['epoch'],
      read_only_state_unchanged=True,clean_shutdown=True,actual_matching_pong=True,no_external_routes=True,current_utxo_authority=False,
      unchanged_prior_rpc=len(old),cases=rows,post_disconnect_refusal=after_row,malformed_grpc_status=3,no_submit_request=True))
 finally:
  if peer is not None:probe.terminate(peer)
  if server is not None:probe.terminate(server)
  check()
# Completely separate offline archive-role executable. No listeners and no
# RPC request; exact previously verified original source review only.
home=base/'archive-cli-home';env=iso.isolated_env(home);before=prior.tree(home);check();assert dual.listening([])
for args in [[],['current-template'],['review-original645','nonce'],['submit']]:
 r=subprocess.run([str(offline),*args],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=20)
 assert r.returncode==2 and not r.stdout and r.stderr
r=subprocess.run([str(offline),'--help'],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=20);assert r.returncode==0 and 'review-original645' in r.stdout and not r.stderr
r=subprocess.run([str(offline),'review-original645'],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=1200)
assert r.returncode==0 and not r.stderr,r.stderr
v=json.loads(r.stdout);expected=archive['inspections'][1]
assert v['scope']=='original-public-archive-review-only' and v['row']==645 and v['id']==expected['id'] and v['utxoRoot']==expected['root'] and v['acceptedSequence']==expected['sequence']
assert v['merkleRoot']==expected['merkle'] and v['canonicalHeaderHex']==archive['canonical_header'] and v['canonicalTransactionPreimages']==archive['canonical_transactions']
assert v['transactionIds']==archive['ids'] and v['fullHashes']==archive['full_hashes'] and v['candidateFeesSompi']==archive['own_fees'] and v['mergesetFeesSompi']==archive['mergeset_fees'] and v['coinbaseOutputSompi']==archive['coinbase_values']
assert v['skipPowArchive'] and v['constructionMatchesOriginal'] and not any(v[k]for k in ['performedPowSearch','currentTemplateAvailable','liveAdmissionAllowed'])
assert prior.tree(home)==before and dual.listening([]);check()
print(json.dumps(dict(current_native_node_cases=result,offline_archive_cli=dict(exact_original_review=True,canonical_header_sha256=hashlib.sha256(bytes.fromhex(v['canonicalHeaderHex'])).hexdigest(),row=v['row'],root=v['utxoRoot'],candidate_fees=v['candidateFeesSompi'],mergeset_fees=v['mergesetFeesSompi'],invalid_commands_refused=4,source_file_tree_unchanged=True,no_listeners=True,live_admission_allowed=False),
    independent_protobuf_checks=sum(len(x['cases'])+1 for x in result),sole_loopback_interface=True,no_external_routes=True,no_active_mining_job=True,no_submit_request=True,
    node_sha256=hashlib.sha256(node.read_bytes()).hexdigest(),offline_sha256=hashlib.sha256(offline.read_bytes()).hexdigest()),indent=2))
