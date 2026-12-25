from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,os,shutil,subprocess,tempfile,time,zlib
H=lambda b:hashlib.sha256(b).digest();sha=lambda b:H(b).hex();le=lambda n,w=8:int(n).to_bytes(w,'little');blob=lambda b:le(len(b))+b;pid=lambda xs:le(len(xs))+b''.join(xs)
def load(name,p,pin):
 assert sha(p.read_bytes())==pin,p
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def tree(d):return {p.name:sha(p.read_bytes())for p in d.glob('node-*')if p.is_file()}
def packets():
 row=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split();return tuple(map(int,(row[0],row[1],row[8],row[9])))
def state_scope(d):
 q=(d/'node-lifecycle').read_bytes();assert len(q)==388 and q[:8]==b'KBNODE01' and q[9]==1 and q[178]==1 and H(q[:356])==q[356:]
 g,root,cap,image,proof=(q[a:b]for a,b in ((18,50),(50,82),(82,114),(114,146),(146,178)))
 generation,cat,source=(q[a:b]for a,b in ((187,219),(219,251),(251,283)))
 assert q[179:187] and generation==(d/'node-sync-active').read_bytes()[8:40] and H((d/'node-catalog-active.manifest').read_bytes())==cat
 lp=H(b'KBRORLC1'+g+cap+image+root+g+b'\x01'+le(len(proof))+proof)
 scope=H(b'KBRORSC1'+b'\x01'+generation+source+cat+H(q)+lp)
 local=b''.join(blob(x)for x in (g,cap,image,root,g,proof))+le(1)+b'\x01'
 return dict(g=g,gen=generation,cat=cat,source=source,life=H(q),local=local,lp=lp,scope=scope,rev=int.from_bytes(q[179:187],'little'))
def nested(obs):return b'KBNRLY01'+le(5,2)+b''.join(bytes([1-i%2])+le(len(x),4)+x for i,x in enumerate(obs['frames']))
def bundle(groups):return b'KBNDEP01'+le(len(groups),2)+b''.join(le(len(group),2)+b''.join(le(len(nested(o)),4)+nested(o)for o in group)for group in groups)
def bfs(s,group):
 t=group[0];pool={o['id']:o for o in group[1:]};q=list(t['parents']);seen=set(q);roots=[];anc=[];known=[]
 assert len(pool)==len(group)-1 and t['id']not in pool
 for x in q:
  if x in pool:
   anc.append(x)
   for y in pool[x]['parents']:
    if y not in seen:seen.add(y);q.append(y)
  elif x==s['g']:known.append(x)
  else:roots.append(x)
 def row(o):return blob(o['id'])+le(len(o['parents']))+b''.join(blob(x)for x in o['parents'])+le(0)+le(5)+le(5)+b''.join(bytes([1-i%2])+le(i)+blob(x)for i,x in enumerate(o['frames']))
 roster=H(b'KBRDEP01'+s['local']+row(t)+le(len(group)-1)+b''.join(row(o)for o in group[1:]))
 pin=H(b'KBRORRV1'+s['scope']+t['id']+roster+pid(roots)+pid(anc))
 return dict(target=t['id'],pool=[o['id']for o in group[1:]],roster=roster,roots=roots,anc=anc,visited=q,known=known,pin=pin)
