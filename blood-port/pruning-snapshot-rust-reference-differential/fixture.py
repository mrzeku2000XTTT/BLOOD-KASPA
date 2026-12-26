#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,runpy,argparse,struct,gzip,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'trusted-cover-rust-reference-differential';assert sha((Q/'run_reference.py').read_bytes())=='e2deeddd14512a47a2cefd25bcecdf01ab7b33d1dfee9f3d7c6bb67203135c02';sys.path.insert(0,str(Q));prior=runpy.run_path(str(Q/'run_reference.py'),run_name='prior_canonical_snapshot_headers')
PINS={'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json':'55fd30c3c52613ab2cdca5b0e55dea471b7abcc4e22fb3d4bbcb3448a84ff580','archive-p602-proof-state-loopback/ACTUAL-P602-BUNDLE.json':'1b732109a64d0a67a89e417efc702074c3a4d9b08255afe0a8caf8079a995d2b','archive-smt-multipoint-stream/ACTUAL-MULTIPOINT-SMT.json':'5699ff6c224b3c162b3ebcc14adf17efa9d34e4d2fb598be47c421f40ee5a7cd'}
def read(k):
 b=(P/k).read_bytes();assert sha(b)==PINS[k];return json.loads(b)
def var(b,p):
 start=p;v=0
 for i in range(10):
  x=b[p];p+=1;v|=(x&127)<<(7*i)
  if not x&128:
   assert i==0 or x!=0;return v,p
 raise AssertionError('varint')
def pb(b):
 p=0;a=[]
 while p<len(b):
  k,p=var(b,p);t=k&7;f=k>>3;assert f>0
  v,p=var(b,p)
  if t==2:assert p+v<=len(b);a.append((f,b[p:p+v]));p+=v
  else:assert t==0;a.append((f,v))
 return a
def unique(b):
 z=pb(b);d=dict(z);assert len(z)==len(d);return d
def nested(b):d=unique(b);assert list(d)==[1]and len(d[1])==32;return d[1]
def typed(payload):
 out=[];seen=set()
 for f,r in pb(payload):
  assert f==1;pair=unique(r);assert set(pair)=={1,2};op=unique(pair[1]);e=unique(pair[2]);k=nested(op[1]);idx=op.get(2,0);assert idx<2**32 and (k,idx)not in seen;seen.add((k,idx))
  sp=unique(e[2]);script=sp.get(1,b'');version=sp.get(2,0);assert version<2**16 and e.get(4,0)in (0,1)
  row=[k,idx,e.get(1,0),e.get(3,0),e.get(4,0),version,script,nested(e[5])if 5 in e else b'']
  out.append(row)
 return out
def lanes(payload):
 a=[]
 for f,r in pb(payload):
  assert f==1;e=unique(r);z=e[1];assert len(z)==64
  a.append([z[:32],z[32:],e.get(2,0),e.get(3,b'')])
 return a
def captures():
 j=read(list(PINS)[0]);assert j['protocol']==11 and j['actual_smt_crypto_checked'] and j['wire_smt_and_state_same_running_native_process'] and not j['current_admission'];e={}
 for x in j['events']:
  if x['direction']=='recv'and x['field']in (25,34,60,61):
   b=bytes.fromhex(x['wire_hex']);assert sha(b)==x['wire_sha256'] and len(b)==x['wire_bytes'];assert x['field']not in e;e[x['field']]=b
 k=read(list(PINS)[1]);case=k['cases'][0];assert case['mode']=='full'and case['events']==263 and case['exact_protoc'] and case['review'] and not k['current_admission'];e2={}
 for direction,h in case['actual']:
  b=bytes.fromhex(h);fields=pb(b)
  for f,p in fields:
   if direction==1 and f in (25,34,60,61):assert f not in e2;e2[f]=b
 return {206:e,602:e2}
