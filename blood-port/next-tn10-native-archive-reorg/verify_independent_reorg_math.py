from pathlib import Path
import hashlib,gzip,json,struct,zlib,importlib.util
M=Path(__file__).resolve().parent.parent/'next-tn10-native-archive-admission/verify_independent_archive_math.py'
assert hashlib.sha256(M.read_bytes()).hexdigest()=='61b72f8abef5d72cb20cf7024505700c6ec26f7ab3acf4542fa8e85ff295a42b'
s=importlib.util.spec_from_file_location('verified_archive25_oracle',M);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
H=m.H;sha=m.sha;q=m.q;hx=m.hx;blob=m.blob;B=m.B
hp=lambda xs:q(len(xs))+b''.join(map(blob,xs))

def source26(source,oracle,raw):
 a=m.fixture(source,oracle);qr=m.qualification(a,source,raw);arc=(source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz').read_bytes();blocks=a['rawBlocks']+[json.loads(gzip.decompress(arc).splitlines()[693])];heads=[z['header']for z in blocks];ids=[hx(x['hash'])for x in heads];lookup={v:i for i,v in enumerate(ids)};work=[(int(h['blueWork'],16),i)for h,i in zip(heads,ids)];parents=[]
 for i,h in enumerate(heads):
  if not i:parents.append(None);continue
  ps=[lookup[hx(x)]for x in h['parentsByLevel'][0]];assert max(ps,key=lambda j:work[j])==ps[0];parents.append(ps[0])
 def path(i):
  out=[]
  while i is not None:out.append(i);i=parents[i]
  return out[::-1]
 oldpath=path(692);newpath=path(691);assert len(oldpath)==len(newpath)==234 and oldpath[:-1]==newpath[:-1] and oldpath[-2]==688 and oldpath[-1]==692 and newpath[-1]==691;assert work[691]>work[692] and work[691][0]==work[692][0];before=list(map(ids.__getitem__,oldpath));after=list(map(ids.__getitem__,newpath));ix=lambda v:H(b'KBVRIX01'+q(0)+hp(v));ix0,ix1=ix(before),ix(after);assert ix0.hex()=='934ffc9fa7a9ff3eecd04a86fcaa60077b2b381973e953c1188495c600ca2d92' and ix1.hex()=='9ad208d0dd935f293548fb9bfbbd835d3a0d6216991d5227a0db7cc0919ef2c1'
 ops=[(0,233,ids[692]),(1,233,ids[692]),(2,233,ids[691]),(3,233,ids[691]),(4,233,b'')];ip=H(b'KBVRIP01'+blob(ix0)+blob(ix1)+blob(ids[688])+hp([ids[692]])+hp([ids[691]])+q(len(ops))+b''.join(bytes([k])+q(i)+blob(h)for k,i,h in ops));assert ip.hex()=='8c8a14d32e54d420722f894e29ca255ee5b52c63ffd5fc21c596d000acafd9d5'
 key=lambda r:(r['id'],r['index']);state={key(r):r for r in a['childRows']};prior={key(r):r for r in a['seed']};reverse=state.copy()
 for r in a['added']:assert reverse.pop(key(r))==r
 for r in a['removed']:assert key(r)not in reverse;reverse[key(r)]=r
 assert reverse==prior
 for r in a['removed']:assert reverse.pop(key(r))==r
 for r in a['added']:assert key(r)not in reverse;reverse[key(r)]=r
 assert reverse==state and heads[691]['utxoCommitment']==heads[692]['utxoCommitment'] and heads[691]['acceptedIdMerkleRoot']==heads[692]['acceptedIdMerkleRoot'] and heads[691]['hashMerkleRoot']!=heads[692]['hashMerkleRoot'] and heads[691]['parentsByLevel']==heads[692]['parentsByLevel'] and heads[691]['daaScore']==heads[692]['daaScore']==690
 def rd(r):return blob(hx(r['id']))+q(r['index'])+q(r['value'])+q(r['version'])+blob(hx(r['script']))+q(r['daa'])+bytes([int(r['coinbase']),0])
 def diff(add,remove):return H(b'KBVDIF01'+q(len(add))+b''.join(rd(r)for r in sorted(add,key=key))+q(len(remove))+b''.join(rd(r)for r in sorted(remove,key=key)))
 dp=diff(a['added'],a['removed']);net=diff([],[]);assert dp.hex()=='b424b776d191c3aa9cd88168e8cc45bdafcf040c7122d856a8093310bf35b1f3' and net.hex()=='0f2152603cb398aeeab6f1689819b6d0da946fd16815cb2b83c217d4129671f3';ar=m.admission(a);recs=[(hx(b['id']),[(hx(x['id']),x['ordinal'])for x in b['slots']if x['outcome'] in ('AcceptedSelectedCoinbase','AcceptedOrdinary')])for b in ar['batches']];assert sum(len(ts)for _,ts in recs)==5
 rp=blob(ids[691])+q(len(recs))+b''.join(blob(sid)+q(len(ts))+b''.join(blob(tid)+q(i)for tid,i in ts)for sid,ts in recs);pathwire=hp([ids[691]])+hp([ids[692]])
 nfp=H(b'KBVSNP01'+blob(bytes(range(5)))+pathwire+q(1)+rp);nnp=H(b'KBVSNP01'+blob(bytes(range(4)))+pathwire+q(0));views=[H(b'KBRGSV26\1'+pathwire+q(1)+rp),H(b'KBRGSV26\1'+pathwire+q(0)),H(b'KBRGSV26\0')];assert nfp.hex()=='872980f87f2f08e66197985e6bd54d698e620ff152a273b10276185039c78012' and nnp.hex()=='753053a1d096f65c1ae4d421fbfd1c32475079c10ba52440586a93e1eaffe037'
 assert sha(oracle.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71';s=importlib.util.spec_from_file_location('old_sibling_tx_oracle',oracle);b=importlib.util.module_from_spec(s);s.loader.exec_module(b);oldbody=[a['full'](t)for t in blocks[692]['transactions']];newbody=[a['full'](t)for t in blocks[691]['transactions']];oldids=[b.txid(b.parse_tx(t)).hex()for t in oldbody];newids=[b.txid(b.parse_tx(t)).hex()for t in newbody];assert oldbody[0]==newbody[0] and oldbody[1]!=newbody[1] and b.merkle(B(t,b'TransactionHash')for t in oldbody).hex()==heads[692]['hashMerkleRoot'];t=blocks[692]['transactions'][1];i=t['inputs'][0];op=i['previousOutpoint'];prev=state[(op['transactionId'],op['index'])];assert prev['value']==654 and [o['value']for o in t['outputs']]==[327,326] and prev['value']-sum(z['value']for z in t['outputs'])==1 and not prev['coinbase'] and prev['daa']==690
 pt=hx(prev['id'])+q(prev['index'],4);script=q(prev['version'],2)+blob(hx(prev['script']));outs=b''.join(q(o['value'])+hx(o['scriptPublicKey'])[:2]+blob(hx(o['scriptPublicKey'])[2:])for o in t['outputs']);k=b'TransactionSigningHash';dig=B(q(0,2)+B(pt,k)+B(q(i['sequence']),k)+B(b'\x01',k)+pt+script+q(prev['value'])+q(i['sequence'])+b'\x01'+B(outs,k)+q(t['lockTime'])+bytes(20)+q(0)+bytes(32)+b'\x01',k);vp=source/'blood-port/signature-verification/generate_vectors.py';sr=vp.read_bytes();assert sha(sr)=='4883c5231e5766d7fdb6493cd918e704ad48a5ead76179144345586d3cc1a40d';vo={'__file__':str(vp),'__name__':'read_only'};exec(compile(sr.decode().split('def h(b):',1)[0],str(vp),'exec'),vo);assert vo['verify']('schnorr',hx(prev['script'])[1:-1],dig,hx(i['signatureScript'])[1:-1])=='Valid' and dig.hex()=='5a153a679a527744d840a5b274c81b310458010ba5eb6eec57d2c263612d5a77';assert not any(x[0]==oldids[1]for x in state)and key(prev) in state
 own=[dict(row=692,ordinal=i,id=b.txid(b.parse_tx(t)).hex(),fullHash=B(t,b'TransactionHash').hex(),canonicalPin=sha(t),outcome='OwnCoinbaseCheckedNotApplied' if i==0 else 'OwnOrdinaryCheckedNotApplied',fee=i)for i,t in enumerate(oldbody)];assert own[1]['id']=='b3b221a3cbc0c39cb47484ac8633c564b9023b6384bfbc85e2679a223fa8edb5';old_ar={**ar,'row':692,'id':ids[692].hex(),'own':own,'ownExcludedIds':oldids};assert old_ar['coinbaseHash']==own[0]['fullHash'] and old_ar['ownFees']==1 and oldids==old_ar['ownExcludedIds'];ownproof=dict(id=oldids[1],signatureDigest=dig.hex(),verifiedOriginalSignature=True,prevId=prev['id'],prevIndex=prev['index'],prevValue=654,values=[327,326],fee=1,notApplied=True,storageMass=t['storageMass']);assert ownproof['storageMass']==45
 suffix=raw[len(a['wire'])+4:];at=0
 def take(n):
  nonlocal at
  assert at+n<=len(suffix);v=suffix[at:at+n];at+=n;return v
 def u(n):return int.from_bytes(take(n),'little')
 def packet():return take(u(4))
 assert take(8)==b'KBQUAL01' and u(2)==693
 for h in heads:assert packet()==a['header'](h)
 assert u(2)==2
 for t in oldbody:assert packet()==t
 assert u(2)==410
 vers=[(take(32),u(8),take(32),take(32))for _ in range(410)];assert u(2)==205;markers=[]
 for _ in range(205):
  bs,bi,typ,c=u(8),take(32),u(1),u(2);assert typ==0 and c==2;markers.append((bs,bi,[take(32)for j in range(c)]))
 assert u(2)==2;lanes=[(take(20),take(32),take(32),u(8))for _ in range(2)];lr,pc,ps=take(32),take(32),take(32);assert u(1)==4;br=[]
 for _ in range(4):
  bid=take(32);score=u(8);r0,r1=take(32),take(32);assert u(2)==2;leaves=[(take(32),take(32))for j in range(2)];assert u(2)==2;touch=[]
  for j in range(2):
   k=take(32);v=u(1);assert v==1;touch.append((k,take(32)))
  br.append((bid,score,r0,r1,leaves,touch))
 assert at==len(suffix) and br[2][1:]==br[3][1:] and br[2][0]==ids[692]and br[3][0]==ids[691]
 bl=lambda tag,x:b.blake3.keyed(x,tag.encode());Z=bytes(32);empt=[Z]
 for _ in range(256):empt.append(bl('SeqCommitActiveNode',empt[-1]*2))
 def prefix(k,d):return (int.from_bytes(k,'big')&(((1<<256)-1)^((1<<(256-d))-1))).to_bytes(32,'big')
 def bit(k,d):return (k[d//8]>>(7-d%8))&1
 def make_tree(ls):
  nodes={}
  def walk(ls,d):
   if not ls:return empt[256-d]
   if len(ls)==1:
    k,v=ls[0];nodes[d,prefix(k,d)]=k+v;return bl('SeqCommitActiveCollapsedNode',k+v)
   left=walk([x for x in ls if not bit(x[0],d)],d+1);right=walk([x for x in ls if bit(x[0],d)],d+1);h=bl('SeqCommitActiveNode',left+right);nodes[d,prefix(ls[0][0],d)]=h;return h
  return walk(sorted(ls),0),nodes
 fps=[];branch_nodes=[]
 for block,score,r0,r1,leaves,touch in br[2:]:
  assert [k for k,v in leaves]==[k for k,v in touch];h0,n0=make_tree(leaves);h1,n1=make_tree([(k,bl('SeqCommitActiveLeaf',t+q(score)))for k,t in touch]);assert h0==r0 and h1==r1 and set(n0)==set(n1) and len(n1)==6;changes=[(d,k,v)for (d,k),v in sorted(n1.items())if n0[d,k]!=v];assert len(changes)==6;md=max(d for d,k,v in changes);assert md==4;leaf=[k for k,t in touch];d=b'KBSMFL01'+blob(block)+q(score)+blob(r1)+bytes([md])+q(len(changes))+b''.join(bytes([d])+blob(k)+blob(v)for d,k,v in changes)+hp(leaf)+hp([])+hp([])+q(len(touch))+b''.join(blob(k)+blob(t)for k,t in touch);fps.append(H(d));branch_nodes.append([(d,k.hex(),v.hex())for d,k,v in changes])
 assert branch_nodes[0]==branch_nodes[1] and [f.hex()for f in fps]==['34b312dc6f844012a3194580e2c8eaf3711743e97c5d2323b8819770dd762c05','5505509b244eaae9f42c18701b30bdaf156321fe143dc4a3ad9e25d23300ecf2'];src=hx(qr['sourcePin']);qp=hx(qr['digest']);root=hx(qr['childRoot']);seq=hx(qr['childSequence']);ln=br[2][3]
 def reorg_state(tip,fp,ixx):
  vals=[src,qp,tip,ids[688],root,seq,ln,fp,ixx,tip];d=H(b'KBRGST26'+b''.join(map(blob,vals))+q(233)+q(691)+q(1164)+q(2)+q(6));return dict(zip(('source','qualification','tip','common','utxoRoot','sequenceRoot','laneRoot','branchFlush','indexPin','laneVersionBlock'),[x.hex()for x in vals]),highest=233,score=691,utxoRows=1164,laneVersions=2,branchNodes=6,digest=d.hex())
 before_state=reorg_state(ids[692],fps[0],ix0);after_state=reorg_state(ids[691],fps[1],ix1);assert before_state['digest']=='1d94c3d3fc9fee4a8493834766fa43f6d077e63eea4be350d747c7166d5ffb40' and after_state['digest']=='af9dba5ff165184b3f4fae914f3da1472a9b18a33f5e87560d4e2ee2f3d7ea84'
 diffp=hx('d49888f4ddeb7496afee79e514254cb676cb3c89400bbb8dd58977852c4e8b4b');journal=hx('4bc7c17def498f7e71113ced01e7f861e3961489ea4f8dd17a53a4c3d1ee151b');ss=hx(qr['sequenceReceipt']);ll=hx(qr['laneReceipt']);bb=hx(qr['branchReceipt']);aa=hx(qr['acceptedReceipt']);upstream=[('consensus/src/processes/traversal_manager.rs','f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae'),('consensus/src/model/stores/selected_chain.rs','cc6d6ec4e8d4790c62bd7e844b5cadf044b6a7c32bb679930f6518b99815070f'),('consensus/src/pipeline/virtual_processor/processor.rs','dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb'),('consensus/notify/src/notification.rs','bebccce95840f5a249a2700583e7de6a8a2477a808c1f77ff2fc2f43e739d715')]
 for path,pin in upstream:assert sha((source/path).read_bytes())==pin,(path,pin)
 od=hx(before_state['digest']);nd=hx(after_state['digest']);d=b'KBRGJN26'+b''.join(map(blob,[qp,src,od,nd,diffp,journal,ss,ll,bb,aa,dp,dp,net,ip,nfp,nnp,*views,*[hx(p)for f,p in upstream]]))+hp([ids[692]])+hp([ids[691]])+blob(bytes(range(4)))+q(5)+b''.join(bytes([k])+q(i)+blob(h)for k,i,h in ops)+b''.join(map(q,[4,10,0,0,5,1,490]));base=H(d);assert base.hex()=='810c077db038c529df91d357bc56bad5bff829a22f4d818586297804a7bf7acd'
 d0=b'KBRAOD26'+b''.join(map(blob,[src,aa,ids[692],ids[688],hx(ar['priorRoot']),root,hx(own[0]['fullHash'])]))+b''.join(map(q,[692,1158,1164,5,1,5,0,3,176000000005,44000000000,4,*ar['payouts'],2]))+b''.join(q(x['row'])+q(x['ordinal'])+blob(hx(x['id']))+blob(hx(x['fullHash']))+q(x['fee'])for x in own);op=H(d0);fin=H(b'KBRGVA26'+b''.join(map(blob,[base,op,ids[692],root,od,nd])));assert len(d0)==624 and op.hex()=='9e25be7cda23482be62cc46d340a73cf94d84efa3786a63c5ffb0df3b35c0299' and fin.hex()=='ee991dc924e5096a04270360561ff0588a69fd17687bd0329983672fd0f7c531'
 accepted=[dict(id=ids[691].hex(),sources=[dict(id=sid.hex(),accepted=[dict(id=tid.hex(),ordinal=i)for tid,i in ts])for sid,ts in recs])];nview=dict(added=[ids[691].hex()],removed=[ids[692].hex()],acceptance=accepted);blankview={**nview,'acceptance':[]};notif=dict(digest=nfp.hex(),events=list(range(5)),sourceReads=1,**nview);none=dict(digest=nnp.hex(),events=list(range(4)),sourceReads=0,**blankview)
 report=dict(digest=fin.hex(),baseDigest=base.hex(),oldAdmissionPin=op.hex(),qualification=qp.hex(),source=src.hex(),before=before_state,after=after_state,removed=[ids[692].hex()],added=[ids[691].hex()],chainOps=[dict(kind=['DeleteReverse','DeleteForward','WriteReverse','WriteForward','Highest'][k],index=i,hash=h.hex())for k,i,h in ops],logicalActions=list(range(4)),netRemove=0,netAdd=0,reverseRemove=10,reverseAdd=4,forwardRemove=4,forwardAdd=10,oldDiff=dp.hex(),newDiff=dp.hex(),netDiff=net.hex(),indexPlan=ip.hex(),diffReceipt=diffp.hex(),journalReceipt=journal.hex(),sequenceReceipt=ss.hex(),laneReceipt=ll.hex(),branchReceipt=bb.hex(),acceptanceReceipt=aa.hex(),notification=notif,noSubscription=none,fullSubscriber=nview,withoutIds=blankview,inactiveSubscriber=None,subscriberPins=[x.hex()for x in views],acceptedCount=5,pruneCutoff=490,oldAcceptedPastChecked=True,oldBodyRootChecked=True,oldOwnAdmissionChecked=True,newArchiveQualified=True,archiveReorgReviewed=True,currentAuthorized=False,physicalWriteAllowed=False,notificationDispatchAllowed=False)
 return dict(archive=a,qualification=qr,oldAdmission=old_ar,newAdmission=ar,oldOwnProof=ownproof,reorg=report,paths=[before,after],rows=a['childRows'],heads=heads,selectedRows=[oldpath,newpath],branchNodes=branch_nodes,sourcePins=dict(upstream))

def physical26(a):
 rr=a['reorg'];paths=a['paths'];heads=a['heads'];ids=[hx(h['hash'])for h in heads];crc=lambda x:q(zlib.crc32(x)&0xffffffff,4);seal=lambda x:x+crc(x)
 def emit(d):return b''.join(q(len(k),2)+q(len(v),4)+k+v for k,v in sorted(d.items()))
 def image(d,rev):return seal(b'KBP10DB!'+b'\1'+q(rev)+q(len(d),4)+emit(d))
 def wal(a,b,old,new,rev):
  hdr=seal(b'KBPWAL01'+q(rev-1 if rev else 0)+crc(a[:-4]))
  if rev==0:return hdr
  rem={k:v for k,v in old.items()if new.get(k)!=v};add={k:v for k,v in new.items()if old.get(k)!=v};body=q(rev-1)+q(rev)+crc(a[:-4])+crc(b[:-4])+q(len(rem),2)+q(len(add),2)+q(len(b),4)+emit(rem)+emit(add)+b;frame=seal(seal(b'FRM1'+q(len(body),4))+body);return hdr+bytes(y for x in frame for y in (0xa0|(x>>4),0xa0|(x&15)))
 def bundle(kind,old,new,rev,files):
  before=image(old,0);after=image(new,rev);log=wal(before,after,old,new,rev);obj=b'KBBREDO1'+q(len(before),4)+q(len(log),4)+before+log;files[kind+sha(obj)]=obj
  return dict(object=sha(obj),base=sha(before),wal=sha(log),image=sha(after),objectBytes=len(obj),baseBytes=len(before),walBytes=len(log),imageBytes=len(after),rows=len(new))
 groups=[{}for _ in range(64)]
 for r in a['rows']:
  i=r['index'];tx=hx(r['id']);sc=hx(r['script']);k=b'\x1b'+tx+q(i,max(1,(i.bit_length()+7)//8));v=struct.pack('<QHQ',r['value'],r['version'],len(sc))+sc+struct.pack('<QB',r['daa'],r['coinbase'])+b'\0';assert k not in groups[tx[0]>>2];groups[tx[0]>>2][k]=v
 files={};shards=[];desc=[]
 for i,g in enumerate(groups):
  r=bundle('state-shard-',g,g,0,files);shards.append(dict(index=i,**r));desc.append(q(0)+q(len(g),2)+hx(r['object'])+q(r['objectBytes'],4))
 assert len(files)==64 and sum(x['objectBytes']for x in shards)==122888
 forwards=[{b'\x14'+q(i):x for i,x in enumerate(v)}|{b'\x16':q(233)}for v in paths];reverses=[{b'\x15'+x:q(i)for i,x in enumerate(v)}for v in paths];assert [len(d)for d in forwards]==[235,235] and [len(d)for d in reverses]==[234,234]
 for old,new in (forwards,reverses):assert sum(new.get(k)!=v for k,v in old.items())==sum(old.get(k)!=v for k,v in new.items())==1
 prev=bytes(32);prevcombined=bytes(32);rep=[];tips=[692,691]
 for rev,row in enumerate(tips):
  h=heads[row];st=rr[['before','after'][rev]];root=hx(h['utxoCommitment']);seq=hx(h['acceptedIdMerkleRoot']);man=b'KBBIDX64'+q(rev)+q(row)+ids[row]+root+seq+q(1164)+prev+b''.join(desc);man+=H(man);assert len(man)==3136;previous=prev;prev=H(man);files['state-manifest-'+prev.hex()]=man;f=bundle('reorg-forward-',forwards[0],forwards[rev],rev,files);r=bundle('reorg-reverse-',reverses[0],reverses[rev],rev,files)
  marker=b'KBRGC261'+q(rev)+q(row)+b''.join([hx(rr['source']),hx(rr['qualification']),hx(rr['digest']),hx(st['digest']),ids[row],ids[688],root,seq,hx(st['laneRoot']),hx(st['branchFlush']),hx(st['indexPin']),ids[row],prev,*[hx(f[z])for z in ('object','base','wal','image')],*[hx(r[z])for z in ('object','base','wal','image')],prevcombined])+q(233)+q(691)+q(1164)+q(2)+q(6);marker+=H(marker);assert len(marker)==800;olderCombined=prevcombined;prevcombined=H(marker);files['reorg-generation-'+prevcombined.hex()]=marker;rep.append(dict(revision=rev,row=row,manifest=prev.hex(),previousStateManifest=previous.hex(),combined=prevcombined.hex(),previousCombined=olderCombined.hex(),forward=f,reverse=r,stateImages=[x['image']for x in shards],shards=shards))
 assert [r['manifest']for r in rep]==['d532b50dd3cb3e0af907c37df960559f5febeba9bd0b007349854cb127580982','2ebb13b40052977b8d0c39ce9a2c8734442bfd696a5c9326a5fd835ec7f6b8b1'] and [r['combined']for r in rep]==['7005a6b5b097789f6ed1d6f68ca52e3cc9cf8b95c2e8af4925eabbdc4408ae48','480095a2a705331e1734ded0984acb14e77f8d84fe3cc75503804681bc204e87'];assert len(files)==72;return rep,files
