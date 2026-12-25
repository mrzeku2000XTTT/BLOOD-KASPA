from pathlib import Path
import ast,hashlib,importlib.util,json,os,subprocess,zlib
H=lambda b:hashlib.sha256(b).digest();sha=lambda b:H(b).hex();le=lambda n,w=8:int(n).to_bytes(w,'little');blob=lambda b:le(len(b))+b;pid=lambda xs:le(len(xs))+b''.join(xs)
def load(name,p,pin):
 assert sha(p.read_bytes())==pin,p
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def tree(d):return {p.name:sha(p.read_bytes())for p in d.glob('node-*')if p.is_file()}
def fixture_data(source,oracle_path,protoc):
 P=source/'blood-port';os.environ['BLOOD_RESTORED_PORT_ROOT']=str(P);os.environ['PYTHONDONTWRITEBYTECODE']='1'
 b=load('independent_tx_archive',oracle_path,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71');h=b.h;heads,bodies,meta=b.sources();assert meta['sha256']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
 proto=source/'protocol/p2p/proto/messages.proto';assert sha(proto.read_bytes())=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3' and sha((proto.parent/'p2p.proto').read_bytes())=='6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'
 assert sha((source/'protocol/flows/src/v10/txrelay/flow.rs').read_bytes())=='60a586d1d8ea964b61c0a04b98f70b71a02ab74fd2a9cfbd939232895224d3ce'
 def env(name,body='',request=0,response=0):
  x=f'{name} {{ {body} }}'+(f' request_id:{request}'if request else '')+(f' response_id:{response}'if response else '')
  return subprocess.check_output([str(protoc),'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=x.encode())
 pick={'a':(11,1),'b':(21,2),'c':(23,0),'d':(37,1)};tx={};metaout={}
 for key,(i,j) in pick.items():
  r=bodies[i];row=heads[i];header=row['header'];raws=list(map(bytes.fromhex,r['preimages']));tts=[b.parse_tx(raw)for raw in raws];full=[b.b2(raw,b'TransactionHash')for raw in raws];ids=[b.txid(t)for t in tts]
  assert b.b2(h.canonical(header)[0],b'BlockHash')==bytes.fromhex(row['id']) and row['id']==r['id'] and b.merkle(full).hex()==header['hashMerkleRoot'] and [x.hex()for x in ids]==r['transaction_ids'] and [x.hex()for x in full]==r['full_hashes']
  raw=raws[j];t=tts[j];id=ids[j];fh=full[j];cp=H(raw);sig=bool(t[1]) and all(bool(z[2])for z in t[1]);coin=t[4]==bytes([1])+bytes(19)
  assert (t[0],coin,sig)==((1,True,False)if key=='c'else(0,False,True))
  tx[key]={'id':id,'full':fh,'canonical':cp,'preimage':raw,'tx':t,'text':b.txtext(t),'found':env('transaction',b.txtext(t))}
  metaout[key]={'row':i,'ordinal':j,'blockId':row['id'],'bodyRoot':header['hashMerkleRoot'],'bodyDigest':H(b'BTN10BODY1'+bytes.fromhex(row['id'])+le(len(raws))+b''.join(blob(x)for x in raws)).hex(),'version':t[0],'coinbase':coin,'signedWitnessPresent':sig,'inputs':len(t[1]),'txId':id.hex(),'fullHash':fh.hex(),'canonicalPin':cp.hex(),'foundWirePin':sha(tx[key]['found'])}
 assert [(metaout[k]['txId'],metaout[k]['fullHash']) for k in ('a','b','c','d')]==[
 ('c9163763cc29ba149f22a13848b091307211a0915e7e4b4e541a46fa076655c8','f7621867fcaebfc79f5d48bf27ca6c60041880bdac1090fb24f009fc421dc884'),('df25209c08eff18c203b1bc934cef3f6ed650b9d90d648ba3c10a996d29b4230','eb28dae1f22a42b8450156bd48d26d7800a7404a0208d33d8380f9d16da47c38'),('a558a8b5b5f540affcf337322ce368d0f9644619d8b90d236058b7ea2f0c404b','1af2c0482ef485fea1858cccbafffe0bd6344113c0063caf5bad1d885c281c34'),('7fe6fb5d79c8ff00d5075bbe579b4979f50370a0485fefd6d9abb9d95ebe62be','dbfeb7e591855bf1a164b45cb90f056d678cf62c880aa5a74a03de6910a64f59')]
 tx['m']={'id':H(b'BLOOD-TN10-independent-tx-relay-reported-missing')};tx['n']={'id':H(b'BLOOD-TN10-independent-tx-relay-second-reported-missing')}
 assert len({v['id']for v in tx.values()})==len(tx)
 for k,t in tx.items():t['notfound']=env('transactionNotFound',h.htext('id',t['id']))
 def inv(keys,route=0):return env('invTransactions',' '.join(h.htext('ids',tx[k]['id'])for k in keys),request=route)
 def req(keys,route=0):return env('requestTransactions',' '.join(h.htext('ids',tx[k]['id'])for k in keys),request=route)
 def reply(k,found,route=0):return tx[k]['found'if found else'notfound'] if not route else env('transaction',tx[k]['text'],response=route) if found else env('transactionNotFound',h.htext('id',tx[k]['id']),response=route)
 old=P/'next-tn10-ibd-batch-staging/verify_archive.py';s=old.read_bytes();assert sha(s)=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f'
 names={'h','le','crc','row','snapshot','wal_header','frame'};nodes=[x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef)and x.name in names];assert {n.name for n in nodes}==names
 codec={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),'prior exact journal framing','exec'),codec)
 return tx,metaout,inv,req,reply,env,codec

