#!/usr/bin/env python3
"""Independent source/reference and retained-DAG replay oracle. Uses actual
observed archive header chunks; source oracle is only comparison, never
candidate coloring or cache computation."""
from pathlib import Path
import runpy,sys,json,hashlib,heapq
H=Path(__file__).resolve().parent;P=H.parent
p=P/"trusted-pruning-window-cover/generate.py";old=sys.argv[:];sys.argv=[str(p),"--check"];g=runpy.run_path(str(p),run_name="trusted_original_oracle");sys.argv=old
hs,ids,ps,original_gd,original_past,dw,pm,pmts,rank,ds,bs,ts,own=[g[k]for k in ("hs","ids","ps","gd","past","dw","pm","pmts","rank","ds","bs","ts","own")]
sha,le,nums=(g[k]for k in ("sha","le","nums"));orig=g["results"][0]
N=321;OR=N;K=20;low=206;high=320;MAX=(1<<64)-1
ix={x.hex():i for i,x in enumerate(ids)}
hp=[[list(map(ix.__getitem__,l))for l in h["parentsByLevel"]]for h in hs[:N]]
# Independent minimal descriptor rosters, complete original set relation
# used only for expected projection; stored proof geometry was already checked.
des=json.load(open(P/"archive-pruning-proof-descriptor-builder/source-receipt.json"))["sequence"][0]
source=g["packed"].read_bytes();off=16;levels=[]
for i in range(N):
 levels.append(source[off+32]);off+=37+int.from_bytes(source[off+33:off+37],"little")
roots={d["level"]:d["root"]for d in des["nontrivial_levels"]};tips={d["level"]:d["tip"]for d in des["nontrivial_levels"]}
# Single genesis higher levels are implicit in receipt. Original archived
# descriptor diamond = future(root) ∩ past(tip) on level-specific graph;
# direct level edges independently traversed from tip.
def at(j,l):return hp[j][l]if l<len(hp[j])else ([0]if j else [])
proof_levels=[]
for l in range(255):
 root=roots.get(l,0);tip=tips.get(l,0);seen=set();todo=[tip]
 while todo:
  j=todo.pop()
  if j in seen or root not in original_past[j]:continue
  seen.add(j)
  if j!=root:todo.extend(at(j,l))
 v=sorted(seen,key=rank);assert v and v[0]==root and v[-1]==tip
 proof_levels.append(v)
assert sum(map(len,proof_levels))==des["references"]
proof_union=set().union(*map(set,proof_levels));assert len(proof_union)==des["unique"]
trusted=set(orig["retained_metadata"]);tail=set(orig["header_only_tail"])
extra=set(json.load(open(P/"archive-retained-header-context/source-receipt.json"))["supplement"])
# Exact actual IBD capture and independent original wire plan.
cap=P/"archive-ibd-witness-loopback/ACTUAL-ARCHIVE-IBD.json";plan=P/"archive-ibd-witness-loopback/FIXTURES.json"
assert sha(cap.read_bytes()).hex()=="3e5280881371b4432bbdd643cdaaf43d94f470595d72fb7dc644120ae1749502"
assert sha(plan.read_bytes()).hex()=="58a6721f3e1a4275b5f6fbd0c42c3e28cfce3379817fcfd9616cef64c6b9a560"
capture=json.load(open(cap));f=json.load(open(plan));order=capture["header_body_order"]
assert order==f["header_body_order"] and len(order)==115
observed=[]
for e,m in zip(capture["events"],f["app_frames"]):
 assert e["field"]==m["field"] and e["direction"]==m["direction"] and e["wire_sha256"]==m["wire_sha256"]
 if e["field"]==41:
  w=bytes.fromhex(e["wire_hex"]);assert sha(w).hex()==e["wire_sha256"];observed.append(w)
assert len(observed)==5 and len(capture["events"])==len(f["app_frames"])==139
ibd_header_pin=sha(b"KBRGIBD1"+le(len(observed))+b"".join(le(len(x))+x for x in observed)).hex()
# First-order exact sparse GHOSTDAG algorithm on only supplied prior data.
def gd_bytes(z):
 return le(z["sp"])+nums(z["blue"])+nums(z["red"])+le(len(z["sizes"]))+b"".join(le(k)+le(v)for k,v in sorted(z["sizes"].items()))+le(z["score"])+z["work"].to_bytes(24,"big")
