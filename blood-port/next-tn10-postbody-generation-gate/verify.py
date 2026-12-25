#!/usr/bin/env python3
"""Fresh recovery test. Historical expected hashes are from the measured
pre-reset executable. A passing run writes a new receipt, never the lost one."""
from pathlib import Path
import argparse, ast, gzip, hashlib, json, runpy, shutil, struct, subprocess, tempfile
from fixture import generate,extract_original_body,body_pack,sha,hx
def H(b):return hashlib.sha256(b).digest()
def le(n,w=8):return int(n).to_bytes(w,'little')
def blob(a):return le(len(a))+a
def pack_ids(a):return le(len(a))+b''.join(map(hx,a))
def opt(s):return b'\1'+hx(s)if s is not None else b'\0'
PINS={'generation':'df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e',
'catalog':'a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c',
'lifecycle':'35bb344ff11d80b882f48b6c284f1c566663ab843c9e2acafd6e36882759c495',
'source':'19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2',
'stampPin':'fdfe4176ae9b0ad7d9a55a14543dd7e8cec08e8c5b572f03540d47012b92bddc',
'batchPin':'02ac298caa067ff34ecb983b8ed80bd835e705c1df1d0a8955160464b3e4236b',
'requirementsPin':'7b75ae9ec4652c65b2333ce496a57d6e4d930eb25b1f7418cbf1f3e0466dd8b7',
'transcriptPin':'9e387fbb954c75f6d186a7d31336ab9929c65a534c2a56ae3383743b43256775',
'checkpointPin':'b81238a3147b592ad8a072984bb100ff1a3ef9b4addbec482b34d2380a1e0bbe',
'walPin':'f247fe2903519d7a7ac95a417adb3d96ff504e2d05ff0c45fde197b6e5622e60',
'imagePin':'b870121ad98b3fbf333afe92c86273e58c5acb5609b4ea3907ec5c9094868c92'}
COUNTS=dict(candidateCount=9,missingAuthenticatedBodies=9,isolatedBodies=3,unresolvedReferences=150,sinkReported=2,relayReported=1,orphanReported=2,stageFrames=4)
BARRIERS='MissingDirect UnknownAncestorFrontier MissingHigherReference MissingDeclaredPruningReference AuthenticatedPredecessorStatus AdoptedProcessingPruning AuthenticatedDaaWindow AuthenticatedMedianWindow FullContextualHeaderValidation HistoricalValidationClock BoundBody RootAuthenticatedAcceptedPastUtxos CompleteAcceptedMergeSources ContextualTransactionRules ExactCoinbaseRewards AuthenticatedParentSequenceLanes RecomputedBodyStateCommitments DurableCurrentTn10Authority'.split()
GENESIS='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
IMAGE='3b2169a0b13e81d7cfcce9b4cc27a8dc8c3f5c92dbcdd062f751de11fbd44192'
WAL='08c894aa96b011aa5893bca5e0a221c2a08d1daca1ffdade9a11c7f23cdab9f1'
def read_frames(raw,pos):
 n=int.from_bytes(raw[pos:pos+2],'little');pos+=2;out=[]
 for i in range(n):
  direction,ln=struct.unpack_from('<BI',raw,pos);pos+=5;out.append((direction,raw[pos:pos+ln]));pos+=ln
 assert pos==len(raw);return out
def read_body(raw):
 n=int.from_bytes(raw[8:10],'little');pos=10;h=[]
 for _ in range(n):
  ln=struct.unpack_from('<I',raw,pos)[0];pos+=4;h.append(raw[pos:pos+ln]);pos+=ln
 return h,read_frames(raw,pos)
