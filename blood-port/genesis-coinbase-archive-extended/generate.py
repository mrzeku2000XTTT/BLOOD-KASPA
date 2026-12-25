"""Independent immutable public archived custom genesis-prefix oracle."""
from pathlib import Path
import argparse,hashlib,json,gzip,struct,ast,functools
HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"genesis-prefix-seq-replay/generate.py"
# Execute the vetted setup/functions only, not fixture output generation.
env={"__file__":str(PREV)}
exec(compile(PREV.read_text().split('parts=["// Independent')[0],str(PREV),"exec"),env)
ROOT=HERE.parents[1]
le,he,fixture,proof,b3,lit,row_bytes=(env[k] for k in ("le","he","fixture","proof","b3","lit","row_bytes"))
me=env["me"];me["element"]=functools.lru_cache(maxsize=None)(me["element"]);ZERO=bytes(32);g=env["g"];cb_subnet=b"\1"+bytes(19)
P=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
with gzip.open(P,"rt") as f:
    conf=json.loads(next(f)); rows=[json.loads(next(f)) for _ in range(213)]
assert conf==env["first"]["GorefCustomPruning"]["full_override_config"]
assert conf["skip_proof_of_work"] and conf["blockrate"]["ghostdag_k"]==20
assert rows[0]["header"]["hash"]==g["genesis_hash"]
idx={r["header"]["hash"]:i for i,r in enumerate(rows)}
headers=[r["header"] for r in rows];txs=[r["transactions"][0] for r in rows]
assert all(len(r["transactions"])==1 for r in rows[:-1]) and len(rows[-1]["transactions"])==2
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
source=[fixture(h,t)[0] for h,t in zip(headers[1:-1],txs[1:-1])]
# Last public source body includes a real ordinary v0 tx. Independently
# serialize canonical hash preimages and protobuf wire, without creating or
# signing a transaction. Load existing vetted helper function definitions only.
def defs(file,names,scope):
    parsed=ast.parse(file.read_text());found=[x for x in parsed.body if isinstance(x,ast.FunctionDef) and x.name in names]
    assert {x.name for x in found}==set(names)
    exec(compile(ast.Module(body=found,type_ignores=[]),str(file),"exec"),scope)
    return scope
