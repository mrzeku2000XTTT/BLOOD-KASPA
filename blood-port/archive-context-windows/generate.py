"""Independent actual header/body and generic sampled-window oracle."""
from pathlib import Path
import argparse,ast,gzip,hashlib,json,struct
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PREV=HERE.parent/"genesis-prefix-seq-replay/generate.py"
env={"__file__":str(PREV)}
exec(compile(PREV.read_text().split('parts=["// Independent')[0],str(PREV),"exec"),env)
le,he,proof,b3,lit=(env[k] for k in ("le","he","proof","b3","lit"))
def defs(file,names,scope):
    parsed=ast.parse(file.read_text());found=[x for x in parsed.body if isinstance(x,ast.FunctionDef) and x.name in names]
    assert {x.name for x in found}==set(names)
    exec(compile(ast.Module(body=found,type_ignores=[]),str(file),"exec"),scope);return scope
wire_env=defs(HERE.parent/"consensus-replay-orchestrator/generate.py",{"var","f","b","wire"},{})
pre_env=defs(HERE.parent/"cli-replay/replay_go_bodies.py",{"tx","hashd","merkle"},{"q":le,"h":he,"var":env["vec"],"hashlib":hashlib})
id_env=defs(HERE.parent/"block-body-validation/generate.py",{"txid"},{"q":le,"var":env["vec"],"blake":env["b2"],"keyed":env["keyed"]})
dag_env=defs(HERE.parent/"ghostdag-bounded-archive/generate.py",{"oracle"},{})
P=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
with gzip.open(P,"rt") as f:
    conf=json.loads(next(f));data=[json.loads(next(f)) for _ in range(321)]
