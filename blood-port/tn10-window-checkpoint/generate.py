"""Independent deterministic byte-format oracle for durable checkpoint fixtures.
No network/PoW search; exact pinned existing TN10 projection and proof receipts.
"""
from pathlib import Path
import gzip,json,hashlib
HERE=Path(__file__).resolve().parent; P=HERE.parent
D=P/"tn10-header-bundle-context"; W=P/"tn10-window-history-bootstrap"; G=P/"genesis-bootstrap"
capture=json.load(gzip.open(D/"public-header-bundle.json.gz"));proof=json.load(open(D/"source-receipt.json"));hist=json.load(open(W/"source-receipt.json"));gen=json.load(open(G/"source-receipt.json"))["fixtures"]["Testnet10"]
raw=capture["rows"];byid={r["id"]:r for r in raw}
def sha(b):return hashlib.sha256(b).digest()
def le(v,n=8):return int(v).to_bytes(n,"little")
def hx(x):return bytes.fromhex(x)
def arr(x):return "["+",".join(str(v) for v in x)+"]"
def preimage(h):
 b=le(h["version"],2)+le(len(h["parents"]))
 for l in h["parents"]:
  ps=l["parentHashes"];b+=le(len(ps))+b"".join(map(hx,ps))
 b+=b"".join(hx(h[k]) for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"])
 b+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
 w=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
 return b+le(len(w))+w+hx(h["pruningPoint"])
def bundle_pin(rows):
 b=b"KBTN1001"+le(len(rows))
 for r in rows:
  p=preimage(r["header"]);assert hashlib.blake2b(p,key=b"BlockHash",digest_size=32).hexdigest()==r["id"]
  b+=hx(r["id"])+le(len(p))+p
 return sha(b)
assert sha((D/"public-header-bundle.json.gz").read_bytes()).hex()==hist["source_projection_sha256"]
assert sha((D/"source-receipt.json").read_bytes()).hex()==hist["source_proof_receipt_sha256"]
assert bundle_pin(raw).hex()==hist["bundle_pin"]
assert hashlib.blake2b(hx(gen["header_preimage"]),key=b"BlockHash",digest_size=32).hexdigest()==gen["genesis_hash"]
def record(row):
 h=row["header"]; d=h["parents"][0]["parentHashes"]
 return hx(row["id"])+int(h["blueWork"],16).to_bytes(24,"big")+le(h["blueScore"])+le(h["daaScore"])+le(h["timestamp"])+le(h["bits"])+hx(h["pruningPoint"])+le(len(d))+b"".join(map(hx,d))
def observed_pin(rows):
 return sha(b"KBWME001"+le(len(rows))+b"".join(record(r) for r in rows))
def start(kind,pin,row,count):return b"KBWCP001"+bytes([kind])+pin+le(row)+le(count)
def reconstruct(rows):
 # Oracle uses set closure, independent of Blood implementation bitsets.
 ids=[r["id"] for r in rows];ix={x:i for i,x in enumerate(ids)}; hs=[r["header"] for r in rows]
 direct=[h["parents"][0]["parentHashes"] for h in hs]
 external=list(dict.fromkeys(x for p in direct for x in p if x not in ix))
 ancestors={x:{x} for x in external};out=[]
 def work(i):return int(hs[i]["blueWork"],16)
 def key(i):return work(i),hx(ids[i])
 def ins(a,b,c):return sorted(set(a+b),key=key,reverse=True)[:c]
 for i,(x,d) in enumerate(zip(ids,direct)):
  ancestors[x]={x}.union(*(ancestors[p] for p in d));f=[y for y in external if y in ancestors[x]]
  sp=None;members=[];ds=[];ms=[];wd=[];wm=[];anchor=i;links=0
  if all(p in ix for p in d):
   p=max(d,key=lambda v:key(ix[v]));extra=(ancestors[x]-ancestors[p])-{x}
   if set(f)<=ancestors[p] and all(j in ix and (set(external)&ancestors[p])<=ancestors[j] for j in extra):
    sp=ix[p];members=[sp]+sorted([ix[j] for j in extra],key=key,reverse=True)
    eligible=[j for j in members if int(hs[j]["blueScore"])>=max(0,int(hs[i]["blueScore"])-26440)]
    daa=int(hs[sp]["daaScore"]);assert daa+len(eligible)==int(hs[i]["daaScore"])
    ds=[j for k,j in enumerate(eligible,1) if (daa+k)%40==0];ms=[j for k,j in enumerate(eligible,1) if (daa+k)%100==0]
    o=out[sp];anchor=o["anchor"];links=o["links"]+1;wd=ins(o["observed_daa"],ds,661);wm=ins(o["observed_median"],ms,27)
  nd=sum(work(j)>=work(anchor) for j in wd);nm=sum(work(j)>=work(anchor) for j in wm)
  out.append(dict(row=i,anchor=anchor,links=links,selected_parent=sp,exact_members=members,local_daa=ds,local_median=ms,
   observed_daa=wd,observed_median=wm,newer_daa=nd,newer_median=nm,daa_capacity_deficit=661-nd,
   median_capacity_deficit=27-nm,daa_minimum_deficit=max(0,150-nd),frontier=f))
 return out,external
full,external=reconstruct(raw);assert full==hist["full_rows"] and external==hist["unique_missing_direct"]
def partial(kind,rows,i):
 reports,missing=reconstruct(rows);r=reports[i];pin=observed_pin(rows) if kind==1 else bundle_pin(rows)
 b=start(kind,pin,i,len(rows))+record(rows[i])+le(r["anchor"])+record(rows[r["anchor"]])+le(r["links"])
 sp=r["selected_parent"];b+=b"\0" if sp is None else b"\1"+le(sp)+record(rows[sp])
 for k in ["exact_members","local_daa","local_median","observed_daa","observed_median"]:
  a=r[k];b+=le(len(a))+b"".join(le(j)+record(rows[j]) for j in a)
 for k in ["newer_daa","newer_median","daa_capacity_deficit","median_capacity_deficit","daa_minimum_deficit"]:b+=le(r[k])
 for a in [r["frontier"],missing]:b+=le(len(a))+b"".join(map(hx,a))
 return pin,b,r
def genesis_bytes():
 id=hx(gen["genesis_hash"])
 # Source receipt validated original genesis header and sequence seed.
 return start(0,id,0,1)+id+le(gen["genesis_daa_score"])+le(511705087)+le(1633687894966)+bytes(24)+le(0)+hx(gen["header_utxo_commitment"])+hx(gen["sequence_seed"]["virtual_seq_commit"])+bytes(32)+id+le(0)+le(0)
def obs(row):
 h=row["header"]
 return f'kaspa.tn10_window_history.Observed{{id:{arr(hx(row["id"]))},work_be:{arr(int(h["blueWork"],16).to_bytes(24,"big"))},blue_score:{h["blueScore"]},daa_score:{h["daaScore"]},timestamp:{h["timestamp"]},bits:{h["bits"]},direct:['+",".join(arr(hx(p)) for p in h["parents"][0]["parentHashes"])+f'],pruning_point:{arr(hx(h["pruningPoint"]))}}}'
def inp(row):return "kaspa.tn10_bundle.Input{id:"+arr(hx(row["id"]))+",preimage:"+arr(preimage(row["header"]))+"}"
fixtures=HERE/"fixtures";fixtures.mkdir(exist_ok=True)
receipts={}
def persist(name,b,pin,scope,row=None):
 p=fixtures/(name+".bin");p.write_bytes(b);assert p.read_bytes()==b
 receipts[name]=dict(file=p.name,bytes=len(b),checkpoint_sha256=sha(b).hex(),source_pin=pin.hex(),scope=scope,row=row)
 return sha(b)
v=genesis_bytes();vp=persist("tn10-genesis",v,hx(gen["genesis_hash"]),"Exact configured genesis only")
vm="namespace kaspa.tn10_window_checkpoint\n"
vm+=f'fn genesis_wire()->Vec<u8>{{{arr(v)}}}\nfn genesis_pin()->Vec<u8>{{{arr(vp)}}}\n'
for name,kind,rows,i,native in [
 ("metadata-small",1,raw[:6],5,False),
 ("fixed-one",2,[raw[0]],0,False),
 ("metadata-full-latest",1,raw,len(raw)-1,True),
 ("fixed-pair",2,[byid[r["id"]] for r in proof["fixtures"]["actual_pair"]["reports"]],1,True)]:
 pin,b,r=partial(kind,rows,i);bp=persist(name,b,pin,"metadata diagnostic" if kind==1 else "actual fixed declared-target proof evidence, incomplete history",i)
 ident=name.replace("-","_")
 txt=f'fn {ident}_wire()->Vec<u8>{{{arr(b)}}}\nfn {ident}_source()->Vec<u8>{{{arr(pin)}}}\nfn {ident}_pin()->Vec<u8>{{{arr(bp)}}}\n'
 if kind==1:
  txt+=f'fn {ident}_rows()->Vec<kaspa.tn10_window_history.Observed>{{[\n'+",\n".join(obs(r) for r in rows)+"]}\n"
  txt+=f'''test "{name} exact durable checkpoint and reconstruction from golden bytes"{{
 let rows={ident}_rows();let source={ident}_source();let wire={ident}_wire();let pin={ident}_pin()
 assert observed_source_pin(rows)==.Some(source.clone())
 let .Ok(c)=checkpoint_observed(rows,source,{i}) else{{assert false;return}}
 assert serialize(c)==wire&&summary(c).checkpoint_pin==pin
 let .Ok(restored)=restore_observed(wire,pin,rows,source) else{{assert false;return}}
 let s=summary(restored);assert s.kind is .MetadataOnly&&allowed_flags(s)
 assert s.suffix_links=={r["links"]}&&s.daa_samples.len()=={len(r["observed_daa"])}&&s.median_samples.len()=={len(r["observed_median"])}
}}
'''
 else:
  txt+=f'fn {ident}_input()->Vec<kaspa.tn10_bundle.Input>{{['+",".join(inp(r) for r in rows)+"]}\n"
  txt+=f'''test "{name} real opaque proof evidence durable rebind, no historic import"{{
 let input={ident}_input();let source={ident}_source();let wire={ident}_wire();let pin={ident}_pin()
 let .Ok(b)=kaspa.tn10_bundle.open_bundle(input,source,1798150300000) else{{assert false;return}}
 let .Ok(c)=checkpoint_fixed_bundle(b,input,source,{i}) else{{assert false;return}}
 assert serialize(c)==wire&&summary(c).checkpoint_pin==pin
 let .Ok(restored)=restore_fixed_bundle(wire,pin,b,input,source) else{{assert false;return}}
 let s=summary(restored);assert s.kind is .FixedProofBundle&&s.fixed_declared_target_proofs_checked&&allowed_flags(s)
 assert s.suffix_links=={r["links"]}&&s.daa_samples.len()=={len(r["observed_daa"])}&&s.median_samples.len()=={len(r["observed_median"])}
}}
'''
 if native:
  if name=="metadata-full-latest":native_code="namespace kaspa.tn10_window_checkpoint\n"
  native_code+=txt
 else:vm+=txt
(HERE/"oracle_tests.blood").write_text(vm)
(HERE/"native_full_tests.blood").write_text(native_code)
out=dict(scope="Canonical restart evidence only; no complete current history or live admission.",source_proof_sha256=sha((D/"source-receipt.json").read_bytes()).hex(),source_history_sha256=sha((W/"source-receipt.json").read_bytes()).hex(),source_genesis_sha256=sha((G/"source-receipt.json").read_bytes()).hex(),fixtures=receipts)
(HERE/"source-receipt.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
print(json.dumps(receipts,indent=2))