wire_env=defs(HERE.parent/"consensus-replay-orchestrator/generate.py",{"var","f","b","wire"},{})
pre_env=defs(HERE.parent/"cli-replay/replay_go_bodies.py",{"tx","hashd","merkle"},{"q":le,"h":he,"var":env["vec"],"hashlib":hashlib})
id_env=defs(HERE.parent/"block-body-validation/generate.py",{"txid"},{"q":le,"var":env["vec"],"blake":env["b2"],"keyed":env["keyed"]})
boundary_txs=rows[-1]["transactions"]
bw=b"".join(env["blob"](1,wire_env["wire"](t)) for t in boundary_txs)
fulls=[env["b2"](pre_env["tx"](t),b"TransactionHash") for t in boundary_txs]
assert pre_env["merkle"](fulls).hex()==headers[-1]["hashMerkleRoot"]
bh=env["hbytes"](headers[-1]);bid=env["b2"](bh,b"BlockHash")
assert bid.hex()==headers[-1]["hash"]
source.append(dict(id=bid,header_preimage=bh,body_wire=bw))
ordinary=boundary_txs[1];ordinary_id=id_env["txid"](ordinary)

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
def sequence(selected,ms,daa,blue,parent_tip,shortcut):
    h=headers[selected];ctx=b3("SeqCommitMergesetContext",le(h["timestamp"])+le(daa)+le(blue))
    al=b3("SeqCommitActivityLeaf",tid[selected]+le(txs[selected]["version"],2)+le(0,4))
    lane=b3("SeqCommitLaneKey",cb_subnet)
    tip=b3("SeqCommitLaneTip",parent_tip+lane+al+ctx)
    active=b3("SeqCommitActiveLeaf",tip+le(blue))
    lr=b3("SeqCommitActiveCollapsedNode",lane+active)
    leaves=[b3("SeqCommitMinerPayloadLeaf",he(headers[x]["hash"])+env["vec"](he(headers[x]["blueWork"]).lstrip(b"\0"))+b3("PayloadDigest",he(txs[x]["payload"]))) for x in ms]
    pr=merkle(leaves)
    ar=b3("SeqCommitActivityRoot",he(headers[shortcut]["acceptedIdMerkleRoot"])+lr);pd=b3("SeqCommitMerkleBranch",ctx+pr)
    sr=b3("SeqCommitMerkleBranch",ar+pd);sc=b3("SeqCommitMerkleBranch",he(h["acceptedIdMerkleRoot"])+sr)
    return dict(context=ctx,activity_leaf=al,lane_key=lane,previous_tip=parent_tip,lane_tip=tip,active_leaf=active,lanes_root=lr,miner_payload_leaves=leaves,miner_payload_root=pr,activity_root=ar,payload_context=pd,state_root=sr,sequence_commit=sc,shortcut_row=shortcut,shortcut_digest=he(headers[shortcut]['acceptedIdMerkleRoot']))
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
for i in range(1,213):
    h=headers[i];t=txs[i];ps=parents[i]
    selected=max(ps,key=key)
    assert ps[0]==selected
    ms=[selected]+sorted((past[i]-past[selected])-{i},key=key)
    # Independent all-blue anticone count check over the entire strict past.
    # Every peer's complete anticone is <= K, so the ascending incremental
    # GHOSTDAG selection never has grounds to color a candidate red.
    peers=past[i]-{i}
    assert max(sum(x not in past[y] and y not in past[x] for y in peers) for x in peers)<=20
    blue=headers[selected]["blueScore"]+len(ms)
    assert h["blueScore"]==blue and int(h["blueWork"],16)==int(headers[selected]["blueWork"],16)+sum(work[x] for x in ms)
    non_daa=[x for x in ms if x==0 or headers[x]['blueScore']<max(0,blue-64)]
    eligible=[x for x in ms if x not in non_daa]
    daa=headers[selected]["daaScore"]+len(eligible)
    assert h["daaScore"]==daa and h["pruningPoint"]==g["genesis_hash"]
    high=higher_parents(ps)
    assert high==[sorted(idx[x] for x in l) for l in h["parentsByLevel"][1:]],(i,high)
    desc=eligible[:1]+eligible[1:][::-1]
    dw=dawins[selected]+[x for j,x in enumerate(desc,1) if (headers[selected]["daaScore"]+j)%2==0]
    pw=pmtwins[selected]+[x for j,x in enumerate(desc,1) if (headers[selected]["daaScore"]+j)%10==0]
    dw=sorted(dw,key=key)[-32:];pw=sorted(pw,key=key)[-27:]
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
    shortcut=0
    if blue>=201:
        cutoff=blue-201;shortcut=selected
        while shortcut and headers[shortcut]["blueScore"]>cutoff:
            shortcut=frames[shortcut-1]["selected_parent"]
    sq=sequence(selected,ms,daa,blue,tips[selected],shortcut);assert sq["sequence_commit"].hex()==h["acceptedIdMerkleRoot"],(i,sq["sequence_commit"].hex(),h["acceptedIdMerkleRoot"])
    tips.append(sq["lane_tip"]);states.append(state);dawins.append(dw);pmtwins.append(pw)
    digest,passed,level=proofs[i]; assert not passed
    frames.append(dict(row=i,id=he(h["hash"]),selected_parent=selected,blues=ms,reds=[],non_daa=non_daa,blue_score=blue,blue_work=he(h["blueWork"]),daa_score=daa,bits=h['bits'],past_median_time=median,
        daa_samples=dw,pmt_samples=pw,target_step=step,evaluated_pow_le=digest,pow_meets_target=passed,block_level=level,coinbase_id=tid[i],accepted_coinbase_id=tid[selected],accepted_index=0,subsidy=sub,
        reward_rows=eligible,payout_count=len(t["outputs"]),accepted_output_count=len(txs[selected]["outputs"]),ordinary_unvalidated_count=1 if i==212 else 0,utxo_root=root,utxo_count=len(state),sequence=sq))
    print("row",i,"selected",selected,"blues",ms,"DAA",daa,"samples",dw,"level",level,"seq",sq["sequence_commit"].hex(),"root",root.hex())
