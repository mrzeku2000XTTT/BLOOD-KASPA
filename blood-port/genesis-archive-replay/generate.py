"""Independent immutable public archived custom genesis-prefix oracle."""
from pathlib import Path
import argparse,hashlib,json,gzip,struct
HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"genesis-prefix-seq-replay/generate.py"
# Execute the vetted setup/functions only, not fixture output generation.
env={"__file__":str(PREV)}
exec(compile(PREV.read_text().split('parts=["// Independent')[0],str(PREV),"exec"),env)
ROOT=HERE.parents[1]
le,he,fixture,proof,b3,lit,row_bytes=(env[k] for k in ("le","he","fixture","proof","b3","lit","row_bytes"))
me=env["me"];ZERO=bytes(32);g=env["g"];cb_subnet=b"\1"+bytes(19)
P=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
with gzip.open(P,"rt") as f:
    conf=json.loads(next(f)); rows=[json.loads(next(f)) for _ in range(42)]
assert conf==env["first"]["GorefCustomPruning"]["full_override_config"]
assert conf["skip_proof_of_work"] and conf["blockrate"]["ghostdag_k"]==20
assert rows[0]["header"]["hash"]==g["genesis_hash"]
idx={r["header"]["hash"]:i for i,r in enumerate(rows)}
headers=[r["header"] for r in rows];txs=[r["transactions"][0] for r in rows]
assert all(len(r["transactions"])==1 for r in rows)
parents=[[]]+[[idx[x] for x in h["parentsByLevel"][0]] for h in headers[1:]]
past=[{0}]
for i,ps in enumerate(parents[1:],1):
    assert all(p<i for p in ps)
    past.append({i}.union(*(past[p] for p in ps)))
