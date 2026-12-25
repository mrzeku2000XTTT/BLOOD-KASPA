"""Independent canonical original-archive and nonlinear rule oracle.
Never manufactures valid PoW, connects a node or searches a nonce."""
from pathlib import Path
import hashlib,gzip,json,sys,subprocess
HERE=Path(__file__).resolve().parent;P=HERE.parent;ROOT=P.parent
if "--check" in sys.argv:subprocess.run([sys.executable,str(HERE/"materialize.py")],cwd=HERE,check=True)
A=P/"archive-context-windows/source-receipt.json"
F=P/"full-window-history-authority/source-receipt.json"
G=P/"genesis-bootstrap/source-receipt.json"
B=P/"tn10-header-bundle-context"
L=P/"tn10-genesis-linear-header-validator"
archive=json.load(open(A));full=json.load(open(F));g=json.load(open(G))["fixtures"]
capture=json.load(gzip.open(B/"public-header-bundle.json.gz"));bundle=json.load(open(B/"source-receipt.json"))
def sha(b):return hashlib.sha256(b).digest()
def le(v,n=8):return int(v).to_bytes(n,"little")
def hx(s):return bytes.fromhex(s)
def h(b):return hashlib.blake2b(b,key=b"BlockHash",digest_size=32).digest()
def lit(b):return 'b"'+b.hex()+'"'
def arr(a):return "["+",".join(map(str,a))+"]"
def blob(b):return le(len(b))+b
def roster(r):return le(len(r))+b"".join(map(le,r))
def write(name,s):
    p=HERE/name
    if "--check" in sys.argv: assert p.read_text()==s, name
    else:p.write_text(s)
source=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
assert sha(source.read_bytes()).hex()==archive["source_sha256"]
with gzip.open(source,"rt") as f:
    config=json.loads(next(f));headers=[json.loads(next(f))["header"] for _ in range(321)]
