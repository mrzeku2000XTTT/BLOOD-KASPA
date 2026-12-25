"""Independent Python sets-based graph and sampled-window diagnostic oracle.
Uses captured public headers + previous fixed proof receipts, not proof search.
Keeps actual header hashes/pins independently recomputed; no network or mining.
"""
from pathlib import Path
import gzip,json,hashlib
HERE=Path(__file__).resolve().parent
P=HERE.parent/"tn10-header-bundle-context"
projection_path=P/"public-header-bundle.json.gz"; audit_path=P/"source-receipt.json"
projection=json.load(gzip.open(projection_path)); prior=json.load(open(audit_path))
raw=projection["rows"]; count=len(raw); GEN="f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370"
def le(x,n=8):return int(x).to_bytes(n,"little")
def preimage(h):
 b=le(h["version"],2)+le(len(h["parents"]))
 for lev in h["parents"]:
  ps=lev["parentHashes"];b+=le(len(ps))+b"".join(bytes.fromhex(p) for p in ps)
 b+=b"".join(bytes.fromhex(h[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
 b+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
 w=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
 return b+le(len(w))+w+bytes.fromhex(h["pruningPoint"])
def digest(x):return hashlib.sha256(x).hexdigest()
def pin(rows):
 b=b"KBTN1001"+le(len(rows))
 for r in rows:
  h=preimage(r["header"])
  assert hashlib.blake2b(h,digest_size=32,key=b"BlockHash").hexdigest()==r["id"]
  b+=bytes.fromhex(r["id"])+le(len(h))+h
 return digest(b)
assert digest(projection_path.read_bytes())==prior["projection_sha256"]
assert projection["original_batch_sha256"]==prior["original_batch_sha256"]
assert pin(raw)==prior["fixtures"]["actual_full"]["pin"]
assert len(prior["fixtures"]["actual_full"]["proofs"])==count
assert all(r["id"]==q["hash"] for r,q in zip(raw,prior["fixtures"]["actual_full"]["proofs"]))
def reconstruct(rows,source):
 ids=[r["id"] for r in rows]; ix={v:i for i,v in enumerate(ids)}
 hs=[r["header"] for r in rows]; direct=[h["parents"][0]["parentHashes"] for h in hs]
 frontier=list(dict.fromkeys(x for d in direct for x in d if x not in ix)); assert GEN not in frontier
 gs={x:{x} for x in frontier}; out=[]
 def score(j):return int(hs[j]["blueScore"])
 def work(j):return int(hs[j]["blueWork"],16)
 def key(j):return work(j),bytes.fromhex(ids[j])
 def ins(p,add,cap):return sorted(set(p+add),key=key,reverse=True)[:cap]
 for i,(x,parents) in enumerate(zip(ids,direct)):
  assert x not in gs and all(p in gs for p in parents)
  gs[x]=set.union({x},*(gs[p] for p in parents))
  unknown=[p for p in frontier if p in gs[x]]
  selected=None; members=[]; ds=[];ms=[];od=[];om=[];anchor=i;links=0
  if all(p in ix for p in parents):
   sp=max(parents,key=lambda p:key(ix[p]))
   candidates=(gs[x]-gs[sp])-{x}
   complete=set(unknown)<=gs[sp] and candidates<=set(ix)
   if complete:
    complete=all((set(frontier)&gs[sp])<=gs[j] for j in candidates)
   if complete:
    selected=ix[sp];members=[selected]+sorted((ix[j] for j in candidates),key=key,reverse=True)
    eligible=[j for j in members if score(j)>=max(0,score(i)-26440)]
    pdaa=int(hs[selected]["daaScore"])
    assert pdaa+len(eligible)==int(hs[i]["daaScore"])
    ds=[j for k,j in enumerate(eligible,1) if (pdaa+k)%40==0]
    ms=[j for k,j in enumerate(eligible,1) if (pdaa+k)%100==0]
    old=out[selected];anchor=old["anchor"];links=old["links"]+1
    od=ins(old["observed_daa"],ds,661);om=ins(old["observed_median"],ms,27)
  n=source[i]["nums"]
  assert (n is None)==(selected is None),(i,n,selected)
  if n is not None:
   assert n["daa_match"] and n["blue_match"]
   assert ids[selected]==n["sp"]
   assert [ids[j] for j in members]==n["merge"]
   assert [ids[j] for j in ds]==n["ds"]
   assert [ids[j] for j in ms]==n["med"]
  nd=sum(work(j)>=work(anchor) for j in od);nm=sum(work(j)>=work(anchor) for j in om)
  out.append(dict(row=i,anchor=anchor,links=links,selected_parent=selected,
     exact_members=members,local_daa=ds,local_median=ms,observed_daa=od,observed_median=om,
     newer_daa=nd,newer_median=nm,daa_capacity_deficit=max(0,661-nd),
     median_capacity_deficit=max(0,27-nm),daa_minimum_deficit=max(0,150-nd),frontier=unknown))
 return out,frontier
fs=prior["fixtures"]; full,frontier=reconstruct(raw,fs["actual_full"]["reports"])
byid={x["id"]:x for x in raw}
def arr(vals):return "["+",".join(map(str,vals))+"]"
def bv(h):return arr(bytes.fromhex(h))
def observed(r):
 h=r["header"]
 return f'Observed{{id:{bv(r["id"])},work_be:{arr(int(h["blueWork"],16).to_bytes(24,"big"))},blue_score:{h["blueScore"]},daa_score:{h["daaScore"]},timestamp:{h["timestamp"]},bits:{h["bits"]},direct:['+','.join(bv(p) for p in h["parents"][0]["parentHashes"])+f'],pruning_point:{bv(h["pruningPoint"])}}}'
def inp(r):
 return "kaspa.tn10_bundle.Input{id:"+bv(r["id"])+",preimage:"+arr(preimage(r["header"]))+"}"
# Stable canonical comparison for each row, full partial history and frontier,
# including ordered samples. Use a digest rather than thousands of asserts.
def history_digest(reports):
 x=b"KBWH0001"+le(len(reports))
 for r in reports:
  for v in [r["row"],r["anchor"],r["links"],r["selected_parent"] if r["selected_parent"] is not None else 2**64-1,
            r["newer_daa"],r["newer_median"],r["daa_capacity_deficit"],r["median_capacity_deficit"],r["daa_minimum_deficit"]]:x+=le(v)
  for k in ["exact_members","local_daa","local_median","observed_daa","observed_median"]:
   v=r[k];x+=le(len(v))+b"".join(le(j) for j in v)
  x+=le(len(r["frontier"]))+b"".join(bytes.fromhex(j) for j in r["frontier"])
 return digest(x)
receipt=dict(scope="Conditional observed TN10 suffix only. Existing proof audit measured fixed declared-target proofs for 251; no complete historical DAA/PMT, adopted pruning point, predecessor status or live admission.",
 source_projection_sha256=digest(projection_path.read_bytes()),source_proof_receipt_sha256=digest(audit_path.read_bytes()),
 original_batch_sha256=prior["original_batch_sha256"],bundle_pin=pin(raw),full_row_count=count,
 max_conditional_links=max(r["links"] for r in full),max_observed_daa=max(len(r["observed_daa"]) for r in full),
 max_observed_median=max(len(r["observed_median"]) for r in full),max_newer_daa=max(r["newer_daa"] for r in full),
 max_newer_median=max(r["newer_median"] for r in full),anchor_count=sum(r["links"]==0 for r in full),
 unique_missing_direct=frontier,genesis_direct_edge=False,declared_pruning_points=sorted({r["header"]["pruningPoint"] for r in raw}),
 full_digest=history_digest(full),full_rows=full)
(HERE/"source-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
def fixture(name,actual_rows,report):
 txt=f'fn {name}_rows()->Vec<Observed>{{[\n'+",\n".join(observed(r) for r in actual_rows)+"]}\n"
 txt+=f'test "{name} exact independent partial window digest and deny authority"{{\n let r={name}_rows();let .Ok(h)=diagnose(r) else{{assert false;return}}\n assert history_digest(h)=={bv(history_digest(report))}\n assert !h.fixed_proof_bundle_checked&&!h.live_admission_allowed\n assert checked_flags(h)\n}}\n'
 return txt
vm="namespace kaspa.tn10_window_history\n"
for name in ["actual_one","actual_pair","actual_small"]:
 ar=[byid[r["id"]] for r in fs[name]["reports"]]; rr,_=reconstruct(ar,fs[name]["reports"])
 vm+=fixture(name,ar,rr)
 if name=="actual_one":
  vm+='fn one_input()->Vec<kaspa.tn10_bundle.Input>{['+inp(ar[0])+']}\n'
  vm+=f'''test "opaque verified fixed-proof bundle still refuses history" {{
 let r=one_input();let .Ok(b)=kaspa.tn10_bundle.open_bundle(r,{bv(pin(ar))},1798150300000) else{{assert false;return}}
 let .Ok(h)=from_verified_bundle(b,r) else{{assert false;return}}
 assert h.fixed_proof_bundle_checked&&checked_flags(h)
 assert history_digest(h)=={bv(history_digest(rr))}
 let bad=r.clone();bad[0].preimage[0]=1
 assert from_verified_bundle(b,bad) is .Err(.Identity)
}}
'''
(HERE/"oracle_tests.blood").write_text(vm)
txt="namespace kaspa.tn10_window_history\n"+fixture("actual_full",raw,full)
pair=[byid[r["id"]] for r in fs["actual_pair"]["reports"]]
pairr,_=reconstruct(pair,fs["actual_pair"]["reports"])
txt+="fn pair_input()->Vec<kaspa.tn10_bundle.Input>{["+",".join(inp(r) for r in pair)+"]}\n"
txt+=f'''test "opaque fixed proofs and exact local merge extension still lack anchor history" {{
 let r=pair_input();let .Ok(b)=kaspa.tn10_bundle.open_bundle(r,{bv(pin(pair))},1798150300000) else{{assert false;return}}
 let .Ok(h)=from_verified_bundle(b,r) else{{assert false;return}}
 assert h.fixed_proof_bundle_checked&&checked_flags(h)
 assert h.rows[1].links==1&&h.rows[1].anchor==0&&h.rows[1].selected_parent==.Some(0)
 assert history_digest(h)=={bv(history_digest(pairr))}
}}
'''

(HERE/"native_full_tests.blood").write_text(txt)
print({k:v for k,v in receipt.items() if k!="full_rows"})