def conv(v):
    if isinstance(v,bytes):return v.hex()
    if isinstance(v,list):return [conv(x) for x in v]
    if isinstance(v,dict):return {k:conv(x) for k,x in v.items()}
    return v
parts=["// Public archive fixtures; generated from pinned original source.\nnamespace kaspa.genesis_coinbase_archive"]
def source_literal(d):
    return "SourceBlock{"+",".join(k+":"+lit(v) for k,v in d.items())+"}"
for i,d in enumerate(source,1):parts.append(f"fn row{i}()->SourceBlock {{ {source_literal(d)} }}")
parts.append("fn fixtures()->Vec<SourceBlock> { ["+",".join(f"row{i}()" for i in range(1,213))+"] }")
def test(n,lines):parts.append('test "'+n+'" {\n'+"\n".join("    "+x for x in lines)+"\n}")
def frame_assertions(count):
    lines=[]
    # Extensive every-row fields for small VM fixture.
    for i,f in enumerate(frames[:count]):
        lines.append(f"let f=fs[{i}]")
        for k,v in f.items():
            if isinstance(v,dict):
                for a,b in v.items():lines.append(f"assert f.{k}.{a}=={lit(b)}")
            else:lines.append(f"assert f.{k}=={lit(v)}")
    return lines
# All source rows for authenticated complete history. Native full test
# uses compact flattened expected rows plus a boundary/selected anchor check.
lines=["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
       "let .Ok(boundary)=inspect_first_spend_context(seed,fixtures()) else {assert false;return}",
       "let fs=prior_frames(boundary)", "assert fs.len()==211", "let b=boundary_frame(boundary)",
       "assert b.row==212 && b.ordinary_unvalidated_count==1"]
for vn,vals,typ in [
    ("sps",[f["selected_parent"] for f in frames[:211]],"u64"),
    ("scores",[f["blue_score"] for f in frames[:211]],"u64"),
    ("daas",[f["daa_score"] for f in frames[:211]],"u64"),
    ("bits",[f["bits"] for f in frames[:211]],"u32"),
    ("pmt",[f["past_median_time"] for f in frames[:211]],"u64"),
    ("levels",[f["block_level"] for f in frames[:211]],"u64"),
    ("counts",[f["utxo_count"] for f in frames[:211]],"u64"),
    ("shortcuts",[f["sequence"]["shortcut_row"] for f in frames[:211]],"u64"),
    ("works",b"".join(f["blue_work"] for f in frames[:211]),"u8"),
    ("roots",b"".join(f["utxo_root"] for f in frames[:211]),"u8"),
    ("seqs",b"".join(f["sequence"]["sequence_commit"] for f in frames[:211]),"u8"),
    ("proofs_flat",b"".join(f["evaluated_pow_le"] for f in frames[:211]),"u8")]:
    lines.append(f"let {vn}:Vec<{typ}>={lit(vals)}")
lines+=["for i in 0..fs.len() {",
    "  assert fs[i].row==i+1 && fs[i].selected_parent==sps[i] && fs[i].blue_score==scores[i] && fs[i].daa_score==daas[i] && fs[i].bits==bits[i]",
    "  assert fs[i].past_median_time==pmt[i] && fs[i].block_level==levels[i] && fs[i].utxo_count==counts[i] && fs[i].ordinary_unvalidated_count==0",
    "  assert fs[i].sequence.shortcut_row==shortcuts[i] && fs[i].blue_work==works[i*24..i*24+24]",
    "  assert fs[i].utxo_root==roots[i*32..i*32+32] && fs[i].sequence.sequence_commit==seqs[i*32..i*32+32]",
    "  assert fs[i].evaluated_pow_le==proofs_flat[i*32..i*32+32] && !fs[i].pow_meets_target","}"]
for k,v in frames[-1].items():
    if isinstance(v,dict):
        for a,z in v.items(): lines.append(f"assert b.{k}.{a}=={lit(z)}")
    else:lines.append(f"assert b.{k}=={lit(v)}")
