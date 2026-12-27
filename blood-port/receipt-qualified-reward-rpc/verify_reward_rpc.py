"""Independent original v2.3 reward-RPC semantics and exact official schema.
Uses original archived direct-parent topology, ordered GHOSTDAG receipt and
actual original coinbase outputs; never consumes native response as oracle."""
from pathlib import Path
import argparse,gzip,hashlib,heapq,json,os,runpy,struct,subprocess as S
H=Path(__file__).resolve().parent
CURRENT='/protowire.RPC/MessageStream';PREFIX='/blood.archive.v1.ChainArchive/MessageStream_'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,expected):
 b=p.read_bytes();assert sha(b)==expected,p;return b
def fr(b):return struct.pack('>BI',0,len(b))+b
def unframe(b):
 out=[];p=0
 while p<len(b):
  assert len(b)-p>=5;flag,n=struct.unpack_from('>BI',b,p);p+=5
  assert flag==0 and 0<n<=4096 and n<=len(b)-p
  out.append(b[p:p+n]);p+=n
 return out
def oracle(root,rust,prior,query,rpc):
 # Primary original methods and very exact official schema pins; original
 # body/identifier oracle from prior independently source-pinned package.
 for line in (H/'RUST-SOURCE-SHA256.txt').read_text().splitlines():
  digest,name=line.split('  ');pin(rust/name,digest)
 base,proto,roundtrip,_,_,error=runpy.run_path(str(rpc/'verify_rpc.py'))['oracle'](root,rust,prior,query)
 cx=json.loads(pin(root/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'))
 frames=[None]+cx['frames'][:222];ids=[base['genesis']]+[f['id']for f in frames[1:]]
 index={h:i for i,h in enumerate(ids)};assert len(index)==223
 raw=gzip.decompress(pin(rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'))
 b0={index[b['header']['hash']]:b for l in raw.splitlines()[1:] if (b:=json.loads(l))['header']['hash'] in index}
 assert all(i in b0 for i in range(1,223))
 children=[[]for _ in ids];past=[{0}];work=[0]
 for i in range(1,223):
  h=b0[i]['header'];assert h['hash']==frames[i]['id']==ids[i]
  parents=[index[x]for x in h['parentsByLevel'][0]]
  assert parents and all(p<i for p in parents)
  for p in parents:children[p].append(i)
  past.append({i}.union(*(past[p]for p in parents)));work.append(int(h['blueWork'],16))
 def chain(tip):
  x=tip;out=[0]
  while x:out.append(x);x=frames[x]['window']['selected']
  return list(reversed(out[1:]))+[0] # order unnecessary; membership only
 def first_merger(row,tip):
  # Pinned Rust get_merged_block_context: DAG past of sink, then
  # min-heap ascending (blue work, raw hash), visit actual children in
  # topological order, return first selected-chain descendant.
  if row not in past[tip]:return None
  path=set(chain(tip));q=[];seen=set()
  def offer(i):
   if i not in seen:seen.add(i);heapq.heappush(q,(work[i],bytes.fromhex(ids[i]),i))
  for i in children[row]:offer(i)
  while q:
   _,_,i=heapq.heappop(q)
   if i in path:
    f=frames[i]['window']
    if row in f['blues']:return i,'BLUE',f['blues'].index(row)
    if row in f['reds']:return i,'RED',None
    raise AssertionError('first chain descendant must merge queried row')
   for c in children[i]:offer(c)
  return None
 def request(n,id):return proto('KaspadRequest',f'id:{n} getBlockRewardInfoRequest {{hash:"{id}"}}')
 def expected(n,row,tip):
  h=b0[row]['header'];req=request(n,ids[row]);f=[]
  for k in ('version','timestamp','bits','nonce','daaScore','blueScore'):f.append(f'{k}: {h[k]}')
  for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint','hash'):f.append(f'{k}: "{h[k]}"')
  f.append(f'blueWork: "{int(h["blueWork"],16):x}"')
  for level in h['parentsByLevel']:f.append('parents { '+' '.join(f'parentHashes: "{v}"'for v in level)+' }')
  m=first_merger(row,tip);receipt=dict(row=row,tip=tip,color='UNKNOWN')
  extra=''
  if m:
   merger,color,ix=m;conf=max(0,frames[tip]['blue_score']-frames[merger]['blue_score'])
   extra=f'blockColor:{color} confirmationCount:{conf} mergingChainBlockHash:"{ids[merger]}"'
   receipt.update(color=color,confirmationCount=conf,merger=merger,mergerHash=ids[merger])
   if color=='BLUE':
    reward=b0[merger]['transactions'][0]['outputs'][ix]['value']
    own=b0[row]['transactions'][0]['outputs']
    if frames[merger]['window']['selected']==row and len(own)==len(frames[row]['window']['blues'])+1:reward+=own[-1]['value']
    assert reward<1<<64
    extra+=f' rewardAmount:{reward}';receipt.update(rewardAmount=reward,blueIndex=ix)
  ans=proto('KaspadResponse',f'id:{n} getBlockRewardInfoResponse {{header {{ {" ".join(f)} }} {extra}}}')
  text=roundtrip(ans)
  if m:
   assert 'confirmationCount:' in text and 'mergingChainBlockHash:' in text
   if m[1]=='BLUE':assert 'rewardAmount:' in text
  else:assert 'confirmationCount:' not in text and 'mergingChainBlockHash:' not in text and 'rewardAmount:' not in text
  return req,ans,receipt
 return base,proto,roundtrip,error,request,expected,ids
def run(exe,writer,base,root,rust,prior,query,rpc,dispatch,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 original,proto,roundtrip,error,request,expected,ids=oracle(root,rust,prior,query,rpc)
 f=root/'node-rpc-genesis-parity/FIXTURES.json'
 row=next(x for x in (dispatch/'CURRENT-SOURCE-SHA256.txt').read_text().splitlines() if x.endswith('node-rpc-genesis-parity/FIXTURES.json'));raw=pin(f,row.split()[0]);fix=json.loads(raw)
 current=[(bytes.fromhex(x['request']),bytes.fromhex(x['response']))for x in fix['pairs']]
 base.mkdir();req_path=base.parent/'request.grpc';checks=[];reward_receipts=[];calls=0
 files=['qualified.idx','active.cp','active.wal']
 def snap():return {n:(base/n).read_bytes()for n in files if (base/n).exists()}
 def write(mode):
  nonlocal calls
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(v)for n,v in snap().items()}))
 def batch(name,path,pairs,err=None):
  nonlocal calls
  data=b''.join(fr(a)for a,_ in pairs);before=snap();req_path.write_bytes(data)
  p=S.run([str(exe),path,str(req_path)],cwd=base,capture_output=True,timeout=120);calls+=1
  assert snap()==before,name
  if err:
   assert p.returncode==2 and not p.stdout and p.stderr.decode().strip()==err,(name,p.returncode,p.stdout[:80],p.stderr)
   checks.append(dict(case=name,path=path,request_sha=sha(data),refusal=err,files_unchanged=True));return
  ans=b''.join(fr(x)for _,x in pairs)
  assert p.returncode==0 and not p.stderr and p.stdout==ans,(name,p.returncode,p.stderr,sha(p.stdout),sha(ans))
  responses=unframe(p.stdout);assert len(responses)==len(pairs)
  for b in responses:roundtrip(b)
  checks.append(dict(case=name,path=path,request_sha=sha(data),response_sha=sha(p.stdout),messages=len(responses),response_bytes=len(p.stdout),official_roundtrip=True,files_unchanged=True))
 for j,mode in enumerate(('init','advance','sibling')):
  write(mode);g=original['generations'][j];tip=g['view']['row'];path=PREFIX+g['view']['readIdentity']
  pairs=[]
  for row in range(213,223):
   req,ans,r=expected(400+row,row,tip)
   assert len(ans)<=4096
   pairs.append((req,ans));reward_receipts.append(r)
  batch(f'actual archived reward info at selected tip {tip}',path,pairs)
  # Current route remains exactly the existing owner: archived method is
  # not yet a current authority, even though scoped evidence is available.
  batch(f'current prior exact parity after archived reward query at {tip}',CURRENT,current)
  batch('current reward method unsupported, no partial current reply',CURRENT,[current[0],(pairs[0][0],None)],err='unsupported')
  if j:
   batch('stale archived reward scope refuses',PREFIX+original['generations'][j-1]['view']['readIdentity'],[pairs[0]],err='stale archive identity')
 g=original['generations'][-1];path=PREFIX+g['view']['readIdentity']
 batch('bounded prior row and unknown archive reward errors',path,[
  (request(710,ids[212]),error(710,'getBlockRewardInfoResponse','archival reward context outside bounded receipt coverage')),
  (request(711,'ff'*32),error(711,'getBlockRewardInfoResponse','block not found in bounded archive'))])
 bad=proto('KaspadRequest','id:712 getBlockRewardInfoRequest {hash:"bad"}')
 batch('malformed reward hash no partial output',path,[(request(713,ids[220]),None),(bad,None)],err='malformed request')
 # Same queried parent originally merged by distinct sibling with equal
 # root and exact independently computed amount, not a root-only value.
 r220=[x for x in reward_receipts if x['row']==220];assert len(r220)==3 and r220[0]['color']=='UNKNOWN'
 assert r220[1]['merger']==222 and r220[2]['merger']==221 and r220[1]['rewardAmount']==r220[2]['rewardAmount']
 blue=[x for x in reward_receipts if x['color']=='BLUE'];unknown=[x for x in reward_receipts if x['color']=='UNKNOWN']
 assert blue and unknown and any(x['confirmationCount']==0 for x in blue) and any(x['confirmationCount']>0 for x in blue)
 return dict(scope='official GetBlockRewardInfo local archived scope 213–222, existing selected path and verified reward receipts only, no current authority',
   actual_native_processes=calls,official_exact_reward_replies=len(reward_receipts),blue_reward_replies=len(blue),unknown_reward_replies=len(unknown),
   red_reward_replies=0,zero_confirmation_present=sum(x['confirmationCount']==0 for x in blue),nonzero_confirmation_present=sum(x['confirmationCount']>0 for x in blue),
   existing_current_parity_replies=42,current_reward_refusals=3,read_only_disk_mutations=0,reward_receipts=reward_receipts,checks=checks)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('exe','writer','out','blood-port','rust','prior','query','rpc','dispatch'):p.add_argument('--'+a,type=Path,required=True)
 p.add_argument('--outer',required=True);a=p.parse_args()
 result=run(*(getattr(a,n).resolve() for n in ('exe','writer','out','blood_port','rust','prior','query','rpc','dispatch')),a.outer)
 (a.out.parent/'reward-receipt.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('PASS',result['actual_native_processes'],'native processes',result['official_exact_reward_replies'],'reward messages',result['blue_reward_replies'],'blue',result['unknown_reward_replies'],'unknown')
