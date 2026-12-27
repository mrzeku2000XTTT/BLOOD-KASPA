"""Exact original current parity + historical scope on one dispatcher.
No internet, no actual HTTP/2 service: local coalesced gRPC records only."""
import argparse,hashlib,json,os,runpy,shutil,struct,subprocess as S
from pathlib import Path
H=Path(__file__).resolve().parent
CURRENT='/protowire.RPC/MessageStream'
PREFIX='/blood.archive.v1.ChainArchive/MessageStream_'
def sha(b):return hashlib.sha256(b).hexdigest()
def fr(b):return struct.pack('>BI',0,len(b))+b
def unframe(b):
 out=[];p=0
 while p<len(b):
  assert len(b)-p>=5
  flag,n=struct.unpack_from('>BI',b,p);p+=5;assert flag==0 and n<=4096 and n<=len(b)-p
  out.append(b[p:p+n]);p+=n
 return out
def run(exe,writer,base,root,rust,prior,query,rpc,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 oracle=runpy.run_path(str(rpc/'verify_rpc.py'))['oracle']
 original,proto,roundtrip,block_case,chain_case,error=oracle(root,rust,prior,query)
 # Existing exact parity fixtures include actual Rust comparison receipts.
 p=root/'node-rpc-genesis-parity/FIXTURES.json'
 row=next(x for x in (H/'CURRENT-SOURCE-SHA256.txt').read_text().splitlines() if x.endswith('node-rpc-genesis-parity/FIXTURES.json'))
 raw=p.read_bytes();assert sha(raw)==row.split()[0];fix=json.loads(raw)
 prior_pairs=[(bytes.fromhex(x['request']),bytes.fromhex(x['response'])) for x in fix['pairs']]
 assert len(prior_pairs)==14 and sum(x['reference_exact'] for x in fix['pairs'])==3
 base.mkdir();req_path=base.parent/'request.grpc';checks=[];calls=0;ids=original['generations']
 files=['qualified.idx','active.cp','active.wal']
 def snap(cwd):return {n:(cwd/n).read_bytes() for n in files if (cwd/n).exists()}
 def write(mode):
  nonlocal calls
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(v)for n,v in snap(base).items()}))
 def batch(name,path,pairs,cwd=base,err=None,req=None):
  nonlocal calls
  data=b''.join(fr(a) for a,_ in pairs) if req is None else req
  before=snap(cwd);req_path.write_bytes(data)
  p=S.run([str(exe),path,str(req_path)],cwd=cwd,capture_output=True,timeout=120);calls+=1
  assert snap(cwd)==before,name
  if err:
   assert p.returncode==2 and not p.stdout and p.stderr.decode().strip()==err,(name,p.returncode,p.stdout,p.stderr)
   checks.append(dict(case=name,path=path,request_sha=sha(data),refusal=err,files_unchanged=True));return
  expected=b''.join(fr(x)for _,x in pairs)
  assert p.returncode==0 and not p.stderr and p.stdout==expected,(name,p.returncode,p.stderr,sha(p.stdout),sha(expected))
  responses=unframe(p.stdout);assert len(responses)==len(pairs)
  for b in responses:roundtrip(b)
  checks.append(dict(case=name,path=path,request_sha=sha(data),response_sha=sha(p.stdout),response_bytes=len(p.stdout),messages=len(responses),official_roundtrip=True,files_unchanged=True))
  return responses
 # Current node is genuine independently checked Testnet-10 genesis-only
 # adapter, even when no Custom450 index exists yet.
 batch('current genesis without archive state',CURRENT,prior_pairs)
 for j,mode in enumerate(('init','advance','sibling')):
  write(mode);g=ids[j];tip=g['view']['row'];path=PREFIX+g['view']['readIdentity']
  current_custom=block_case(1000+tip,tip)[0],error(1000+tip,'getBlockResponse','No authenticated local block')
  batch(f'current after archived {tip}, no archived promotion',CURRENT,prior_pairs+[current_custom])
  pairs=[block_case(100+i,i)for i in (220,221,222)]+[block_case(401,tip,False)]+[chain_case(500+i,i,tip)for i in (220,221,222)]
  batch(f'archive block and chain rows at {tip}',path,pairs)
  # Original current service has a real 4096-byte response cap. Keep it,
  # refusing a valid but oversized genesis-to-tip historical chain.
  large=chain_case(700,0,tip);assert len(large[1])>4096
  batch('valid historical chain exceeds original RPC response cap',path,[large],err='malformed request')
  if j:
   old=PREFIX+ids[j-1]['view']['readIdentity']
   batch('stale previous scoped route',old,pairs,err='stale archive identity')
 assert ids[1]['view']['root']==ids[2]['view']['root'] and ids[1]['view']['readIdentity']!=ids[2]['view']['readIdentity']
 g=ids[-1];path=PREFIX+g['view']['readIdentity'];valid=block_case(810,221)
 batch('archive lookup and optional typed refusals',path,[block_case(811,None),chain_case(812,None,221),chain_case(813,222,221,opt=True),chain_case(814,222,221,conf=True)])
 # Neither route can be smuggled into the other. Late failures after valid
 # payload are atomic: no first-response prefix is released.
 denied=(proto('KaspadRequest','id: 901 submitBlockRequest {}'),None)
 for route in (CURRENT,path):
  batch('valid then forbidden write',route,[valid,denied],err='unsupported')
  batch('duplicate message id',route,[valid,valid],err='malformed request')
  batch('compressed record',route,[],req=bytes([1])+fr(valid[0])[1:],err='malformed request')
  batch('truncated last record',route,[],req=fr(valid[0])+fr(denied[0])[:-1],err='malformed request')
  batch('over call budget',route,[(block_case(1200+n,221)[0],None)for n in range(17)],err='malformed request')
  batch('oversized record declaration',route,[],req=b'\x00'+(4097).to_bytes(4,'big'),err='malformed request')
 batch('wrong current route suffix',CURRENT+'_'+g['view']['readIdentity'],[valid],err='unsupported')
 batch('unknown archival path',PREFIX+'ff'*32,[valid],err='stale archive identity')
 batch('uppercase archival pin',PREFIX+'F'*64,[valid],err='unsupported')
 batch('unknown RPC path','/protowire.RPC/NotMessageStream',[valid],err='unsupported')
 batch('current chain unsupported remains existing owner',CURRENT,[chain_case(950,222,221)],err='unsupported')
 # Invalid archive file cannot affect the independent actual current
 # genesis-only dispatch. No automatic fallback on archive route.
 bad=base.parent/'bad-catalogue';bad.mkdir()
 for n in files:shutil.copyfile(base/n,bad/n)
 p=bad/'qualified.idx';b=bytearray(p.read_bytes());b[-1]^=1;p.write_bytes(b)
 batch('corrupt archive no fallback',path,[valid],cwd=bad,err='archive read refused')
 batch('current unaffected by corrupt archive',CURRENT,prior_pairs,cwd=bad)
 good=[x for x in checks if x.get('official_roundtrip')]
 return dict(scope='actual current genesis parity dispatcher + qualified bounded Custom450 archive route, local uncompressed gRPC envelopes only',actual_native_processes=calls,
    official_exact_messages=sum(x['messages'] for x in good),current_original_parity_replies=70,current_custom450_refusals=3,
    archive_full_block_replies=9,archive_transactions=18,archive_chain_replies=9,oversize_response_refusals=3,archive_header_only_replies=3,archive_typed_refusals=4,
    scoped_stale_refusals=3,read_only_disk_mutations=0,all_late_failure_batches_atomic=True,checks=checks,
    current_node_synced=False,current_archive_admission=False,network_listener=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('exe','writer','out','blood-port','rust','prior','query','rpc'):p.add_argument('--'+a,type=Path,required=True)
 p.add_argument('--outer',required=True);a=p.parse_args()
 r=run(*(getattr(a,n).resolve() for n in ('exe','writer','out','blood_port','rust','prior','query','rpc')),a.outer)
 (a.out.parent/'dispatch-receipt.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
 print('PASS',r['actual_native_processes'],'native processes,',r['official_exact_messages'],'exact official coalesced response messages')