lines += ["let s=boundary_state(boundary)",f"assert kaspa.utxostate.count(kaspa.utxocommitment.current(s))=={len(states[212])}",
          f"assert boundary_rows(boundary).len()=={len(states[212])}",
          f"assert boundary_coinbase(boundary).id=={lit(tid[212])}",
          "let ordinary=boundary_ordinary(boundary)",f"assert ordinary.id=={lit(ordinary_id)} && ordinary.full_hash=={lit(fulls[1])}",
          "assert ordinary.tx.inputs.len()==1 && ordinary.tx.outputs.len()==2"]
# Verify the exact input outpoint required for future ordinary validation
# exists in the verified accepted-past state; do not spend or evaluate it.
op=ordinary["inputs"][0]["previousOutpoint"]
matches=[p for p in states[212] if p[:32]==he(op["transactionId"]) and int.from_bytes(p[32:36],"little")==op["index"]]
assert len(matches)==1
pre=matches[0];idxi,accept_daa,amount,cb,ver,sl=struct.unpack_from("<IQQBHQ",pre,32);script=pre[63:]
assert len(script)==sl and cb==1
lines+= [f"let .Some(rec)=kaspa.utxostate.get(kaspa.utxocommitment.current(s),{lit(pre[:32])},{idxi}) else {{assert false;return}}",
          f"assert rec.amount=={amount} && rec.daa_score=={accept_daa} && rec.coinbase && rec.script_version=={ver} && rec.script=={lit(script)}",
          "assert kaspa.utxostate.get(kaspa.utxocommitment.current(s),ordinary.id,0) is .None"]
test("native 211 coinbase rows plus row212 verified pre-spend context only",lines)
native_test=parts.pop()
VM_N=13
witnesses="["+",".join("ProofFixture{digest:"+lit(f["evaluated_pow_le"])+",target_pass:false}" for f in frames[:VM_N])+"]"
oracle_lines=["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
             f"let .Ok(p)=replay_internal(seed,[{','.join(f'row{i}()' for i in range(1,VM_N+1))}],{witnesses},false) else {{assert false;return}}",
             "let fs=frames(p)",f"assert fs.len()=={VM_N}"]+frame_assertions(VM_N)
test("extended prefix structural state machine with independently checked proofs",oracle_lines)
# Test exact actual sampled arithmetic at wide historical scores without
# pushing full DAG into VM; explicit independent sample row IDs.
selected_indices=[13,34,40,65,100,128,180,200,205,211,212]
for i in selected_indices:
    f=frames[i-1];needed=sorted(set([f["selected_parent"],*f["daa_samples"],*f["pmt_samples"]]))
    remap={x:j for j,x in enumerate(needed)}
    header_lines=["let hs:Vec<kaspa.header.Header>=[]","let ids:Vec<Vec<u8>>=[]"]
    for x in needed:
        assert x>0
        header_lines += [f"let s=row{x}()","let .Some(h)=kaspa.header.parse_preimage(s.header_preimage) else {assert false;return}","hs.push(h);ids.push(s.id)"]
    ls=header_lines+[f"let .Some(t)=target_step(hs,ids,{lit([remap[x] for x in f['daa_samples']])},{remap[f['selected_parent']]}) else {{assert false;return}}"]
    ls += [f"assert t.{k}=={lit(remap[v] if k=='removed' and v!=65535 else v)}" for k,v in f["target_step"].items()]
    ls += [f"assert median_time(hs,{lit([remap[x] for x in f['pmt_samples']])},{remap[f['selected_parent']]})==.Some({f['past_median_time']}u64)"]
    test(f"original archived sample arithmetic row {i}",ls)
for i in [1,7,13,24,34,40,50,64,65,80,100,128,150,180,199,200,201,205,211,212]:
    f=frames[i-1]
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
for name,expr in [("empty","[]"),("missing predecessor","[row1(),row5()]"),("reordered rows","[row2(),row1()]"),("duplicate row","[row1(),row1()]"),("ordinary boundary not admitted as ordinary prefix","fixtures()")]:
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
    prior_oracle_sha256=hashlib.sha256(PREV.read_bytes()).hexdigest(),frames=conv(frames),prefix_source=conv(source),first_spend_context=dict(row=212,header_hash=bid.hex(),ordinary_id=ordinary_id.hex(),ordinary_full_hash=fulls[1].hex(),source_daa=headers[212]["daaScore"],median_ms=frames[-1]["past_median_time"],prestate_root=frames[-1]["utxo_root"].hex(),input_outpoint=op,previous_output_preimage=pre.hex(),input_acceptance_daa=accept_daa,input_amount=amount,fee_arithmetic=amount-sum(o["value"] for o in ordinary["outputs"]),pov_daa=headers[212]["daaScore"],actual_transaction_unvalidated=True),
    scope="original public coinbase-only rows 1..211, row212 pre-spend context, row214 logical commitment projection only; skip_pow historical custom Devnet; no live admission")
