"""Independent canonical complete-window proof oracle for actual public
archive rows, exact configured TN10 genesis and real fixed current header.
No node connection, PoW search or private funds/data."""
from pathlib import Path
import gzip,json,hashlib
HERE=Path(__file__).resolve().parent;P=HERE.parent;ROOT=P.parent
A=P/"archive-context-windows";G=P/"genesis-bootstrap";B=P/"tn10-header-bundle-context"
archive=json.load(open(A/"source-receipt.json"));bootstrap=json.load(open(G/"source-receipt.json"))
capture=json.load(gzip.open(B/"public-header-bundle.json.gz"));prior=json.load(open(B/"source-receipt.json"))
def sha(b):return hashlib.sha256(b).digest()
def le(x,n=8):return int(x).to_bytes(n,"little")
def hx(s):return bytes.fromhex(s)
def lit(x):return 'b"'+x.hex()+'"'
def arr(x):return "["+",".join(map(str,x))+"]"
source=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
assert sha(source.read_bytes()).hex()==archive["source_sha256"]
assert sha((B/"public-header-bundle.json.gz").read_bytes()).hex()==prior["projection_sha256"]
frames=archive["frames"];rows=archive["source_rows"];assert len(frames)==len(rows)==320
for r,f in zip(rows,frames):
 assert r["id"]==f["id"]
 assert hashlib.blake2b(hx(r["header_preimage"]),key=b"BlockHash",digest_size=32).hexdigest()==r["id"]
g=bootstrap["fixtures"]["Devnet"];gt=bootstrap["fixtures"]["Testnet10"]
assert hashlib.blake2b(hx(g["header_preimage"]),key=b"BlockHash",digest_size=32).hexdigest()==g["genesis_hash"]
assert hashlib.blake2b(hx(gt["header_preimage"]),key=b"BlockHash",digest_size=32).hexdigest()==gt["genesis_hash"]
def gen_record(x,ts,bits):
 return dict(id=x["genesis_hash"],work="00"*24,blue=0,daa=x["genesis_daa_score"],ts=ts,bits=bits)
# Timestamp/bits are canonical genesis preimage fields after 2+8+96 bytes.
def parse_gen(x):
 h=hx(x["header_preimage"]);return gen_record(x,int.from_bytes(h[106:114],"little"),int.from_bytes(h[114:118],"little"))
m=[parse_gen(g)]+[dict(id=f["id"],work=f["blue_work"],blue=f["blue_score"],daa=f["window"]["daa_score"],ts=f["timestamp"],bits=f["bits"]) for f in frames]
print("configured dev genesis",m[0])
archive_pin=sha(b"KBWAR001"+le(len(m))+b"".join(hx(x["id"]) for x in m))
(HERE/"known.blood").write_text("namespace kaspa.full_window_authority\npriv fn known_archive_pin()->Vec<u8>{"+arr(archive_pin)+"}\n")
def rec(r):return hx(r["id"])+hx(r["work"])+b"".join(le(r[k]) for k in ["blue","daa","ts","bits"])
def claim_bytes(kind,c):
 b=b"KBWFA001"+bytes([kind])+hx(c["source_pin"])+rec(c["subject"])+rec(c["selected"])+hx(c["pruning_point"])
 for k in ["parent_daa","parent_pmt","ordered_mergeset","local_daa","local_pmt","non_daa","retained_daa","retained_pmt"]:
  v=c[k];b+=le(len(v))+b"".join(map(rec,v))
 for k in ["expected_bits","expected_daa","expected_pmt","difficulty_evicted","pmt_evicted"]:b+=le(c[k])
 x=hx(c["excluded_min_id"]);return b+le(len(x))+x
def target(bits):
 e,man=bits>>24,bits&0xffffff
 return man>>(8*(3-e)) if e<=3 else man<<(8*(e-3))
def compact(n):
 if not n:return 0
 size=(n.bit_length()+7)//8
 c=n<<(8*(3-size)) if size<=3 else n>>(8*(size-3))
 if c&0x800000:c>>=8;size+=1
 return size<<24|c