def txscope(state,owner,protocol):
 q=(state/'node-lifecycle').read_bytes();assert len(q)==388 and q[:8]==b'KBNODE01' and q[9]==1 and q[178]==1 and H(q[:356])==q[356:]
 g,root,cap,image,proof=(q[a:b]for a,b in ((18,50),(50,82),(82,114),(114,146),(146,178)))
 generation,cat,source=(q[a:b]for a,b in ((187,219),(219,251),(251,283)))
 assert generation==(state/'node-sync-active').read_bytes()[8:40] and H((state/'node-catalog-active.manifest').read_bytes())==cat
 lp=H(b'KBTXRLC1'+g+cap+image+root+g+b'\x01'+le(len(proof))+proof)
 scope=H(b'KBTXRSC1'+b'\x01'+le(owner)+le(protocol,4)+generation+source+cat+H(q)+lp)
 return dict(owner=owner,protocol=protocol,g=g,gen=generation,cat=cat,source=source,life=H(q),lp=lp,scope=scope,rev=int.from_bytes(q[179:187],'little'))
def out_bytes(x):
 return bytes([x['kind']])+x['id']+x['wire']+le(x['at'])+(b'\x01'+x['full']if x['full']is not None else b'\x00')+(b'\x01'+x['canonical']if x['canonical']is not None else b'\x00')
def review(s,tx,announced,requested,found,records,end,throttle_limit=3000,skipped_known=0,skipped_inflight=0):
 assert len(requested)==len(found)==len(records)-2 and requested and len(set(requested))==len(requested)
 assert records[0][0]==1 and records[1][0]==0 and all(row[0]==1 for row in records[2:])
 start=records[0][1];assert start<=end and sorted(row[1]for row in records)==[row[1]for row in records] and records[-1][1]<=end
 ids=[tx[k]['id']for k in requested];rows=[]
 for k,yes,(_,at,raw) in zip(requested,found,records[2:]):
  t=tx[k];assert raw==t['found'if yes else'notfound']
  rows.append(dict(kind=1 if yes else 2,id=t['id'],wire=H(raw),at=at,full=t['full']if yes else None,canonical=t['canonical']if yes else None))
 n=sum(found);data=b'KBTXRTR1'+s['scope']+le(start)+le(end)+le(len(announced))+le(len(ids))+le(n)+le(len(ids)-n)+le(throttle_limit)+b'\x00'+le(skipped_known)+le(skipped_inflight)+pid(ids)+le(len(records))
 for inc,at,raw in records:data+=bytes([inc])+le(at)+blob(raw)
 transcript=H(data);pin=H(b'KBTXREV1'+s['scope']+transcript+le(start)+le(end)+le(len(rows))+b''.join(out_bytes(x)for x in rows))
 return dict(start=start,end=end,transcript=transcript,pin=pin,rows=rows)
def retention(s,codec,begin_ms,events):
 active=[];seen=[];expired=0;now=begin_ms;chain=H(b'KBTXRIN1'+s['scope']+le(now));steps=[]
 def marker():
  d=b'KBTXRST1'+b'\x01'+le(s['owner'])+le(s['protocol'],4)+s['gen']+s['source']+s['cat']+s['life']+s['lp']+s['scope']+chain+le(now)+le(expired)+pid(seen)+le(len(active))
  for x,f,u in active:d+=x['pin']+x['transcript']+le(x['start'])+le(x['end'])+le(f)+le(u)+le(len(x['rows']))+b''.join(out_bytes(r)for r in x['rows'])
  return [(b'\x1c\x01',d)]
 old=marker();base=codec['snapshot'](old,0);wal=codec['wal_header'](base,0)
 for which,at,items in events:
  assert at>=now;now=at
  if which=='stage':
   assert items and all(x['end']<=now<x['end']+120000 and x['pin']not in seen for x in items) and all(u>now for x,f,u in active)
   chain=H(b'KBTXRCH1'+chain+b'\x01'+le(now)+le(len(items))+b''.join(x['pin']for x in items))
   for x in items:seen.append(x['pin']);active.append((x,now,now+120000))
  else:
   assert which=='expire' and not items;gone=[x['pin']for x,f,u in active if u<=now];assert gone
   active=[(x,f,u)for x,f,u in active if u>now];expired+=len(gone);chain=H(b'KBTXRCH1'+chain+b'\x02'+le(now)+pid(gone))
  rr=marker();wal+=codec['frame'](old,rr,len(steps));old=rr;image=codec['snapshot'](rr,len(steps)+1)
  reports=[]
  for x,_,_ in active:
   for z in x['rows']:
    reports.append(dict(kind='Found'if z['kind']==1 else'ReportedNotFound',id=z['id'].hex(),fullHash=z['full'].hex()if z['full']is not None else None,canonicalPin=z['canonical'].hex()if z['canonical']is not None else None,responseWirePin=z['wire'].hex(),reportedMs=z['at'],batchPin=x['pin'].hex(),localStatusAuthenticated=False))
  steps.append(dict(scope=s['scope'].hex(),revision=len(steps)+1,activeBatchPins=[x['pin'].hex()for x,_,_ in active],orderedReports=reports,seenBatches=len(seen),expiredBatches=expired,clockMs=now,basePin=sha(base),walPin=sha(wal),imagePin=sha(image),diagnosticOnly=True,localTxStatusAuthenticated=False,actualMempoolWritten=False,mempoolAdmissionAllowed=False,broadcastAllowed=False,synced=False))
 return base,wal,steps
