from pathlib import Path
import hashlib,gzip,base64,json,struct,importlib.util,functools,os
H=lambda b:hashlib.sha256(b).digest();sha=lambda b:H(b).hex();q=lambda x,w=8:int(x).to_bytes(w,'little');hx=bytes.fromhex;B=lambda d,k:hashlib.blake2b(d,key=k,digest_size=32).digest();blob=lambda b:q(len(b))+b
def fixture(source,oracle_path):
 P=source/'blood-port';os.environ['BLOOD_RESTORED_PORT_ROOT']=str(P);os.environ['PYTHONDONTWRITEBYTECODE']='1';cp=P/'historical-indexed-state-replay/checkpoints';mraw=(cp/'manifest.json').read_bytes();assert sha(mraw)=='fb41bb5c68aa0b12a5cb741fd09220e9b1431d6a2bf3d31efe388adfd92abc7e';m=json.loads(mraw)['files']['source-receipt.json'];parts=[]
 for c in m['chunks']:
  x=(cp/c['file']).read_bytes();assert len(x)==c['bytes'] and sha(x)==c['sha256'];parts.append(x)
 z=base64.b64decode(b''.join(parts));assert len(z)==m['compressed_bytes']and sha(z)==m['compressed_sha256'];raw=gzip.decompress(z);assert len(raw)==m['bytes']and sha(raw)==m['sha256']=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53';doc=json.loads(raw);seed=doc['selected_seeds']['688'];ch=doc['actual_children']['691']
 ar=(source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz').read_bytes();assert sha(ar)=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970';v=gzip.decompress(ar).splitlines();cfg=json.loads(v[0]);blocks=[json.loads(x)for x in v[1:693]];assert len(blocks)==692 and cfg['skip_proof_of_work'] and cfg['blockrate']['pruning_depth']==450 and cfg['blockrate']['coinbase_maturity']==200 and cfg['storage_mass_parameter']==10000
 assert sha(oracle_path.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71';spec=importlib.util.spec_from_file_location('public_tx',oracle_path);b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
 fp=P/'cli-replay/replay_go_bodies.py';s=fp.read_bytes();assert sha(s)=='4aa516070cebf0e8695c71dc25ab6d3b0a3e6ebe723cea04af3922b738d660c3';ns={'__file__':str(fp),'__name__':'readonly_fixture'};exec(compile(s.decode(),str(fp),'exec'),ns);full=ns['tx'];tid=lambda t:b.txid(b.parse_tx(full(t)));fh=lambda t:B(full(t),b'TransactionHash')
 def hb(h):return q(h['version'],2)+q(len(h['parentsByLevel']))+b''.join(q(len(ps))+b''.join(map(hx,ps))for ps in h['parentsByLevel'])+b''.join(hx(h[k])for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+q(h['timestamp'])+q(h['bits'],4)+q(h['nonce'])+q(h['daaScore'])+q(h['blueScore'])+blob(hx(h['blueWork']).lstrip(b'\0'))+hx(h['pruningPoint'])
 ids={};past=[];work=[]
 for i,z in enumerate(blocks):
  h=z['header'];assert B(hb(h),b'BlockHash').hex()==h['hash'];ids[h['hash']]=i;work.append((int(h['blueWork'],16),h['hash']));mask=1<<i
  if i:
   ps=[ids[x]for x in h['parentsByLevel'][0]];assert max(ps,key=lambda j:work[j])==ps[0]
   for x in ps:mask|=past[x]
  past.append(mask)
  for t in z['transactions']:assert b.parse_tx(full(t))[0]==t['version']
  assert b.merkle(map(fh,z['transactions'])).hex()==h['hashMerkleRoot']
 child=691;ps=[ids[x]for x in blocks[child]['header']['parentsByLevel'][0]];sp=max(ps,key=lambda j:work[j]);merges=[sp]+sorted([i for i in range(child)if (past[child]>>i)&1 and not (past[sp]>>i)&1],key=lambda j:work[j]);assert sp==688 and merges==[688,690,687,689]==ch['merges'];pov=blocks[child]['header']['daaScore'];assert pov==ch['pov']==690
 mp=P/'utxo-commitment/generate_fixtures.py';s=mp.read_bytes();assert sha(s)=='ac8ea26364ddb0679ee5fe58088dfe58ec9f4e539d21d844db8fd56310a61afa';mu={'__file__':str(mp),'__name__':'read_only'};exec(compile(s.decode().split('rust=RUST.read_text()',1)[0],str(mp),'exec'),mu)
 vp=P/'signature-verification/generate_vectors.py';s=vp.read_bytes();assert sha(s)=='4883c5231e5766d7fdb6493cd918e704ad48a5ead76179144345586d3cc1a40d';vo={'__file__':str(vp),'__name__':'read_only'};exec(compile(s.decode().split('def h(b):',1)[0],str(vp),'exec'),vo)
 assert mu['finalize']().hex()=='544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0'
 def rb(r):return hx(r['id'])+struct.pack('<IQQBHQ',r['index'],r['daa'],r['value'],r['coinbase'],r['version'],len(hx(r['script'])))+hx(r['script'])
 key=lambda r:(r['id'],r['index'])
 def outrows(t,creator,coinbase):return [dict(id=tid(t).hex(),index=j,value=x['value'],version=int.from_bytes(hx(x['scriptPublicKey'])[:2],'little'),script=hx(x['scriptPublicKey'])[2:].hex(),daa=pov,coinbase=coinbase,creator=creator)for j,x in enumerate(t['outputs'])]
 old={key(r):r for r in seed['rows']};assert len(old)==len(seed['rows'])==1158;el=functools.lru_cache(maxsize=None)(mu['element']);prime=mu['P'];acc=1
 for r in old.values():acc=acc*el(rb(r))%prime
 root=lambda a:mu['digest'](b'MuHashFinalize',a.to_bytes(384,'little')).hex();assert root(acc)==seed['root']==blocks[sp]['header']['utxoCommitment']
 state=old.copy();cb=outrows(blocks[sp]['transactions'][0],sp,True);assert cb==ch['coinbase_add'];removed=[];added=list(cb);accepted=[tid(blocks[sp]['transactions'][0]).hex()];fees=0;masses=[0,0,0];witnesses=[]
 for r in cb:assert key(r)not in state;state[key(r)]=r;acc=acc*el(rb(r))%prime
 def digest(prev,t):
  i=t['inputs'][0];pt=hx(prev['id'])+q(prev['index'],4);script=q(prev['version'],2)+blob(hx(prev['script']));outs=b''.join(q(o['value'])+hx(o['scriptPublicKey'])[:2]+blob(hx(o['scriptPublicKey'])[2:])for o in t['outputs']);k=b'TransactionSigningHash';return B(q(0,2)+B(pt,k)+B(q(i['sequence']),k)+B(b'\x01',k)+pt+script+q(prev['value'])+q(i['sequence'])+b'\x01'+B(outs,k)+q(t['lockTime'])+bytes(20)+q(0)+bytes(32)+b'\x01',k)
 def check_spend(t,view,creator,ordinal):
  i=t['inputs'][0];op=i['previousOutpoint'];old=view[(op['transactionId'],op['index'])];assert t['version']==0 and len(t['inputs'])==1 and i['sigOpCount']==1 and i['sequence']==0 and t['lockTime']==0 and t['subnetworkId']==bytes(20).hex() and t['gas']==0 and t['payload']=='' and (not old['coinbase'] or pov-old['daa']>=200) and pov>=old['daa'];w=hx(i['signatureScript']);assert len(w)==66 and w[0]==65 and w[-1]==1;sk=hx(old['script']);assert old['version']==0 and len(sk)==34 and sk[0]==32 and sk[-1]==0xac;dig=digest(old,t);assert vo['verify']('schnorr',sk[1:-1],dig,w[1:-1])=='Valid'
  ar=outrows(t,creator,False);v=old['value']-sum(r['value']for r in ar);assert v>=0 and all(r['value']>0 for r in ar);plural=lambda s:(63+len(hx(s))+99)//100;assert plural(old['script'])==1;storage=max(0,sum(10000*plural(r['script'])**2//r['value']for r in ar)-10000//old['value']);assert storage==t['storageMass'];size=94+sum(52+len(hx(z['signatureScript']))for z in t['inputs'])+sum(18+len(hx(o['scriptPublicKey']))-2 for o in t['outputs'])+len(hx(t['payload']));compute=size+10*sum(len(hx(o['scriptPublicKey']))for o in t['outputs'])+1000*sum(z['sigOpCount']for z in t['inputs']);trans=size*4
  return dict(row=creator,ordinal=ordinal,id=tid(t).hex(),full_hash=fh(t).hex(),digest=dig.hex(),spent=old,fee=v,storage=storage,compute=compute,transient=trans,add=ar)
 for j,r in enumerate(merges):
  sourceblock=blocks[r];res=[check_spend(t,state,r,k)for k,t in enumerate(sourceblock['transactions'][1:],1)];assert res==ch['sources'][j]['accepted']
  for a in res:
   oldr=a['spent'];assert state.pop(key(oldr))==oldr;acc=acc*pow(el(rb(oldr)),-1,prime)%prime;removed.append(oldr)
   for z in a['add']:assert key(z)not in state;state[key(z)]=z;acc=acc*el(rb(z))%prime;added.append(z)
   accepted.append(a['id']);fees+=a['fee'];masses=[x+a[k]for x,k in zip(masses,('storage','compute','transient'))];witnesses.append(a)
 assert len(state)==1164 and root(acc)==ch['root']==blocks[child]['header']['utxoCommitment'];assert state=={key(r):r for r in ch['rows']};fresh=1
 for z in state.values():fresh=fresh*el(rb(z))%prime
 assert root(fresh)==root(acc);own=[check_spend(t,state,child,k)for k,t in enumerate(blocks[child]['transactions'][1:],1)];assert own==ch['own'] and all(key(z['spent'])in state for z in own);ownids=[tid(t).hex()for t in blocks[child]['transactions']];assert not(set(accepted)&set(ownids));assert len(removed)==4 and len(added)==10 and fees==5 and masses==[1690,7732,4848]
 wire=b'KBNHA251'+q(5,2);blockmeta=[];blockwire={}
 for i in [688,690,687,689,691]:
  z=blocks[i];p=hb(z['header']);t=[full(x)for x in z['transactions']];part=q(i,2)+q(len(p),4)+p+q(len(t),2)+b''.join(q(len(x),4)+x for x in t);wire+=part;blockwire[i]=part
  blockmeta.append(dict(row=i,id=z['header']['hash'],headerPin=sha(p),bodyRoot=z['header']['hashMerkleRoot'],declaredRoot=z['header']['utxoCommitment'],declaredSequence=z['header']['acceptedIdMerkleRoot'],daa=z['header']['daaScore'],txIds=[tid(x).hex()for x in z['transactions']],fullHashes=[fh(x).hex()for x in z['transactions']],canonicalPins=[sha(x)for x in t]))
 def record(r):
  sc=hx(r['script']);return hx(r['id'])+q(r['index'],4)+q(r['value'])+q(r['version'],2)+q(len(sc),4)+sc+q(r['daa'])+bytes([int(r['coinbase']),0])
 wire+=q(len(seed['rows']),4)+b''.join(record(r)for r in seed['rows']);assert len(wire)==114512 and sha(wire)=='16c3d27a8ba7d3b302fced64b9036e575bc7418643fd71159c2ecfaa0409d617'
 summary=dict(scope='Custom450 normalized original public historical archive, skip PoW, not current TN10',archiveSha256=sha(ar),sourceReceiptSha256=m['sha256'],inputBundlePin=sha(wire),archiveHeadersAndBodyRootsVerified=692,parent=blocks[sp]['header']['hash'],child=blocks[child]['header']['hash'],parentRoot=seed['root'],childRoot=root(acc),parentUtxos=len(old),childUtxos=len(state),orderedSourceRows=merges,povDaa=pov,acceptedIds=accepted,ownExcludedIds=ownids,ordinaryAccepted=len(witnesses),ordinaryDeclined=0,feeSompi=fees,masses=masses,removedCount=len(removed),addedCount=len(added),publicSignaturesVerified=len(witnesses)+len(own),declaredChildSequence=blocks[child]['header']['acceptedIdMerkleRoot'],legacyOrderedMerkle=b.merkle(map(hx,accepted)).hex(),legacySortedMerkle=b.merkle(sorted(map(hx,accepted))).hex(),currentAuthority=False,skipPowArchive=True,blocks=blockmeta,acceptedWitnesses=witnesses,ownExcludedWitnesses=own)
 return dict(wire=wire,summary=summary,seed=seed['rows'],childRows=list(state.values()),removed=removed,added=added,coinbaseAdd=cb,blockwire=blockwire,record=record,rawBlocks=blocks,sourceReceipt=doc,header=hb,full=full)
import zlib
def admission(a):
 s=a['summary']; blocks=s['blocks']; raw=a['rawBlocks']; by={(v['row'],v['ordinal']):v['fee']for v in s['acceptedWitnesses']}; by.update({(v['row'],v['ordinal']):v['fee']for v in s['ownExcludedWitnesses']})
 def slots(b):
  row=b['row'];return [dict(row=row,ordinal=i,id=tid,fullHash=fh,canonicalPin=p,outcome=('OwnCoinbaseCheckedNotApplied' if not i else 'OwnOrdinaryCheckedNotApplied') if row==691 else ('AcceptedOrdinary' if i else ('AcceptedSelectedCoinbase' if row==688 else 'ExcludedNonselectedCoinbase')),fee=by.get((row,i),0)) for i,(tid,fh,p) in enumerate(zip(b['txIds'],b['fullHashes'],b['canonicalPins']))]
 batches=[];payouts=[]
 for b in blocks[:-1]:
  row=b['row'];sub=int.from_bytes(hx(raw[row]['transactions'][0]['payload'])[8:16],'little');sl=slots(b);fee=sum(x['fee']for x in sl);payouts.append(sub+fee);batches.append(dict(row=row,id=b['id'],sourceDaa=b['daa'],povDaa=s['povDaa'],slots=sl,fee=fee,subsidy=sub,reward=sub+fee))
 own=slots(blocks[-1]);sub=int.from_bytes(hx(raw[691]['transactions'][0]['payload'])[8:16],'little');cb=blocks[-1]['fullHashes'][0];r=dict(row=691,id=s['child'],parentId=s['parent'],priorRoot=s['parentRoot'],priorRows=1158,root=s['childRoot'],rows=1164,batches=batches,own=own,acceptedIds=s['acceptedIds'],ownExcludedIds=s['ownExcludedIds'],fees=5,ownFees=sum(v['fee']for v in own),accepted=5,ordinaryDeclines=0,excludedCoinbases=3,payouts=payouts,payoutTotal=sum(payouts),ownSubsidy=sub,coinbaseHash=cb,archiveTransactionQualified=True,chainQualifiedByTransactionGate=False,virtualTransitionAppliedByTransactionGate=False,currentAuthorized=False);assert r['payouts']==[44000000001,44000000001,44000000001,44000000002] and r['ownFees']==1;return r
def physical(a):
 ar=admission(a); s=a['summary']; blocks=s['blocks']; proof=b'KBADMP25'+hx('438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c')+hx('0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007')+b''.join(hx(z) for b in [blocks[0],blocks[-1]] for z in [b['id'],b['declaredRoot'],b['declaredSequence']])+b''.join(q(x)for x in [1158,1164,5,1,5,0,3,4]); codes={'AcceptedSelectedCoinbase':1,'AcceptedOrdinary':2,'ExcludedNonselectedCoinbase':3,'DeclinedOrdinary':4,'OwnCoinbaseCheckedNotApplied':5,'OwnOrdinaryCheckedNotApplied':6}
 def slot(z):return q(z['row'])+q(z['ordinal'])+hx(z['id'])+hx(z['fullHash'])+bytes([codes[z['outcome']]])+q(z['fee'])
 for b in ar['batches']:proof+=q(b['row'])+hx(b['id'])+b''.join(q(b[k])for k in ('sourceDaa','povDaa','fee','subsidy','reward'))+q(len(b['slots']))+b''.join(map(slot,b['slots']))
 proof+=q(len(ar['own']))+b''.join(map(slot,ar['own']))+q(len(ar['payouts']))+b''.join(map(q,ar['payouts']))+q(ar['ownSubsidy'])+q(ar['payoutTotal'])+hx(ar['coinbaseHash']);assert len(proof)==1666
 crc=lambda x:q(zlib.crc32(x)&0xffffffff,4);seal=lambda x:x+crc(x)
 def groups(rows):
  gs=[{} for _ in range(64)]
  for r in rows:
   i=r['index'];tx=hx(r['id']); sc=hx(r['script']); k=b'\x1b'+tx+q(i,max(1,(i.bit_length()+7)//8));v=struct.pack('<QHQ',r['value'],r['version'],len(sc))+sc+struct.pack('<QB',r['daa'],r['coinbase'])+b'\0';assert k not in gs[tx[0]>>2];gs[tx[0]>>2][k]=v
  return gs
 def emit(d):return b''.join(q(len(k),2)+q(len(v),4)+k+v for k,v in sorted(d.items()))
 def image(d,rev):return seal(b'KBP10DB!'+b'\1'+q(rev)+q(len(d),4)+emit(d))
 def wal(a,b,old,new,rev):
  hdr=seal(b'KBPWAL01'+q(rev-1 if rev else 0)+crc(a[:-4]))
  if rev==0:return hdr
  rem={k:v for k,v in old.items()if new.get(k)!=v};add={k:v for k,v in new.items()if old.get(k)!=v};body=q(rev-1)+q(rev)+crc(a[:-4])+crc(b[:-4])+q(len(rem),2)+q(len(add),2)+q(len(b),4)+emit(rem)+emit(add)+b;frame=seal(seal(b'FRM1'+q(len(body),4))+body);return hdr+bytes(y for x in frame for y in (0xa0|(x>>4),0xa0|(x&15)))
 old=None;prev=bytes(32);loc=[0]*64;desc=[None]*64;files={};reports=[]
 for rev,(rows,h) in enumerate(zip([a['seed'],a['childRows']],[blocks[0],blocks[-1]])):
  gg=groups(rows);changed=[];sizes=[];images=[]
  for i,g in enumerate(gg):
   beforeg=g if old is None else old[i]
   if old is not None and beforeg==g:images.append(sha(image(g,loc[i])));continue
   before=image(beforeg,loc[i]);loc[i]+=int(old is not None);after=image(g,loc[i]);log=wal(before,after,beforeg,g,loc[i]);obj=b'KBBREDO1'+q(len(before),4)+q(len(log),4)+before+log;desc[i]=q(loc[i])+q(len(g),2)+H(obj)+q(len(obj),4);changed.append(i);sizes.append(len(obj));images.append(sha(after));files['index-shard-'+sha(obj)]=obj
  n=sum(map(len,gg));man=b'KBBIDX64'+q(rev)+q(h['row'])+hx(h['id'])+hx(h['declaredRoot'])+hx(h['declaredSequence'])+q(n)+prev+b''.join(desc);man+=H(man);assert len(man)==3136;prior=prev;prev=H(man);old=gg;files['index-manifest-'+prev.hex()]=man;side=b'KBADS25!'+bytes([rev])+prev+H(proof)+proof;assert len(side)==1739;files['index-proof-'+prev.hex()]=side
  reports.append(dict(row=h['row'],revision=rev,id=h['id'],root=h['declaredRoot'],sequence=h['declaredSequence'],rows=n,previous=prior.hex(),manifest=prev.hex(),imageDigests=images,changed=changed,changedObjectsBytes=sum(sizes),stagingBytes=sum(sizes)+len(man),proofPin=sha(proof),sidecarPin=sha(side),sidecarLen=len(side),descriptors=[dict(index=i,localRevision=int.from_bytes(d[:8],'little'),rows=int.from_bytes(d[8:10],'little'),objectPin=d[10:42].hex(),objectBytes=int.from_bytes(d[42:46],'little'))for i,d in enumerate(desc)]))
 assert [r['manifest']for r in reports]==['1ccb03aaf3c4d5308be1fdafc623065a3e6f8890b8a34a947d97d1bea9789a49','c8215226e55aadafc9a462384696cfa235575b0cfccdfa64b6e43138294cba81'];assert reports[1]['changed']==[0,7,18,24,28,30,39,58] and reports[1]['stagingBytes']==56640;assert reports[0]['proofPin']=='d7018bfcf341105bb91033883156f775b2d0c5525348ba4b98abcf3b702ad468' and [r['sidecarPin']for r in reports]==['1b2379c5d85be899f13e5b6ac149f73b4d1b58ba1438aecc9f0968b2b0d8186b','af09affc0d73a14c4ed240aef9571027a169b4b753de6698053cff75c60da73d'];return reports,files
def qualification(a,source,raw):
 base=a['wire'];suffix=raw[len(base)+4:];pos=0
 assert raw==base+q(len(suffix),4)+suffix and len(raw)==552098 and len(suffix)==437582 and sha(raw)=='911f116d08930f71e592a7e255aadf544f5c5e930f1d4122a4ec3406e561f382' and sha(suffix)=='438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c'
 arc=(source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz').read_bytes();lines=gzip.decompress(arc).splitlines();blocks=a['rawBlocks']+[json.loads(lines[693])]
 def take(n):
  nonlocal pos
  assert n>=0 and pos+n<=len(suffix);b=suffix[pos:pos+n];pos+=n;return b
 def read(n):return int.from_bytes(take(n),'little')
 def packet():return take(read(4))
 assert take(8)==b'KBQUAL01' and read(2)==693
 for z in blocks:assert packet()==a['header'](z['header']) and B(a['header'](z['header']),b'BlockHash').hex()==z['header']['hash']
 assert read(2)==2
 for t in blocks[-1]['transactions']:assert packet()==a['full'](t)
 assert pos==371256 and sha(suffix[pos:])=='08c1a73c9d24e3b7b535e46076e7c5aea2db3576d12574c585f6b972cb0f8fed'
 qr=dict(digest='0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007',parentId=a['summary']['parent'],childId=a['summary']['child'],parentRoot=a['summary']['parentRoot'],childRoot=a['summary']['childRoot'],parentSequence=blocks[688]['header']['acceptedIdMerkleRoot'],childSequence=blocks[691]['header']['acceptedIdMerkleRoot'],sourcePin=sha(suffix),headerPin='d4b894532232c80f0ab76ef9ed819f2b235e8a393c2042f491ebf2e8d18a36e4',powPin='f493608505b669b052847c01e8ec37615de15ab08257ac223133c134ce60780d',pruningPoint=blocks[206]['header']['hash'],pruningRow=206,pruningSampleRow=602,selectedRow=688,orderedSources=[688,690,687,689],headerCount=693,fixedPowChecked=6,powMetTarget=0,powSkippedByArchive=True,kip21Required=True,archiveQualified=True,currentAuthorized=False,physicalWriteAllowed=False,laneReceipt='8409dbbd2034e7c82ffcb7edf1859358fa6db06208e1d0ee74d3b8e876a40a37',branchReceipt='03e8934b170fb88b5509358bba9d6a95b5bcc0a03eb818c4ffc920be963636b4',sequenceReceipt='c58d779cc5a2aef0cb7ba08d21542beb7fa56191074b2401335fde55b305f9a4',acceptedReceipt='1cf2dc55f86fe90b15e86eb7be9cb651888196d870befc709f8170cd4904fb5e')
 d=b'KBQREV01'+b''.join(blob(hx(qr[k]))for k in ['sourcePin','headerPin','powPin','parentId','childId','parentRoot','childRoot','parentSequence','childSequence','pruningPoint','acceptedReceipt','sequenceReceipt','laneReceipt','branchReceipt'])+b''.join(q(i)for i in [206,602,688,4,688,690,687,689]);assert sha(d)==qr['digest'];return qr