def proof_for(row):
 w=frames[row-1]["window"];p=w["selected"];pw=frames[p-1]["window"]
 order=[p]+list(reversed(w["ordered_mergeset"][1:]));assert order[0]==w["ordered_mergeset"][0]
 floor=max(0,m[row]["blue"]-64);eligible=[i for i in order if i and m[i]["blue"]>=floor];non=[i for i in order if i not in eligible]
 ds=[i for j,i in enumerate(eligible,1) if (m[p]["daa"]+j)%2==0];ms=[i for j,i in enumerate(eligible,1) if (m[p]["daa"]+j)%10==0]
 key=lambda i:(int(m[i]["work"],16),hx(m[i]["id"]))
 d=sorted(pw["difficulty_samples"]+ds,key=key)[-32:];a=sorted(pw["pmt_samples"]+ms,key=key)[-27:]
 assert d==w["difficulty_samples"] and a==w["pmt_samples"] and len(d)==len(pw["difficulty_samples"])==32 and len(a)==len(pw["pmt_samples"])==27
 low=min(d,key=lambda i:(m[i]["ts"],*key(i)));latest=max(m[i]["ts"] for i in d)
 avg=sum(target(m[i]["bits"]) for i in d if i!=low)//31
 adjusted=min(avg*max(1,latest-m[low]["ts"])//(1000*2*31),(1<<255)-1);bits=compact(adjusted)
 times=sorted(m[i]["ts"] for i in a);end=(27+11+1)//2;median=(sum(times[end-11:end])+5)//11
 assert low==w["target"]["removed"] and bits==w["target"]["bits"]==m[row]["bits"] and median==w["pmt"]
 assert m[p]["daa"]+len(eligible)==m[row]["daa"]
 return dict(subject=m[row],selected=m[p],pruning_point=g["genesis_hash"],source_pin=archive_pin.hex(),
   parent_daa=[m[i] for i in pw["difficulty_samples"]],parent_pmt=[m[i] for i in pw["pmt_samples"]],
   ordered_mergeset=[m[i] for i in order],local_daa=[m[i] for i in ds],local_pmt=[m[i] for i in ms],non_daa=[m[i] for i in non],
   retained_daa=[m[i] for i in d],retained_pmt=[m[i] for i in a],expected_bits=bits,expected_daa=m[row]["daa"],expected_pmt=median,
   excluded_min_id=m[low]["id"],difficulty_evicted=len(pw["difficulty_samples"])+len(ds)-len(d),pmt_evicted=len(pw["pmt_samples"])+len(ms)-len(a))
claims={}
for row in [283,320]:
 c=proof_for(row);b=claim_bytes(1,c)
 claims[str(row)]=dict(proof_pin=sha(b).hex(),claim=c,bytes=len(b),measured_pow_matches=frames[row-1]["pow_meets_target"])
gen=parse_gen(gt);assert gen["ts"]==1633687894966 and gen["bits"]==511705087
c=dict(subject=gen,selected=gen,pruning_point=gen["id"],source_pin=gen["id"],
       expected_bits=gen["bits"],expected_daa=0,expected_pmt=gen["ts"],excluded_min_id="",difficulty_evicted=0,pmt_evicted=0)
for k in ["parent_daa","parent_pmt","ordered_mergeset","local_daa","local_pmt","non_daa","retained_daa","retained_pmt"]:c[k]=[]
genproof=sha(claim_bytes(0,c))
# Genuine latest captured opaque current fixed-target proof lane, same
# actual earlier test header, independently recompute canonical hash/pin.
x=capture["rows"][0];h=x["header"]
pre=le(h["version"],2)+le(len(h["parents"]))
for lev in h["parents"]:
 ps=lev["parentHashes"];pre+=le(len(ps))+b"".join(map(hx,ps))
pre+=b"".join(hx(h[k]) for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"])
pre+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
w=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0");pre+=le(len(w))+w+hx(h["pruningPoint"])
assert hashlib.blake2b(pre,key=b"BlockHash",digest_size=32).hexdigest()==x["id"]
current_pin=sha(b"KBTN1001"+le(1)+hx(x["id"])+le(len(pre))+pre)
assert current_pin.hex()==prior["fixtures"]["actual_one"]["pin"]
(HERE/"oracle_tests.blood").write_text("namespace kaspa.full_window_authority\n"+
 f'fn tn10_genesis_proof_pin()->Vec<u8>{{{arr(genproof)}}}\n'+
 f'fn actual_header()->Vec<kaspa.tn10_bundle.Input>{{[kaspa.tn10_bundle.Input{{id:unhex({lit(hx(x["id"]))}),preimage:unhex({lit(pre)})}}]}}\n'+
 f'fn actual_source_pin()->Vec<u8>{{{arr(current_pin)}}}\n')
text="namespace kaspa.full_window_authority\nfn original_archive()->Vec<kaspa.archive_context.SourceBlock>{\n let r:Vec<kaspa.archive_context.SourceBlock>=[]\n"
for row in rows:
 text+=f' r.push(kaspa.archive_context.SourceBlock{{id:unhex({lit(hx(row["id"]))}),header_preimage:unhex({lit(hx(row["header_preimage"]))}),body_wire:unhex({lit(hx(row["body_wire"]))})}})\n'
text+=" r}\n"
for row,v in claims.items():text+=f'fn proof_pin_{row}()->Vec<u8>{{{arr(hx(v["proof_pin"]))}}}\n'
(HERE/"native_fixture_tests.blood").write_text(text)
receipt=dict(scope="Genuine complete original archived custom Devnet skip-PoW fixture proof; exact configured TN10 genesis special case; current genuine fixed declared-target body cannot authorize missing history.",archive_source_sha256=archive["source_sha256"],archive_context_receipt_sha256=sha((A/"source-receipt.json").read_bytes()).hex(),
 archive_header_identity_pin=archive_pin.hex(),archive_claims=claims,tn10_genesis_claim=c,tn10_genesis_proof_pin=genproof.hex(),
 current_header_id=x["id"],current_bundle_pin=current_pin.hex(),current_admission_authorized=False)
(HERE/"source-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print("archive pin",archive_pin.hex(),"genesis pin",genproof.hex())
print({k:dict(proof=v["proof_pin"],bits=v["claim"]["expected_bits"],daa=v["claim"]["expected_daa"],pmt=v["claim"]["expected_pmt"],local=[len(v["claim"]["local_daa"]),len(v["claim"]["local_pmt"])],evicted=[v["claim"]["difficulty_evicted"],v["claim"]["pmt_evicted"]],proof_meets=v["measured_pow_matches"]) for k,v in claims.items()})
