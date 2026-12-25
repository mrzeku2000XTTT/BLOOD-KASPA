#!/usr/bin/env python3
"""Actual unified native RPC current-state refusal and separate read-only
archive index processes, all in isolated loopback-only net/PID namespace."""
from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
iso=load('index_iso',P/'peer-rust-reference-loopback/isolation.py')
dual=load('index_dual',P/'node-genesis-dual-service/verify_live.py')
prior=load('index_prior',P/'tn10-native-loopback-node/verify_live.py')
probe=load('index_probe',P/'peer-grpc-independent-loopback/verify_independent.py')
node,offline,fixture=map(lambda s:Path(s).resolve(),sys.argv[1:4]);outer=sys.argv[4];base=Path(sys.argv[5]).resolve();protoc=sys.argv[6]
assert os.getpid()==1,'fresh PID namespace required'
isolation,check=iso.activate(outer)
wire=json.loads((P/'node-genesis-dual-service/FIXTURES.json').read_text());m=json.loads((P/'tn10-native-node/fixture-manifest.json').read_text());f=json.loads((H/'rpc-fixture-manifest.json').read_text())
mining=json.loads((P/'tn10-mining-rpc-refusal/fixture-manifest.json').read_text())['cases'][0]
archive=json.loads((H/'archive-fixture-manifest.json').read_text())
q=f['cases'];old=[wire['rpc'][i]for i in [2,4]]
result=[]
def text_decode(raw):
 return subprocess.check_output([protoc,f'-I{R}/rpc/grpc/core/proto','--decode=protowire.KaspadResponse','messages.proto'],input=raw).decode()
def inspect_response(raw,req):
 assert raw.hex()==req['response'],req['name']
 txt=text_decode(raw)
 assert req['route']+'Response {' in txt and 'error {' in txt and req['error'] in txt,txt
 for k in ('entries {','balance:','circulatingSompi:','maxSompi:', 'utxoEntry {','nextCursor {','returnAddress:'):
  assert k not in txt,txt
 return dict(case=req['name'],wire_hex=raw.hex(),sha256=hashlib.sha256(raw).hexdigest(),official_protoc_decoded=True,error_only=True,no_current_index_success=True)
