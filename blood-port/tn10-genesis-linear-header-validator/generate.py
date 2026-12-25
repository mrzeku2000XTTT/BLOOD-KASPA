"""Independent exact configured genesis/current fixed proof/negative
unmined direct-child diagnostic vectors. Never searches a nonce."""
from pathlib import Path
import importlib.util,gzip,json,hashlib
HERE=Path(__file__).resolve().parent;P=HERE.parent;B=P/"tn10-header-bundle-context"
G=P/"genesis-bootstrap/source-receipt.json";F=P/"full-window-history-authority/source-receipt.json"
g=json.load(open(G))["fixtures"]["Testnet10"];full=json.load(open(F))
projection=json.load(gzip.open(B/"public-header-bundle.json.gz"));prior=json.load(open(B/"source-receipt.json"))
def sha(b):return hashlib.sha256(b).digest()
def le(x,n=8):return int(x).to_bytes(n,"little")
def hx(s):return bytes.fromhex(s)
def lit(x):return 'b"'+x.hex()+'"'
def arr(x):return "["+",".join(map(str,x))+"]"
def bh(b):return hashlib.blake2b(b,key=b"BlockHash",digest_size=32).digest()
gen=hx(g["genesis_hash"]);raw=hx(g["header_preimage"]);assert bh(raw)==gen
assert full["tn10_genesis_claim"]["subject"]["id"]==gen.hex()
stamp=int.from_bytes(raw[106:114],"little");bits=int.from_bytes(raw[114:118],"little")
assert stamp==1633687894966 and bits==0x1e7fffff
target=(bits&0xffffff)<<(8*((bits>>24)-3))
own=(1<<256)//(target+1)
assert own==131072
clock=1798150300000;proof=hx(full["tn10_genesis_proof_pin"])
root_pin=sha(b"KBWLIN01"+proof+le(len(raw))+raw+le(clock))
# Existing accessible public captures: known current actual headers only.
# No new external calls. Determine actual direct child coverage.
verified_files=[
 P/"live-header-fixtures/fixtures/tn10-headers.json",P/"live-header-fixtures/fixtures/tn10-getblocks.json",
 P/"cli-replay/public-tn10-same-block/source.json",P/"tn10-transaction-evidence/public-body-source.json",
]
def headers(x):
 if isinstance(x,dict):
  if isinstance(x.get("header"),dict) and "parents" in x["header"] and "daaScore" in x["header"]:yield x["header"]
  for v in x.values():yield from headers(v)
 elif isinstance(x,list):
  for y in x:yield from headers(y)
invent=[]
for p in verified_files:
 hs=list(headers(json.load(open(p))))
 found=sum(bool(h["parents"] and gen.hex() in h["parents"][0]["parentHashes"]) for h in hs)
 invent.append(dict(source=str(p.relative_to(P)),sha256=sha(p.read_bytes()).hex(),headers=len(hs),genesis_direct_children=found))
raws=projection["rows"];assert sha((B/"public-header-bundle.json.gz").read_bytes()).hex()==prior["projection_sha256"]
invent.append(dict(source="tn10-header-bundle-context/public-header-bundle.json.gz",sha256=prior["projection_sha256"],headers=len(raws),
                   genesis_direct_children=sum(gen.hex() in r["header"]["parents"][0]["parentHashes"] for r in raws)))
# Separate transaction evidence stores bodies by ID, not header JSON.
# Verify every included/excluded body's named original capture row and
# associate all exact body preimages to the immutable header projection.
bod=P/"tn10-transaction-evidence/public-body-source.json";body=json.load(open(bod))
assert body["original_batch_sha256"]==projection["original_batch_sha256"] and body["header_bundle_pin"]==prior["fixtures"]["actual_full"]["pin"]
for row in body["exact_bodies"]+body["excluded_bodies"]:
 assert row["id"]==raws[row["row"]]["id"]
for entry in invent:
 if entry["source"]=="tn10-transaction-evidence/public-body-source.json":
  entry["linked_exact_body_headers"]=len(body["exact_bodies"])
  entry["linked_excluded_body_headers"]=len(body["excluded_bodies"])
  entry["scope"]="Body preimages tied to same 251 current headers; no additional predecessor header capture."
assert all(v["genesis_direct_children"]==0 for v in invent)
capture=P/"peer-sync-checkpoint/fixtures/genesis-capture.json";report=json.load(open(capture))
invent.append(dict(source=str(capture.relative_to(P)),sha256=sha(capture.read_bytes()).hex(),
                   scope=report["source"],genesis_direct_children=0))
