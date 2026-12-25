from pathlib import Path
import hashlib,os,sys,subprocess,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'next-tn10-native-tx-relay-progression'))
from verify_independent_tx_math import H,sha,le,blob,pid,load,tree,review,retention,txscope
def fixture(source,oracle_path,protoc):
 P=source/'blood-port';os.environ['BLOOD_RESTORED_PORT_ROOT']=str(P);os.environ['PYTHONDONTWRITEBYTECODE']='1'
 b=load('independent_revalidation_body_oracle',oracle_path,'79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71');h=b.h;heads,bodies,smeta=b.sources();assert smeta['sha256']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
 source_pins={'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718','mining/src/mempool/replace_by_fee.rs':'8891f13fd76362fdac6fb45b20dc465b9d7f82f3cda0908d370e66c93a41974e','mining/src/mempool/validate_and_insert_transaction.rs':'a7b8a207f65dd2fd87b8c40e5ad2d2106f212ea39d74adc3989a640338638610','mining/src/manager.rs':'c784b12d49a362feee87b237fc53fdd9c58fe4f24ea243ad95fb65a513bf26cc','protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3','protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'}
 for f,pin in source_pins.items():assert sha((source/f).read_bytes())==pin,f
 proto=source/'protocol/p2p/proto/messages.proto'
 def env(n,text='',req=0,resp=0):return subprocess.check_output([str(protoc),'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=(f'{n} {{ {text} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')).encode())
 picks={'x':(21,2),'y':(21,1),'z':(37,1),'w':(62,2),'u':(62,1),'q':(65,1)};tx={};meta={}
 for k,(i,j) in picks.items():
  r=bodies[i];head=heads[i];raws=[bytes.fromhex(x)for x in r['preimages']];tt=[b.parse_tx(x)for x in raws];ids=[b.txid(x)for x in tt];full=[b.b2(x,b'TransactionHash')for x in raws]
  assert b.b2(h.canonical(head['header'])[0],b'BlockHash').hex()==head['id']==r['id'] and b.merkle(full).hex()==head['header']['hashMerkleRoot'] and [x.hex()for x in ids]==r['transaction_ids'] and [x.hex()for x in full]==r['full_hashes']
  t=tt[j];assert t[0]==0 and t[4]==bytes(20) and all(x[2]for x in t[1]) and t[1]
  tx[k]=dict(id=ids[j],full=full[j],raw=raws[j],canonical=H(raws[j]),tx=t,found=env('transaction',b.txtext(t)))
  meta[k]=dict(originalRow=i,ordinal=j,blockId=r['id'],bodyRoot=head['header']['hashMerkleRoot'],bodyDigest=H(b'BTN10BODY1'+bytes.fromhex(r['id'])+le(len(raws))+b''.join(blob(x)for x in raws)).hex(),id=ids[j].hex(),fullHash=full[j].hex(),canonicalPin=sha(raws[j]),foundWirePin=sha(tx[k]['found']),signedWitnessPresent=True,version=0,inputs=len(t[1]),outputs=len(t[2]))
 assert tx['z']['id'].hex()=='7fe6fb5d79c8ff00d5075bbe579b4979f50370a0485fefd6d9abb9d95ebe62be' and tx['q']['id'].hex()=='15a35fde7d1f4e6b20fd242582675aba254a54505a62beeef060d672041e5375'
 assert [(x[0],x[1])for x in tx['z']['tx'][1]]==[(tx['x']['id'],0),(tx['y']['id'],0)] and [(x[0],x[1])for x in tx['q']['tx'][1]]==[(tx['w']['id'],0),(tx['u']['id'],0)]
 for k in ('m','n','r','s'):tx[k]={'id':H(b'BLOOD-TN10-independent-revalidation-reported-id-'+k.encode())}
 for k,v in tx.items():v['nf']=env('transactionNotFound',h.htext('id',v['id']));v['notfound']=v['nf']
 def inv(keys):return env('invTransactions',' '.join(h.htext('ids',tx[k]['id'])for k in keys))
 def req(keys):return env('requestTransactions',' '.join(h.htext('ids',tx[k]['id'])for k in keys))
 def reply(k,yes):return tx[k]['found'if yes else'nf']
 slots={};mass={}
 for k,parents in [('z',('x','y')),('q',('w','u'))]:
  t=tx[k]['tx'];v,ins,outs,lock,sub,gas,payload,declared=t;sl=[]
  for pi,ip in zip(parents,ins):
   p=tx[pi];assert ip[0]==p['id'] and ip[1]==0;value,sv,script=p['tx'][2][0]
   sl.append(dict(producerId=p['id'].hex(),producerFull=p['full'].hex(),outputIndex=0,value=value,scriptVersion=sv,script=script.hex(),daaScore=(1<<64)-1,coinbase=False,acceptedUtxoAuthenticated=False))
  size=94+sum(52+len(x[2])for x in ins)+sum(18+len(x[2])for x in outs)+len(payload);compute=size+10*sum(2+len(x[2])for x in outs)+1000*sum(x[4]for x in ins);trans=size*4;norm=max(compute,(trans+1)//2);fee=sum(x['value']for x in sl)-sum(x[0]for x in outs);den=max(norm,declared)
  assert (size,compute,trans,norm,fee,den)==(434,3154,1736,3154,317600,3154)
  slots[k]=sl;mass[k]=dict(id=tx[k]['id'].hex(),full=tx[k]['full'].hex(),estimatedSize=size,compute=compute,transient=trans,normalizedNoncontextual=norm,declaredStorage=declared,provisionalFee=fee,provisionalNormalizedRate={'fee':fee,'mass':den})
 assert [q['value']for q in slots['z']]==[23980410773,3632299204]and [q['value']for q in slots['q']]==[23670623141,2075577388]
 return tx,meta,slots,mass,inv,req,reply,env,source_pins
def f64_gt(a,b):return a is not None and b is not None and a[1]!=0 and b[1]!=0 and float(a[0])/float(a[1])>float(b[0])/float(b[1])
assert not f64_gt((2**53+1,1),(2**53,1));assert f64_gt((2**53+2,1),(2**53,1));assert not f64_gt((2**64-1,2**64-1),(2**64-2,2**64-1));assert not f64_gt((10,3),(20,6))
def actual_scope_bits(state):
 q=(state/'node-lifecycle').read_bytes();assert len(q)==388 and q[:8]==b'KBNODE01' and q[9]==1 and q[178]==1 and H(q[:356])==q[356:]
 g,root,cap,image,proof=(q[a:b]for a,b in ((18,50),(50,82),(82,114),(114,146),(146,178)));generation,cat,source=(q[a:b]for a,b in ((187,219),(219,251),(251,283)))
 assert generation==(state/'node-sync-active').read_bytes()[8:40] and H((state/'node-catalog-active.manifest').read_bytes())==cat
 return dict(gen=generation,source=source,cat=cat,life=H(q),locraw=g+cap+image+root+g+b'\x01'+le(len(proof))+proof)
def opt(v):return b'\x00'if v is None else b'\x01'+v
def exchange(state,tx,codec,owner,token,start,ann,ask,found,raws):
 sc=txscope(state,owner,11);records=[(1,start,raws[0]),(0,start+2,raws[1])]+[(1,start+i+3,w)for i,w in enumerate(raws[2:])];end=start+len(raws)+1
 ev=review(sc,tx,ann,ask,found,records,end,skipped_inflight=len(ann)-len(set(ann)))
 base,wal,steps=retention(sc,codec,0,[('stage',end,[ev])]);r=steps[-1]
 link=H(b'KBTXJLINK'+le(owner)+le(token)+sc['scope']+le(1)+H(base)+H(wal)+bytes.fromhex(r['imagePin'])+pid([ev['pin']]))
 packet=H(b'KBTXJFIN1'+le(start)+le(end)+le(len(records))+b''.join(bytes([inc])+le(t)+blob(w)for inc,t,w in records))
 own=H(b'KBTXPOW1'+le(owner)+le(token)+le(start)+le(end)+packet+sc['scope']+le(1)+H(base)+H(wal)+bytes.fromhex(r['imagePin'])+ev['pin']+link)
 return dict(owner=owner,token=token,start=start,end=end,ann=ann,ask=ask,found=found,raws=raws,records=records,ret_scope=sc['scope'],retention=r,ret_base=H(base),ret_wal=H(wal),ret_image=bytes.fromhex(r['imagePin']),batch=ev['pin'],link=link,packet=packet,owner_pin=own)
def life_oracle(state,tx,codec,xs):
 ctx=actual_scope_bits(state);lp=H(b'KBTXJLC1'+ctx['locraw']);scope=H(b'KBTXJSC1'+b'\x01'+le(11,4)+ctx['gen']+ctx['source']+ctx['cat']+ctx['life']+lp)
 chain=H(b'KBTXJIN1'+scope+le(0));rows=[];jobs=[];events=[];reports=[];clock=0;steps=[]
 def summary(j):return [len(rows),len(jobs),j['owner'],j['token'],j['phase'],len(j['ids']),j['next'],j['tx'],j['nf'],j['released'],0]
 def sb(s):return b''.join(le(x)for x in s[:4])+bytes([s[4]])+b''.join(le(x)for x in s[5:])
 def state_bytes():return b'KBTXJRS1'+le(len(rows))+b''.join(x[0]+le(x[1])+le(x[2])+le(x[3])for x in rows)+le(len(jobs))+b''.join(le(j['owner'])+le(j['token'])+pid(j['ids'])+sb(summary(j))for j in jobs)
 def marker():
  st=state_bytes();ev=events[-1]if events else b'';return [(b'\x1c\x01',b'KBTXJST1'+b'\x01'+le(11,4)+ctx['gen']+ctx['source']+ctx['cat']+ctx['life']+lp+scope+chain+le(clock)+le(len(events))+blob(st)+blob(ev))]
 old=marker();base=codec['snapshot'](old,0);wal=codec['wal_header'](base,0)
 def push(k,j,at,packet,before,id=None,full=None,canonical=None,link=None):
  nonlocal chain,clock,old,wal
  after=H(state_bytes());sm=summary(j);e=b'KBTXJEV1'+bytes([k])+le(j['owner'])+le(j['token'])+le(at)+packet+opt(id)+opt(full)+opt(canonical)+sb(sm)+before+after+opt(link);pin=H(e)
  chain=H(b'KBTXJCH1'+chain+pin);events.append(e);clock=at;rr=marker();wal+=codec['frame'](old,rr,len(steps));old=rr;steps.append(H(codec['snapshot'](rr,len(steps)+1)))
  reports.append(dict(kind=k,owner=j['owner'],token=j['token'],now=at,packetPin=packet.hex(),txid=id.hex()if id else None,fullHash=full.hex()if full else None,canonicalPin=canonical.hex()if canonical else None,beforeRowsPin=before.hex(),afterRowsPin=after.hex(),retentionPin=link.hex()if link else None,pin=pin.hex(),summary=sm))
 for x in xs:
  assert not rows and not jobs;ids=[tx[k]['id']for k in x['ask']];before=H(state_bytes());j=dict(owner=x['owner'],token=x['token'],phase=1,ids=ids,next=0,tx=0,nf=0,released=0);jobs.append(j);rows.extend((id,j['owner'],j['token'],x['start']+1)for id in ids)
  packet=H(b'KBTXJCL1'+le(x['start'])+le(x['start']+1)+le(x['start']+2)+H(x['raws'][0])+H(x['raws'][1])+b'\x01\x00'+le(0)*5);push(1,j,x['start']+2,packet,before)
  for i,(k,yes)in enumerate(zip(x['ask'],x['found'])):
   before=H(state_bytes());assert rows.pop(0)[0]==tx[k]['id'];j['next']+=1;j['released']+=1;j['tx'if yes else'nf']+=1;j['phase']=2 if j['next']==len(ids)else 1
   push(2 if yes else 3,j,x['start']+3+i,H(x['raws'][2+i]),before,tx[k]['id'],tx[k]['full']if yes else None,tx[k]['canonical']if yes else None)
  before=H(state_bytes());jobs.remove(j);j['phase']=3;push(7,j,x['end'],x['packet'],before,link=x['link'])
 assert not rows and not jobs and len(events)<=24
 return dict(scope=scope,base=H(base),wal=H(wal),image=steps[-1],frames=len(steps),events=reports)
def peer_oracle(state,tx,codec,first,second):
 life=life_oracle(state,tx,codec,[first,second]);ctx=actual_scope_bits(state);local=H(b'KBTXPLC1'+ctx['locraw']);scope=H(b'KBTXPSC1'+b'\x01'+le(11,4)+ctx['gen']+ctx['source']+ctx['cat']+ctx['life']+local)
 missing=[];rawmiss=[];known=set(second['ann']);secondres=dict(zip(second['ask'],second['found']))
 for k,yes in zip(first['ask'],first['found']):
  if yes:continue
  code=1 if k not in known else 2 if k not in secondres else 3 if secondres[k]else 4
  label=('','NotAnnouncedBySecond','AnnouncedNotRequested','ReturnedBySecond','NotFoundBySecond')[code]
  full=tx[k]['full']if code==3 else None;canonical=tx[k]['canonical']if code==3 else None
  rawmiss.append(tx[k]['id']+bytes([code])+opt(full)+opt(canonical));missing.append(dict(id=tx[k]['id'].hex(),state=label,secondFullHash=full.hex()if full else None,secondCanonicalPin=canonical.hex()if canonical else None))
 assert 0<len(missing)<=16
 payload=b'KBTXPPR1'+scope+life['scope']+life['base']+life['wal']+life['image']+first['owner_pin']+second['owner_pin']+le(len(missing))+b''.join(rawmiss);pair=H(payload)
 def marker(phase):return [(b'\x1c\x01',b'KBTXPST1'+bytes([phase])+pair+payload)]
 base=codec['snapshot'](marker(0),0);wal=codec['wal_header'](base,0)+codec['frame'](marker(0),marker(1),0);image=codec['snapshot'](marker(1),1)
 return dict(scope=scope.hex(),lifeScope=life['scope'].hex(),lifeBase=life['base'].hex(),lifeWal=life['wal'].hex(),lifeImage=life['image'].hex(),missing=missing,pairPin=pair.hex(),basePin=sha(base),walPin=sha(wal),imagePin=sha(image),base=base,wal=wal,life=life,first=first,second=second)
def tx_bundle(raws,directions=None):
 if directions is None:directions=[1,0]+[1]*(len(raws)-2)
 assert len(raws)==len(directions)
 return b'KBNTXR01'+le(len(raws),2)+b''.join(bytes([d])+le(len(x),4)+x for d,x in zip(directions,raws))
def rate_bytes(r):return b'\x00'if r is None else b'\x01'+le(r[0])+le(r[1])
def outcome(k,flags=(1,0,0,0,1),rate=(317600,3154),conflicts=()):return (k,tuple(flags),rate,list(conflicts))
def encode_input(tx,first,second,candidates,producers,outcomes):
 a=tx_bundle(first)if isinstance(first,(list,tuple))else first;b=tx_bundle(second)if isinstance(second,(list,tuple))else second
 d=b'KBNMPR01'+le(len(a),4)+a+le(len(b),4)+b+le(len(candidates),2)
 d+=b''.join(tx[k]['id']+bytes([p])for k,p in candidates)+le(len(producers),2)+b''.join(tx[k]['id']for k in producers)+le(len(outcomes),2)
 for k,flags,rate,conf in outcomes:d+=tx[k]['id']+bytes(flags)+rate_bytes(rate)+le(len(conf),2)+b''.join(tx[x]['id']+rate_bytes(r)for x,r in conf)
 return d
def standard(tx,inv,req,reply,alternate=False):
 a=(list('xyzqmn'),list('xyzqmn'),[True,True,False,False,False,False]);b=(list('zqwuxr'),list('zqwuxr'),[True,True,True,True,True,False])if alternate else(list('zqwumr'),list('zqwumr'),[True,True,True,True,False,False])
 def raw(x):ann,ask,found=x;return [inv(ann),req(ask)]+[reply(k,y)for k,y in zip(ask,found)]
 ar,br=raw(a),raw(b);c=[('z',0),('q',1)];pr=list('yuwx');o=[outcome('q',conflicts=[('m',(1,1))]),outcome('z',conflicts=[('m',(1,1)),('n',(2,1))])]
 return a,b,ar,br,c,pr,o,encode_input(tx,ar,br,c,pr,o)
