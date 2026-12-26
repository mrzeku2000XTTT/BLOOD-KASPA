"""Exact source-only actual descriptor/cover role fixture and modeled
status cases. No historical runtime status is supplied/observed."""
from pathlib import Path
import json,gzip,hashlib,base64,io,itertools
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:int(n).to_bytes(w,'little');vv=lambda r:' '.join(map(str,[len(r),*r]));PIN='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
DES=P/'archive-pruning-proof-descriptor-builder/source-receipt.json';ORIG=P/'pruning-proof-rust-reference-differential/VERIFICATION.json';COVER=P/'trusted-cover-rust-reference-differential/VERIFICATION.json'
assert sha(DES.read_bytes())=='33b716e06979b9cc8489be4b9f3081523ba7901611b74745fe0564322ec00cc3' and sha(ORIG.read_bytes())=='ce4d021676f7f8e19320abb371270ea5025737f78009b927baaac12232856995' and sha(COVER.read_bytes())=='c95d94b4ef573ab0afb16989393e76f4dda7771e5f8c14563c5e6ded388172bd'
def source():
 S=P/'scalable-pruning-proof-context';f=S/'archive-source.bin';size=1856474
 if f.exists():b=f.read_bytes()
 else:
  c=S/'checkpoints';m=json.load(open(c/'manifest.json'));assert m['raw_bytes']==size and m['raw_sha256']==PIN and len(m['chunks'])==2;raw=b''
  for x in m['chunks']:
   z=(c/x['file']).read_bytes();assert len(z)==x['bytes'] and sha(z)==x['sha256'];raw+=z
  with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(raw,validate=True)),mode='rb')as f:b=f.read(size+1)
 assert len(b)==size and sha(b)==PIN;return b
# All non-status inputs below are independently pinned original source.
# The statuses are explicit modeled matrix labels, never database observations.
def build(out=None):
 b=source();assert b[:8]==b'KBSPS001' and int.from_bytes(b[8:16],'little')==3056;n=1053;at=16;ids=[];levels=[];raws=[]
 for j in range(n):
  x=b[at:at+32];lv=b[at+32];sz=int.from_bytes(b[at+33:at+37],'little');raw=b[at+37:at+37+sz];at+=37+sz;assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==x;ids.append(x);levels.append(lv);raws.append(raw)
 a=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(a.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(a,'rt')as f:cfg=json.loads(next(f));h=[json.loads(next(f))['header']for _ in range(n)]
 assert cfg['skip_proof_of_work'] and cfg['max_block_level']==254;assert all(bytes.fromhex(q['hash'])==ids[j]for j,q in enumerate(h));idx={x:j for j,x in enumerate(ids)};assert len(idx)==n
 pars=[[ [idx[bytes.fromhex(z)]for z in l]for l in q['parentsByLevel']]for q in h];work=[int(q['blueWork'],16)for q in h];rank=lambda j:(work[j],ids[j]);past=[]
 def parents(j,l):return pars[j][l]if l<len(pars[j])else([0]if j else [])
 for j in range(n):
  p={j};
  for q in parents(j,0):assert q<j;p|=past[q]
  past.append(p)
 d=json.load(open(DES))['sequence'];o=json.load(open(ORIG))['descriptors'];c=json.load(open(COVER))['cases'];cases=[];lines=['KBRET001',str(n)]
 for j in range(n):lines.append(f'{ids[j].hex()} {levels[j]} {len(pars[j])} '+' '.join(vv(x)for x in pars[j]))
 lines.append('2')
 for k,kc in [(0,0),(2,1)]:
  q=d[k];o1=o[k];cv=c[kc];point=q['point'];relay=q['relay'];size=relay+1
  assert o1['point']==point and o1['relay']==relay and o1['blood_prior_full_audit_digest']==q['digest'] and cv['point']==point and cv['frontier']==relay
  # Prior compiled-original descriptors supply actual root/tip/count; independently
  # reconstruct roster solely from canonical original parent-by-level topology.
  lm={x['level']:x for x in q['nontrivial_levels']};assert q['singleton_genesis_levels']['last']==254
  proof=[]
  for l in range(255):
   x=lm.get(l,q['singleton_genesis_levels']['metadata']);rt,tip=x['root'],x['tip'];seen={tip};todo=[tip];children={}
   for j in todo:
    if rt not in past[j]:continue
    for p in parents(j,l):
     children.setdefault(p,[]).append(j)
     if p not in seen:seen.add(p);todo.append(p)
   used={rt};todo=[rt]
   for j in todo:
    for v in children.get(j,[]):
     if v not in used and v in past[tip]:used.add(v);todo.append(v)
   rr=sorted(used,key=rank);assert len(rr)==x['count'] and rr[0]==rt and rr[-1]==tip;proof.append(rr)
  assert sum(map(len,proof))==q['references'] and len(set(sum(proof,[])))==q['unique']
  rr=cv['rosters'];owners=rr['anticone'];meta=rr['retained_metadata'];legacy=rr['legacy_metadata'];tail=rr['header_only_tail']
  # Original actual sampling chain references, exclude current point exactly.
  j=relay;hist=[]
  while j:
   p=idx[bytes.fromhex(h[j]['pruningPoint'])]
   if not hist or hist[-1]!=p:hist.append(p)
   j=max(parents(j,0),key=rank)
  assert hist[0]==point and hist[-1]==0;history=hist[1:][::-1];assert history==([0]if point==206 else[0,206,402])
  aff={x:0 for x in owners+meta+legacy+tail+proof[0]};full=set(owners)
  for l in range(1,255):
   for r in proof[l]+[p for j in owners if l>levels[j]for p in parents(j,l)]:aff.setdefault(r,l)
  assert all(j<size for j in aff)
  payload=b'KBROLE01'+b''.join(map(le,[point,relay,size]));classes={}
  for j in range(size):
   role='full' if j in full else ('level0' if aff.get(j)==0 else 'higher' if j in aff else 'history_only' if j in history else 'unkept');classes.setdefault(role,[]).append(j);payload+=le(j)+ids[j]+le(j in full)+le(aff.get(j,65535))+le(j in history)
  print('original role projection',point,{x:len(y)for x,y in classes.items()})
  cases.append(dict(point=point,relay=relay,n=size,descriptor=q['digest'],cover=cv['cover_digest'],role_digest=sha(payload),classes={x:len(y)for x,y in classes.items()},examples={x:y[:4]for x,y in classes.items()},history=history,level0=sum(l==0 for l in aff.values()),higher=sum(l>0 for l in aff.values()),full=len(full),history_only=len(set(history)-aff.keys()),unkept=size-len(set(aff)|set(history))))
  lines.append(f'{point} {relay} {vv(owners)} {vv(meta)} {vv(legacy)} {vv(tail)} {vv(history)}');lines.extend(vv(x)for x in proof)
 # All status labels below are deliberate isolated model states, not
 # observed statuses; real row identifiers/parents from original source.
 scenarios=[]
 for row in [206,211]:
  assert pars[row][0]
  for init,parent,trusted,header_only in itertools.product(range(6),range(6),[0,1],[0,1]):scenarios.append((row,init,parent,trusted,header_only,0,0))
  for tr,fault in itertools.product([0,1],[1,2,3]):scenarios.append((row,0,5,tr,0,fault,0))
  for init,tr,fault in itertools.product([0,2,3],[0,1],range(1,6)):scenarios.append((row,init,5,tr,0,0,fault))
 lines.append(str(len(scenarios)));lines.extend(' '.join(map(str,x))for x in scenarios)
 if out:out.write_bytes(('\n'.join(lines)+'\n').encode())
 return cases,scenarios