for progress in (False,True):
 name='partial'if progress else 'genesis';root=base/name;root.mkdir();home=root/'home';env=iso.isolated_env(home);prefix=root/'state'/'node';server=peer=None
 try:
  check();initial=prior.prepare(node,env,home,prefix,m,progress);before=prior.checkpoint_files(prefix)
  server,sl,pp,rp,opened=prior.start(node,env,home,prefix,11,False,dual,m,progress);assert opened['epoch']==initial['epoch']+1
  peer=subprocess.Popen([str(node),'client',str(pp),'11','identity'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
  pl=dual.Lines(peer);sl.exact(f'PEER ACTIVE protocol=11 pong=1 PID {server.pid}',15);pl.exact(f'CLIENT DATA PASS protocol=11 PID {peer.pid}',12)
  check();assert dual.listening([pp,rp]);during=prior.checkpoint_files(prefix)
  # Existing 16-request bound: all 13 address/index cases and 3 retained
  # exact unrelated node status/mining controls. No subscriptions or writes.
  pid,answers,_=dual.query(env,home,rp,'active',[x['request']for x in q]+[x['request']for x in old]+[mining['request']],0)
  assert pid not in (server.pid,peer.pid) and len(answers)==16
  rows=[inspect_response(a,x)for a,x in zip(answers,q)]
  assert answers[len(q):]==[bytes.fromhex(x['response'])for x in old]+[bytes.fromhex(mining[name])]
  assert prior.checkpoint_files(prefix)==during
  sl.exact(f'RPC FIRST CLOSED PID {server.pid}');pl.exact(f'CLIENT CLOSED PID {peer.pid}');pl.end(probe)
  sl.exact(f'PEER CLOSED protocol=11 pong=1 PID {server.pid}')
  pid2,post,_=dual.query(env,home,rp,'after',[q[0]['request'],f['malformed_envelope']],3)
  assert pid2 not in (pid,server.pid,peer.pid) and len(post)==1
  after_row=inspect_response(post[0],q[0]);assert prior.same_non_lifecycle(during,prior.checkpoint_files(prefix))
  sl.exact(f'NODE CLOSED unchanged_checkpoint=true PID {server.pid}');stopped=json.loads(sl.line(180));assert stopped['event']=='loopback-stopped';sl.end(probe)
  closed=prior.check_state(stopped,m,prefix,True,progress);assert closed['epoch']==opened['epoch']
  after=prior.checkpoint_files(prefix);assert prior.same_non_lifecycle(before,after)
  assert dual.listening([]);check()
  step=prior.command(node,env,home,['--offline-node','status',prefix])[0];assert prior.check_state(step,m,prefix,True,progress)==closed
  assert prior.checkpoint_files(prefix)==after
  result.append(dict(actual_unified_node_state=name,configured_genesis=m['genesis'],generation=m['generation6']if progress else None,epoch=closed['epoch'],
      read_only_state_unchanged=True,clean_shutdown=True,actual_matching_pong=True,no_external_routes=True,current_utxo_authority=False,
      unchanged_prior_rpc=3,cases=rows,post_disconnect_refusal=after_row,malformed_grpc_status=3))
 finally:
  if peer is not None:probe.terminate(peer)
  if server is not None:probe.terminate(server)
  check()
# Completely separate archive-role executable; original-root durable state
# from existing source-only fixture provision utility, not a current RPC.
root=base/'archive';root.mkdir();home=root/'home';env=iso.isolated_env(home);prefix=root/'archive-state'/'archive';prefix.parent.mkdir()
checks=[]
def command(exe,*a,rc=0):
 r=subprocess.run([str(exe),*map(str,a)],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=300)
 assert r.returncode==rc,(a,r.returncode,r.stdout[:128],r.stderr[:512]);checks.append((exe.name,str(a[0]) if a and isinstance(a[0],str)else ('provision-original' if a else 'empty'),rc))
 if rc==0:assert not r.stderr
 else:assert not r.stdout.strip() and r.stderr
 return r.stdout
def read(*a,rc=0):
 before=prior.tree(root);s=command(offline,*a,rc=rc);assert prior.tree(root)==before;assert dual.listening([]);check()
 return s
def summary(v,a):
 assert v['scope']=='public-archive-index-only' and v['row']==a['row'] and v['root']==a['root'] and v['blockId']==a['block']
 assert v['daa']==a['daa'] and v['utxoCount']==a['count'] and v['scriptBuckets']==1 and v['totalUtxoSompi']==str(a['total'])
 assert v['historicalOnly'] and not any(v[k]for k in ['currentBalanceAvailable','currentAuthority','ownershipVerified']) and v['circulatingSupply'] is None
def params(p,**kw):
 return ['archive-page',prefix,kw.get('row',p['row']),kw.get('from_daa',p['from_daa']),kw.get('to_daa',p['to_daa']),kw.get('limit',p['limit']),kw.get('token',p['input_token']or'none'),*kw.get('addresses',p['addresses'])]
for a in archive['states']:
 row=a['row'];command(fixture,prefix,row)
 s=json.loads(read('archive-summary',prefix,row));summary(s,a)
 v=json.loads(read('archive-balances',prefix,row,archive['absent'],archive['watch'],archive['watch']));summary(v,a)
 assert v['balances']==[dict(address=archive['absent'],balanceSompi='0',utxoCount=0)]+[dict(address=archive['watch'],balanceSompi=str(a['total']),utxoCount=a['count'])]*2
 for p in [x for x in archive['pages']if x['row']==row]:
  v=json.loads(read(*params(p)));summary(v,a)
  assert v['entries']==p['entries'] and v['nextToken']==p['next_token'] and v['nextCursor']==p['next_cursor']
 if row==4996:
  read('archive-summary',prefix,5000,rc=2)
first=archive['pages'][1];old=archive['pages'][0]
read(*params(first,token=old['next_token']),rc=2)
read(*params(first,token=first['next_token'],addresses=first['addresses'][::-1]),rc=2)
read(*params(first,token=first['next_token'],from_daa=1),rc=2)
read(*params(first,token=first['next_token'][:-1]+('0'if first['next_token'][-1]!='0'else'1')),rc=2)
read(*params(first,addresses=[archive['watch']]*2),rc=2)
read(*params(first,from_daa=2,to_daa=1),rc=2)
read(*params(first,limit=0),rc=2)
read(*params(first,limit=257),rc=2)
read('archive-balances',prefix,5000,'invalid',rc=2)
read('archive-summary',prefix,4996,rc=2)
read('archive-summary',root/'absent',5000,rc=2)
for a in [[],['current'],['sign'],['broadcast']]:read(*a,rc=2)
assert 'archive-page' in read('--help')
print(json.dumps(dict(current_native_node_cases=result,independent_protobuf_checks=sum(len(x['cases'])+1 for x in result),retained_rpc_checks=6,
    archival_cli_checks=len(checks),archival_read_only_checks=sum(x[0]==offline.name for x in checks),archival_source_provisioners=2,
    archive_rows=[a['row']for a in archive['states']],archive_exact_page_checks=len(archive['pages']),original_roots_and_all_read_only_file_bytes_unchanged=True,
    all_invalid_controls_refused=True,sole_loopback_interface=True,no_external_routes=True,no_current_index_authority=True,no_writes_submitted=True,
    node_sha256=hashlib.sha256(node.read_bytes()).hexdigest(),offline_sha256=hashlib.sha256(offline.read_bytes()).hexdigest()),indent=2))