for cp in sorted((ROOT/"testing/integration/testdata/dags_for_json_tests").glob("*/blocks.json.gz")):
    with gzip.open(cp,"rt") as f:
        next(f);next(f)
        for i,line in enumerate(f,1):
            d=json.loads(line)
            if len(d["transactions"])>1:
                receipt["first_non_coinbase_boundary"][cp.parent.name]=dict(row=i,hash=d["header"]["hash"],transaction_count=len(d["transactions"]),daa=d["header"]["daaScore"])
                break
        else:receipt["first_non_coinbase_boundary"][cp.parent.name]=None
# Public later header row214 chooses row212; its accepted past consists
# of the row212 coinbase, the existing ordinary source tx, and no ordinary
# transactions in its other merged source row211. Derive a purely logical
# before/after projection for the authorization adapter, not admission.
with gzip.open(P,"rt") as f:
    next(f)
    later=[json.loads(next(f)) for _ in range(215)][214]
lh=later["header"];assert lh["parentsByLevel"][0]==[headers[212]["hash"],headers[211]["hash"]]
assert lh["daaScore"]==212 and len(rows[211]["transactions"])==1
cb_rows=[row_bytes(tid[212],j,o["value"],lh["daaScore"],he(o["scriptPublicKey"])) for j,o in enumerate(txs[212]["outputs"])]
accept_base=states[212]+cb_rows
assert pre in accept_base
ordinary_add=[]
for j,o in enumerate(ordinary["outputs"]):
    spk_bytes=he(o["scriptPublicKey"])
    ordinary_add.append(ordinary_id+struct.pack("<IQQBHQ",j,lh["daaScore"],o["value"],0,int.from_bytes(spk_bytes[:2],"little"),len(spk_bytes[2:]))+spk_bytes[2:])
projection=[x for x in accept_base if x!=pre]+ordinary_add
projected=me["finalize"](projection)
assert projected.hex()==lh["utxoCommitment"],(projected.hex(),lh["utxoCommitment"])
receipt["first_spend_context"]["accepted_past_state_preimages"]=[x.hex() for x in states[212]]
receipt["first_spend_context"]["later_acceptance_projection"]=dict(row=214,header_hash=lh["hash"],selected_parent_row=212,
    actual_accepting_pov_daa=lh["daaScore"],acceptance_base_preimages=[x.hex() for x in accept_base],acceptance_base_root=me["finalize"](accept_base).hex(),
    remove_preimage=pre.hex(),added_preimages=[x.hex() for x in ordinary_add],projected_state_preimages=[x.hex() for x in projection],
    archived_expected_root=lh["utxoCommitment"],projected_root=projected.hex(),source_header_accepted_root=lh["acceptedIdMerkleRoot"],
    warning="Logical commitment corroboration ONLY; no script or transaction acceptance is asserted")
