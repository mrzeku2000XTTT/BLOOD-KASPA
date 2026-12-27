"""Future isolated *actual* subprocess oracle for the smallest corrected archive front.
Original expected chain/reward/color projections preserved verbatim from the
independently verified prior script, with the existing block/chain-v1 oracle.
No build, materialization or actual process invocation in the source-only review.
No listener, no Net, no daemon startup, no current route, no testnet authority.
Requires fresh explicitly provided workspace/executable and isolated namespace.
Never deletes any files or invokes a compiler.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,os,runpy,stat,struct,subprocess as S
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
def run(exe,writer,out,root,rust,prior,query,rpc,dispatch,reward,color,chain,footprint,driver_stage,exe_sha,outer,combined_manifest=None):
 assert os.readlink('/proc/self/ns/net')!=outer
 assert not out.exists() and out.parent.is_dir()
 for q in (driver_stage,root,rust,prior,query,rpc,dispatch,reward,color,chain,footprint):
  assert out!=q and out not in q.parents and q not in out.parents, (out,q)
 assert out not in exe.parents and out not in writer.parents and exe!=writer
 assert not exe.is_symlink() and not writer.is_symlink() and exe.is_file() and writer.is_file()
 assert len(exe_sha)==64 and exe_sha==sha(exe.read_bytes()) and exe_sha!=OLD_CHAIN_EXE
 assert sha(writer.read_bytes())==WRITER_SHA
 verify_inputs(chain,footprint,prior,query,rpc,dispatch,reward)
 stage_count,stage_bytes=verify_driver_stage(footprint,driver_stage,combined_manifest)
 assert (stage_count,stage_bytes)==((475,9170596) if combined_manifest else (210,1828764))
 assert S.check_output(['git','-C',str(rust),'rev-parse','HEAD']).decode().strip()==REFERENCE
 for p,ledger in ((rust,'RUST-SOURCE-SHA256.txt'),(color,'COLOR-PRIOR-SHA256.txt')):
  for line in (chain/ledger).read_text().splitlines():
   h,n=line.split('  ');pin(p/n,h)
 original,proto,roundtrip,error,rrequest,reward_expected,ids=runpy.run_path(str(reward/'verify_reward_rpc.py'))['oracle'](root,rust,prior,query,rpc)
 original2,_,_,block_case,chain_case,_=runpy.run_path(str(rpc/'verify_rpc.py'))['oracle'](root,rust,prior,query)
 assert original2==original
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
 # Fresh private fixture tree only; no existing path is reused or deleted.
 out.mkdir();base=out/'actual';base.mkdir();requests=out/'requests';requests.mkdir()
 checks=[];results=[];calls=0;file_seq=0;scope_refusals=0;v1_count=0;block_count=0;extra_typed=0
 files=['qualified.idx','active.cp','active.wal']
 def snapshot():
  # Whole bounded private run tree, including every copied fixture, generated
  # request, directory, FIFO and symlink. Never open a symlink or FIFO.
  got={}
  for p in sorted(out.rglob('*')):
   n=str(p.relative_to(out));s=p.lstat();m=stat.S_IMODE(s.st_mode)
   if stat.S_ISREG(s.st_mode):got[n]=('regular',m,s.st_size,s.st_mtime_ns,sha(p.read_bytes()))
   elif stat.S_ISLNK(s.st_mode):got[n]=('symlink',m,os.readlink(p))
   elif stat.S_ISFIFO(s.st_mode):got[n]=('fifo',m)
   elif stat.S_ISDIR(s.st_mode):got[n]=('directory',m)
   else:raise AssertionError(('unexpected private object',n))
  return got
 def request_file(raw):
  nonlocal file_seq
  file_seq+=1;p=requests/f'{file_seq:04d}.grpc'
  with p.open('xb') as f:f.write(raw)
  return p
 def writer_snapshot():
  assert {p.name for p in base.iterdir()}==set(files)
  return {n:sha((base/n).read_bytes()) for n in files}
 def write(mode):
  nonlocal calls
  before={n:v for n,v in snapshot().items() if not n.startswith('actual/')}
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr,(mode,p.returncode,p.stderr)
  assert {n:v for n,v in snapshot().items() if not n.startswith('actual/')}==before
  assert writer_snapshot()==WRITER_STATES[mode],mode
  checks.append(dict(case='separate exact pinned fixture writer '+mode,files=writer_snapshot()))
 def same_tree_call(name,args,raw=None,expected=None,err=None,reply_count=None):
  nonlocal calls
  before=snapshot();p=S.run([str(exe),*map(str,args)],cwd=out,capture_output=True,timeout=120);calls+=1
  assert snapshot()==before,('driver changed private tree',name)
  row=dict(case=name,files_unchanged=True,request_sha=None if raw is None else sha(raw))
  if err is not None:
   assert p.returncode==2 and p.stdout==b'' and p.stderr.decode().strip()==err,(name,p.returncode,p.stdout[:80],p.stderr)
   row.update(refusal=err,stdout_bytes=0)
  else:
   assert expected is not None and p.returncode==0 and not p.stderr and p.stdout==expected,(name,p.returncode,p.stderr,sha(p.stdout),sha(expected))
   responses=unframe(p.stdout);assert len(responses)==reply_count
   for b in responses:roundtrip(b)
   row.update(response_sha=sha(p.stdout),messages=len(responses),response_bytes=len(p.stdout),official_roundtrip=True)
  checks.append(row)
 def cmd(directory,pin_value,path):
  return [ACTION,str(directory),pin_value,str(path),MARKER]
 def batch(name,scope,pairs,err=None,directory=None):
  # Current RPC route can never pass the raw archive pin parser. No current
  # parity claimed by this fixture-only driver.
  nonlocal scope_refusals
  raw=b''.join(fr(a) for a,_ in pairs);req_path=request_file(raw)
  if scope==CURRENT:
   assert err=='archive read identity';pin_value=CURRENT;scope_refusals+=1
  else:
   assert scope.startswith(PREFIX);pin_value=scope[len(PREFIX):]
  expected=None if err is not None else b''.join(fr(b) for _,b in pairs)
  same_tree_call(name,cmd(base if directory is None else directory,pin_value,req_path),raw,expected,err,len(pairs))
 for j,mode in enumerate(('init','advance','sibling')):
  write(mode);g=original['generations'][j];tip=g['view']['row'];scope=PREFIX+g['view']['readIdentity']
  # Exact inherited V2 oracle: path, strict > positive confirmation, actual
  # acceptance-coverage refusal and NONE optional-header-only projection.
  for k,conf in enumerate((None,0,1,5,6,(1<<64)-1)):
   pairs=[]
   for start in range(213,223):
    req,ans,rece=case(1000+j*100+k*10+start-213,start,tip,conf);pairs.append((req,ans));results.append(rece)
   batch(f'original v2 NONE paths at tip {tip}, confirmation {conf}',scope,pairs)
  batch('current v2 request and current route explicitly refused',CURRENT,[current[0],(pairs[0][0],None)],err='archive read identity')
  batch('current exact parity request corpus explicitly refused',CURRENT,current,err='archive read identity')
  batch('prior reward and color retained',scope,[color_case(1800,220,tip),reward_expected(1801,220,tip)[:2],color_case(1802,213,tip),reward_expected(1803,213,tip)[:2]])
  # All existing archive methods tested through corrected front, not new owners.
  ps=[block_case(2100+j*50+i*2+flag,row,bool(flag)) for i,row in enumerate((220,221,222)) for flag in (0,1)]
  batch('official rebound archive GetBlock header and body cases',scope,ps);block_count+=len(ps)
  ps=[chain_case(2120+j*50+i,row,tip) for i,row in enumerate((220,221,222))]
  batch('official archive V1 reduced selected-chain deltas',scope,ps);v1_count+=len(ps)
  if j:batch('stale prior archive identity refusal',PREFIX+original['generations'][j-1]['view']['readIdentity'],[pairs[0]],err='stale archive identity')
 g=original['generations'][-1];scope=PREFIX+g['view']['readIdentity'];pin_value=g['view']['readIdentity']
 controls=[]
 for k,level in enumerate((None,'LOW','HIGH','FULL')):
  n=1900+k;controls.append((request(n,ids[220],level),error(n,'getVirtualChainFromBlockV2Response','archive v2 supports explicit NONE verbosity only')))
 controls.extend([(request(1910,ids[212]),error(1910,'getVirtualChainFromBlockV2Response','archive v2 start outside bounded acceptance coverage')),
    (request(1911,'ff'*32),error(1911,'getVirtualChainFromBlockV2Response','block not found in bounded archive'))])
 batch('default/richer verbosity, prior row and unknown hash refuse precisely',scope,controls);extra_typed+=len(controls)
 controls2=[block_case(3000,None),chain_case(3001,None,g['view']['row']),
  chain_case(3002,222,g['view']['row'],opt=True),chain_case(3003,222,g['view']['row'],conf=True)]
 batch('typed archived GetBlock/V1 unknown and missing acceptance confirmation authority',scope,controls2);extra_typed+=len(controls2)
 invalid=proto('KaspadRequest','id:1920 getVirtualChainFromBlockV2Request {startHash:"bad" dataVerbosityLevel:NONE}')
 batch('malformed v2 after valid case refuses no partial output',scope,[(request(1921,ids[220]),None),(invalid,None)],err='malformed request')
 # Equal-root siblings have different pins. At minConfirmation=1 the removed
 # sibling remains and the added sibling is trimmed, not fabricated.
 assert original['generations'][1]['view']['root']==g['view']['root']
 assert original['generations'][1]['view']['readIdentity']!=pin_value
 for tip,start in ((222,221),(221,222)):
  no=next(x for x in results if x['start']==start and x['tip']==tip and x['minConfirmation'] is None)
  zero=next(x for x in results if x['start']==start and x['tip']==tip and x['minConfirmation']==0)
  pos=next(x for x in results if x['start']==start and x['tip']==tip and x['minConfirmation']==1)
  assert no['removed']==zero['removed']==pos['removed']==[start] and no['added']==zero['added']==[tip] and pos['added']==[]
 # Explicit front-specific argument and file controls. Isolated fresh paths
 # only, and never enter a daemon startup or listener. All expected fatal
 # failures are exit 2, exact reason and zero stdout with all bytes unchanged.
 good=block_case(3100,221);valid=fr(good[0]);valid_resp=fr(good[1]);req_path=request_file(valid)
 front_start=len(checks)
 def refusal(name,args,why,raw=None):same_tree_call(name,args,raw=raw,err=why)
 if combined_manifest is None:
  refusal('no archive action',[],'archive command')
  refusal('unknown action',['--status'],'archive command')
 refusal('missing private archive directory',[ACTION],'private archive directory required')
 refusal('missing pin',[ACTION,str(base)],'archive read identity required')
 refusal('missing request file',[ACTION,str(base),pin_value],'request file required')
 refusal('missing explicit marker',cmd(base,pin_value,req_path)[:-1],'explicit --custom450-222-only required')
 refusal('wrong marker',cmd(base,pin_value,req_path)[:-1]+['--other-profile'],'explicit --custom450-222-only required')
 refusal('extra argument',cmd(base,pin_value,req_path)+['extra'],'explicit --custom450-222-only required')
 for label,bad in [('63 bytes',pin_value[:-1]),('65 bytes',pin_value+'0'),('uppercase',pin_value.upper()),('nonhex','g'+pin_value[1:]),('route not raw pin',scope),('empty','')]:
  assert bad!=pin_value
  refusal('invalid raw pin '+label,cmd(base,bad,req_path),'archive read identity')
 # A 64-character valid-format but wrong value must be stale, not repaired.
 bogus='0'*64;assert bogus not in [v['view']['readIdentity'] for v in original['generations']]
 refusal('well-formed wrong archive pin',cmd(base,bogus,req_path),'stale archive identity')
 for label,bad_dir in [('empty',''),('dot','.'),('non-normalized relative','./actual'),('parent segment','actual/../actual'),('double separator',str(out)+'//actual'),('trailing slash',str(base)+'/'),('backslash','actual\\x'),('oversized name','a'*2049)]:
  refusal('invalid private directory '+label,cmd(bad_dir,pin_value,req_path),'invalid archive directory')
 same_tree_call('normalized absolute directory',cmd(base,pin_value,req_path),valid,valid_resp,reply_count=1)
 same_tree_call('normalized relative directory',cmd('actual',pin_value,req_path),valid,valid_resp,reply_count=1)
 # Request file final symlink and FIFO never opened. A timeout is FAILURE.
 refusal('missing request path',cmd(base,pin_value,requests/'absent.grpc'),'request file refused')
 q=request_file(b'');refusal('zero request file',cmd(base,pin_value,q),'malformed request',b'')
 q=request_file(b'\0'*65617);refusal('aggregate exceeds bounded input',cmd(base,pin_value,q),'request file refused',b'\0'*65617)
 q=requests/'sym.grpc';q.symlink_to(req_path);refusal('request final symlink',cmd(base,pin_value,q),'request file refused')
 q=requests/'fifo.grpc';os.mkfifo(q);refusal('request FIFO',cmd(base,pin_value,q),'request file refused')
 q=request_file(fr(b'\0'*4097));refusal('4097-byte frame',cmd(base,pin_value,q),'malformed request',fr(b'\0'*4097))
 batch('duplicate request IDs',scope,[good,good],err='malformed request')
 # Use 17 different valid requests so count boundary, not duplicate ID, fails.
 ps=[block_case(3200+i,221,False) for i in range(17)]
 batch('17 distinct frames refuse without partial output',scope,ps,err='malformed request')
 batch('16 frames exact allowed boundary',scope,ps[:16])
 raw=valid+struct.pack('>BI',0,2)+b'\x08';q=request_file(raw);refusal('late truncated record refuses all output',cmd(base,pin_value,q),'malformed request',raw)
 raw=valid+struct.pack('>BI',1,1)+b'\x08';q=request_file(raw);refusal('late compressed record refused',cmd(base,pin_value,q),'malformed request',raw)
 raw=valid+fr(b'\x00');q=request_file(raw);refusal('late malformed protobuf no partial',cmd(base,pin_value,q),'malformed request',raw)
 batch('late current GetBlockDagInfo method on archive scope refuses all',scope,[good,(proto('KaspadRequest','id:3500 getBlockDagInfoRequest {}'),None)],err='unsupported')
 batch('late submit write method on archive scope refuses all',scope,[good,(proto('KaspadRequest','id:3501 submitBlockRequest {}'),None)],err='unsupported')
 # Separate copies for each type of bad immutable/fixed input. No deletion of
 # good fixture, no reading a symlink/FIFO, no path outside this run tree.
 for leaf in files:
  for kind in ('missing','symlink','fifo','corrupt'):
   d=out/(leaf.replace('.','-')+'-'+kind);d.mkdir()
   for n in files:
    p=d/n
    if n==leaf and kind=='missing':continue
    if n==leaf and kind=='symlink':p.symlink_to(base/n);continue
    if n==leaf and kind=='fifo':os.mkfifo(p);continue
    data=(base/n).read_bytes()
    if n==leaf and kind=='corrupt':data=bytes([data[0]^1])+data[1:]
    with p.open('xb') as fp:fp.write(data)
   refusal('bad archive '+leaf+' '+kind,cmd(d,pin_value,req_path),'archive read refused')
 assert writer_snapshot()==WRITER_STATES['sibling']
 valids=[x for x in results if not x.get('scope_refusal')];trim=sum(x['added']!=x['untrimmed']for x in valids);removed=sum(len(x['removed'])for x in valids);groups=sum(x['groups']for x in valids)
 assert (len(valids),len(results)-len(valids),groups,removed,trim)==(120,60,57,99,64)
 assert scope_refusals==6 and v1_count==9 and block_count==18 and extra_typed==10
 return dict(scope=('actual corrected combined daemon explicit private archive command only; configured listener not tested by this harness' if combined_manifest else 'corrected separate private archive command driver; no current listener/Net or current authority; not a combined daemon test'),
   candidate_executable_sha256=exe_sha,stage_file_count=stage_count,stage_sources_bytes=stage_bytes,
   compiler_invoked_by_this_harness=False,stage_input_hashes_verified=True,actual_native_processes=calls,
   exact_chain_v2_responses=len(valids),exact_out_of_coverage_path_refusals=len(results)-len(valids),exact_added_optional_header_groups=groups,
   exact_removed_hashes=removed,trimmed_cases=trim,accepted_transaction_projections=0,original_batch_limit=batch_limit,
   current_scope_refusals=scope_refusals,existing_current_parity_replies=0,existing_reward_and_color_exact_replies=12,
   existing_getblock_exact_replies=block_count,existing_chain_v1_exact_replies=v1_count,existing_extra_typed_error_replies=extra_typed,
   additional_front_controls=len(checks)-front_start,read_only_private_tree_mutations=0,chain_receipts=results,checks=checks,
   current_adoption=False,public_network=False)

ACTION='--offline-archive-fixture-rpc';MARKER='--custom450-222-only'
REFERENCE='2607c4629fe3eddad4e957247c6955358fc96e04'
WRITER_SHA='12e3d630002e455b11b1dfdbaa7bfd6d806cbcfc299f50f5633fe961197b6ccb'
OLD_CHAIN_EXE='0168d5bcfaa5def0fe0c50340ac5fda7e00160e94314e94416bf1684388ac239'
STAGE_PLAN_SHA='324896879e762c5d93a9ce1274944b94743f26d7fa54bd627f27bf9b5af92fc5'
CP='37ebb3135bef8c6a5576f63f271637b6ba833d9a541bde1cb6c4ce1fd9a37c92';CAT='d376449f88001bd0e7bb5958a9fc86beb2e8239f31d6e31d239b9ee09015a5ff'
WRITER_STATES={mode:{'qualified.idx':CAT,'active.cp':CP,'active.wal':wal} for mode,wal in (
 ('init','542f83781c4c2e805a428f222b3a8509fbdfa066abd55910bc5e7c14c9584b38'),
 ('advance','6266f9527c49498ecbac59bd6e6593dbdaf4737b9d555d7fbc4a05165023b6f4'),
 ('sibling','398de52f6b73e056fac32e0e35257af9ccb45e2b35c94bf2a10d2234abbd6267'))}
def verify_inputs(chain,footprint,prior,query,rpc,dispatch,reward):
 for dirpath,relative,expected in (
  (chain,'verify_chain_v2_rpc.py','5b5af09cc8149c3284d35501bd8e8453e34e79caf76912d2283eaf3c96a3d8c1'),
  (chain,'RUST-SOURCE-SHA256.txt','1150c80d994e97cd7dd69b54ec565d53b9e95edeed9422a6578d2c28e4b65c89'),
  (chain,'COLOR-PRIOR-SHA256.txt','70d1383663011a42cde8c8042a3d68828c0b61a668a14320bf6711d02fd06ee1'),
  (footprint,'proposal/SEGMENTATION.json',STAGE_PLAN_SHA),
  (prior,'oracle.json','953117d85cdbd031c49ebf82ad3bf052be188de83decae9db3774685eae594ea'),
  (query,'oracle.py','075ab719a6599247e80fe53a798af5f95b72a5694b9bf5b56746107290e727f2'),
  (rpc,'verify_rpc.py','c65806ecf26c9d06bda1d5fe9703a89690039f654feb7117fb59f356ec9b38ae'),
  (rpc,'RPC-SOURCE-SHA256.txt','bc53ba2ccc70c905227754b225bbf858235dd62e4caef5ebe24823583ef582f8'),
  (dispatch,'CURRENT-SOURCE-SHA256.txt','d1610d8421cfdcba5fa8bc1d6473d42f265c1915f172c96756cc1dcaaff76af5'),
  (reward,'verify_reward_rpc.py','b653fa1c8ebc6a2b61946d95e5f02f3d7feffcfccb4cb359ef0b5536bbcdfcbc'),
  (reward,'RUST-SOURCE-SHA256.txt','3a4ea18923ab4713cfca6e81fe65ed06241526caac8e06138ed4e9f5fa7f2497')):
  pin(dirpath/relative,expected)
def verify_driver_stage(footprint,stage,combined_manifest=None):
 j=json.loads(pin(footprint/'proposal/SEGMENTATION.json',STAGE_PLAN_SHA));want=j['archive_driver_src_hashes']
 assert len(want)==210 and j['archive_driver_transitive_packages']==65
 if combined_manifest is not None:
  raw=pin(combined_manifest,'2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab')
  want={n:h for h,n in (line.split('  ',1) for line in raw.decode().splitlines())};assert len(want)==475
 found={}
 total=0
 for f in stage.rglob('*'):
  r=f.relative_to(stage)
  if '.blood' in r.parts:continue
  if f.is_symlink():raise AssertionError(('symlink in candidate stage',r))
  if f.is_file() and (f.suffix=='.blood' or f.name=='LICENSE'):
   data=f.read_bytes();found[str(r)]=sha(data);total+=len(data)
 assert found==want and total==(9170596 if combined_manifest else 1828764)
 if combined_manifest is not None:
  assert 'native-node/entry.blood' in found and 'archive-fixture-front/command.blood' in found
  return len(found),total
 # Exact two entry/workspace projections; no full native-node or HTTP/TLS
 # package, only prior closed archive dependency list.
 assert 'archive-fixture-front/driver_test_entry.blood' in found
 assert not any(n.split('/')[0] in ('native-node','http','tls','grpc-net','native-acquire') for n in found)
 return len(found),total
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('exe','writer','out','blood-port','rust','prior','query','rpc','dispatch','reward','color','chain','footprint','driver-stage'):
  p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--combined-source-manifest',type=Path,help='Optional exact corrected 475-file full daemon manifest; tests explicit offline action only');p.add_argument('--expected-exe-sha256',required=True);p.add_argument('--outer',required=True);a=p.parse_args()
 assert not a.out.exists() and not a.out.is_symlink() and not a.exe.is_symlink() and not a.writer.is_symlink()
 result=run(*(getattr(a,n).resolve() for n in ('exe','writer','out','blood_port','rust','prior','query','rpc','dispatch','reward','color','chain','footprint','driver_stage')),a.expected_exe_sha256,a.outer,a.combined_source_manifest)
 with (a.out/'archive-front-driver-receipt.json').open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.write('\n')
 print('PASS',result['actual_native_processes'],'isolated native processes;',result['exact_chain_v2_responses'],'exact v2 paths and',result['current_scope_refusals'],'current scope refusals; no current parity claimed')