def pre(h,override=False):
 b=le(h["version"],2)+le(len(h["parents"]))
 for level in h["parents"]:
  ps=level["parentHashes"];b+=le(len(ps))+b"".join(map(hx,ps))
 b+=b"".join(hx(h[k]) for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"])
 b+=le(0 if override else h["timestamp"])+le(h["bits"],4)+le(0 if override else h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
 w=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
 return b+le(len(w))+w+hx(h["pruningPoint"])
real=[]
txt="namespace kaspa.tn10_linear_header\n"
txt+=f'fn root_genesis_pin()->Vec<u8>{{{arr(proof)}}}\nfn root_chain_pin()->Vec<u8>{{{arr(root_pin)}}}\n'
for i in [0,8]:
 x=raws[i];p=pre(x["header"]);assert bh(p).hex()==x["id"]
 v=prior["fixtures"]["actual_full"]["proofs"][i];assert v["hash"]==x["id"]
 txt+=f'fn real_{i}()->kaspa.tn10_bundle.Input{{kaspa.tn10_bundle.Input{{id:unhex({lit(hx(x["id"]))}),preimage:unhex({lit(p)})}}}}\n'
 real.append(dict(original_capture_row=i,id=x["id"],declared_daa=x["header"]["daaScore"],level=v["level"],parents=x["header"]["parents"][0]["parentHashes"]))
# Exactly one predetermined unmined direct-child-shaped negative. Its
# context fields are the genesis-only next-header expectation. Fixed nonce
# zero is never changed or searched. The independent proof is INVALID.
h=dict(version=2,parents=[dict(parentHashes=[gen.hex()])],hashMerkleRoot="01"*32,acceptedIdMerkleRoot="00"*32,
 utxoCommitment="02"*32,timestamp=stamp+1,bits=bits,nonce=0,daaScore=0,blueScore=1,blueWork=hex(own)[2:],pruningPoint=gen.hex())
p=pre(h);id=bh(p);pp=bh(pre(h,True))
spec=importlib.util.spec_from_file_location("fixed_pow_oracle",B/"pow_oracle.py");mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
powval,attempt=mod.pow_value(pp,h["timestamp"],0);assert int.from_bytes(powval,"little")>target
txt+=f'fn unmined_candidate()->kaspa.tn10_bundle.Input{{kaspa.tn10_bundle.Input{{id:unhex({lit(id)}),preimage:unhex({lit(p)})}}}}\n'
txt+=f'fn negative_pow()->Vec<u8>{{{arr(powval)}}}\n'
# Independent arithmetic-only direct-chain cache sampling boundary controls.
# No headers, PoW or authority constructed for these synthetic drills.
def compact(n):
 size=(n.bit_length()+7)//8
 c=(n<<(8*(3-size))) if size<=3 else n>>(8*(size-3))
 if c&0x800000:c>>=8;size+=1
 return size<<24|c
arithmetic_bits=compact(target*5//4)
txt+=f'fn expected_synthetic_retarget_bits()->u32{{{arithmetic_bits}}}\n'
(HERE/"oracle_tests.blood").write_text(txt)
receipt=dict(scope="Exact configured genuine TN10 genesis and real current fixed proof controls; bounded current-service direct-linear contextual validation. No authenticated historic current chain or mining.",
 corpus_coverage=invent,genesis_id=gen.hex(),genesis_preimage_sha256=sha(raw).hex(),genesis_window_proof_pin=proof.hex(),root_chain_pin=root_pin.hex(),
 reference_clock_ms=clock,first_child_expected=dict(blue_score=1,blue_work=own.to_bytes(24,"big").hex(),daa=0,bits=bits,pmt=stamp,explicit_parent_levels=[gen.hex()],daa_cache=0,pmt_cache=0),
 actual_current_negative_controls=real,fixed_unmined_negative=dict(id=id.hex(),nonce=0,pow_le=powval.hex(),pre_pow=pp.hex(),matrix_rank_attempt=attempt,meets_declared_target=False),
 synthetic_arithmetic_only=dict(minimum_retarget_daa=6000,capacity_evict_daa=26480,retarget_bits=arithmetic_bits,synthetic_timestamp_spacing_ms=5000,pmt_full_evict_daa=2800),
 limits="No existing genuine ordinary direct child found in inspected local TN10 captures; no full current network admission authority.")
(HERE/"source-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print(json.dumps(receipt,indent=2)[:3000])