def run(supplement):
 level0=set(proof_levels[0])|trusted|(extra if supplement else set())
 present=proof_union|trusted|tail|(extra if supplement else set())
 reach={OR:{OR}};relations={OR:[]}
 meta={OR:dict(sp=OR,blue=[],red=[],sizes={},score=0,work=0)}
 overrides={};j=low;sc=bs(ps[low][0])
 while j:
  if bs(j)+200<=sc:break
  q=ps[j][0];overrides[j]=q;j=q
 assert set(overrides)<=present
 def anc(a,b):return a==OR or a in reach[b]
 def rr(a):return (-1,b"")if a==OR else rank(a)
 def reach_add(j,parents):reach[j]={j}|set().union(*(reach[p]for p in parents))
 reduced={}
 for j in sorted(present,key=rank):
  cand=set(x for l in range(255)for x in at(j,l)if x in present)
  kept=[]
  for q in sorted(cand,key=rank,reverse=True):
   assert q in reach and rank(q)[0]<rank(j)[0]
   if not any(anc(q,b)for b in kept):kept.append(q)
  if j in overrides:assert overrides[j]in kept
  reduced[j]=kept or [OR];reach_add(j,reduced[j])
 lost=sum((a in original_past[b])and not anc(a,b)for a in present for b in present)
 false=sum(anc(a,b)and a not in original_past[b]for a in present for b in present)
 assert false==0
 def size(peer,z):
  cur=z
  while True:
   if peer in cur["sizes"]:return cur["sizes"][peer]
   p=cur["sp"]
   if p in (OR,0):raise ValueError("missing blue peer size")
   cur=meta[p]
 def color(par):
  assert len(set(par))==len(par)
  assert all(not anc(a,b)for a in par for b in par if a!=b)
  sp=max(par,key=rr)
  z=dict(sp=sp,blue=[sp],red=[],sizes={sp:0},score=0,work=0)
  if sp==OR:return z
  pending=[q for q in par if q!=sp];seen=set(pending)
  for q in pending:
   for a in relations[q]:
    if a not in seen and not anc(a,sp):seen.add(a);pending.append(a)
  for q in sorted(seen,key=rr):
   if len(z["blue"])==K+1:z["red"].append(q);continue
   cur=z;chain=None;touch={};rejected=False
   while True:
    if chain is not None and anc(chain,q):break
    for b in cur["blue"]:
     if anc(b,q):continue
     assert not anc(q,b)
     touch[b]=size(b,z)
     if len(touch)>K or touch[b]>=K:rejected=True;break
    if rejected:break
    chain=cur["sp"];cur=meta[chain]
   if rejected:z["red"].append(q);continue
   z["blue"].append(q);z["sizes"][q]=len(touch)
   z["sizes"].update({b:x+1 for b,x in touch.items()})
  z["score"]=meta[sp]["score"]+len(z["blue"]);z["work"]=meta[sp]["work"]+sum(own[q]for q in z["blue"])
  return z
 # Apply proof-only fallback independently. Actual pre-prune trusted
 # rows are the immutable checked wire metadata; original trusted map
 # values below match prior native observed bytes. Supplement mode
 # recomputes every row with complete supplied prestate instead.
 fallback=0;proof_overrides=0
 for j in sorted(level0,key=rank):
  par=[q for q in ps[j]if q in relations and q!=OR]or [OR]
  relations[j]=par
  if supplement:
   if j==0:z=dict(sp=OR,blue=[],red=[],sizes={},score=0,work=0)
   else:z=color(par)
   assert z["score"]==bs(j) and z["work"]==rank(j)[0]
   # independent fixture comparison only
   expected=original_gd[j];assert z["sp"]==(expected["sp"]if expected["sp"]is not None else OR)
   assert z["blue"]==expected["blue"] and z["red"]==expected["red"] and z["sizes"]==expected["sizes"]
  elif j in trusted:
   x=original_gd[j];z=dict(sp=x["sp"]if x["sp"]in trusted else OR,
      blue=[q for q in x["blue"]if q in trusted],red=[q for q in x["red"]if q in trusted],
      sizes={q:v for q,v in x["sizes"].items()if q in trusted},score=bs(j),work=rank(j)[0])
   if z["sp"]==OR:fallback+=1
  else:
   z=color(par);proof_overrides+=int(z["score"]!=bs(j)or z["work"]!=rank(j)[0]);z["score"]=bs(j);z["work"]=rank(j)[0]
  meta[j]=z
 initial=b"KBRGSEED"+le(len(present))+le(len(level0))+le(len(overrides))
 for j in sorted(present,key=rank):
  initial+=le(j)+nums(reduced[j])+le(overrides.get(j,MAX))+nums(sorted(reach[j]-{OR}))
 for j in sorted(level0):initial+=le(j)+gd_bytes(meta[j])
 initial=sha(initial)
 def calc_parents(j):
  direct=ps[j][:]
  i=next(i for i,q in enumerate(direct)if anc(low,q));direct[0],direct[i]=direct[i],direct[0]
  out=[]
  for l in range(255):
   cand={q:[q]for q in direct if levels[q]>=l}
   if cand:
    grandparents=list(dict.fromkeys(q for p in direct if levels[p]<l for q in at(p,l)));first=0
   else:
    grandparents=list(dict.fromkeys(at(direct[0],l)));first=len(grandparents)
    grandparents=list(dict.fromkeys(grandparents+[q for p in direct[1:]for q in at(p,l)]))
   if not cand and first==len(grandparents):q=grandparents
   else:
    for i,p in enumerate(grandparents):
     known=p in reach
     refs=[p]if known else [q for q in relations if q!=OR and relations[q]==[OR]and p in at(q,l)]
     if i<first:cand[p]=refs;continue
     if not known:continue
     before=len(cand);cand={q:x for q,x in cand.items()if not any(anc(z,p)for z in x)}
     if len(cand)<before or not any(anc(p,z)for x in cand.values()for z in x):cand[p]=refs
    q=list(cand)
   if l and q==[0]:break
   out.append(q)
  return out
 def walk(j,cap,rate):
  heap=[];steps=0
  while True:
   z=meta[j];sp=z["sp"]
   if sp==OR:return (2 if len(heap)==cap else 3),[a[-1]for a in sorted(heap)],steps
   if sp==0:return 0,[a[-1]for a in sorted(heap)],steps
   if steps and len(heap)==cap and rank(sp)<heap[0][:2]:return 1,[a[-1]for a in sorted(heap)],steps
   if not z["blue"]or z["blue"][0]!=sp:raise ValueError("linked selected missing")
   seq=[sp]+sorted(z["blue"][1:]+z["red"],key=rank,reverse=True)
   eligible=[q for q in seq if q and bs(q)>=max(0,bs(j)-64)]
   for i,q in enumerate(eligible,1):
    if (ds(sp)+i)%rate:continue
    if len(heap)==cap and rank(q)<heap[0][:2]:
     if steps:break
     continue
    assert not any(x[-1]==q for x in heap)
    heapq.heappush(heap,rank(q)+(q,))
    if len(heap)>cap:heapq.heappop(heap)
   j=sp;steps+=1
 def calc_target(d,sp):
  if d[0]>=3:return None
  a=d[1]
  if len(a)<16:return hs[sp]["bits"]
  mi=min(a,key=lambda q:(ts(q),rank(q)));x=[q for q in a if q!=mi]
  avg=sum(g["target"](hs[q]["bits"])for q in x)//len(x)
  return g["compact"](min((1<<255)-1,avg*max(1,max(map(ts,a))-ts(mi))//(len(x)*2000)))
 def calc_pmt(p,sp):
  if p[0]>=3:return None
  t=sorted(map(ts,p[1]));count=min(11,len(t));end=(len(t)+count+1)//2
  return (sum(t[end-count:end])+count//2)//count if count else ts(sp)
 result=[];old=0;fail=None
 for j in order:
  if j in meta:old+=1;continue
  try:
   # Independently reconstruct from available relation/metadata; no
   # full-source ghostdag oracle used to populate new entries here.
   assert all(q in meta for q in ps[j]) and any(anc(low,q)for q in ps[j])
   z=color(ps[j]);pp=calc_parents(j);higher=len(pp)==len(hp[j])and all(set(a)==set(b)and len(a)==len(b)for a,b in zip(pp,hp[j]))
   expected=original_gd[j]
   matched=(z["sp"]==expected["sp"] and z["blue"]==expected["blue"] and z["red"]==expected["red"] and z["sizes"]==expected["sizes"])
   score=z["score"]==bs(j);work=z["work"]==rank(j)[0];assert score and work
   meta[j]=z;relations[j]=ps[j];reach_add(j,ps[j])
   d=walk(j,32,2);p=walk(j,27,10)
   daascore=ds(z["sp"])+sum(q and bs(q)>=max(0,bs(j)-64)for q in z["blue"]+z["red"])
   bits=calc_target(d,z["sp"]);pmt=calc_pmt(p,z["sp"])
   assert daascore==ds(j) and bits==hs[j]["bits"] and (pmt is None or (pmt==pmts[j] and ts(j)>pmt))
   result.append(dict(row=j,sp=z["sp"],blue=z["blue"],red=z["red"],sizes=z["sizes"],score=z["score"],work=z["work"],matched=matched,
        parents=pp,derived_daa=daascore,derived_bits=bits,derived_pmt=pmt,
        first_parent=z["sp"]==ps[j][0],higher=higher,level_count=len(pp),daa=d[1],pmt=p[1],dstop=d[0],pstop=p[0],dsteps=d[2],psteps=p[2],
        dexact=d[0]<3 and d[1]==dw[j],pexact=p[0]<3 and p[1]==pm[j]))
  except (ValueError,AssertionError,KeyError) as e:fail=(j,str(e));break
 print("supplement",supplement,"initial reach",len(present),"level0",len(level0),"lost",lost,"originfallback",fallback,"proof_override",proof_overrides,"old",old,"new",len(result),"match",sum(z["matched"]for z in result),"first",sum(z["first_parent"]for z in result),"higher",sum(z["higher"]for z in result),"DAA",sum(z["dexact"]for z in result),"PMT",sum(z["pexact"]for z in result),"fail",fail)
 return dict(supplement=supplement,initial_reach=len(present),level0=len(level0),lost=lost,originfallback=fallback,proof_override=proof_overrides,already=old,new=len(result),initial_digest=initial.hex(),results=result,failed=fail)
B=run(False);R=run(True)
print("first incomplete pm",next((x["row"]for x in B["results"]if not x["pexact"]),None),"first higher mismatch",next((x["row"]for x in B["results"]if not x["higher"]),None))

assert B["failed"] is None and R["failed"] is None and B["new"]==R["new"]==109
assert all(x["matched"] and x["higher"] and x["dexact"]for x in B["results"]+R["results"])
assert all(not x["pexact"]for x in B["results"]) and all(x["pexact"]for x in R["results"])
def result_digest(r):
 b=b"KBRGDR01"+bytes.fromhex(r["initial_digest"])
 for x in r["results"]:
  b+=le(x["row"])+gd_bytes(x)+le(len(x["parents"]))+b"".join(nums(a)for a in x["parents"])
  b+=bytes([x["first_parent"],x["higher"]])+le(x["derived_daa"])+le(x["derived_bits"] if x["derived_bits"]is not None else MAX)+le(x["derived_pmt"]if x["derived_pmt"]is not None else MAX)
  b+=bytes([x["dstop"]])+le(x["dsteps"])+nums(x["daa"])+bytes([x["pstop"]])+le(x["psteps"])+nums(x["pmt"])
 return sha(b).hex()
for a in [B,R]:a["result_digest"]=result_digest(a)
meta={k:v for k,v in B.items()if k!="results"};meta2={k:v for k,v in R.items()if k!="results"}
print("digests",meta,meta2,"IBD header capture",ibd_header_pin)
def stats(a):
 return a|{ "matched_gd":sum(x["matched"]for x in a["results"]),"higher":sum(x["higher"]for x in a["results"]),"first_parent":sum(x["first_parent"]for x in a["results"]),"daa_complete":sum(x["dexact"]for x in a["results"]),"pmt_complete":sum(x["pexact"]for x in a["results"])}
receipt=dict(scope="Actual original archived skip-PoW retained reachability and sparse contextual GHOSTDAG, actual observed header response sequence; no live/current admission",source=g["archive_pin"].hex(),ibd_capture_sha=sha(cap.read_bytes()).hex(),independent_plan_sha=sha(plan.read_bytes()).hex(),ibd_header_pin=ibd_header_pin,observed_header_count=115,observed_chunk_hashes=[sha(x).hex()for x in observed],baseline=stats(B),supplement=stats(R))
def hf(name,s):return f'priv fn {name}()->Vec<u8>{{unhex(b"{s}")}}\n'
fixture="namespace kaspa.scalable_proof\npriv fn actual_ibd_header_frames()->Vec<Vec<u8>>{["+",\n".join('unhex(b"'+x.hex()+'")'for x in observed)+"]}\n"
fixture+=hf("actual_ibd_header_pin",ibd_header_pin)+hf("baseline_seed_pin",B["initial_digest"])+hf("supplement_seed_pin",R["initial_digest"])+hf("baseline_gd_pin",B["result_digest"])+hf("supplement_gd_pin",R["result_digest"])
for name,text in [("native_fixture.blood",fixture),("source-receipt.json",json.dumps(receipt,sort_keys=True,indent=2)+"\n")]:
 p=H/name
 if "--check" in sys.argv:assert p.read_text()==text,name
 else:p.write_text(text)