H=headers;ids=[hx(x["hash"]) for x in H];index={x:i for i,x in enumerate(ids)}
def raw(x):
    b=le(x["version"],2)+le(len(x["parentsByLevel"]))
    for level in x["parentsByLevel"]:b+=le(len(level))+b"".join(map(hx,level))
    b+=b"".join(hx(x[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    b+=le(x["timestamp"])+le(x["bits"],4)+le(x["nonce"])+le(x["daaScore"])+le(x["blueScore"])
    return b+blob(int(x["blueWork"],16).to_bytes(24,"big").lstrip(b"\0"))+hx(x["pruningPoint"])
raws=list(map(raw,H));assert all(h(p)==i for p,i in zip(raws,ids))
assert raws[0].hex()==g["Devnet"]["header_preimage"] and ids[0].hex()==g["Devnet"]["genesis_hash"]
for i in range(1,321):
    x=archive["source_rows"][i-1];assert x["id"]==ids[i].hex() and x["header_preimage"]==raws[i].hex()
assert full["archive_header_identity_pin"]==sha(b"KBWAR001"+le(321)+b"".join(ids)).hex()
def target(b):
    e=b>>24;v=b&0xffffff
    return v>>(8*(3-e)) if e<=3 else v<<(8*(e-3))
def compact(n):
    size=(n.bit_length()+7)//8
    c=(n<<(8*(3-size))) if size<=3 else n>>(8*(size-3))
    if c&0x800000:c>>=8;size+=1
    return size<<24|c
work=[(1<<256)//(target(x["bits"])+1) for x in H]
key=lambda i:(int(H[i]["blueWork"],16),ids[i])
parents=[[]]+[[index[hx(y)] for y in x["parentsByLevel"][0]] for x in H[1:]]
past=[{0}];selected=[321];allblue=[set()];windows=[([],[])]
rows=[]
levels=[254]+[x["block_level"] for x in archive["frames"]]
measured=[b""]+[hx(x["evaluated_pow_le"]) for x in archive["frames"]]
def depth(i,d):
    score=H[i]["blueScore"]
    if score<d:return 0
    cutoff=score-d;j=selected[i]
    while j and H[j]["blueScore"]>=cutoff:j=selected[j]
    return j
def higher(ps):
    out=[ps]
    for l in range(1,255):
        cand=set()
        for p in ps:
            if levels[p]>=l:cand.add(p)
            elif l>=len(H[p]["parentsByLevel"]):cand.add(0)
            else:cand.update(index[hx(x)] for x in H[p]["parentsByLevel"][l])
        top=sorted(a for a in cand if not any(a!=b and a in past[b] for b in cand))
        if top==[0]:break
        out.append(top)
    return out
for i,x in enumerate(H):
    if i==0:
        r=dict(row=0,id=ids[0].hex(),selected=321,direct=[],blues=[],reds=[],mergeset=[],non_daa=[],daa_cache=[],pmt_cache=[],
               parent_levels=[],daa_score=0,bits=x["bits"],pmt=x["timestamp"],blue_score=0,merge_root=0,finality=0,
               work_be="00"*24,processing_pruning=ids[0].hex(),level=254,pow_le="",meets=False,ordinary_pow=False,selected_first=False)
    else:
        ps=parents[i];assert ps and all(p<i for p in ps)
        assert all(a not in past[b] for a in ps for b in ps if a!=b)
        pp=set.union(*(past[p] for p in ps));past.append(pp|{i})
        sp=max(ps,key=key);selected.append(sp)
        merge=[sp]+sorted(pp-past[sp],key=key)
        # Independently recompute whole inherited blue set and every
        # member's anticone cardinality (real archive is all-blue).
        blue=allblue[sp]|set(merge);allblue.append(blue)
        assert len(blue)==x["blueScore"] and sum(work[j] for j in blue)==int(x["blueWork"],16)
        assert max(sum(a not in past[b] and b not in past[a] for b in blue) for a in blue)<=20
        limit=max(0,x["blueScore"]-64);non=[j for j in merge if j==0 or H[j]["blueScore"]<limit]
        eligible=[j for j in [sp]+list(reversed(merge[1:])) if j not in non]
        daa=H[sp]["daaScore"]+len(eligible);assert daa==x["daaScore"]
        d,pm=windows[sp];d=d+[j for k,j in enumerate(eligible,1) if (H[sp]["daaScore"]+k)%2==0]
        pm=pm+[j for k,j in enumerate(eligible,1) if (H[sp]["daaScore"]+k)%10==0]
        d=sorted(d,key=key)[-32:];pm=sorted(pm,key=key)[-27:];windows.append((d,pm))
        if len(d)<16:bits=H[sp]["bits"]
        else:
            mn=min(d,key=lambda j:(H[j]["timestamp"],key(j)));avg=sum(target(H[j]["bits"]) for j in d if j!=mn)//(len(d)-1)
            bits=compact(min((1<<255)-1,avg*max(1,max(H[j]["timestamp"] for j in d)-H[mn]["timestamp"])//((len(d)-1)*2000)))
        assert bits==x["bits"]
        if not pm:median=H[sp]["timestamp"]
        else:
            times=sorted(H[j]["timestamp"] for j in pm);wid=min(11,len(times));end=(len(times)+wid+1)//2
            median=(sum(times[end-wid:end])+wid//2)//wid
        assert x["timestamp"]>median
        high=higher(ps)
        assert high[0]==ps and high[1:]==[sorted(index[hx(y)] for y in l) for l in x["parentsByLevel"][1:]]
        actual=archive["frames"][i-1];w=actual["window"]
        assert selected[i]==w["selected"] and merge==w["ordered_mergeset"] and d==w["difficulty_samples"] and pm==w["pmt_samples"] and median==w["pmt"]
        assert not actual["pow_meets_target"] and int.from_bytes(measured[i],"little")>target(x["bits"])
        assert levels[i]==max(0,254-int.from_bytes(measured[i],"little").bit_length()) and hx(x["pruningPoint"])==ids[0]
        r=dict(row=i,id=ids[i].hex(),selected=sp,direct=ps,blues=merge,reds=[],mergeset=merge,non_daa=non,daa_cache=d,pmt_cache=pm,
               parent_levels=high,daa_score=daa,bits=bits,pmt=median,blue_score=x["blueScore"],merge_root=depth(i,128),finality=depth(i,200),
               work_be=int(x["blueWork"],16).to_bytes(24,"big").hex(),processing_pruning=ids[0].hex(),level=levels[i],
               pow_le=measured[i].hex(),meets=False,ordinary_pow=False,selected_first=ps[0]==sp)
    rows.append(r)
def sourcepin(ids,raws):return sha(b"KBNLS001"+le(len(ids))+b"".join(i+blob(p) for i,p in zip(ids,raws)))
def commitment(scope,source,proof,clock,rows,pr=None):
    b=b"KBNLHA01"+bytes([scope])+source+proof+le(clock)+le(len(rows))+le((1<<64)-1 if pr is None else pr)
    for r in rows:
        b+=le(r["row"])+hx(r["id"])+le(r["selected"])
        for k in ("direct","blues","reds","mergeset","non_daa","daa_cache","pmt_cache"):b+=roster(r[k])
        b+=le(len(r["parent_levels"]))+b"".join(map(roster,r["parent_levels"]))
        b+=b"".join(le(r[k]) for k in ("daa_score","bits","pmt","blue_score","merge_root","finality"))
        b+=hx(r["work_be"])+hx(r["processing_pruning"])+bytes([r["level"]])+blob(hx(r["pow_le"]))
        b+=bytes([r["meets"],r["ordinary_pow"],r["selected_first"]])
    return sha(b)
source_pin=sourcepin(ids,raws);clock=max(x["timestamp"] for x in H)+1000
proof320=hx(full["archive_claims"]["320"]["proof_pin"]);proof283=hx(full["archive_claims"]["283"]["proof_pin"])
pins={str(i):commitment(1,source_pin,p,clock,rows,i).hex() for i,p in [(283,proof283),(320,proof320)]}
# Configured real TN10 root, separate scope exactly.
gt=g["Testnet10"];gid=hx(gt["genesis_hash"]);gt_raw=hx(gt["header_preimage"]);assert h(gt_raw)==gid
gclock=1798150300000;gproof=hx(full["tn10_genesis_proof_pin"]);gts=int.from_bytes(gt_raw[106:114],"little");gbits=int.from_bytes(gt_raw[114:118],"little")
g_row=dict(row=0,id=gid.hex(),selected=1,direct=[],blues=[],reds=[],mergeset=[],non_daa=[],daa_cache=[],pmt_cache=[],parent_levels=[],
           daa_score=0,bits=gbits,pmt=gts,blue_score=0,merge_root=0,finality=0,work_be="00"*24,processing_pruning=gid.hex(),
           level=250,pow_le="",meets=False,ordinary_pow=False,selected_first=False)
g_src=sourcepin([gid],[gt_raw]);g_pin=commitment(0,g_src,gproof,gclock,[g_row])
def current_pre(x):
    x=x.copy();x["parentsByLevel"]=[l["parentHashes"] for l in x["parents"]];return raw(x)
current=[]
code="namespace kaspa.nonlinear_header\n"
for name,val in [("genesis_proof",gproof),("genesis_pin",g_pin),("genesis_source",g_src),("archive_source",source_pin),("archive_identity",hx(full["archive_header_identity_pin"])),
                 ("proof_283",proof283),("proof_320",proof320),("context_283",hx(pins["283"])),("context_320",hx(pins["320"]))]:
    code+=f'fn {name}()->Vec<u8>{{unhex({lit(val)})}}\n'
code+=f'fn archive_clock()->u64{{{clock}}}\n'
for j in (0,8,2):
    x=capture["rows"][j];hxid=hx(x["id"]);p=current_pre(x["header"])
    assert h(p)==hxid
    pr=bundle["fixtures"]["actual_full"]["proofs"][j];assert pr["hash"]==x["id"]
    pid=x["header"]["parents"][0]["parentHashes"][0];assert pid!=gid.hex()
    current.append(dict(row=j,id=x["id"],first_parent=pid,level=pr["level"]))
    code+=f'fn real_{j}()->kaspa.profile_context.HeaderInput{{kaspa.profile_context.HeaderInput{{id:unhex({lit(hxid)}),preimage:unhex({lit(p)})}}}}\n'
    code+=f'fn missing_{j}()->Vec<u8>{{unhex({lit(hx(pid))})}}\nfn level_{j}()->u8{{{pr["level"]}}}\n'
# Reuse exact prior single fixed unmined nonce-zero negative, don't regenerate/search.
prior=(L/"oracle_tests.blood").read_text()
line=next(x for x in prior.splitlines() if x.startswith("fn unmined_candidate()"))
code+=line.replace("kaspa.tn10_bundle.Input","kaspa.profile_context.HeaderInput")+"\n"
write("oracle_tests.blood",code)
native="namespace kaspa.nonlinear_header\nfn original()->Vec<kaspa.archive_context.SourceBlock>{\n let v:Vec<kaspa.archive_context.SourceBlock>=[]\n"
for x in archive["source_rows"]:
    native+=f' v.push(kaspa.archive_context.SourceBlock{{id:unhex({lit(hx(x["id"]))}),header_preimage:unhex({lit(hx(x["header_preimage"]))}),body_wire:unhex({lit(hx(x["body_wire"]))})}})\n'
native+=" v}\n"
write("native_fixture_tests.blood",native)
receipt=dict(scope="Complete bounded header context only. Current exact genesis, actual ordinary current declared-target proofs blocked by absent parents; actual nonlinear original custom 320 skip-PoW archive, no live/header status/body acceptance claim.",
 original_source_sha256=archive["source_sha256"],archive_context_receipt_sha256=sha(A.read_bytes()).hex(),full_window_receipt_sha256=sha(F.read_bytes()).hex(),
 archive_clock_ms=clock,archive_source_pin=source_pin.hex(),archive_context_pins=pins,archive_rows_including_genesis=321,
 archive_nonlinear_rows=sum(len(row["direct"])>1 for row in rows),archive_ordinary_pow_passes=0,
 archive_non_genesis_merge_roots=sum(row["merge_root"]!=0 for row in rows),archive_non_genesis_finality=sum(row["finality"]!=0 for row in rows),
 archive_rows=rows,current_genesis_source_pin=g_src.hex(),current_genesis_context_pin=g_pin.hex(),current_genesis_proof_pin=gproof.hex(),
 current_candidates=current,current_header_status_authenticated=False,current_body_context_authenticated=False,current_live_admission=False)
write("source-receipt.json",json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print({k:v for k,v in receipt.items() if k!="archive_rows"})
