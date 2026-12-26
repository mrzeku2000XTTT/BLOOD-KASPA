#!/usr/bin/env python3
"""Independent original archive lane provenance and canonical Rust
OwnedSmtProof wire oracle. No live/current state, no captured payload as
oracle. Prove() sets tail bitmap bits to 1, unlike earlier mathematically
valid fixture witnesses whose unused bitmap tail was zero."""
from pathlib import Path
import sys,runpy,json,hashlib,collections
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
a=runpy.run_path(str(P/'archive-dynamic-joint-rpc-range/rpc_oracle.py'),run_name='original_graph')
proto,roundtrip,topology,chain_from=(a[k]for k in ('proto','roundtrip','topology','chain_from'))
k=runpy.run_path(str(P/'kip21-smt-proof-stream/generate.py'),run_name='prior_original_math')
b3,tree,leaf,seq,bit,E,canon,quote=(k[x]for x in ('b3','tree','leaf','seq','bit','E','canon','quote'))
sha=lambda raw:hashlib.sha256(raw).hexdigest();le=lambda n:int(n).to_bytes(8,'little');hx=bytes.fromhex;Z=bytes(32)
CB=b3('SeqCommitLaneKey',b'\1'+bytes(19));NATIVE=b3('SeqCommitLaneKey',bytes(20))
FOREIGN=CB[:-1]+bytes([CB[-1]^1]);KEYS=[CB,NATIVE,Z,FOREIGN]
def canonical_proof(items,key):
 # Independent top-down semantic tree, original prove walk and terminal
 # encoding. Tail bitmap ones for exact Rust generation, not merely
 # verifier-equivalent prior fixture bytes. Full/empty-root/nonmember and
 # CollapsedOther all distinct.
 assert len({a for a,b in items})==len(items) and all(len(a)==len(b)==32 and b!=Z for a,b in items) and len(key)==32
 active=list(items);bitmap=bytearray([255]*32);siblings=[];d=0
 while d<256 and len(active)>1:
  side=bit(key,d);other=[x for x in active if bit(x[0],d)!=side]
  if other:
   h=tree(other,d+1);assert h!=E[255-d];bitmap[d//8]&=255^(1<<(d%8));siblings.append(h)
  active=[x for x in active if bit(x[0],d)==side];d+=1
 if d==256 or not active:terminal=b'\0';leaf_value=active[0][1]if active else None
 elif active[0][0]==key:terminal=bytes([1,d]);leaf_value=active[0][1]
 else:terminal=bytes([2,d])+active[0][0]+active[0][1];leaf_value=None
 result=bytes(bitmap)+terminal+b''.join(siblings)
 return result,leaf_value
def verify_root(key,value,wire):
 tag=wire[32];d=256 if tag==0 else wire[33];off={0:33,1:34,2:98}[tag]
 assert all(wire[i//8]&(1<<(i%8)) for i in range(d,256))
 n=sum(not bool(wire[i//8]&(1<<(i%8)))for i in range(d));assert len(wire)==off+n*32
 if value is not None:
  assert tag!=2;x=k['coll'](key,value)
 elif tag==2:
  foreign,foreign_leaf=wire[34:66],wire[66:98];assert foreign!=key and all(bit(foreign,i)==bit(key,i)for i in range(d));x=k['coll'](foreign,foreign_leaf)
 else:
  assert tag==0;x=Z
 for i in range(d-1,-1,-1):
  if wire[i//8]&(1<<(i%8)):s=E[255-i]
  else:n-=1;s=wire[off+n*32:off+(n+1)*32];assert s!=E[255-i]
  x=k['node'](s,x)if bit(key,i)else k['node'](x,s)
 assert n==0;return x
def source():
 g=topology();p=P/'kip21-smt-proof-stream/FIXTURES.json';assert sha(p.read_bytes())=='45436a9307bdbb65c89194883d9c13065004a2324575d4d39d4c17e4a5e47e27'
 f=json.loads(p.read_text());assert f['finality']==200 and f['actual_archive_rows']==320
 rows={x['row']:x for x in f['actual']};heads=[b['header']for b in g['blocks']];pre=b'KBLSRPC1'+le(len(rows));counts=collections.Counter()
 for i,r in sorted(rows.items()):
  h=heads[i];sp=g['selected'][i];sc=sp
  while sc and heads[sc]['blueScore']>=h['blueScore']-200:sc=g['selected'][sc]
  assert r['point']==h['hash'] and r['blue_score']==h['blueScore'] and r['parent']==sp and r['shortcut']==sc
  assert r['sequence']==h['acceptedIdMerkleRoot'] and r['parent_seq']==heads[sp]['acceptedIdMerkleRoot'] and r['shortcut_seq']==heads[sc]['acceptedIdMerkleRoot']
  assert k['blockhash'](h)==h['hash']
  leaves=[(hx(l['key']),leaf(hx(l['tip']),l['score']))for l in r['lanes']]
  assert all(l['key']in (CB.hex(),NATIVE.hex())and 0<=h['blueScore']-l['score']<=200 for l in r['lanes'])
  assert tree(leaves).hex()==r['root'] and seq(hx(r['root']),hx(r['payload']),hx(r['parent_seq']),hx(r['shortcut_seq'])).hex()==r['sequence']
  pre+=le(i)+hx(r['point'])+le(sp)+le(sc)+le(r['blue_score'])+b''.join(hx(r[q])for q in ('root','payload','parent_seq','shortcut_seq','sequence'))+le(len(leaves))
  for l in sorted(r['lanes'],key=lambda l:l['key']):pre+=hx(l['key'])+hx(l['tip'])+le(l['score'])
  counts[len(leaves)]+=1
 assert counts[1]+counts[2]==320
 floor=rows[206];assert floor['point']=='7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860'and floor['root']=='89e27316bd419e77fc3f97f767c0221d36d08df4f360f7fa6e43771d4c6ec277'
 # Verify previous archive snapshot metadata independently; its
 # verifier-equivalent proof fixture may omit ignored tail bits.
 old=P/'archive-smt-witness-loopback/FIXTURES.json';assert sha(old.read_bytes())=='6d036afd32f86f2b605617ce24a8414422a7ca277e26a28407001d0a481c4bdf';x=json.loads(old.read_text());assert x['point_row']==206 and x['pins']['sequence']==floor['sequence'] and x['pins']['smt_root']==floor['root']
 meta=dict(rows=320,entries=counts[1]+2*counts[2],one=counts[1],two=counts[2],tablePin=sha(pre),archiveFloorRow=206,floorHash=floor['point'],floorRoot=floor['root'],floorSequence=floor['sequence'],nativeLaneKey=NATIVE.hex(),coinbaseLaneKey=CB.hex(),selectedFloorOnly=True,currentAuthority=False,originalFixtureSha256=sha(p.read_bytes()),previousArchivedSmtSourceSha256=sha(old.read_bytes()))
 return g,rows,meta
def wire_req(n,id,key):return proto('KaspadRequest',f'id:{n} getSeqCommitLaneProofRequest {{blockHash:{quote(hx(id))} laneKey:{quote(key)}}}')
def wire_err(n,msg):return proto('KaspadResponse',f'id:{n} getSeqCommitLaneProofResponse {{error {{message:{json.dumps(msg)}}}}}')
def build(rev,prepared=None):
 g,rows,meta=prepared or source();j=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][rev];tip=j['row'];selected=j['selectedPath'];assert selected==chain_from(g['selected'],tip) and 206 in selected
 path='/blood.archive.v1.ChainArchive/MessageStream_'+j['jointGeneration'];base='/blood.archive.v1.ChainArchive/MessageStream_';target=[r for r in selected if r>=206];cs=[];results=[];vectors=[]
 allq=[(r,key)for r in target for key in KEYS]
 for start in range(0,len(allq),16):
  label=f'proof-page-{start//16+1:02d}';req=[];ans=[]
  for n,(r,key)in enumerate(allq[start:start+16],1):
   x=rows[r];req.append(wire_req(n,x['point'],key));items=[(hx(l['key']),leaf(hx(l['tip']),l['score'])) for l in x['lanes']]
   proof,val=canonical_proof(items,key);root=verify_root(key,val,proof);assert root.hex()==x['root']
   exact_lane=next((l for l in x['lanes']if hx(l['key'])==key),None)
   assert (val is None)==(exact_lane is None)
   f=f'smtProof:{quote(proof)}'
   if exact_lane:f+=f' laneTip:{quote(hx(exact_lane["tip"]))} laneBlueScore:{exact_lane["score"]}'
   f+=' '+' '.join(f'{field}:{quote(hx(x[k]))}'for field,k in [('payloadAndCtxDigest','payload'),('parentSeqCommit','parent_seq'),('inactivityShortcut','shortcut_seq')])
   ans.append(proto('KaspadResponse',f'id:{n} getSeqCommitLaneProofResponse {{{f}}}'))
   name=f'r{rev}-{r}-{KEYS.index(key)}'
   results.append(dict(case=label,id=n,vector=name,row=r,key=key.hex(),present=exact_lane is not None,lane=exact_lane,terminal=proof[32],depth=256 if proof[32]==0 else proof[33],proofBytes=len(proof),proofSha256=sha(proof),root=x['root'],sequence=x['sequence'],parent=x['parent'],shortcut=x['shortcut']))
   vectors.append((name,items,key,root,proof))
  cs.append((label,req,0,ans,path))
 errs=[(0,'genesis has no selected-parent sequence proof'),(203,'block before explicit archival proof floor'),(319,'block not in active archived selected chain'),(214 if rev==1 else 320,'block not in active archived selected chain'),(None,'block not found in bounded archive')]
 req=[wire_req(n,g['ids'][r]if r is not None else 'ff'*32,CB)for n,(r,e)in enumerate(errs,1)];ans=[wire_err(n,e)for n,(r,e)in enumerate(errs,1)];cs.append(('archive-lane-explicit-refusals',req,0,ans,path))
 q=cs[0][1][0]
 if rev==1:cs.extend([('wrong-generation',[q],12,[],base+'ff'*32),('current-official-route',[q],12,[],'/protowire.RPC/MessageStream'),('malformed-after-valid',[q,b'\xff'],3,[],path),('current-notification',[proto('KaspadRequest','id:1 notifyVirtualChainChangedRequest{}')],12,[],path)]);assert len(cs)==16
 else:
  old=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][1]['jointGeneration'];cs.extend([('old-high-generation',[q],12,[],base+old),('inverse-current-official-route',[q],12,[],'/protowire.RPC/MessageStream'),('bad-key-after-valid',[q,proto('KaspadRequest','id:2 getSeqCommitLaneProofRequest{blockHash:"bad" laneKey:"bad"}')],3,[],path)]);assert len(cs)==5
 for name,req,code,ans,p in cs:
  for r in ans:roundtrip('KaspadResponse',r)
 return cs,dict(revision=rev,sink=tip,joint=j['jointGeneration'],selectedAtOrAfterArchiveFloor=target,proofs=results,typedErrors=[dict(row=r,error=e)for r,e in errs],cases=[dict(case=n,status=c,requests=len(q),responses=len(ans),responseSha256=[sha(v)for v in ans])for n,q,c,ans,p in cs]),vectors
def synthetic():
 zero=Z;one=bytes([1])*32;two=bytes([2])*32;three=bytes([3])*32;last=Z[:-1]+b'\1';high=b'\x80'+Z[1:]
 sets=[('empty',[],three),('single-included',[(one,two)],one),('single-other',[(one,two)],three),('last-bit',[(zero,one),(last,two)],zero),('empty-branch',[(zero,one),(last,two)],high),('last-bit-second',[(zero,one),(last,two)],last)]
 out=[]
 for name,items,key in sets:
  p,v=canonical_proof(items,key);r=tree(items);assert verify_root(key,v,p)==r;out.append((name,items,key,r,p))
 return out
def manifest():
 prepared=source();rows=[];vectors=[]
 for rev in (1,2):
  cs,info,v=build(rev,prepared);rows.append(info);vectors.extend(v)
 controls=synthetic();vectors.extend(controls)
 doc=dict(scope='original archive canonical lane table and selected floor proof metadata only; no actual current pruning, virtual or import authority',table=prepared[2],generations=rows,synthetic=[dict(vector=n,items=[[a.hex(),b.hex()]for a,b in xs],key=k.hex(),root=r.hex(),proofSha256=sha(pr),terminal=pr[32])for n,xs,k,r,pr in controls])
 return doc,vectors
def cases(rev):return build(rev)[0]
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit-rust',type=Path);o=p.parse_args();doc,v=manifest();f=H/'LANE-ORACLE.json';text=json.dumps(doc,indent=2)+'\n'
 if o.check:assert f.read_text()==text
 else:f.write_text(text)
 if o.emit_rust:
  o.emit_rust.parent.mkdir(parents=True,exist_ok=True);o.emit_rust.write_text(str(len(v))+'\n'+''.join(' '.join([n,str(len(xs)),*(y.hex()for a in xs for y in a),key.hex()])+'\n'for n,xs,key,r,p in v))
 print('Independent original lane table',doc['table'],flush=True)
 for r in doc['generations']:
  proof=r['proofs'];print('archival generation',r['revision'],'selected floor rows',len(r['selectedAtOrAfterArchiveFloor']),'actual requests',len(proof),'inclusion',sum(x['present']for x in proof),'exclusion',sum(not x['present']for x in proof),'terminals',dict(collections.Counter(x['terminal']for x in proof)),flush=True)
 print('compiled original reference vectors (planned)',len(v),flush=True)

# Decode actual received official RPC bytes independently of native generated
# fields. Strict varint/length subset, exact terminal and commitment checked
# against independently selected original header context.
def parse_wire(raw):
 p=0;fs={}
 def var():
  nonlocal p
  n=0
  for j in range(10):
   assert p<len(raw);b=raw[p];p+=1
   assert j!=9 or b<=1;n|=(b&127)<<(7*j)
   if b<128:
    assert j==0 or b!=0
    return n
  raise AssertionError('varint')
 while p<len(raw):
  t=var();f,w=t>>3,t&7;assert f and f not in fs
  if w==0:v=var()
  else:
   assert w==2;l=var();assert l<=len(raw)-p;v=raw[p:p+l];p+=l
  fs[f]=v
 return fs
def actual_proof(raw,ir,rows):
 o=parse_wire(raw);assert set(o)=={101,1119} and o[101]==ir['id'];fs=parse_wire(o[1119]);x=rows[ir['row']];key=hx(ir['key'])
 assert set(fs)==({1,2,3,4,5,6}if ir['present']else{1,4,5,6})
 proof=fs[1];assert len(proof)==ir['proofBytes']and sha(proof)==ir['proofSha256']and proof[32]==ir['terminal']
 if ir['present']:
  assert fs[2].hex()==ir['lane']['tip']and fs[3]==ir['lane']['score'];value=leaf(fs[2],fs[3])
 else:value=None
 root=verify_root(key,value,proof)
 assert root.hex()==x['root']and fs[4].hex()==x['payload']and fs[5].hex()==x['parent_seq']and fs[6].hex()==x['shortcut_seq']
 assert seq(root,fs[4],fs[5],fs[6]).hex()==x['sequence']==ir['sequence']
 return dict(row=ir['row'],present=ir['present'],terminal=proof[32],proofSha256=sha(proof),root=root.hex(),sequence=x['sequence'])