assert conf==env["first"]["GorefCustomPruning"]["full_override_config"]
H=[d["header"] for d in data];ids=[he(h["hash"]) for h in H];idx={h:i for i,h in enumerate(ids)}
parents=[[]]+[[idx[he(x)] for x in h["parentsByLevel"][0]] for h in H[1:]]
decode=env["pe"]["decode"]
own=[(1<<256)//(decode(h["bits"])+1) for h in H]
colors=dag_env["oracle"](ids,own,parents,20)
assert all(r[3]==h["blueScore"] and r[4]==int(h["blueWork"],16) for r,h in zip(colors,H))
past=[{0}]
for i,ps in enumerate(parents[1:],1):past.append({i}.union(*(past[p] for p in ps)))
source=[]
tids=[];fulls=[];proofs=[None]
for i,d in enumerate(data):
    h=d["header"];txs=d["transactions"]
    assert len(txs)==(2 if i>=212 else 1)
    tid=[id_env["txid"](t) for t in txs];full=[env["b2"](pre_env["tx"](t),b"TransactionHash") for t in txs]
    assert pre_env["merkle"](full).hex()==h["hashMerkleRoot"]
    raw=env["hbytes"](h);assert env["b2"](raw,b"BlockHash")==ids[i]
    tids.append(tid);fulls.append(full)
    if i:
        source.append(dict(id=ids[i],header_preimage=raw,body_wire=b"".join(env["blob"](1,wire_env["wire"](t)) for t in txs)))
        proofs.append(proof(h));assert not proofs[-1][1]
def key(i):return int(H[i]["blueWork"],16),ids[i]
def encode(x):
    sz=(x.bit_length()+7)//8
    mant=x<<(8*(3-sz)) if sz<=3 else x>>(8*(sz-3))
    if mant>0x7fffff:mant>>=8;sz+=1
    return (sz<<24)|mant
def target(rows,sp):
    if len(rows)<16:return dict(bits=H[sp]["bits"],fallback=True,removed=65535,measured_ms=0,expected_ms=0,average_be=b"",target_be=b"")
    removed=min(rows,key=lambda i:(H[i]["timestamp"],key(i)))
    avg=sum(decode(H[x]["bits"]) for x in rows if x!=removed)//(len(rows)-1)
    measured=max(max(H[x]["timestamp"] for x in rows)-H[removed]["timestamp"],1)
    expected=(len(rows)-1)*2000;adjusted=min((1<<255)-1,avg*measured//expected)
    return dict(bits=encode(adjusted),fallback=False,removed=removed,measured_ms=measured,expected_ms=expected,average_be=avg.to_bytes(32,"big"),target_be=adjusted.to_bytes(32,"big"))
def pmt(rows,sp):
    if not rows:return H[sp]["timestamp"]
    times=sorted(H[x]["timestamp"] for x in rows);k=min(11,len(times));end=(len(times)+k+1)//2
    return (sum(times[end-k:end])+k//2)//k
def high(ps):
    out=[]
    for lev in range(1,255):
        cand=set()
        for p in ps:
            if p==0 or proofs[p][2]>=lev:cand.add(p)
            elif len(H[p]["parentsByLevel"])>lev:cand.update(idx[he(x)] for x in H[p]["parentsByLevel"][lev])
            else:cand.add(0)
        top=sorted(x for x in cand if not any(x!=y and x in past[y] for y in cand))
        if top==[0]:break
        out.append(top)
    return out
def payload(t):
    p=he(t["payload"]);blue,sub,ver,size=struct.unpack_from("<QQHB",p)
    return blue,sub,ver,p[19:19+size]
W=[dict(row=0,selected=len(H),blues=[],reds=[],lowest_daa_score=0,ordered_mergeset=[],non_daa=[],eligible=[],daa_score=0,pmt=H[0]["timestamp"],
    difficulty_samples=[],pmt_samples=[],difficulty_evicted=0,pmt_evicted=0,target=target([],0))]
C=[]
for i in range(1,len(H)):
    h=H[i];sp,blues,reds,score,work=colors[i]
    assert not reds and parents[i][0]==sp
    assert high(parents[i])==[sorted(idx[he(x)] for x in l) for l in h["parentsByLevel"][1:]]
    assert h["pruningPoint"]==H[0]["hash"]
    rest=sorted(blues[1:]+reds,key=key);order=[sp]+rest
    floor=max(score-64,0)
    non=[x for x in order if x==0 or H[x]["blueScore"]<floor]
    eligible=[x for x in order if x not in non]
    daa=H[sp]["daaScore"]+len(eligible);assert daa==h["daaScore"]
    desc=[x for x in [sp]+rest[::-1] if x in eligible]
    raw_d=W[sp]["difficulty_samples"]+[x for j,x in enumerate(desc,1) if (H[sp]["daaScore"]+j)%2==0]
    raw_p=W[sp]["pmt_samples"]+[x for j,x in enumerate(desc,1) if (H[sp]["daaScore"]+j)%10==0]
    assert len(set(raw_d))==len(raw_d) and len(set(raw_p))==len(raw_p)
    dw=sorted(raw_d,key=key)[-32:];pw=sorted(raw_p,key=key)[-27:]
    t=target(dw,sp);assert t["bits"]==h["bits"]
    med=pmt(pw,sp);assert h["timestamp"]>med
    win=dict(row=i,selected=sp,blues=blues,reds=reds,lowest_daa_score=floor,ordered_mergeset=order,non_daa=non,eligible=eligible,
        daa_score=daa,pmt=med,difficulty_samples=dw,pmt_samples=pw,difficulty_evicted=len(raw_d)-len(dw),pmt_evicted=len(raw_p)-len(pw),target=t)
    W.append(win)
    payload_blue,sub,ver,script=payload(data[i]["transactions"][0]);assert payload_blue==score and sub==44000000000
    basis=[]
    for x in order:
        _,s,v,sc=payload(data[x]["transactions"][0])
        basis.append(dict(source_row=x,source_hash=ids[x],blue=x in blues,daa_eligible=x in eligible,subsidy=s,miner_script_version=v,miner_script=sc,ordinary_source_transactions=len(data[x]["transactions"])-1))
    out=data[i]["transactions"][0]["outputs"]
    assert len(out)==len(eligible)
    for o,x in zip(out,eligible):
        _,s,v,sc=payload(data[x]["transactions"][0]);assert o["value"]>=s and he(o["scriptPublicKey"])==le(v,2)+sc
    shortcut=0
    if score>=201:
        shortcut=sp
        while shortcut and H[shortcut]["blueScore"]>score-201:shortcut=colors[shortcut][0]
    ctx=b3("SeqCommitMergesetContext",le(H[sp]["timestamp"])+le(daa)+le(score))
    pr,passed,lvl=proofs[i]
    C.append(dict(row=i,id=ids[i],window=win,blue_score=score,blue_work=work.to_bytes(24,"big"),timestamp=h["timestamp"],bits=h["bits"],
        evaluated_pow_le=pr,pow_meets_target=passed,block_level=lvl,header_parent_levels=len(h["parentsByLevel"]),declared_utxo_root=he(h["utxoCommitment"]),
        declared_sequence_root=he(h["acceptedIdMerkleRoot"]),pruning_point=he(h["pruningPoint"]),context_hash=ctx,shortcut_row=shortcut,
        shortcut_header_sequence=he(H[shortcut]["acceptedIdMerkleRoot"]),parent_sequence=he(H[sp]["acceptedIdMerkleRoot"]),
        current_coinbase_id=tids[i][0],current_coinbase_full=fulls[i][0],ordinary_ids=tids[i][1:],ordinary_fulls=fulls[i][1:],merge_reward_basis=basis))
stats=dict(source_rows=len(C),first_full_pmt=next(f["row"] for f in W if len(f["pmt_samples"])==27),
    first_pmt_eviction=next(f["row"] for f in W if f["pmt_evicted"]),pmt_eviction_occurrences=sum(f["pmt_evicted"] for f in W),
    first_difficulty_eviction=next(f["row"] for f in W if f["difficulty_evicted"]),difficulty_eviction_occurrences=sum(f["difficulty_evicted"] for f in W),
    nonsubsidy_ordinary_source_count=sum(len(x["ordinary_ids"]) for x in C),actual_non_genesis_non_daa=sum(sum(x!=0 for x in f["non_daa"]) for f in W))
print(stats)
def conv(x):
    if isinstance(x,bytes):return x.hex()
    if isinstance(x,dict):return {k:conv(v) for k,v in x.items()}
    if isinstance(x,list):return [conv(v) for v in x]
    return x
def litb(x):return str(x).lower() if type(x) is bool else lit(x)
parts=["namespace kaspa.archive_context"]
def sl(d):return "SourceBlock{"+",".join(k+":"+lit(v) for k,v in d.items())+"}"
for i,d in enumerate(source,1):parts.append(f"fn row{i}()->SourceBlock {{ {sl(d)} }}")
parts.append("fn fixtures()->Vec<SourceBlock> {\n    let out:Vec<SourceBlock>=[]\n"+"\n".join("    for s in ["+",".join(f"row{i}()" for i in range(start,min(start+64,321)))+"] {out.push(s.clone())}" for start in range(1,321,64))+"\n    out\n}")
def test(n,lines):return 'test "'+n+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n"
# Native entire actual header/body context, exact intermediate arrays for each row.
lines=["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
       "let .Ok(a)=reconstruct(seed,fixtures()) else {assert false;return}","let fs=rows(a)","assert fs.len()==320"]
for vn,vs,typ in [
    ("sp",[f["window"]["selected"] for f in C],"u64"),("blue",[f["blue_score"] for f in C],"u64"),
    ("daa",[f["window"]["daa_score"] for f in C],"u64"),("bits",[f["bits"] for f in C],"u32"),("pmt",[f["window"]["pmt"] for f in C],"u64"),
    ("de",[f["window"]["difficulty_evicted"] for f in C],"u64"),("pe",[f["window"]["pmt_evicted"] for f in C],"u64"),
    ("sc",[f["shortcut_row"] for f in C],"u64"),("levels",[f["block_level"] for f in C],"u64"),("ordinary",[len(f["ordinary_ids"]) for f in C],"u64"),
    ("work",b"".join(f["blue_work"] for f in C),"u8"),("ctx",b"".join(f["context_hash"] for f in C),"u8"),
    ("proofs_flat",b"".join(f["evaluated_pow_le"] for f in C),"u8"),("utxo",b"".join(f["declared_utxo_root"] for f in C),"u8"),
    ("seq",b"".join(f["declared_sequence_root"] for f in C),"u8"),("cids",b"".join(f["current_coinbase_id"] for f in C),"u8")]:
    lines.append(f"let {vn}:Vec<{typ}>={lit(vs)}")
for k,vn in [("blues","bl"),("reds","rd"),("ordered_mergeset","mo"),("eligible","el"),("non_daa","nd"),("difficulty_samples","ds"),("pmt_samples","ps")]:
    offsets=[0];ed=[]
    for f in W[1:]:ed+=f[k];offsets.append(len(ed))
    lines+= [f"let {vn}off:Vec<u64>={lit(offsets)}",f"let {vn}v:Vec<u64>={lit(ed)}"]
lines += ["for i in 0..fs.len() {",
    "  let f=fs[i];let w=f.window",
    "  assert f.row==i+1 && w.selected==sp[i] && f.blue_score==blue[i] && w.daa_score==daa[i] && f.bits==bits[i] && w.pmt==pmt[i]",
    "  assert w.difficulty_evicted==de[i] && w.pmt_evicted==pe[i] && f.shortcut_row==sc[i] && f.block_level==levels[i]",
    "  assert f.blue_work==work[i*24..i*24+24] && f.context_hash==ctx[i*32..i*32+32] && f.evaluated_pow_le==proofs_flat[i*32..i*32+32] && !f.pow_meets_target",
    "  assert f.declared_utxo_root==utxo[i*32..i*32+32] && f.declared_sequence_root==seq[i*32..i*32+32]",
    "  assert f.current_coinbase.id==cids[i*32..i*32+32] && f.ordinary_unvalidated.len()==ordinary[i]",
    "  assert f.merge_reward_basis.len()==w.ordered_mergeset.len()"]
for k,vn in [("blues","bl"),("reds","rd"),("ordered_mergeset","mo"),("eligible","el"),("non_daa","nd"),("difficulty_samples","ds"),("pmt_samples","ps")]:
    lines.append(f"  assert w.{k}=={vn}v[{vn}off[i]..{vn}off[i+1]]")
lines.append("}")
# Explicit later source context and reward descriptors including ordinary IDs.
for i in [212,213,214,215,216,220,280,320]:
    f=C[i-1];lines.append(f"let .Some(f)=at(a,{i}) else {{assert false;return}}")
    lines.extend([f"assert f.id=={lit(f['id'])}",f"assert f.shortcut_header_sequence=={lit(f['shortcut_header_sequence'])} && f.parent_sequence=={lit(f['parent_sequence'])}"])
    for j,b in enumerate(f["merge_reward_basis"]):
        for k,v in b.items():lines.append(f"assert f.merge_reward_basis[{j}].{k}=={litb(v)}")
    for j,tid in enumerate(f["ordinary_ids"]):
        lines.append(f"assert f.ordinary_unvalidated[{j}].id=={lit(tid)} && f.ordinary_unvalidated[{j}].full_hash=={lit(f['ordinary_fulls'][j])}")
    for k,v in f["window"]["target"].items():lines.append(f"assert f.window.target.{k}=={litb(v)}")
native=test("native complete 320 public source contexts including PMT full eviction",lines)
# Small real archive wrapper; all proof/body/identity gates retained in VM.
parts.append(test("actual seven-row header/body context with all original fixed proofs",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
    "let .Ok(a)=reconstruct(seed,[row1(),row2(),row3(),row4(),row5(),row6(),row7()]) else {assert false;return}",
    "let .Some(f)=at(a,7) else {assert false;return}",
    f"assert f.context_hash=={lit(C[6]['context_hash'])} && f.window.selected==5 && f.merge_reward_basis.len()==4",
    f"assert f.declared_sequence_root=={lit(C[6]['declared_sequence_root'])} && f.window.daa_score==5"]))
# Pure reusable window reconstruction on actual metadata, 41 vertices.
# Source meta helpers keep source header parsing independent of window math.
def meta(i):
    h=H[i]
    return "kaspa.archive_windows.Meta{id:"+lit(ids[i])+",bits:"+str(h["bits"])+",timestamp:"+str(h["timestamp"])+",blue_score:"+str(h["blueScore"])+",blue_work_be:"+lit(he(h["blueWork"]))+",daa_score:"+str(h["daaScore"])+"}"
n=41;offs=[0];es=[]
for ps_ in parents[:n]:es+=ps_;offs.append(len(es))
ls=["let m=["+",".join(meta(i) for i in range(n))+"]",
    f"let .Some(w)=kaspa.archive_windows.reconstruct(kaspa.archive_windows.custom_1bps(),m,{lit(offs)},{lit(es)}) else {{assert false;return}}",
    "let f=kaspa.archive_windows.frames(w)","assert f.len()==41"]
for i in [0,7,13,24,34,40]:
    f=W[i]
    for k,v in f.items():
        if isinstance(v,dict):
            for a,b in v.items():ls.append(f"assert f[{i}].{k}.{a}=={litb(b)}" if i else f"assert f[0].{k}.{a}=={litb(b)}")
        elif i==0 and k=="selected":ls.append("assert f[0].selected==41")
        else:ls.append(f"assert f[{i}].{k}=={litb(v)}")
parts.append(test("reusable complete real 41-vertex sampled window state",ls))
for i in [34,66,100,128,180,212,214,220,260,280,300,320]:
    f=W[i];needed=sorted(set([f["selected"],*f["difficulty_samples"],*f["pmt_samples"]]))
    remap={x:j for j,x in enumerate(needed)}
    ls=["let m=["+",".join(meta(x) for x in needed)+"]","let r=kaspa.archive_windows.custom_1bps()",
        f"let .Some(t)=kaspa.archive_windows.sampled_target(r,m,{lit([remap[x] for x in f['difficulty_samples']])},{remap[f['selected']]}) else {{assert false;return}}"]
    for k,v in f["target"].items():ls.append(f"assert t.{k}=={litb(remap[v] if k=='removed' and v!=65535 else v)}")
    ls.append(f"assert kaspa.archive_windows.sampled_pmt(r,m,{lit([remap[x] for x in f['pmt_samples']])},{remap[f['selected']]})==.Some({f['pmt']}u64)")
    parts.append(test(f"archival sampled arithmetic row {i}",ls))
for i in [1,34,66,128,212,213,214,215,216,220,280,300,320]:
    f=C[i-1];parts.append(test(f"fixed original public proof row {i}",[
        f"let s=row{i}()","let .Some(h)=kaspa.header.parse_preimage(s.header_preimage) else {assert false;return}",
        "let .Some(p)=kaspa.pow_validation.check_claimed_header(h,s.id) else {assert false;return}",
        f"assert p.pow_le=={lit(f['evaluated_pow_le'])} && !p.passed",
        f"assert proof_level(p.pow_le)==.Some({f['block_level']}u64)"]))
for label,expr in [("empty","[]"),("missing","[row1(),row3()]"),("duplicate","[row1(),row1()]"),("wrong order","[row2(),row1()]")]:
    parts.append(test("reject "+label,["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",f"assert reconstruct(seed,{expr}) is .Err(_)"]))
parts.append(test("ordinary source cannot anchor standalone",["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}","assert reconstruct(seed,[row212()]) is .Err(_)"]))
receipt=dict(pin=env["PIN"],source_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),full_override=conf,stats=stats,
    frames=conv(C),source_rows=conv(source),scope="original public context only; no ordinary tx accepted, no declared UTXO/sequence roots claimed computed",
    files={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in env["FILES"]+["consensus/src/processes/past_median_time.rs","consensus/src/processes/ghostdag/protocol.rs","consensus/src/model/stores/ghostdag.rs"]})
ident="namespace kaspa.archive_context\n\nfn archive_hashes()->Vec<Vec<u8>> { "+lit(ids[1:])+" }\n"
outputs={"archive_ids.blood":ident,"context_tests.blood":"\n\n".join(parts)+"\n","native_full_tests.blood":"namespace kaspa.archive_context\n\n"+native,
    "source-receipt.json":json.dumps(receipt,indent=2,sort_keys=True)+"\n"}
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");args=ap.parse_args()
for p,d in outputs.items():
    if args.check:assert (HERE/p).read_text()==d,p
    else:(HERE/p).write_text(d)