def oracle(s,reviews,codec):
 active=[];seen=[];expired=0;now=10;chain=H(b'KBRORIN1'+s['scope']+le(now));steps=[]
 def marker():
  d=b'KBRORST1'+b'\x01'+s['gen']+s['source']+s['cat']+s['life']+s['lp']+s['scope']+chain+le(now)+le(expired)+pid(seen)+le(len(active))
  for r,t,u in active:d+=r['target']+r['roster']+r['pin']+le(t)+le(u)+pid(r['roots'])+pid(r['anc'])
  return [(b'\x1c\x01',d)]
 rr=marker();base=codec['snapshot'](rr,0);wal=codec['wal_header'](base,0)
 def update(which,at,review=None):
  nonlocal active,seen,expired,now,chain,rr,wal
  old=rr;now=at
  if which==1:
   chain=H(b'KBRORCH1'+chain+b'\x01'+le(now)+le(1)+review['pin']);active.append((review,now,now+120000));seen.append(review['pin'])
  else:
   gone=[r['pin']for r,t,u in active if u<=now];assert len(gone)==1
   active=[(r,t,u)for r,t,u in active if u>now];expired+=len(gone);chain=H(b'KBRORCH1'+chain+b'\x02'+le(now)+pid(gone))
  rr=marker();wal+=codec['frame'](old,rr,len(steps));image=codec['snapshot'](rr,len(steps)+1)
  steps.append(dict(scope=s['scope'].hex(),revision=len(steps)+1,activeIds=[r['target'].hex()for r,t,u in active],activeRosters=[r['roster'].hex()for r,t,u in active],expired=expired,seen=len(seen),clockMs=now,basePin=sha(base),walPin=sha(wal),imagePin=sha(image)))
 for i,r in enumerate(reviews):update(1,100+i*100,r)
 for i in range(len(reviews)):update(2,120100+i*100)
 assert not active and expired==len(seen)==len(reviews)
 return base,wal,steps