decode=env["pe"]["decode"]
work=[(1<<256)//(decode(h["bits"])+1) for h in headers]
def encode(x):
    size=(x.bit_length()+7)//8
    mantissa=x<<(8*(3-size)) if size<=3 else x>>(8*(size-3))
    if mantissa>0x7fffff:mantissa>>=8;size+=1
    return (size<<24)|mantissa
def target_step(rows,selected):
    if len(rows)<16:
        return dict(bits=headers[selected]["bits"],fallback=True,removed=65535,measured_ms=0,expected_ms=0,average_be=b"",target_be=b"")
    removed=min(rows,key=lambda i:(headers[i]["timestamp"],key(i)))
    avg=sum(decode(headers[x]["bits"]) for x in rows if x!=removed)//(len(rows)-1)
    dur=max(max(headers[x]["timestamp"] for x in rows)-headers[removed]["timestamp"],1)
    want=(len(rows)-1)*2000
    target=min((1<<255)-1,avg*dur//want)
    return dict(bits=encode(target),fallback=False,removed=removed,measured_ms=dur,expected_ms=want,average_be=avg.to_bytes(32,"big"),target_be=target.to_bytes(32,"big"))
def median_time(rows,selected):
    if not rows:return headers[selected]["timestamp"]
    times=sorted(headers[x]["timestamp"] for x in rows)
    k=min(11,len(times));end=(len(times)+k+1)//2
    return (sum(times[end-k:end])+k//2)//k
source=[fixture(h,t)[0] for h,t in zip(headers[1:],txs[1:])]
tid=[env["tx_bytes"](t)[2] for t in txs]
proofs=[None]+[proof(h) for h in headers[1:]]
def key(i):
    return int(headers[i]["blueWork"],16),he(headers[i]["hash"])
def merkle(leaves):
    assert leaves
    while len(leaves)>1:
        leaves=[b3("SeqCommitMerkleBranch",leaves[i]+(leaves[i+1] if i+1<len(leaves) else ZERO)) for i in range(0,len(leaves),2)]
    return leaves[0]
def spk(t):
    p=he(t["payload"]);blue,sub,ver,sl=struct.unpack_from("<QQHB",p)
    return blue,sub,ver,p[19:19+sl]
def sequence(selected,ms,daa,blue,parent_tip):
    h=headers[selected];ctx=b3("SeqCommitMergesetContext",le(h["timestamp"])+le(daa)+le(blue))
    al=b3("SeqCommitActivityLeaf",tid[selected]+le(txs[selected]["version"],2)+le(0,4))
    lane=b3("SeqCommitLaneKey",cb_subnet)
    tip=b3("SeqCommitLaneTip",parent_tip+lane+al+ctx)
    active=b3("SeqCommitActiveLeaf",tip+le(blue))
    lr=b3("SeqCommitActiveCollapsedNode",lane+active)
    leaves=[b3("SeqCommitMinerPayloadLeaf",he(headers[x]["hash"])+env["vec"](he(headers[x]["blueWork"]).lstrip(b"\0"))+b3("PayloadDigest",he(txs[x]["payload"]))) for x in ms]
    pr=merkle(leaves)
    ar=b3("SeqCommitActivityRoot",ZERO+lr);pd=b3("SeqCommitMerkleBranch",ctx+pr)
    sr=b3("SeqCommitMerkleBranch",ar+pd);sc=b3("SeqCommitMerkleBranch",he(h["acceptedIdMerkleRoot"])+sr)
    return dict(context=ctx,activity_leaf=al,lane_key=lane,previous_tip=parent_tip,lane_tip=tip,active_leaf=active,lanes_root=lr,miner_payload_leaves=leaves,miner_payload_root=pr,activity_root=ar,payload_context=pd,state_root=sr,sequence_commit=sc)
def higher_parents(ps):
    result=[]
    for lev in range(1,255):
        choices=set()
        for p in ps:
            if p==0: choices.add(0)
            elif proofs[p][2]>=lev: choices.add(p)
            else: choices.update(idx[x] for x in headers[p]["parentsByLevel"][lev] if lev<len(headers[p]["parentsByLevel"])) if lev<len(headers[p]["parentsByLevel"]) else choices.add(0)
        retained=sorted(x for x in choices if not any(x!=y and x in past[y] for y in choices))
        if retained==[0]: break
        result.append(retained)
    return result
frames=[];states=[[]];tips=[ZERO];dawins=[[]];pmtwins=[[]]
for i in range(1,41):
    h=headers[i];t=txs[i];ps=parents[i]
    selected=max(ps,key=key)
    ms=[selected]+sorted((past[i]-past[selected])-{i},key=key)
    # Independent all-blue anticone count check over the entire strict past.
    # Every peer's complete anticone is <= K, so the ascending incremental
    # GHOSTDAG selection never has grounds to color a candidate red.
    peers=past[i]-{i}
    assert max(sum(x not in past[y] and y not in past[x] for y in peers) for x in peers)<=20
    blue=headers[selected]["blueScore"]+len(ms)
    assert h["blueScore"]==blue and int(h["blueWork"],16)==int(headers[selected]["blueWork"],16)+sum(work[x] for x in ms)
    non_daa=[0] if selected==0 else []
    eligible=[x for x in ms if x not in non_daa]
    daa=headers[selected]["daaScore"]+len(eligible)
    assert h["daaScore"]==daa and h["pruningPoint"]==g["genesis_hash"]
    high=higher_parents(ps)
    assert high==[sorted(idx[x] for x in l) for l in h["parentsByLevel"][1:]],(i,high)
    desc=eligible[:1]+eligible[1:][::-1]
    dw=dawins[selected]+[x for j,x in enumerate(desc,1) if (headers[selected]["daaScore"]+j)%2==0]
    pw=pmtwins[selected]+[x for j,x in enumerate(desc,1) if (headers[selected]["daaScore"]+j)%10==0]
    dw.sort(key=key);pw.sort(key=key);assert len(dw)<=32 and len(pw)<=27
    assert len(set(dw))==len(dw) and len(set(pw))==len(pw)
    step=target_step(dw,selected);assert step["bits"]==h["bits"],(i,step,h["bits"])
    median=median_time(pw,selected);assert h["timestamp"]>median
    payload_blue,sub,scriptver,script=spk(t);assert payload_blue==blue and sub==44000000000
    assert len(t["outputs"])==len(eligible)
    for o,x in zip(t["outputs"],eligible):
        _,v,ver,s=spk(txs[x]);assert o["value"]==v and he(o["scriptPublicKey"])==le(ver,2)+s
    # Parent UTXO state excludes the parent's current coinbase, which is accepted now.
    state=states[selected]+[row_bytes(tid[selected],j,o["value"],daa,he(o["scriptPublicKey"])) for j,o in enumerate(txs[selected]["outputs"])]
    root=me["finalize"](state);assert root.hex()==h["utxoCommitment"],(i,root.hex())
    sq=sequence(selected,ms,daa,blue,tips[selected]);assert sq["sequence_commit"].hex()==h["acceptedIdMerkleRoot"],(i,sq["sequence_commit"].hex(),h["acceptedIdMerkleRoot"])
    tips.append(sq["lane_tip"]);states.append(state);dawins.append(dw);pmtwins.append(pw)
    digest,passed,level=proofs[i]; assert not passed
    frames.append(dict(row=i,id=he(h["hash"]),selected_parent=selected,blues=ms,reds=[],non_daa=non_daa,blue_score=blue,blue_work=he(h["blueWork"]),daa_score=daa,bits=h['bits'],past_median_time=median,
        daa_samples=dw,pmt_samples=pw,target_step=step,evaluated_pow_le=digest,pow_meets_target=passed,block_level=level,coinbase_id=tid[i],accepted_coinbase_id=tid[selected],accepted_index=0,subsidy=sub,
        reward_rows=eligible,payout_count=len(t["outputs"]),accepted_output_count=len(txs[selected]["outputs"]),utxo_root=root,utxo_count=len(state),sequence=sq))
    print("row",i,"selected",selected,"blues",ms,"DAA",daa,"samples",dw,"level",level,"seq",sq["sequence_commit"].hex(),"root",root.hex())
def conv(v):
    if isinstance(v,bytes):return v.hex()
    if isinstance(v,list):return [conv(x) for x in v]
    if isinstance(v,dict):return {k:conv(x) for k,x in v.items()}
    return v
parts=["// Public archive fixtures; generated from pinned original source.\nnamespace kaspa.genesis_archive"]
def source_literal(d):
    return "SourceBlock{"+",".join(k+":"+lit(v) for k,v in d.items())+"}"
for i,d in enumerate(source,1):parts.append(f"fn row{i}()->SourceBlock {{ {source_literal(d)} }}")
parts.append("fn fixtures()->Vec<SourceBlock> { ["+",".join(f"row{i}()" for i in range(1,41))+"] }")
def test(n,lines):parts.append('test "'+n+'" {\n'+"\n".join("    "+x for x in lines)+"\n}")
def frame_assertions(count):
    lines=[]
    for i,f in enumerate(frames[:count]):
        lines.append(f"let f=fs[{i}]")
        for k,v in f.items():
            if isinstance(v,dict):
                for a,b in v.items():lines.append(f"assert f.{k}.{a}=={lit(b)}")
            else:lines.append(f"assert f.{k}=={lit(v)}")
    return lines
lines=["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
       "let .Ok(p)=replay(seed,fixtures()) else {assert false;return}","let fs=frames(p)","assert fs.len()==40"]
lines+=frame_assertions(40)
lines+=["let .Some(s)=committed_at(p,40) else {assert false;return}",
        f"assert kaspa.utxostate.count(kaspa.utxocommitment.current(s))=={len(states[40])}"]
# Verify every real row in final selected-chain state by exact outpoint,
# script, amount, accepting DAA, and coinbase flag.
for pre in states[40]:
    txid=pre[:32];idxi,daa,amount,cb,ver,sl=struct.unpack_from("<IQQBHQ",pre,32);script=pre[63:]
    assert len(script)==sl and cb==1
    lines += [f"let .Some(rec)=kaspa.utxostate.get(kaspa.utxocommitment.current(s),{lit(txid)},{idxi}) else {{assert false;return}}",
              f"assert rec.amount=={amount} && rec.daa_score=={daa} && rec.coinbase && rec.script_version=={ver} && rec.script=={lit(script)}"]
test("native production full forty actual archive blocks",lines)
native_test=parts.pop()
# VM state-machine test on new multi-output prefix; separately verify all
# actual proof digests and real sampled arithmetic cases.
VM_N=13
witnesses="["+",".join("ProofFixture{digest:"+lit(f["evaluated_pow_le"])+",target_pass:false}" for f in frames[:VM_N])+"]"
oracle_lines=["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
             f"let .Ok(p)=replay_internal(seed,[{','.join(f'row{i}()' for i in range(1,VM_N+1))}],{witnesses}) else {{assert false;return}}",
             "let fs=frames(p)",f"assert fs.len()=={VM_N}"]+frame_assertions(VM_N)
test("extended prefix structural state machine with independently checked proofs",oracle_lines)
# Arithmetic on all original headers: explicit oracle windows are not a
# claim of VM deriving the full membership. Native production derives it.
parts.append("fn all_headers()->Vec<kaspa.header.Header> {\n    let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {return []}\n    let .Some(g)=kaspa.header.parse_preimage(kaspa.genesis_bootstrap.header_preimage(seed)) else {return []}\n    let hs:Vec<kaspa.header.Header>=[g]\n    for source in fixtures() {let .Some(h)=kaspa.header.parse_preimage(source.header_preimage) else {return []};hs.push(h)}\n    hs\n}")
hids=lit([he(h["hash"]) for h in headers[:41]])
for f in frames[12:40]:
    if f["row"] not in (13,20,24,29,34,35,36,37,38,39,40):continue
    ls=["let hs=all_headers()","assert hs.len()==41",
        f"let .Some(t)=target_step(hs,{hids},{lit(f['daa_samples'])},{f['selected_parent']}) else {{assert false;return}}"]
    ls += [f"assert t.{k}=={lit(v)}" for k,v in f["target_step"].items()]
    ls += [f"assert median_time(hs,{lit(f['pmt_samples'])},{f['selected_parent']})==.Some({f['past_median_time']}u64)"]
    test(f"original archived sample arithmetic row {f['row']}",ls)
for i,f in enumerate(frames,1):
    test(f"immutable public proof row {i} separately verified",[
        f"let s=row{i}()",
        "let .Some(h)=kaspa.header.parse_preimage(s.header_preimage) else {assert false;return}",
        "let .Some(p)=kaspa.pow_validation.check_claimed_header(h,s.id) else {assert false;return}",
        f"assert p.pow_le=={lit(f['evaluated_pow_le'])} && !p.passed",
        f"assert proof_level(p.pow_le)==.Some({f['block_level']}u64)"])

for count in [1,6]:
    test(f"valid chronological prefix of {count} rows",[
        "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
        f"let .Ok(p)=replay(seed,[{','.join(f'row{i}()' for i in range(1,count+1))}]) else {{assert false;return}}",
        f"assert frames(p).len()=={count}",f"assert frames(p)[{count-1}].sequence.sequence_commit=={lit(frames[count-1]['sequence']['sequence_commit'])}"])
for name,expr in [("empty","[]"),("missing predecessor","[row1(),row5()]"),("reordered rows","[row2(),row1()]"),("duplicate row","[row1(),row1()]"),("unsupported forty-first row","["+','.join(f"row{i}()" for i in range(1,42))+"]")]:
    test(name+" is refused",["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",f"assert replay(seed,{expr}) is .Err(_)"])
for net in ["Mainnet","Testnet10","Simnet"]:
    test(net+" refuses custom archive",[
        f"let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.{net}) else {{assert false;return}}","assert replay(seed,[row1()]) is .Err(_)"])
for field in ["id","header_preimage","body_wire"]:
    test("tampered "+field+" refuses",["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}","let a=row1()",f"a.{field}[0]=a.{field}[0]^1u8","assert replay(seed,[a]) is .Err(_)"])
# Negative checks on actual merge only after public immutable fixture gate:
# internal pure checking derives rule mismatches, tested with authenticated
# prior frames and independently modified target fields (no nonce changed/search).
receipt=dict(source_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),pinned=env["PIN"],full_override=conf,
    source_files={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in env["FILES"]+["consensus/src/model/stores/ghostdag.rs","crypto/merkle/src/lib.rs","consensus/seq-commit/src/hashing.rs","consensus/src/processes/past_median_time.rs","consensus/src/pipeline/header_processor/post_pow_validation.rs"]},
    first_non_coinbase_boundary={},
    prior_oracle_sha256=hashlib.sha256(PREV.read_bytes()).hexdigest(),frames=conv(frames),prefix_source=conv(source),
    scope="original public rows 1..40 only; skip_pow historical custom Devnet; no live admission")
for cp in sorted((ROOT/"testing/integration/testdata/dags_for_json_tests").glob("*/blocks.json.gz")):
    with gzip.open(cp,"rt") as f:
        next(f);next(f)
        for i,line in enumerate(f,1):
            d=json.loads(line)
            if len(d["transactions"])>1:
                receipt["first_non_coinbase_boundary"][cp.parent.name]=dict(row=i,hash=d["header"]["hash"],transaction_count=len(d["transactions"]),daa=d["header"]["daaScore"])
                break
        else:receipt["first_non_coinbase_boundary"][cp.parent.name]=None
# Public identity guard's lookup source is not a test-only function.
ident="namespace kaspa.genesis_archive\n\nfn archive_hashes()->Vec<Vec<u8>> { "+lit([x["id"] for x in source[:40]])+" }\n"
outputs={"native_full_tests.blood":"namespace kaspa.genesis_archive\n\n"+native_test+"\n","replay_tests.blood":"\n\n".join(parts)+"\n","archive_ids.blood":ident,"source-receipt.json":json.dumps(receipt,indent=2,sort_keys=True)+"\n"}
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");a=ap.parse_args()
for path,data in outputs.items():
    if a.check:assert (HERE/path).read_text()==data,path
    else:(HERE/path).write_text(data)