# Independently derive exact row214 header-only context, no ordinary
# script or state application. Reuse verified selected-parent history.
assert past[211]-past[212]=={211}
child_selected=212;child_ms=[212,211]
child_blue=headers[212]["blueScore"]+2
child_daa=headers[212]["daaScore"]+2
assert child_blue==lh["blueScore"] and child_daa==lh["daaScore"]
assert int(headers[212]["blueWork"],16)+work[211]+work[212]==int(lh["blueWork"],16)
assert higher_parents(child_ms)==[sorted(idx[x] for x in lev) for lev in lh["parentsByLevel"][1:]]
child_dw=sorted(dawins[212]+[x for j,x in enumerate(child_ms,1) if (headers[212]["daaScore"]+j)%2==0],key=key)[-32:]
child_pw=sorted(pmtwins[212]+[x for j,x in enumerate(child_ms,1) if (headers[212]["daaScore"]+j)%10==0],key=key)[-27:]
child_target=target_step(child_dw,212);assert child_target["bits"]==lh["bits"]
child_pmt=median_time(child_pw,212);assert lh["timestamp"]>child_pmt
child_shortcut=212
while child_shortcut and headers[child_shortcut]["blueScore"]>child_blue-201:child_shortcut=frames[child_shortcut-1]["selected_parent"]
child_pow,child_pass,child_level=proof(lh);assert not child_pass
child_context=b3("SeqCommitMergesetContext",le(headers[212]["timestamp"])+le(child_daa)+le(child_blue))
child_txs=later["transactions"]
child_wire=b"".join(env["blob"](1,wire_env["wire"](t)) for t in child_txs)
child_full=[env["b2"](pre_env["tx"](t),b"TransactionHash") for t in child_txs]
assert pre_env["merkle"](child_full).hex()==lh["hashMerkleRoot"]
child_raw=env["hbytes"](lh);child_id=env["b2"](child_raw,b"BlockHash");assert child_id.hex()==lh["hash"]
child_src=dict(id=child_id,header_preimage=child_raw,body_wire=child_wire)
child_expected=dict(source_row=214,id=child_id,selected_parent_row=212,blues=child_ms,reds=[],eligible=child_ms,non_daa=[],
    blue_score=child_blue,blue_work=he(lh["blueWork"]),daa_score=child_daa,bits=lh["bits"],past_median_time=child_pmt,
    daa_samples=child_dw,pmt_samples=child_pw,target_step=child_target,evaluated_pow_le=child_pow,pow_meets_target=child_pass,block_level=child_level,
    header_parent_levels=len(lh["parentsByLevel"]),timestamp=lh["timestamp"],pruning_point=he(lh["pruningPoint"]),declared_utxo=he(lh["utxoCommitment"]),
    declared_sequence=he(lh["acceptedIdMerkleRoot"]),context_hash=child_context,shortcut_row=child_shortcut,shortcut_digest=he(headers[child_shortcut]["acceptedIdMerkleRoot"]),
    previous_coinbase_lane_tip=frames[211]["sequence"]["lane_tip"],parent_sequence=he(headers[212]["acceptedIdMerkleRoot"]))
receipt["child_context"]={"source":conv(child_src),"expected":conv(child_expected),"current_coinbase_id":id_env["txid"](child_txs[0]).hex(),
    "current_coinbase_full":child_full[0].hex(),"current_unvalidated_ordinary_id":id_env["txid"](child_txs[1]).hex(),"current_unvalidated_ordinary_full":child_full[1].hex()}
parts.append("fn original_child214()->SourceBlock {"+source_literal(child_src)+"}")
# Full production test already verified boundary; check exact child header
# context and current source body, not its ordinary tx authorization/roots.
extra=["let .Ok(child)=inspect_child_context(boundary,original_child214()) else {assert false;return}"]
for k,v in child_expected.items():
    if isinstance(v,dict):
        for a,z in v.items():extra.append(f"assert child.{k}.{a}=={lit(z)}")
    else:extra.append(f"assert child.{k}=={lit(v)}")
extra += [f"assert child.current_coinbase.id=={lit(id_env['txid'](child_txs[0]))}",
          f"assert child.current_unvalidated_ordinary.id=={lit(id_env['txid'](child_txs[1]))}"]
native_test=native_test.rsplit("\n}",1)[0]+"\n"+"\n".join("    "+x for x in extra)+"\n}\n"
# Public identity guard's lookup source is not a test-only function.
ident="namespace kaspa.genesis_coinbase_archive\n\nfn archive_hashes()->Vec<Vec<u8>> { "+lit([x["id"] for x in source[:212]])+" }\nfn child_archive_hash()->Vec<u8> { "+lit(child_id)+" }\n"
outputs={"native_full_tests.blood":"namespace kaspa.genesis_coinbase_archive\n\n"+native_test+"\n","replay_tests.blood":"\n\n".join(parts)+"\n","archive_ids.blood":ident,"source-receipt.json":json.dumps(receipt,indent=2,sort_keys=True)+"\n"}
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");a=ap.parse_args()
for path,data in outputs.items():
    if a.check:assert (HERE/path).read_text()==data,path
    else:(HERE/path).write_text(data)
