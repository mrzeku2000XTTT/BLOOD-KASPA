"""Independent oracle for exact real source-subset checkpoint/recovery bytes.
Reads prior verified public-data relay fixture helpers, checks wire receipt
hashes, never runs a peer, changes a body, or searches a nonce."""
from pathlib import Path
import gzip,json,hashlib,re
HERE=Path(__file__).resolve().parent;P=HERE.parent
B=P/"tn10-header-bundle-context";R=P/"tn10-frontier-relay-intake"
proj=json.load(gzip.open(B/"public-header-bundle.json.gz"));proof=json.load(open(B/"source-receipt.json"))
intake=json.load(open(R/"source-receipt.json"));raw=proj["rows"]
def sha(b):return hashlib.sha256(b).digest()
def le(x,n=8):return int(x).to_bytes(n,"little")
def hx(x):return bytes.fromhex(x)
def arr(x):return "["+",".join(map(str,x))+"]"
def lit(x):return 'b"'+x.hex()+'"'
assert sha((B/"public-header-bundle.json.gz").read_bytes()).hex()==intake["bundle_projection_sha256"]
assert sha((B/"source-receipt.json").read_bytes()).hex()==intake["proof_receipt_sha256"]
assert proj["original_batch_sha256"]==intake["original_batch_sha256"]
def header(h):
 b=le(h["version"],2)+le(len(h["parents"]))
 for lev in h["parents"]:
  ps=lev["parentHashes"];b+=le(len(ps))+b"".join(map(hx,ps))
 b+=b"".join(hx(h[k]) for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"])
 b+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
 w=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
 return b+le(len(w))+w+hx(h["pruningPoint"])
def source_pin(rows):
 b=b"KBTN1001"+le(len(rows))
 for r in rows:
  p=header(r["header"]);assert hashlib.blake2b(p,key=b"BlockHash",digest_size=32).hexdigest()==r["id"]
  b+=hx(r["id"])+le(len(p))+p
 return sha(b)
def record(row):
 h=row["header"];ps=h["parents"][0]["parentHashes"]
 return hx(row["id"])+int(h["blueWork"],16).to_bytes(24,"big")+le(h["blueScore"])+le(h["daaScore"])+le(h["timestamp"])+le(h["bits"])+hx(h["pruningPoint"])+le(len(ps))+b"".join(map(hx,ps))
def reconstruct(rows):
 ids=[r["id"] for r in rows];ix={x:i for i,x in enumerate(ids)};hs=[r["header"] for r in rows]
 d=[h["parents"][0]["parentHashes"] for h in hs];frontier=list(dict.fromkeys(x for ps in d for x in ps if x not in ix))
 ancestry={x:{x} for x in frontier};reports=[]
 def work(i):return int(hs[i]["blueWork"],16)
 def key(i):return work(i),hx(ids[i])
 for i,(x,ps) in enumerate(zip(ids,d)):
  ancestry[x]={x}.union(*(ancestry[p] for p in ps));f=[j for j in frontier if j in ancestry[x]]
  sp=None;members=[];ds=[];ms=[];wd=[];wm=[];anchor=i;links=0
  if all(p in ix for p in ps):
   p=max(ps,key=lambda j:key(ix[j]));extra=(ancestry[x]-ancestry[p])-{x}
   if set(f)<=ancestry[p] and all(j in ix and (set(frontier)&ancestry[p])<=ancestry[j] for j in extra):
    sp=ix[p];members=[sp]+sorted((ix[j] for j in extra),key=key,reverse=True)
    eligible=[j for j in members if int(hs[j]["blueScore"])>=max(0,int(hs[i]["blueScore"])-26440)]
    pd=int(hs[sp]["daaScore"]);assert pd+len(eligible)==int(hs[i]["daaScore"])
    ds=[j for k,j in enumerate(eligible,1) if (pd+k)%40==0];ms=[j for k,j in enumerate(eligible,1) if (pd+k)%100==0]
    old=reports[sp];anchor=old["anchor"];links=old["links"]+1
    wd=sorted(set(old["daa"]+ds),key=key,reverse=True)[:661];wm=sorted(set(old["pmt"]+ms),key=key,reverse=True)[:27]
  nd=sum(work(j)>=work(anchor) for j in wd);nm=sum(work(j)>=work(anchor) for j in wm)
  reports.append(dict(row=i,anchor=anchor,links=links,selected_parent=sp,members=members,local_daa=ds,local_pmt=ms,daa=wd,pmt=wm,
      nd=nd,nm=nm,daa_deficit=661-nd,pmt_deficit=27-nm,min_deficit=max(0,150-nd),frontier=f))
 return reports,frontier
def checkpoint(rows,target):
 p=source_pin(rows);reports,missing=reconstruct(rows);i=next(i for i,r in enumerate(rows) if r["id"]==target);r=reports[i]
 b=b"KBWCP001"+bytes([2])+p+le(i)+le(len(rows))+record(rows[i])+le(r["anchor"])+record(rows[r["anchor"]])+le(r["links"])
 sp=r["selected_parent"];b+=b"\0" if sp is None else b"\1"+le(sp)+record(rows[sp])
 for k in ["members","local_daa","local_pmt","daa","pmt"]:
  q=r[k];b+=le(len(q))+b"".join(le(j)+record(rows[j]) for j in q)
 for k in ["nd","nm","daa_deficit","pmt_deficit","min_deficit"]:b+=le(r[k])
 for q in [r["frontier"],missing]:b+=le(len(q))+b"".join(map(hx,q))
 return p,b,r,missing
def recovery(indices,target_ix,route,batch):
 rows=[raw[i] for i in indices];id=raw[target_ix]["id"];p,b,r,missing=checkpoint(rows,id)
 key=",".join(map(str,indices))
 if key in intake["source_pins"]:assert p.hex()==intake["source_pins"][key]
 out=b"KBWAC001"+p+sha(b)+hx(id)+le(route)+le(batch)+le(len(b))+b
 return p,b,r,missing,out
def inp(r):return "kaspa.tn10_bundle.Input{id:unhex("+lit(hx(r["id"]))+"),preimage:unhex("+lit(header(r["header"]))+")}"
# Preserve genuine prior reconstructed relay body bytes from tests; exact
# SHA and size cross-check against original independent protoc receipts.
oldtests="\n".join((R/n).read_text() for n in ["oracle_tests.blood","native_full_tests.blood"])
def wire(name):
 m=re.search(r"fn "+name+r'\(\)->Vec<u8>\{unhex\(b"([0-9a-f]+)"\)\}',oldtests)
 assert m,name
 b=hx(m[1]);assert len(b)==intake["wire"][name]["bytes"] and sha(b).hex()==intake["wire"][name]["sha256"]
 return b
good7=wire("good7");good6=wire("good6_next")
# Only envelope route metadata changes after durable restart. Real original
# body and header bytes unchanged. Prior exact protobuf field 101 suffix.
assert good6.endswith(hx("a8069103"))
routed6=good6[:-2]+hx("9203")
multi0=wire("multi0");multi1=wire("multi1")
fixture_specs=[
 ("initial8",[8],8,400,1),
 ("expanded78",[7,8],8,401,1),
 ("resumed78",[7,8],8,402,1),
 ("expanded678",[6,7,8],8,404,1),
 ("initial2",[2],2,600,2),
 ("expanded012",[0,1,2],2,602,2),
]
receipts={};fx=HERE/"fixtures";fx.mkdir(exist_ok=True)
base='namespace kaspa.tn10_window_acquisition\n'
vm=base;native=base
for name,indices,target,route,batch in fixture_specs:
 p,c,r,missing,b=recovery(indices,target,route,batch)
 filename=name+".bin";(fx/filename).write_bytes(b);assert (fx/filename).read_bytes()==b
 receipts[name]=dict(rows=indices,target_row=target,source_pin=p.hex(),checkpoint_pin=sha(c).hex(),recovery_pin=sha(b).hex(),
   bytes=len(b),route_high_water=route,batch_size=batch,conditional_context=r,missing_direct=missing)
 # Include compact canonical original headers only once per pool.
 txt=f'fn {name}_source()->Vec<u8>{{unhex({lit(p)})}}\nfn {name}_checkpoint_pin()->Vec<u8>{{unhex({lit(sha(c))})}}\nfn {name}_wire()->Vec<u8>{{unhex({lit(b)})}}\nfn {name}_pin()->Vec<u8>{{unhex({lit(sha(b))})}}\n'
 if name!="resumed78":
  txt+=f'fn {name}_rows()->Vec<kaspa.tn10_bundle.Input>{{['+",".join(inp(raw[i]) for i in indices)+"]}\n"
 if name=="initial8":vm+=txt
 else:native+=txt
vm+='fn good7()->Vec<u8>{unhex('+lit(good7)+')}\n'
for name,b in [("old_route6",good6),("new_route6",routed6),("multi0",multi0),("multi1",multi1)]:
 native+=f'fn {name}()->Vec<u8>{{unhex({lit(b)})}}\n'
(HERE/"oracle_tests.blood").write_text(vm)
(HERE/"native_fixture_tests.blood").write_text(native)
result=dict(scope="Genuine public captured headers and prior independently reconstructed actual body wire fixtures; no live relay or full history.",
 source_projection_sha256=sha((B/"public-header-bundle.json.gz").read_bytes()).hex(),
 source_proof_sha256=sha((B/"source-receipt.json").read_bytes()).hex(),
 source_intake_sha256=sha((R/"source-receipt.json").read_bytes()).hex(),
 fixtures=receipts,rerouted6=dict(body_unchanged=True,old_route=401,new_route=402,wire_sha256=sha(routed6).hex()),
 limits="Current public source retains actual bodies for first ten headers only. Actual tested DAA 658139608-610 does not cross a sampling boundary; no invented DAA/PMT samples or current window authority.")
(HERE/"source-receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print({k:{x:v[x] for x in ["rows","checkpoint_pin","recovery_pin","bytes","route_high_water"]}|{"suffix":v["conditional_context"]["links"],"anchor":v["conditional_context"]["anchor"],"samples":[v["conditional_context"]["daa"],v["conditional_context"]["pmt"]]} for k,v in receipts.items()})