def run(a):
 P=a.source/'blood-port';os.environ['BLOOD_RESTORED_PORT_ROOT']=str(P)
 b=load('body_oracle',a.oracle,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71')
 iso=load('isolation',P/'peer-rust-reference-loopback/isolation.py','7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c');assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 a.work.mkdir();home=a.work/'home';home.mkdir();env=iso.isolated_env(home)
 oldtree=tree(a.older);latesttree=tree(a.latest)
 orig=json.loads((P/'tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files'];assert latesttree==orig and len(oldtree)==29
 marks={'node-sync-active':'2205bd07618caf830be10cc543ed11d53f7dd845b0e5bf108b6f83b479caee7a','node-catalog-active.manifest':'b9f9b5d1b6c87b9960d9999b0cd70faf648434aa97beaba98d949c5185a128f4','node-lifecycle':'a57f347556583743092537cdf40411551c622341025e61a34dab920b44800966','node-sync-intent':'6cf55263e0ca1f16804d41cbac610110984b2b7eefd3db2f0f0af7a0cfbd1618'}
 assert all(oldtree[k]==v for k,v in marks.items())and all(orig[k]==v for k,v in oldtree.items()if k not in marks)
 roster=a.latest/'split/consumer/expanded24.roster';rp=sha(roster.read_bytes());assert rp=='77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534';look='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
 heads,bodies,meta=b.sources();rows={};h=b.h
 for i in (16,17,18,19,20,21,22,23,36):
  x=heads[i]['header'];r=bodies[i];id=bytes.fromhex(heads[i]['id']);canon=h.canonical(x)[0];assert b.b2(canon,b'BlockHash')==id and r['id']==id.hex()
  pre=list(map(bytes.fromhex,r['preimages']));tx=[b.parse_tx(p)for p in pre];full=[b.b2(p,b'TransactionHash')for p in pre];ids=[b.txid(t)for t in tx];root=b.merkle(full)
  assert root.hex()==x['hashMerkleRoot'] and [z.hex()for z in full]==r['full_hashes'] and [z.hex()for z in ids]==r['transaction_ids']
  raw=b'KBNBODY1'+le(len(pre),2)+b''.join(le(len(p),4)+p for p in pre);digest=H(b'BTN10BODY1'+id+le(len(pre))+b''.join(blob(p)for p in pre));rows[i]=dict(id=id,parents=list(map(bytes.fromhex,x['parents'][0]['parentHashes'])),header=h.headertext(x),body=' '.join('transactions { '+b.txtext(t)+' }'for t in tx),root=root,digest=digest,bodyfile=raw)
 assert sha(rows[18]['bodyfile'])=='469a9c820c5ca03605a55ffb8ac7210f6cc5632e4fff3e8d2a483802e63056aa' and rows[18]['digest'].hex()=='d1299d9459d8419d77b840e53e7d9fdbec05f727f02f6f26c18dc1cc64c91fa5'
 assert sha(rows[20]['bodyfile'])=='60b449dfc9fd957c996a0f8e472ed80f976e381e21f5aa94a1b7650151606a08' and rows[20]['digest'].hex()=='7c8f731defd06017f3e5c7a73a22f32983237534f1f223bff993bb448a2cbe8c'
 proto=a.source/'protocol/p2p/proto/messages.proto';assert sha(proto.read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
 def envmsg(name,text='',req=0,resp=0):return subprocess.check_output([a.protoc,'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=(f'{name} {{ {text} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')).encode())
 def obs(i,claim_genesis=False,wrong_body=None,route=None):
  x=rows[i];route=600+i if route is None else route;g=state_scope(a.latest)['g'];ids=[x['id']]+x['parents']+([g]if claim_genesis else [])
  frames=[envmsg('invRelayBlock',h.htext('hash',x['id'])),envmsg('requestRelayBlocks',h.htext('hashes',x['id']),req=route),envmsg('block','header { '+x['header']+' } '+rows[wrong_body if wrong_body is not None else i]['body'],resp=route),envmsg('requestBlockLocator',h.htext('highHash',x['id'])+' limit:9',req=route),envmsg('blockLocator',' '.join(h.htext('hashes',j)for j in ids),resp=route)]
  return dict(id=x['id'],parents=x['parents'],frames=frames)
 ob={i:obs(i)for i in rows}
 # Existing independently measured physical journal codec only, no imported generator side effects.
 codec_path=P/'next-tn10-ibd-batch-staging/verify_archive.py';raw=codec_path.read_bytes();assert sha(raw)=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f'
 names={'h','le','crc','row','snapshot','wal_header','frame'};nodes=[n for n in ast.parse(raw.decode()).body if isinstance(n,ast.FunctionDef)and n.name in names];assert {n.name for n in nodes}==names
 codec={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),'prior exact journal oracle','exec'),codec)
 calls=[]
 def invoke(state,*args):
  before=packets();t=time.monotonic();p=subprocess.run([str(a.node),'--offline-acquire',str(state/'node'),str(roster),rp,*map(str,args)],cwd=state,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=120)
  assert packets()==before;check();assert tree(a.latest)==latesttree and tree(a.older)==oldtree
  return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'elapsed_ms':round((time.monotonic()-t)*1000)}
 def copy(source,dest):
  dest.mkdir()
  for p in source.glob('node-*'):
   if p.is_file():shutil.copyfile(p,dest/p.name)
  assert tree(dest)==tree(source);return dest
 def offer(state,i):
  f=a.work/f'body{i}.bin';f.write_bytes(rows[i]['bodyfile']);r=invoke(state,'batch-body',look,rows[i]['id'].hex(),f,sha(f.read_bytes()));assert r['exit']==0,r
  q=json.loads(r['stdout']);n=q['native'];p=n['progress'];assert p['visibleHeaders']==24 and not any(n[k]for k in ('synced','networkStarted','currentAdmissionAllowed','currentActiveUtxo'))
  st=state_scope(state);assert st['source'].hex()==look and p['generationDigest']==st['gen'].hex() and p['catalogDigest']==st['cat'].hex()
  calls.append(dict(state=state.name,row=i,bodyfilePin=sha(f.read_bytes()),isolatedDigest=rows[i]['digest'].hex(),receipt=q,scope=st['scope'].hex()))
  return p
 A=copy(a.latest,a.work/'copy-A');B=copy(a.latest,a.work/'copy-B')
 for state,order in [(A,[18,20]),(B,[20,18])]:
  for j,i in enumerate(order):
   p=offer(state,i);assert p['generationRevision']==8+j and p['isolatedBodies']==7+j
  current=tree(state)
  for i in (17,18,19,20,23):
   r=invoke(state,'candidate-review',rows[i]['id'].hex());assert r['exit']==0,r;q=json.loads(r['stdout']);assert q['body']['isolationPassed']and q['body']['bodyDigest']==rows[i]['digest'].hex() and not q['admissionAllowed']and not q['synced']
   assert tree(state)==current
 assert state_scope(A)['gen']!=state_scope(B)['gen'] and state_scope(A)['scope']!=state_scope(B)['scope']
 expected_states={a.latest:latesttree,a.older:oldtree,A:tree(A),B:tree(B)}
 cases=[];ids={i:x['id'].hex()for i,x in rows.items()};initial_packets=packets()
 def unchanged():
  for p,t in expected_states.items():assert tree(p)==t,(p,'node state changed')
  assert packets()==initial_packets
  check()
  assert not [p for p in home.rglob('*')if p.is_file()]
 def pairtree(pair):
  if pair is None:return {}
  return {p.name:p.read_bytes()for p in pair.iterdir()}if pair.is_dir()else {}
 rf=('poolMembershipAuthenticated','independentMissingParentsAuthenticated','rootsRequestAllowed','consensusRetryAllowed','orphanInsertAllowed')
 df=('actualPoolWritten','rootsRequestAllowed','consensusRetryAllowed','currentAdmissionAllowed','synced')
 tf=('currentMissingBodyIndexAuthenticated','currentCompleteAllowed','stateImportAllowed','synced','actualPoolWritten','rootsRequestAllowed','consensusRetryAllowed','orphanInsertAllowed','stateWritten','publicNetworkStarted','currentAdmissionAllowed')
 def case(name,state,groups,ok=True,*,raw=None,mode=None,pair=None,wrongpin=False,extra=None):
  prevpair=pairtree(pair)
  if raw is None:raw=bundle(groups)
  f=a.work/(name+'.bin');f.write_bytes(raw);pin=sha(raw)
  args=['offline-relay-dependency-review',look,f,pin if not wrongpin else '00'*32]
  if mode:args += [mode,pair,'--diagnostic-pair-only']
  if extra:args += extra
  rc=invoke(state,*args)
  if not ok:
   assert rc['exit']==2 and not rc['stdout'],(name,rc)
   assert pairtree(pair)==prevpair,(name,'negative changed pair')
   cases.append({'name':name,'exit':rc['exit'],'bundlePin':pin,'stderr':rc['stderr'].strip(),'negativePairUnchanged':True})
   unchanged();print('PASS',name,'refused',flush=True);return None
  assert rc['exit']==0 and rc['stdout'],(name,rc)
  r=json.loads(rc['stdout']);s=state_scope(state)
  assert r['event']=='offline-relay-dependency-review' and r['network']=='kaspa-testnet-10' and r['protocol']==11
  assert r['wireBundlePin']==pin and r['groupCount']==len(groups)
  for k,v in dict(generation=s['gen'].hex(),sourcePin=s['source'].hex(),catalog=s['cat'].hex(),lifecycleDigest=s['life'].hex()).items():assert r[k]==v,(name,k,r[k],v)
  assert all(r[k]is False for k in tf),(name,'authority flags')
  assert all(r[k]is True for k in ('declaredReplayClockOnly','duplicateStageRefusedWithoutMutation','prematureExpiryRefusedWithoutMutation','postTransferAuthorityRechecked'))
  assert r['diagnosticPairWritten'] is (mode=='retain') and r['diagnosticPairRecovered'] is (mode in ('retain','recover'))
  expected=[bfs(s,g)for g in groups]
  for got,want in zip(r['rootReviews'],expected):
   exp=dict(target=want['target'].hex(),poolIds=[x.hex()for x in want['pool']],rosterDigest=want['roster'].hex(),missingRoots=[x.hex()for x in want['roots']],candidateAncestors=[x.hex()for x in want['anc']],visited=[x.hex()for x in want['visited']],authenticatedLocalBodies=[x.hex()for x in want['known']])
   for k,v in exp.items():assert got[k]==v,(name,k,got[k],v)
   assert all(got[k]is False for k in rf)
  assert len(r['rootReviews'])==len(expected)
  snap,wal,steps=oracle(s,expected,codec);stage=steps[:len(groups)];expiry=steps[len(groups):];final=steps[-1]
  for gotseq,wantseq in ((r['stageReceipts'],stage),(r['expiryReceipts'],expiry),([r['finalRetentionReceipt']],[final])):
   assert len(gotseq)==len(wantseq)
   for got,want in zip(gotseq,wantseq):
    for k,v in want.items():assert got[k]==v,(name,k,got[k],v)
    assert got['diagnosticOnly'] is True and all(got[k]is False for k in df)
  if mode:assert pairtree(pair)=={'relay-diagnostic.snap':snap,'relay-diagnostic.wal':wal},(name,'exact physical pair mismatch')
  cases.append({'name':name,'exit':0,'bundlePin':pin,'receipt':r,'physicalPairExact':bool(mode)})
  unchanged();print('PASS',name,'exact independent root and physical journal arithmetic',flush=True);return r
 G=lambda *indices:[ob[i]for i in indices]
 p19=case('baseline-parent-chain',a.latest,[G(19,17)])
 assert p19['rootReviews'][0]['missingRoots']==[ids[16]]
 p23=case('baseline-irrelevant-pool',a.latest,[G(23,17)])
 assert p23['rootReviews'][0]['missingRoots']==[ids[22]]
 bare=case('augmented-no-pool',A,[G(20)])
 assert bare['rootReviews'][0]['missingRoots']==[ids[18],ids[19]]
 one=case('augmented-left-pool',A,[G(20,18)])
 assert one['rootReviews'][0]['missingRoots']==[ids[19],ids[17]]
 one2=case('augmented-right-pool',A,[G(20,19)])
 assert one2['rootReviews'][0]['missingRoots']==[ids[18],ids[17]]
 siblings=case('augmented-shared-root-dedup',A,[G(20,18,19)])
 rv=siblings['rootReviews'][0]
 assert rv['missingRoots']==[ids[17]] and rv['candidateAncestors']==[ids[18],ids[19]] and rv['visited']==[ids[18],ids[19],ids[17]]
 rev=case('augmented-reordered-pool',A,[G(20,19,18)])
 assert rev['rootReviews'][0]['missingRoots']==rv['missingRoots'] and rev['rootReviews'][0]['rosterDigest']!=rv['rosterDigest']
 deeper=case('augmented-expanded-shared-root',A,[G(20,18,19,17)])
 assert deeper['rootReviews'][0]['missingRoots']==[ids[16]] and deeper['rootReviews'][0]['visited']==[ids[18],ids[19],ids[17],ids[16]]
 irrelevant=case('augmented-unreachable-pool',A,[G(20,18,19,17,23)])
 assert irrelevant['rootReviews'][0]['missingRoots']==[ids[16]] and irrelevant['rootReviews'][0]['visited']==deeper['rootReviews'][0]['visited']
 multi=[G(20,18,19),G(23,17)]
 m=case('augmented-two-groups',A,multi)
 assert [x['clockMs']for x in m['stageReceipts']]==[100,200] and [x['clockMs']for x in m['expiryReceipts']]==[120100,120200]
 assert m['stageReceipts'][1]['activeIds']==[ids[20],ids[23]] and m['expiryReceipts'][0]['activeIds']==[ids[23]] and m['finalRetentionReceipt']['activeIds']==[]
 other=case('other-generation-same-archive',B,multi)
 assert other['rootReviews']==m['rootReviews'] and other['finalRetentionReceipt']['scope']!=m['finalRetentionReceipt']['scope']
 case('baseline-missing-durable-target',a.latest,[G(20)],False)
 case('baseline-missing-durable-pool',a.latest,[G(19,18)],False)
 case('outside-active-source',A,[G(36)],False)
 case('duplicate-pool',A,[G(20,18,18)],False)
 case('self-in-pool',A,[G(20,20)],False)
 case('duplicate-active-target',A,[G(20,18),G(20,19)],False)
 case('duplicate-identical-group',A,[G(20,18),G(20,18)],False)
 normal=bundle(multi)
 case('target-header-mismatched-body',A,[[obs(20,wrong_body=23)]],False)
 claim=case('claimed-genesis-not-ancestry',A,[[obs(20,claim_genesis=True),ob[18],ob[19]]])
 assert claim['rootReviews'][0]['missingRoots']==[ids[17]] and claim['rootReviews'][0]['authenticatedLocalBodies']==[]
 assert claim['rootReviews'][0]['rosterDigest']!=rv['rosterDigest']
 for name,raw in [('bad-outer-magic',b'BADDEP01'+normal[8:]),('missing-group-count',normal[:9]),('zero-groups',normal[:8]+le(0,2)+normal[10:]),('too-many-groups',normal[:8]+le(9,2)+normal[10:]),('zero-members',normal[:10]+le(0,2)+normal[12:]),('oversized-member-length',normal[:12]+le(0xffffffff,4)+normal[16:]),('wrong-nested-magic',normal[:16]+b'BADRLY01'+normal[24:]),('wrong-nested-count',normal[:24]+le(4,2)+normal[26:]),('wrong-first-direction',normal[:26]+b'\x00'+normal[27:]),('truncated-final-byte',normal[:-1]),('trailing-byte',normal+b'\x00'),('oversized-bundle',normal+b'\x00'*2097153)]:
  case(name,A,multi,False,raw=raw)
 case('wrong-bundle-pin',A,multi,False,wrongpin=True)
 case('older-coherent-view-missing-new-source-bodies',a.older,multi,False)
 pairs=[]
 def fresh_pair():
  p=Path(tempfile.mkdtemp(prefix='blood-relay-orphan-qa-'));pairs.append(p);return p
 pair=fresh_pair()
 try:
  saved=case('durable-private-retain',A,multi,mode='retain',pair=pair)
  cold=case('durable-private-cold-recover',A,multi,mode='recover',pair=pair)
  assert saved['finalRetentionReceipt']==cold['finalRetentionReceipt']
  case('retain-existing-pair',A,multi,False,mode='retain',pair=pair)
  case('cross-generation-recover',B,multi,False,mode='recover',pair=pair)
  case('wrong-pool-order-recover',A,[G(20,19,18),G(23,17)],False,mode='recover',pair=pair)
  case('wrong-group-order-recover',A,list(reversed(multi)),False,mode='recover',pair=pair)
  good=pairtree(pair)
  for name,file,change in [('truncated-wal','relay-diagnostic.wal',lambda x:x[:-1]),('extra-wal-byte','relay-diagnostic.wal',lambda x:x+b'\x00'),('corrupt-wal-byte','relay-diagnostic.wal',lambda x:x[:len(x)//2]+bytes([x[len(x)//2]^1])+x[len(x)//2+1:]),('corrupt-checkpoint','relay-diagnostic.snap',lambda x:x[:len(x)//2]+bytes([x[len(x)//2]^1])+x[len(x)//2+1:])]:
   bad=fresh_pair()
   for n,v in good.items():(bad/n).write_bytes(change(v)if n==file else v)
   case(name,A,multi,False,mode='recover',pair=bad)
  case('invalid-private-path',A,multi,False,mode='retain',pair=Path('/tmp/invalid-relay-diagnostic-path'))
  case('no-explicit-approval',A,multi,False,pair=pair,extra=['retain',pair,'--wrong-flag'])
  unchanged()
  def encode_scope(s):return {k:v.hex()if isinstance(v,bytes)else v for k,v in s.items()}
  result={'scope':'isolated source-bound archived relay/orphan scheduling; no native sync or current admission','binarySha256':sha(a.node.read_bytes()),'baselineOriginalFilesUnchanged':True,'baselineLatestFiles':len(latesttree),'baselineOlderFiles':len(oldtree),'augmentedA':encode_scope(state_scope(A)),'augmentedB':encode_scope(state_scope(B)),'copyOnlyAddedBodyReceipts':calls,'caseCount':len(cases),'cases':cases,'allPassed':True,'noPublicConnections':True,'realOrphanPoolWritten':False,'currentAuthority':False}
  a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
  print('independent dependency cases',len(cases),'PASS',sha(a.receipt.read_bytes()))
 finally:
  for p in pairs:shutil.rmtree(p)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for arg in ('node','source','latest','older','work','receipt'):p.add_argument(arg,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',type=Path,required=True);p.add_argument('--oracle',type=Path,required=True)
 run(p.parse_args())
