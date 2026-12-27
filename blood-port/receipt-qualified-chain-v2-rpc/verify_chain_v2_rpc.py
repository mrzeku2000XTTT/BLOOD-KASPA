"""Independent original v2.3 explicit NONE chain membership/protobuf oracle.
Reads exact original selected parent/score/merge receipt and archive headers.
Neither a Blood response nor new store controls expected bytes."""
from pathlib import Path
import argparse,gzip,hashlib,json,os,runpy,struct,subprocess as S
H=Path(__file__).resolve().parent
CURRENT='/protowire.RPC/MessageStream';PREFIX='/blood.archive.v1.ChainArchive/MessageStream_'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):b=p.read_bytes();assert sha(b)==h,p;return b
def fr(b):return struct.pack('>BI',0,len(b))+b
def unframe(b):
 out=[];p=0
 while p<len(b):
  assert len(b)-p>=5;flag,n=struct.unpack_from('>BI',b,p);p+=5
  assert flag==0 and 0<n<=4096 and n<=len(b)-p
  out.append(b[p:p+n]);p+=n
 return out
def run(exe,writer,base,root,rust,prior,query,rpc,dispatch,reward,color,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 for p,ledger in ((rust,'RUST-SOURCE-SHA256.txt'),(color,'COLOR-PRIOR-SHA256.txt')):
  for line in (H/ledger).read_text().splitlines():
   h,n=line.split('  ');pin(p/n,h)
 original,proto,roundtrip,error,rrequest,reward_expected,ids=runpy.run_path(str(reward/'verify_reward_rpc.py'))['oracle'](root,rust,prior,query,rpc)
 cx=json.loads(pin(root/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'))
 frames=[None]+cx['frames'][:222]
 raw=gzip.decompress(pin(rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'))
 rows={x:i for i,x in enumerate(ids)}
 lines=raw.splitlines();batch_limit=json.loads(lines[0])['blockrate']['mergeset_size_limit']*10;assert batch_limit==640
 headers={rows[b['header']['hash']]:b['header'] for l in lines[1:] if (b:=json.loads(l))['header']['hash'] in rows}
 assert set(range(1,223))<=set(headers)
 for n in range(1,223):
  h=headers[n];assert int(h['blueScore'])==frames[n]['blue_score'] and h['hash']==ids[n]
 def path(r):
  result=[]
  while r:result.append(r);r=frames[r]['window']['selected']
  return [0]+result[::-1]
 def request(n,h,level='NONE',conf=None):
  return proto('KaspadRequest',f'id:{n} getVirtualChainFromBlockV2Request {{startHash:"{h}" '+(f'dataVerbosityLevel:{level} 'if level is not None else '')+(f'minConfirmationCount:{conf}'if conf is not None else '')+'}')
 def case(n,start,tip,conf):
  a=path(start);b=path(tip);ix=0
  while ix<min(len(a),len(b)) and a[ix]==b[ix]:ix+=1
  removed=a[ix:][::-1];added=b[ix:][:batch_limit]
  original_added=added.copy()
  if conf is not None and conf>0:
   while added and max(0,int(headers[tip]['blueScore'])-int(headers[added[-1]]['blueScore']))<=conf:added.pop()
  # Exact original accumulated merged-block budget. At NONE, original
  # optional header hash is present and all accepted transaction projections
  # are empty according to RpcOptionalTransaction::is_empty; omitted.
  if any(r<213 or r>222 for r in added):
   return request(n,ids[start],conf=conf),error(n,'getVirtualChainFromBlockV2Response','archive v2 added path outside bounded acceptance coverage'),dict(start=start,tip=tip,minConfirmation=conf,removed=removed,added=[],untrimmed=original_added,groups=0,scope_refusal=True)
  count=0;retained=[]
  for r in added:
   assert 213<=r<=222
   f=frames[r]['window'];assert f['blues']==f['ordered_mergeset'] and not f['reds']
   count+=len(f['ordered_mergeset'])
   if count>batch_limit:break
   retained.append(r)
  txt=' '.join(f'removedChainBlockHashes:"{ids[r]}"'for r in removed)+' '+' '.join(f'addedChainBlockHashes:"{ids[r]}"'for r in retained)
  txt+=' '+' '.join(f'chainBlockAcceptedTransactions {{chainBlockHeader {{hash:"{ids[r]}"}}}}'for r in retained)
  ans=proto('KaspadResponse',f'id:{n} getVirtualChainFromBlockV2Response {{{txt}}}')
  return request(n,ids[start],conf=conf),ans,dict(start=start,tip=tip,minConfirmation=conf,removed=removed,added=retained,untrimmed=original_added,groups=len(retained))
 def color_case(n,row,tip):
  _,_,rc=reward_expected(n,row,tip);h=ids[row]
  req=proto('KaspadRequest',f'id:{n} getCurrentBlockColorRequest {{hash:"{h}"}}')
  ans=error(n,'getCurrentBlockColorResponse',f"Block {h} doesn't have any merger block.") if rc['color']=='UNKNOWN' else proto('KaspadResponse',f'id:{n} getCurrentBlockColorResponse {{blue:{str(rc["color"]=="BLUE").lower()}}}')
  return req,ans
 f=root/'node-rpc-genesis-parity/FIXTURES.json'
 row=next(x for x in (dispatch/'CURRENT-SOURCE-SHA256.txt').read_text().splitlines() if x.endswith('node-rpc-genesis-parity/FIXTURES.json'));fix=json.loads(pin(f,row.split()[0]))
 current=[(bytes.fromhex(x['request']),bytes.fromhex(x['response']))for x in fix['pairs']]
 base.mkdir();req_path=base.parent/'request.grpc';checks=[];results=[];calls=0
 files=['qualified.idx','active.cp','active.wal']
 def snap():return {n:(base/n).read_bytes()for n in files if (base/n).exists()}
 def write(mode):
  nonlocal calls
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(v)for n,v in snap().items()}))
 def batch(name,path,pairs,err=None):
  nonlocal calls
  raw=b''.join(fr(a)for a,_ in pairs);before=snap();req_path.write_bytes(raw)
  p=S.run([str(exe),path,str(req_path)],cwd=base,capture_output=True,timeout=120);calls+=1
  assert snap()==before,name
  if err:
   assert p.returncode==2 and not p.stdout and p.stderr.decode().strip()==err,(name,p.returncode,p.stdout[:80],p.stderr)
   checks.append(dict(case=name,path=path,request_sha=sha(raw),refusal=err,files_unchanged=True));return
  ans=b''.join(fr(x)for _,x in pairs)
  assert p.returncode==0 and not p.stderr and p.stdout==ans,(name,p.returncode,p.stderr,sha(p.stdout),sha(ans))
  responses=unframe(p.stdout);assert len(responses)==len(pairs)
  for b in responses:roundtrip(b)
  checks.append(dict(case=name,path=path,request_sha=sha(raw),response_sha=sha(p.stdout),messages=len(responses),response_bytes=len(p.stdout),official_roundtrip=True,files_unchanged=True))
 for j,mode in enumerate(('init','advance','sibling')):
  write(mode);g=original['generations'][j];tip=g['view']['row'];scope=PREFIX+g['view']['readIdentity']
  # Genuine selected/nonselected/sibling paths under each cold view;
  # explicit zero differs from omitted verbosity, not from absent confirm.
  for k,conf in enumerate((None,0,1,5,6,(1<<64)-1)):
   pairs=[]
   for start in range(213,223):
    req,ans,receipt=case(1000+j*100+k*10+start-213,start,tip,conf);pairs.append((req,ans));results.append(receipt)
   batch(f'original v2 NONE paths at tip {tip}, confirmation {conf}',scope,pairs)
  batch('current v2 method unsupported no partial reply',CURRENT,[current[0],(pairs[0][0],None)],err='unsupported')
  batch('current exact parity retained',CURRENT,current)
  batch('prior reward and color retained',scope,[color_case(1800,220,tip),reward_expected(1801,220,tip)[:2],color_case(1802,213,tip),reward_expected(1803,213,tip)[:2]])
  if j:batch('stale prior archive identity refusal',PREFIX+original['generations'][j-1]['view']['readIdentity'],[pairs[0]],err='stale archive identity')
 g=original['generations'][-1];scope=PREFIX+g['view']['readIdentity']
 controls=[]
 for k,level in enumerate((None,'LOW','HIGH','FULL')):
  n=1900+k;controls.append((request(n,ids[220],level),error(n,'getVirtualChainFromBlockV2Response','archive v2 supports explicit NONE verbosity only')))
 controls.extend([(request(1910,ids[212]),error(1910,'getVirtualChainFromBlockV2Response','archive v2 start outside bounded acceptance coverage')),
    (request(1911,'ff'*32),error(1911,'getVirtualChainFromBlockV2Response','block not found in bounded archive'))])
 batch('default/richer verbosity, prior row and unknown hash refuse precisely',scope,controls)
 invalid=proto('KaspadRequest','id:1920 getVirtualChainFromBlockV2Request {startHash:"bad" dataVerbosityLevel:NONE}')
 batch('malformed v2 after valid case refuses no partial output',scope,[(request(1921,ids[220]),None),(invalid,None)],err='malformed request')
 # Present explicit NONE (wire zero) is not missing or ignored. Opposite
 # equal-root siblings have one remove+one add at no min; trim removes add
 # only and does not manufacture an optional header group.
 for tip,start in ((222,221),(221,222)):
  no=next(x for x in results if x['start']==start and x['tip']==tip and x['minConfirmation'] is None)
  zero=next(x for x in results if x['start']==start and x['tip']==tip and x['minConfirmation']==0)
  pos=next(x for x in results if x['start']==start and x['tip']==tip and x['minConfirmation']==1)
  assert no['removed']==zero['removed']==pos['removed']==[start] and no['added']==zero['added']==[tip] and pos['added']==[]
 valid=[x for x in results if not x.get('scope_refusal')];trim=sum(x['added']!=x['untrimmed']for x in valid);removed=sum(len(x['removed'])for x in valid);groups=sum(x['groups']for x in valid)
 assert trim>0 and removed>0 and groups>0
 return dict(scope='official GetVirtualChainFromBlockV2 explicit NONE qualified historical rows213–222 only, read-only, no virtual/current authority',
   actual_native_processes=calls,exact_chain_v2_responses=len(valid),exact_out_of_coverage_path_refusals=len(results)-len(valid),exact_added_optional_header_groups=groups,exact_removed_hashes=removed,
   trimmed_cases=trim,accepted_transaction_projections=0,original_batch_limit=batch_limit,current_refusals=3,existing_current_parity_replies=42,
   existing_reward_and_color_exact_replies=12,read_only_disk_mutations=0,chain_receipts=results,checks=checks)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('exe','writer','out','blood-port','rust','prior','query','rpc','dispatch','reward','color'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--outer',required=True);a=p.parse_args()
 result=run(*(getattr(a,n).resolve() for n in ('exe','writer','out','blood_port','rust','prior','query','rpc','dispatch','reward','color')),a.outer)
 (a.out.parent/'chain-v2-receipt.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('PASS',result['actual_native_processes'],'processes',result['exact_chain_v2_responses'],'original v2 paths',result['exact_added_optional_header_groups'],'header groups',result['trimmed_cases'],'confirmation-trimmed')