def fixture(out):
 for k,v in {'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4','protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3','consensus/core/src/api/mod.rs':'a828e669d78a54b97fac38e4052a50b71ea75a12a65bce99addabac2b9cf49e0'}.items():assert sha((R/k).read_bytes())==v,k
 out.mkdir(parents=True,exist_ok=True);hs,_,_=prior['load']();ix={h['hash']:j for j,h in enumerate(hs)};caps=captures();multi=read(list(PINS)[2]);notes=[];lines=['KBSMTR01','2']
 for point,expected_n in [(206,198),(602,987)]:
  h=hs[point];parent=ix[h['parentsByLevel'][0][0]];shortcut=point;chain=[]
  while hs[shortcut]['blueScore']>h['blueScore']-201:chain.append(shortcut);shortcut=ix[hs[shortcut]['parentsByLevel'][0][0]]
  assert (parent,shortcut,len(chain))==((203,3,66)if point==206 else(599,401,67))
  e=caps[point];assert set(e)=={25,34,60,61}
  payload={f:unique(v)[f]for f,v in e.items()};assert payload[34]==b''
  q=next(x for x in multi['cases']if x['row']==point and x['mode']=='full');assert q['positive_review'];assert [e[f].hex()for f in (60,61)]==[x['wire_hex']for x in q['events']if x['direction']=='recv']
  md=unique(payload[60]);assert len(md[1])==96;root,pd,ps=[md[1][i:i+32]for i in range(0,96,32)];ll=lanes(payload[61]);assert len(ll)==md[2]==(1 if point==206 else 2);assert ps.hex()==hs[parent]['acceptedIdMerkleRoot'];assert all(h['blueScore']-200<=z[2]<=h['blueScore'] for z in ll)
  rows=typed(payload[25]);assert len(rows)==expected_n;assert len({(x[0],x[1])for x in rows})==expected_n
  # Exact original typed preimage digest from input rows, not root recomputation here.
  le=lambda x,n=8:x.to_bytes(n,'little')
  def pre(x):k,i,a,d,c,v,sc,cv=x;return k+le(i,4)+le(d)+le(a)+bytes([c])+le(v,2)+le(len(sc))+sc+cv
  psort=sorted(rows,key=lambda r:r[0]+le(r[1],4));typed_digest=sha(le(len(rows))+b''.join(le(len(pre(r)))+pre(r)for r in psort))
  meta=[point,h['hash'],hs[parent]['hash'],hs[shortcut]['hash'],h['utxoCommitment'],h['acceptedIdMerkleRoot'],hs[parent]['acceptedIdMerkleRoot'],hs[shortcut]['acceptedIdMerkleRoot'],h['blueScore'],h['daaScore'],root.hex(),pd.hex(),ps.hex(),len(ll),len(rows),len(chain)+1,hs[0]['hash']]
  token=lambda v: (v.hex()if v else '-') if isinstance(v,bytes)else str(v)
  lines.append(' '.join(map(token,meta)))
  for j in chain+[shortcut]:lines.append(hs[j]['hash']+' '+str(hs[j]['blueScore']))
  for r in ll:lines.append(' '.join(map(token,r)))
  for r in rows:lines.append(' '.join(map(token,r)))
  for f in (25,34,60,61):(out/f'point{point}-wire{f}.bin').write_bytes(e[f])
  for j,n in [(point,'point'),(parent,'parent'),(shortcut,'shortcut')]: (out/f'point{point}-{n}.bin').write_bytes(prior['raw'](hs[j]))
  notes.append(dict(point=point,parent_row=parent,shortcut_row=shortcut,chain_links=len(chain),point_id=h['hash'],parent_id=hs[parent]['hash'],shortcut_id=hs[shortcut]['hash'],score=h['blueScore'],daa=h['daaScore'],utxo_root=h['utxoCommitment'],sequence=h['acceptedIdMerkleRoot'],parent_sequence=hs[parent]['acceptedIdMerkleRoot'],shortcut_sequence=hs[shortcut]['acceptedIdMerkleRoot'],root=root.hex(),payload_digest=pd.hex(),rows=len(rows),typed_digest=typed_digest,lanes=[dict(key=k.hex(),tip=t.hex(),score=sc,proof=pr.hex())for k,t,sc,pr in ll],wire={str(f):sha(e[f])for f in e},original_source='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'))
 (out/'input.txt').write_text('\n'.join(lines)+'\n');(out/'fixture.json').write_text(json.dumps(dict(source=PINS,input=sha((out/'input.txt').read_bytes()),cases=notes),indent=2,sort_keys=True)+'\n')
 return notes
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);x=a.parse_args();print(json.dumps(fixture(x.stage),indent=2))