def records(raw,start):return le(len(raw))+b''.join(bytes([d])+le(start+i)+blob(v)for i,(d,v)in enumerate(raw))
def state(p):return {x.name:sha(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
def copy_state(a,b):
 b.mkdir()
 for f in a.glob('node-*'):
  if f.is_file():shutil.copyfile(f,b/f.name)
 assert state(a)==state(b)
def context(src,roster,source):
 raw=roster.read_bytes();pos=10;out=[]
 for _ in range(int.from_bytes(raw[8:10],'little')):
  pin=raw[pos:pos+32].hex();clock,n=struct.unpack_from('<QH',raw,pos+32);pos+=42
  for i in range(n):
   id=raw[pos:pos+32].hex();sz=struct.unpack_from('<I',raw,pos+32)[0];pos+=36
   if pin==source:out.append((id,raw[pos:pos+sz]))
   pos+=sz
 assert pos==len(raw)and len(out)==24
 bp=src/'blood-port';source=gzip.decompress((bp/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes());m=json.loads(source)
 assert [x[0]for x in out]==[x['id']for x in m['rows'][:24]]
 return out,{i:r['header']for (i,_),r in zip(out,m['rows'])}
def independent(src,roster,bundles,m,query):
 rows,heads=context(src,roster,PINS['source']);ids=m['ids'];canonical=dict(rows)
 genesis=GENESIS;pruning=heads[ids[0]]['pruningPoint']
 assert all(heads[i]['pruningPoint']==pruning for i in ids) and pruning not in canonical and pruning!=genesis
 sc=H(b'KBPBSCP1'+le(11,4)+b''.join(hx(x)for x in (PINS['generation'],PINS['source'],PINS['lifecycle'],pruning,ids[0],ids[-2],ids[-1]))+b'\0')
 hf=read_frames(bundles['headers'],8);observed=ids[1:]
 hp=H(b'KBPBHDR1'+records(hf,10)+le(len(observed))+b''.join(hx(i)+H(canonical[i])for i in observed)+le(10)+le(10+len(hf))+le(4)+bytes([3,12,13,14])+le(9)+b'\0\0')
 def pass_pin(k,wanted,target,q,at,start):
  headers,body_frames=read_body(bundles[k]);outside=sum(x not in observed for x in wanted)
  d=b'KBPBPAS1'+hx(target)+le(q)+le(at)+le(outside)+pack_ids(wanted)+b'\1'+records(body_frames,start)+le(len(wanted))
  for x in wanted:
   row=str(next(i for i,(id,_)in enumerate(rows)if id==x));d+=hx(x)+hx(m['bodies'][row]['digest'])
  return H(d)
 sink=pass_pin('sink',[ids[0],ids[-3]],ids[-2],29,139,30)
 relay=pass_pin('relay',[ids[-1]],ids[-1],139,250,140)
 op=H(b'KBPBORP1'+le(2)+hx(ids[-3])+b'\2'+hx(ids[-1])+b'\1')
 tr=H(b'KBPBTRN1'+sc+hp+sink+relay+op+le(25)+le(261))
 assert tr.hex()==PINS['transcriptPin'],tr.hex()
 # Independently reconstruct the source-order batch/requirement inputs with
 # real candidate read APIs and canonical original header/body data.
 prev=query(['ibd-batch-review',PINS['generation'],PINS['catalog'],PINS['lifecycle'],*ids])
 data=b'KBIBDCUR1'+b''.join(hx(x)for x in (PINS['lifecycle'],PINS['generation'],PINS['catalog'],PINS['source'],IMAGE,WAL))+le(len(ids))
 entries=prev['entries'];assert [e['id']for e in entries]==ids and prev['imagePin']==IMAGE and prev['walPin']==WAL
 bscope=src/'blood-port';original=extract_original_body(bscope);exact={x['id']:x for x in original['exact_bodies']}
 br=runpy.run_path(str(bscope/'block-body-validation/generate.py'),run_name='body_oracle')
 fn=next(x for x in ast.parse((bscope/'tn10-transaction-evidence/generate_vectors.py').read_text()).body if isinstance(x,ast.FunctionDef)and x.name=='parse')
 s={'full':br['full']};exec(compile(ast.Module(body=[fn],type_ignores=[]),'pinned parse','exec'),s)
 for i,e in zip(ids,entries):
  assert e['declaredRoot']==heads[i]['utxoCommitment'] and e['bodyRoot']==heads[i]['hashMerkleRoot'] and not e['localKnown']
  data+=le(e['ordinal'])+hx(i)+hx(e['declaredRoot'])+hx(e['bodyRoot'])+opt(e['selected'])+opt(e['bodyDigest'])+bytes([e['bodyIsolated'],dict(MissingBody=1,MissingSelected=2,MissingParent=3,CurrentAuthority=4)[e['blocker']]])
 batch=H(data);assert batch.hex()==prev['receiptPin']==PINS['batchPin']
 requirements=b'KBPBREQ1'+batch+le(len(ids))
 def frontier(i):
  result=set();todo=[i];seen=set()
  while todo:
   x=todo.pop()
   if x in seen:continue
   seen.add(x)
   if x in heads:todo.extend(heads[x]['parents'][0]['parentHashes'])
   elif x!=genesis:result.add(x)
  return sorted(result)
 refs=0
 for i,e in zip(ids,entries):
  q=query(['candidate-review',i]);idx=e['ordinal'];h=heads[i]
  assert q['row']==idx and q['candidate']==i and q['admissionAllowed'] is False and q['localKnownStatusRows']==1 and q['declaredTargetProofPassed']
  direct=h['parents'][0]['parentHashes'];assert q['directParents']==direct
  requirements+=le(idx)+hx(i)+hx(h['utxoCommitment'])+hx(h['acceptedIdMerkleRoot'])+hx(h['hashMerkleRoot'])+opt(e['selected'])+bytes([e['selected']==genesis,e['selected']==genesis])
  requirements+=pack_ids(direct)+bytes([p==genesis for p in direct])+pack_ids(frontier(i))+le(len(q['writeBarriers']))+bytes(BARRIERS.index(x)+1 for x in q['writeBarriers'])
  requirements+=bytes([e['bodyIsolated']])
  if e['bodyIsolated']:
   o=exact[i];txs=list(map(hx,o['preimages']));tids=o['transaction_ids'];full=o['full_hashes']
   assert e['bodyDigest']==sha(b'BTN10BODY1'+hx(i)+le(len(txs))+b''.join(map(blob,txs)))==q['body']['bodyDigest']
   assert all(sha1==hashlib.blake2b(t,key=b'TransactionHash',digest_size=32).hexdigest()for sha1,t in zip(full,txs))
   needs=[]
   for j,raw in enumerate(txs):
    t=s['parse'](raw)
    for k,p in enumerate(t['inputs']):
     z=p['previousOutpoint'];needs.append((j,k,tids[j],full[j],z['transactionId'],z['index']))
   refs+=len(needs)
   requirements+=hx(e['bodyDigest'])+le(len(tids))+b''.join(hx(x)+hx(y)for x,y in zip(tids,full))+le(len(needs))+le(len({(z[-2],z[-1])for z in needs}))
   requirements+=b''.join(le(j)+le(k)+hx(id)+hx(f)+hx(p)+le(n,4)for j,k,id,f,p,n in needs)
 assert refs==150
 req=H(requirements);assert req.hex()==PINS['requirementsPin'],req.hex()
 # Independently reconstruct the actual diagnostic projection journal.
 # Genesis root from locally captured current gate proof, not network.
 local=query(['candidate-review',ids[0]])
 assert local['localGenesis']==genesis
 # Root is immutable genesis metadata in the pinned source, mapped from
 # previous native gate receipt (not a current candidate root).
 previous=(bscope/'next-tn10-commit-regression/VERIFIED.json').read_bytes();assert sha(previous)=='ce6580986c631cce355ce4260e0a9325a51e24a837068712afa869a585f89cd0';ck=json.loads(previous)
 # Prior published metadata is intentionally checked from pinned genesis receipt.
 gp=(bscope/'tn10-local-predecessor-authority/source-receipt.json').read_bytes()
 assert sha(gp)=='55acf3997eb18fbc48c9e9a72b45b686de4c97ae25505f9daac3462fb6934cbe'
 gs=json.loads(gp);root=gs['empty_utxo_root'];assert gs['genesis']==genesis and ck['genesis_root']==root=='544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0'
 stamp=H(b'KBPBSTP1'+sc+hx(PINS['catalog'])+hx(genesis)+hx(root)+hx(IMAGE)+hx(WAL)+batch+req)
 assert stamp.hex()==PINS['stampPin']
 old=bscope/'next-tn10-ibd-batch-staging/verify_archive.py'
 # Execute only pinned pure serializer functions, not archive producer.
 source=old.read_bytes();assert sha(source)=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f';nodes=ast.parse(source).body;names={'h','le','crc','row','snapshot','wal_header','frame'}
 funcs=[x for x in nodes if isinstance(x,ast.FunctionDef)and x.name in names];import zlib
 oracle={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=funcs,type_ignores=[]),'journal oracle','exec'),oracle)
 def row(phase,chain):return [(b'\x1c\x01',b'KBPBGEN1'+bytes([phase])+stamp+batch+req+sc+hp+chain)]
 chain=H(b'KBPBPRE1');r=row(0,chain);base=oracle['snapshot'](r,0);wal=oracle['wal_header'](base,0);ends=[]
 for j,d in enumerate((sink,relay,op,tr)):
  chain=H(b'KBPBCHN1'+chain+bytes([j+1])+d+stamp*(2 if j<3 else 1));n=row(j+1,chain);wal+=oracle['frame'](r,n,j);r=n;ends.append(len(wal))
 im=oracle['snapshot'](r,4)
 assert len(base)==234 and len(wal)==5624 and ends==[1424,2824,4224,5624]
 assert sha(base)==PINS['checkpointPin'] and sha(wal)==PINS['walPin'] and sha(im)==PINS['imagePin']
 return base,wal,ends,root is not None
def run(a):
 b,m=generate(a.source,a.latest,a.protoc)
 assert {k:len(v)for k,v in b.items()}==dict(headers=14511,sink=9897,relay=13577,orphans=76)
 latest=state(a.latest);older=state(a.older);assert len(latest)==70 and len(older)==29
 with tempfile.TemporaryDirectory(prefix='postbody-recovery-')as tmp:
  w=Path(tmp);st=w/'latest';old=w/'older';copy_state(a.latest,st);copy_state(a.older,old)
  r=a.latest/'split/consumer/expanded24.roster';rp=m['rosterPin'];assert sha(r.read_bytes())==rp
  fixed=[str(a.binary),'--offline-acquire',str(st/'node'),str(r),rp]
  def immutable():assert state(st)==latest==state(a.latest) and state(old)==older==state(a.older)
  def query(params):
   z=subprocess.run(fixed+params,capture_output=True,text=True,timeout=420);immutable();assert z.returncode==0,(params,z.stdout,z.stderr);return json.loads(z.stdout)
  base,wal,ends,full_stamp=independent(a.source,r,b,m,query)
  calls=[]
  def call(name,data=b,extra=(),deny=False,badpin=None):
   args=[*fixed,'offline-postbody-generation-review',PINS['source']]
   for k in ('headers','sink','relay','orphans'):
    p=w/(name+'-'+k+'.bin');p.write_bytes(data[k]);args.extend([str(p),badpin if k=='headers'and badpin else sha(data[k])])
   q=subprocess.run(args+list(map(str,extra)),capture_output=True,text=True,timeout=420);immutable()
   calls.append(dict(case=name,exit=q.returncode))
   if deny:assert q.returncode==2 and not q.stdout,(name,q.stdout,q.stderr);calls[-1]['refusal']=q.stderr.strip();return None
   assert q.returncode==0,(name,q.stdout,q.stderr);v=json.loads(q.stdout)
   assert all(v[k]==x for k,x in PINS.items())and all(v[k]==x for k,x in COUNTS.items())
   assert v['structuralAuditComplete']and not any(v[k]for k in ('localMissingIndexAuthenticated','actualOrphanValidationAuthenticated','currentStateImportAllowed','synced','stateWritten'))
   assert hx(v['checkpoint'])==base and hx(v['wal'])==wal
   return v
  def recover(name,cp,ww,deny=False,data=b):
   p=w/(name+'.checkpoint');p.write_bytes(cp);q=w/(name+'.wal');q.write_bytes(ww)
   return call(name,data,['recover',p,q],deny)
  good=call('complete-cold')
  assert call('repeat-cold')==good
  assert recover('exact-byte-recovery',base,wal)==good
  assert recover('exact-repeat-recovery',base,wal)==good
  for i in range(7):call('stale-boundary-'+str(i),extra=['alternate',i,old/'node'],deny=True)
  for name,cut in [('header-only',24),('first-stage-only',ends[0]),('torn-second',ends[1]-1),('torn-final',ends[-1]-1)]:recover(name,base,wal[:cut],True)
  c=bytearray(wal);c[ends[0]+10]^=1;recover('corrupt-stage',base,bytes(c),True)
  recover('torn-base',base[:-1],wal,True)
  foreign=dict(b);x=bytearray(b['orphans']);x[42]=1;foreign['orphans']=bytes(x)
  recover('alternate-orphan-foreign-wal',base,wal,True,foreign)
  partial=dict(b);partial['relay']=b['relay'][:-1];call('partial-relay',partial,deny=True)
  call('wrong-header-pin',badpin='00'*32,deny=True)
  assert len(calls)==20
  return dict(scope='Fresh recovered native source test: historical captured TN10 reports and diagnostic-only exact journal, no current history/adoption',nativeBinarySha256=sha(a.binary.read_bytes()),verifiedCases=len(calls),unchangedLatest=len(latest),unchangedOlder=len(older),fullStampIndependentlyDerived=full_stamp,receipt={k:good[k]for k in PINS|COUNTS},calls=calls)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('binary','source','latest','older','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'))
 a=p.parse_args();v=run(a);a.receipt.write_text(json.dumps(v,indent=2)+'\n');print('PASS',v['verifiedCases'],'new native recovery cases; all 99 state files unchanged')
