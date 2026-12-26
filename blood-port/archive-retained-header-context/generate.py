#!/usr/bin/env python3
"""Independent exact original retained context and sampled cache oracle.
Consumes previous independently authenticated original source oracle; no Blood results or live proof."""
from pathlib import Path
import runpy,sys,json,hashlib,heapq
H=Path(__file__).resolve().parent;P=H.parent
p=P/"trusted-pruning-window-cover/generate.py";old=sys.argv[:];sys.argv=[str(p),"--check"];g=runpy.run_path(str(p),run_name="trusted_original_oracle");sys.argv=old
hs,ids,ps,gd,past,dw,pm,pmts,rank,ds,bs,ts=[g[k]for k in ("hs","ids","ps","gd","past","dw","pm","pmts","rank","ds","bs","ts")]
sha,le,nums=(g[k]for k in ("sha","le","nums"))
r=g["results"][0];low=206;high=320;N=658;MAX=(1<<64)-1
assert r["point"]==low and r["frontier"]==657
desc=json.load(open(P/"archive-pruning-proof-descriptor-builder/source-receipt.json"))["sequence"][0]
assert desc["point"]==low and desc["relay"]==657
level0=desc["nontrivial_levels"][0];root=level0["root"];p0={j for j in past[low]if root in past[j]}
assert root==34 and len(p0)==level0["count"]==169
ibd=json.load(open(P/"archive-ibd-proof-backed-replay/VERIFICATION.json"))["report"]
j=high;chain=[]
while j!=low:chain.append(j);j=gd[j]["sp"];assert j is not None
order=[q for j in chain[::-1]for q in [gd[j]["sp"]]+sorted(gd[j]["blue"][1:]+gd[j]["red"],key=rank)if q not in past[low]]+[high]
assert set(order)==past[high]-past[low] and len(order)==len(set(order))==115
ordered=sha(b"".join(map(le,order)))
assert ordered.hex()==ibd["exactOrderPin"] and ids[low].hex()==ibd["lowId"] and ids[high].hex()==ibd["highId"]
trusted=set(r["retained_metadata"]);repair=set.union(*(past[j]for j in r["anticone"]));extra=sorted(repair-trusted)
assert len(trusted)==77 and len(repair)==211 and not set(order)&set(extra)
pruned=sum(len(set(gd[j]["blue"]+gd[j]["red"])-trusted)+len(set(gd[j]["sizes"])-trusted)for j in trusted)
fallback=sum(j and gd[j]["sp"]not in trusted for j in trusted)
def linked(rows):
 return {j:dict(sp=gd[j]["sp"]if gd[j]["sp"]in rows else None,blue=[x for x in gd[j]["blue"]if x in rows],red=[x for x in gd[j]["red"]if x in rows])for j in rows}
# Python min-heap, immutable complete root contexts and exact Rust
# cache-miss early termination, independent of Blood sorted bounded vector.
def walk(j,known,cap,rate):
 heap=[];steps=0
 def convert(end):return dict(end=end,samples=[x[-1]for x in sorted(heap)],steps=steps)
 while True:
  if j not in known:return convert(4)
  z=known[j];sp=z["sp"]
  if sp is None:return convert(2 if len(heap)==cap else 3)
  if sp==0:return convert(0)
  if steps and len(heap)==cap and rank(sp)<heap[0][:2]:return convert(1)
  others=[sp]+sorted(z["blue"][1:]+z["red"],key=rank,reverse=True)
  eligible=[q for q in others if q and bs(q)>=max(0,bs(j)-64)]
  for i,q in enumerate(eligible,1):
   if (ds(sp)+i)%rate:continue
   if len(heap)==cap and rank(q)<heap[0][:2]:
    if steps:break
    continue
   assert not any(x[-1]==q for x in heap)
   heapq.heappush(heap,rank(q)+(q,))
   if len(heap)>cap:heapq.heappop(heap)
  j=sp;steps+=1
target,compact=g["target"],g["compact"]
def evaluate(j,known):
 info=gd[j];sp=info["sp"];deps=set(ps[j]+info["blue"]+info["red"])
 assert deps<=known.keys()
 d=walk(j,known,32,2);p=walk(j,known,27,10)
 daa=ds(sp)+sum(q!=0 and bs(q)>=max(0,bs(j)-64)for q in info["blue"]+info["red"])
 def bits(d):
  if d["end"]>=3:return None
  a=d["samples"]
  if len(a)<16:return hs[sp]["bits"]
  mi=min(a,key=lambda q:(ts(q),rank(q)));x=[q for q in a if q!=mi]
  avg=sum(target(hs[q]["bits"])for q in x)//len(x);return compact(min((1<<255)-1,avg*max(1,max(map(ts,a))-ts(mi))//(len(x)*2000)))
 def pmt(p):
  if p["end"]>=3:return None
  t=sorted(map(ts,p["samples"]));count=min(11,len(t));end=(len(t)+count+1)//2
  return (sum(t[end-count:end])+count//2)//count if count else ts(sp)
 b=bits(d);m=pmt(p);de=d["samples"]==dw[j] and b==hs[j]["bits"] and daa==ds(j);pe=p["samples"]==pm[j] and m==pmts[j] and ts(j)>m
 return dict(row=j,daa=d,pmt=p,actual_daa=ds(j),derived_daa=daa,actual_bits=hs[j]["bits"],derived_bits=b,expected_pmt=pmts[j],derived_pmt=m,daa_exact=de,pmt_exact=pe,valid=de and pe)
def ctxbytes(q):
 b=le(q["row"])
 for w in (q["daa"],q["pmt"]):b+=bytes([w["end"]])+le(w["steps"])+nums(w["samples"])
 b+=b"".join(le(q[k]if q[k]is not None else MAX)for k in ("actual_daa","derived_daa","actual_bits","derived_bits","expected_pmt","derived_pmt"))
 return b+bytes([q["daa_exact"],q["pmt_exact"]])
def replay(seed):
 known=linked(seed);b=b"KBRCTX01"+le(len(seed));old=0;new=0;checked=[]
 for i,j in enumerate(order,1):
  if j in known:old+=1;continue
  known[j]=gd[j]
  x=evaluate(j,known);b+=ctxbytes(x);checked.append(x)
  if not x["valid"]:return dict(known=len(seed),received=i,already=old,new=new,blocked=x,digest=sha(b).hex(),complete=False)
  new+=1
 return dict(known=len(seed),received=len(order),already=old,new=new,blocked=None,digest=sha(b).hex(),complete=True)
a=replay(trusted);b=replay(repair)
assert a["blocked"]["row"]==211 and a["blocked"]["daa_exact"] and not a["blocked"]["pmt_exact"] and a["blocked"]["pmt"]["end"]==3
assert a["new"]==0 and b["new"]==109 and b["complete"]
z=a["blocked"];missing=[j for j in pm[z["row"]]if j not in z["pmt"]["samples"] and j not in p0]
pin=sha(b"KBRRET01"+g["archive_pin"]+bytes.fromhex(desc["digest"])+bytes.fromhex(r["cover_digest"])+bytes.fromhex(r["wire_pin"])+ordered+nums(extra)+nums(missing)+bytes.fromhex(a["digest"])+bytes.fromhex(b["digest"]))
receipt=dict(scope="Original Custom450 skip-PoW archive; exact retained metadata link/cold cache diagnostic, independent complete archive ancestry supplement, no ordinary current state",source=g["archive_pin"].hex(),point=low,high=high,descriptor=desc["digest"],cover=r["cover_digest"],wire=r["wire_pin"],ordered_rows=order,ordered_digest=ordered.hex(),root=root,proof_level0=len(p0),proof_refs=desc["references"],proof_unique=desc["unique"],initial_trusted=len(trusted),pruned=pruned,origin=fallback,supplement=extra,missing_pmt_not_in_level0=missing,baseline=a,restored=b,report_digest=pin.hex(),ibd_proof_receipt=ibd["receipt"],ibd_transcript=ibd["transcriptPin"],low_id=ibd["lowId"],high_id=ibd["highId"],low_root=ibd["lowRoot"],high_root=ibd["highRoot"],low_sequence=ibd["lowSequence"],high_sequence=ibd["highSequence"])
def hex_fn(name,v):return f'priv fn {name}()->Vec<u8>{{unhex(b"{v}")}}\n'
def list_fn(name,v):return f'priv fn {name}()->Vec<u64>{{['+",".join(str(x)+"u64"for x in v)+']}\n'
fixture="namespace kaspa.scalable_proof\n"
for name in ("source","descriptor","cover","wire","ordered_digest","report_digest","low_id","high_id","low_root","high_root","low_sequence","high_sequence"):fixture+=hex_fn("expected_"+name,receipt[name])
for name in ("ordered_rows","supplement","missing_pmt_not_in_level0"):fixture+=list_fn("expected_"+name,receipt[name])
fixture+=hex_fn("expected_baseline",a["digest"])+hex_fn("expected_restored",b["digest"])
fixture+=list_fn("expected_daa",z["daa"]["samples"])+list_fn("expected_pmt",z["pmt"]["samples"])
for name,value in [("expected_pruned",pruned),("expected_origin",fallback),("expected_daa_steps",z["daa"]["steps"]),("expected_pmt_steps",z["pmt"]["steps"]),("expected_bits",z["actual_bits"]),("expected_median",z["expected_pmt"])]:fixture+=f"priv fn {name}()->u64{{{value}u64}}\n"
for name,text in [("expected.blood",fixture),("source-receipt.json",json.dumps(receipt,sort_keys=True,indent=2)+"\n")]:
 path=H/name
 if "--check" in sys.argv:assert path.read_text()==text,name
 else:path.write_text(text)
print("actual baseline",a,"restored",b,"pruned",pruned,"fallback",fallback,"extra",len(extra),"missing proof-level0",missing,"receipt",pin.hex())
