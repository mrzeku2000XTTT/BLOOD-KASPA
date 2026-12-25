"""Independent public source direct-prefix fixtures, immutable header proof
digest/level, sequencing and MuHash oracle, no nonce search or network.
"""
from pathlib import Path
import argparse,ast,ctypes,ctypes.util,gzip,hashlib,json,struct,re,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"transaction-codec"/"fixtures"))
from blake3_fixture import keyed
FILES=[
 "consensus/src/processes/parents_builder.rs","consensus/pow/src/lib.rs",
 "consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs",
 "consensus/src/pipeline/virtual_processor/utxo_validation.rs","consensus/src/pipeline/virtual_processor/processor.rs",
 "consensus/src/processes/window.rs","consensus/src/processes/difficulty.rs","consensus/src/processes/coinbase.rs",
 "consensus/core/src/muhash.rs","consensus/seq-commit/src/hashing.rs","crypto/smt/src/tree.rs","crypto/hashes/src/hashers.rs",
]
src={f:(ROOT/f).read_text() for f in FILES}
genpath=HERE.parent/"genesis-bootstrap/source-receipt.json"
g=json.loads(genpath.read_text())["fixtures"]["Devnet"]
childpath=HERE.parent/"genesis-to-first-child/source-receipt.json"
first=json.loads(childpath.read_text())["archives"]
# Reuse only the named vetted independent oracle function definitions from
# prior source, without executing their fixture-writing module bodies.
def oracle_functions(path,names,env):
    tree=ast.parse(path.read_text())
    defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in defs}==set(names)
    exec(compile(ast.Module(body=defs,type_ignores=[]),str(path),"exec"),env)
    return env
pow_oracle=HERE.parent/"pow-validation/generate.py"
N=ctypes.CDLL(ctypes.util.find_library("nettle"));permute=N.nettle_sha3_permute
A=ctypes.c_uint64*25
permute.argtypes=[ctypes.POINTER(A)];permute.restype=None
pe=oracle_functions(pow_oracle,{"left_encode","encode_string","cshake","rol","rand","rank","matrix","heavy","pow_value","decode"},
    {"A":A,"permute":permute,"RATE":136,"MASK":(1<<64)-1,"struct":struct,"ctypes":ctypes})
mu_oracle=HERE.parent/"utxo-commitment/generate_fixtures.py"
me=oracle_functions(mu_oracle,{"rot","chacha","digest","stream","element","serialize","finalize"},
    {"P":(1<<3072)-1103717,"MASK":(1<<32)-1,"struct":struct,"hashlib":hashlib})
ZERO=bytes(32); CB=b"\1"+bytes(19)
assert me["finalize"]().hex()==g["empty_local_muhash"]
def le(n,w=8):return n.to_bytes(w,"little")
def vec(b):return le(len(b))+b
def var(n):
    out=bytearray()
    while n>=128:out.append((n&127)|128);n>>=7
    out.append(n);return bytes(out)
def field(i,n):return var(i*8)+var(n)
def blob(i,b):return var(i*8+2)+var(len(b))+b
def he(s):return bytes.fromhex(s)
def lit(v):
    if type(v) is bool:return str(v).lower()
    if isinstance(v,bytes):return "["+",".join(map(str,v))+"]"
    if isinstance(v,list):return "["+",".join(lit(x) for x in v)+"]"
    return str(v)
def b2(data,tag):return hashlib.blake2b(data,key=tag,digest_size=32).digest()
def b3(label,data):
    tag=re.search(r"struct "+label+r'\s*=>\s*b"([^"]+)"',src[FILES[-1]])[1].encode()
    return keyed(data,tag)
def tx_bytes(tx):
    assert not tx["inputs"]
    ver=tx["version"];subnet=he(tx["subnetworkId"]);pay=he(tx["payload"])
    mass=tx.get("storageMass",0)
    pre=le(ver,2)+le(0)+le(len(tx["outputs"]))
    wire=field(1,ver) if ver else b""
    for out in tx["outputs"]:
        spk=he(out["scriptPublicKey"])
        pre+=le(out["value"])+spk[:2]+vec(spk[2:])+(b"\0" if ver else b"")
        wire+=blob(3,field(1,out["value"])+blob(2,blob(1,spk[2:])+(field(2,int.from_bytes(spk[:2],"little")) if spk[:2]!=b"\0\0" else b"")))
    pre+=le(tx["lockTime"])+subnet+le(tx["gas"])
    full=b2(pre+vec(pay)+(le(mass) if ver or mass else b""),b"TransactionHash")
    tid=b3("TransactionV1Id",b3("PayloadDigest",pay)+b3("TransactionRest",pre+vec(b""))) if ver else b2(pre+vec(pay),b"TransactionID")
    if tx["lockTime"]:wire+=field(4,tx["lockTime"])
    wire+=blob(5,blob(1,subnet))
    if tx["gas"]:wire+=field(6,tx["gas"])
    if pay:wire+=blob(8,pay)
    if mass:wire+=field(9,mass)
    return wire,full,tid
def hbytes(h,pow_pre=False):
    raw=le(h["version"],2)+le(len(h["parentsByLevel"]))
    for lev in h["parentsByLevel"]:raw+=le(len(lev))+b"".join(he(x) for x in lev)
    raw+=b"".join(he(h[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    raw+=le(0 if pow_pre else h["timestamp"])+le(h["bits"],4)+le(0 if pow_pre else h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
    return raw+vec(he(h["blueWork"]).lstrip(b"\0"))+he(h["pruningPoint"])
def fixture(h,tx,authentic=True):
    raw=hbytes(h);id=b2(raw,b"BlockHash")
    tw,full,tid=tx_bytes(tx)
    if authentic:
        assert id.hex()==h["hash"] and full.hex()==h["hashMerkleRoot"]
    return dict(id=id,header_preimage=raw,body_wire=blob(1,tw)),tid,full
def proof(h):
    pre=b2(hbytes(h,True),b"BlockHash")
    # Evaluate exactly the original source nonce; no search.
    digest,_=pe["pow_value"](pre,h["timestamp"],h["nonce"])
    n=int.from_bytes(digest,"little")
    return digest,n<=pe["decode"](h["bits"]),max(254-n.bit_length(),0)
def sequence(h,tx,id,previous_tip,virtual_blue,virtual_daa):
    tid=tx_bytes(tx)[2]
    ctx=b3("SeqCommitMergesetContext",le(h["timestamp"])+le(virtual_daa)+le(virtual_blue))
    leaf=b3("SeqCommitActivityLeaf",tid+le(tx["version"],2)+le(0,4))
    lane=b3("SeqCommitLaneKey",CB)
    tip=b3("SeqCommitLaneTip",previous_tip+lane+leaf+ctx)
    act=b3("SeqCommitActiveLeaf",tip+le(virtual_blue))
    root=b3("SeqCommitActiveCollapsedNode",lane+act)
    mpl=b3("SeqCommitMinerPayloadLeaf",id+vec(he(h["blueWork"]).lstrip(b"\0"))+b3("PayloadDigest",he(tx["payload"])))
    activity=b3("SeqCommitActivityRoot",ZERO+root)
    pd=b3("SeqCommitMerkleBranch",ctx+mpl)
    sr=b3("SeqCommitMerkleBranch",activity+pd)
    commit=b3("SeqCommitMerkleBranch",he(h["acceptedIdMerkleRoot"])+sr)
    return dict(context_hash=ctx,activity_leaf=leaf,lane_key=lane,previous_lane_tip=previous_tip,next_lane_tip=tip,
      active_leaf=act,lanes_root=root,miner_payload_leaf=mpl,activity_root=activity,payload_and_context=pd,state_root=sr,virtual_seq_commit=commit)
def row_bytes(id,idx,val,score,spk):
    return id+struct.pack("<IQQBHQ",idx,score,val,1,int.from_bytes(spk[:2],"little"),len(spk[2:]))+spk[2:]
def printable(d):return {k:(v.hex() if isinstance(v,bytes) else printable(v) if isinstance(v,dict) else v) for k,v in d.items()}
parts=["// Independent original public archived bytes and derived read-only sequence/MuHash receipts.\nnamespace kaspa.genesis_prefix\n"]
def test(name,lines):parts.append('test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n")
def fun(name,fixture):
    parts.append("fn "+name+"()->SourceBlock { SourceBlock{"+",".join(k+":"+lit(v) for k,v in fixture.items())+"} }\n")
def assert_fields(pre,items):return [f"assert {pre}.{k}=={lit(v)}" for k,v in items.items()]
names={"goref-1060-tx-265-blocks":"Goref1060","goref-notx-5000-blocks":"Goref5000","goref_custom_pruning_depth":"GorefCustomPruning"}
records={}
prefixes={}
for path in sorted((ROOT/"testing/integration/testdata/dags_for_json_tests").glob("*/blocks.json.gz")):
    profile=names[path.parent.name]
    with gzip.open(path,"rt") as f:
        conf=json.loads(next(f));gen=json.loads(next(f));rows=[json.loads(x) for x in f]
    assert conf==first[profile]["full_override_config"] and gen["header"]["hash"]==g["genesis_hash"]
    # Independently find longest genesis-rooted sole-direct-parent chain
    # of coinbase-only v1 bodies across the entire supplied corpus.
    paths={g["genesis_hash"]:[]};best=[]
    for i,d in enumerate(rows,1):
        h=d["header"];parents=h["parentsByLevel"][0]
        if len(parents)==1 and parents[0] in paths and len(d["transactions"])==1 and d["transactions"][0]["version"]==1:
            seq=paths[parents[0]]+[i];paths[h["hash"]]=seq
            if len(seq)>len(best):best=seq
    want={"Goref1060":[1],"Goref5000":[1,2],"GorefCustomPruning":[1,5]}[profile]
    assert best==want,(profile,best)
    prev_tip=he(g["sequence_seed"]["lane_tip"])
    parent_id=he(g["genesis_hash"]);parent_tx=he(g["genesis_tx_id"])
    prev_time=int.from_bytes(he(g["header_preimage"])[106:114],"little")
    virtual_seq=he(g["sequence_seed"]["virtual_seq_commit"])
    state_rows=[];expected_frames=[];fixture_names=[]
    for n,i in enumerate(best,1):
        d=rows[i-1];h=d["header"];tx=d["transactions"][0]
        source,tid,full=fixture(h,tx)
        name=profile+"_row"+str(i);fun(name,source);fixture_names.append(name)
        assert h["parentsByLevel"][0]==[parent_id.hex()]
        work=n*int(g["virtual_blue_work"],16)
        assert h["blueScore"]==n and h["daaScore"]==n-1 and int(h["blueWork"],16)==work
        assert h["acceptedIdMerkleRoot"]==virtual_seq.hex()
        assert h["utxoCommitment"]==me["finalize"](state_rows).hex()
        pow_le,target_pass,level=proof(h)
        if n>1:
            assert len(h["parentsByLevel"])==expected_frames[-1]["block_level"]+1
            assert all(lev==[parent_id.hex()] for lev in h["parentsByLevel"])
        ps=he(tx["payload"]);blue,sub,ver,sl=struct.unpack_from("<QQHB",ps)
        assert blue==n and sub==44000000000
        payout=len(tx["outputs"])
        assert payout==n-1
        if n==2:
            out=tx["outputs"][0]
            assert out["value"]==44000000000 and he(out["scriptPublicKey"])==le(expected_frames[-1]["virtual_reward_script_version"],2)+expected_frames[-1]["virtual_reward_script"]
        virtual_daa=n
        virtual_blue=n+1
        # Only the second child's actual output enters its *virtual* state.
        old_root=me["finalize"](state_rows);old_count=len(state_rows)
        for k,o in enumerate(tx["outputs"]):
            state_rows.append(row_bytes(tid,k,o["value"],virtual_daa,he(o["scriptPublicKey"])))
        virtual_root=me["finalize"](state_rows)
        sq=sequence(h,tx,source["id"],prev_tip,virtual_blue,virtual_daa)
        frame=dict(source_row=i,id=source["id"],selected_parent=parent_id,blue_score=n,blue_work=work.to_bytes(24,"big"),daa_score=n-1,
          bits=h["bits"],timestamp=h["timestamp"],past_median_time=prev_time,header_parent_levels=len(h["parentsByLevel"]),
          evaluated_pow_le=pow_le,pow_meets_claimed_target=target_pass,block_level=level,coinbase_id=tid,coinbase_full_hash=full,
          subsidy=sub,payout_count=payout,accepted_parent_id=parent_id,accepted_parent_coinbase=parent_tx,accepted_parent_index=0,
          sequence_commit=virtual_seq,utxo_commitment=old_root,utxo_count=old_count,virtual_blue_score=virtual_blue,
          virtual_blue_work=((n+1)*int(g["virtual_blue_work"],16)).to_bytes(24,"big"),virtual_daa_score=virtual_daa,
          virtual_bits=h["bits"],virtual_past_median_time=h["timestamp"],
          virtual_daa_window_len=virtual_daa//conf["blockrate"]["difficulty_sample_rate"],
          virtual_pmt_window_len=virtual_daa//conf["blockrate"]["past_median_time_sample_rate"],
          virtual_reward_subsidy=sub,virtual_reward_fees=0,virtual_reward_script_version=ver,virtual_reward_script=ps[19:19+sl],
          virtual_sequence=sq,virtual_root=virtual_root,virtual_utxo_count=len(state_rows))
        expected_frames.append(frame)
        prev_tip=sq["next_lane_tip"];virtual_seq=sq["virtual_seq_commit"];parent_id=source["id"];parent_tx=tid;prev_time=h["timestamp"]
        if n==1:
            # Independently corroborate computed first-child state/sequence
            # against previously verified fixture receipt.
            assert sq["virtual_seq_commit"].hex()==first[profile]["virtual_sequence"]["virtual_seq_commit"]
    # On the custom archive, the actual later merged row7 selects row5.
    # Its POV DAA differs from the hypothetical direct virtual DAA2.
    # Verify the actual root after deriving the same single observed output
    # at the actual recorded acceptance DAA (5), WITHOUT admitting the
    # merged branch or claiming its other rules were checked.
    corroboration=None
    if profile=="GorefCustomPruning":
        later=rows[6]["header"];tip_tx=rows[best[-1]-1]["transactions"][0];tip_id=tx_bytes(tip_tx)[2]
        assert later["parentsByLevel"][0][0]==parent_id.hex() and len(later["parentsByLevel"][0])>1
        shifted=[row_bytes(tip_id,i,o["value"],later["daaScore"],he(o["scriptPublicKey"])) for i,o in enumerate(tip_tx["outputs"])]
        retimed=me["finalize"](shifted)
        assert retimed.hex()==later["utxoCommitment"] and retimed!=virtual_root
        corroboration=dict(row=7,hash=later["hash"],header_utxo_commitment=later["utxoCommitment"],
            parent_count=len(later["parentsByLevel"][0]),observed_daa_score=later["daaScore"],virtual_daa_score=expected_frames[-1]["virtual_daa_score"],
            direct_virtual_root=virtual_root.hex(),retimed_observed_utxo_preimage=shifted[0].hex())
    print(profile,want,"levels",[f["block_level"] for f in expected_frames],"root",virtual_root.hex(),"corroboration",corroboration)
    test_lines=["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
        f"let .Ok(p)=replay_archive_prefix(seed,.{profile},[{','.join(n+'()' for n in fixture_names)}]) else {{assert false;return}}",
        "assert rules(p).skip_pow_configured","assert rules(p).target_time_per_block==1000",
        "let fs=frames(p)",f"assert fs.len()=={len(expected_frames)}"]
    for i,frame in enumerate(expected_frames):
        test_lines.append(f"let f=fs[{i}]")
        test_lines+=assert_fields("f",{k:v for k,v in frame.items() if k!="virtual_sequence"})
        test_lines+=assert_fields("f.virtual_sequence",frame["virtual_sequence"])
    last=expected_frames[-1]
    test_lines +=[
        "let v=virtual_state(p)","let b=block_state(p)",
        "let .Some(vr)=kaspa.utxocommitment.root(v) else {assert false;return}",
        "let .Some(br)=kaspa.utxocommitment.root(b) else {assert false;return}",
        f"assert vr=={lit(last['virtual_root'])}",f"assert br=={lit(last['utxo_commitment'])}",
        f"assert kaspa.utxostate.count(kaspa.utxocommitment.current(v))=={last['virtual_utxo_count']}",
        f"assert kaspa.utxostate.count(kaspa.utxocommitment.current(b))=={last['utxo_count']}"]
    if len(best)==2:
        test_lines +=[f"let .Some(row)=kaspa.utxostate.get(kaspa.utxocommitment.current(v),{lit(last['coinbase_id'])},0) else {{assert false;return}}",
            "assert row.amount==44000000000 && row.daa_score==2 && row.coinbase",
            f"assert row.script=={lit(expected_frames[0]['virtual_reward_script'])}"]
    test(profile+" exact public direct prefix and actual virtual state",test_lines)
    if corroboration:
        test(profile+" observed merged POV DAA commitment corroboration only",[
            "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
            f"let .Ok(p)=replay_archive_prefix(seed,.{profile},[{','.join(n+'()' for n in fixture_names)}]) else {{assert false;return}}",
            "let fs=frames(p)","let v=virtual_state(p)","let b=block_state(p)",
            "let .Some(row)=kaspa.utxostate.get(kaspa.utxocommitment.current(v),fs[1].coinbase_id,0) else {assert false;return}",
            "assert row.daa_score==2",
            "let observed=archive_custom_merge_row7()",
            "assert kaspa.header.matches_preimage_hash(observed.header_preimage,observed.id)",
            "let .Some(h)=kaspa.header.parse_preimage(observed.header_preimage) else {assert false;return}",
            "assert h.parents[0..32]==fs[1].id && h.level_counts[0]>1",
            "let timed=row.clone()", "timed.daa_score=h.daa_score",
            "assert timed.daa_score==5",
            "let .Ok(rebuilt)=kaspa.utxocommitment.apply(b,kaspa.utxostate.Diff{add:[move timed],remove:[]}) else {assert false;return}",
            "let .Some(root)=kaspa.utxocommitment.root(rebuilt) else {assert false;return}",
            f"assert root=={lit(he(corroboration['header_utxo_commitment']))}",
            "assert root==h.utxo_commitment && root!=fs[1].virtual_root"])
    if len(best)==2:
        test(profile+" exact first child alone remains valid",[
            "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
            f"let .Ok(p)=replay_archive_prefix(seed,.{profile},[{fixture_names[0]}()]) else {{assert false;return}}",
            "assert frames(p).len()==1",
            "assert kaspa.utxostate.count(kaspa.utxocommitment.current(virtual_state(p)))==0"])
    records[profile]={"file":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
        "full_archive_override":conf,"longest_pure_genesis_direct_chain_rows":best,
        "frames":[{**printable(r),"virtual_sequence":printable(r["virtual_sequence"])} for r in expected_frames],
        "virtual_muhash_row_preimages":[r.hex() for r in state_rows],
        "later_merged_header_root_corroboration_only":corroboration}
    prefixes[profile]=(rows,best,fixture_names)
# Actual source sibling/merge barriers, no attempt to admit them.
for profile,(rows,best,names2) in prefixes.items():
    if profile=="Goref1060":
        d=rows[1];s,_,_=fixture(d["header"],d["transactions"][0]);name="archive_sibling_1060"
        fun(name,s)
        test("Goref1060 historical sibling refuses extension",[
            "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
            f"assert replay_archive_prefix(seed,.{profile},[{names2[0]}(),{name}()]) is .Err(.UnsupportedBranch)"])
    elif profile=="Goref5000":
        d=rows[2];s,_,_=fixture(d["header"],d["transactions"][0]);name="archive_sibling_5000";fun(name,s)
        test("Goref5000 actual second-height sibling cannot replace pinned second child",[
            "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
            f"assert replay_archive_prefix(seed,.{profile},[{names2[0]}(),{name}()]) is .Err(.WrongArchiveIdentity)"])
        test("Goref5000 actual sibling after direct prefix cannot extend tip",[
            "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
            f"assert replay_archive_prefix(seed,.{profile},[{names2[0]}(),{names2[1]}(),{name}()]) is .Err(.UnsupportedPrefix)"])
    else:
        d=rows[6];s,_,_=fixture(d["header"],d["transactions"][0]);name="archive_custom_merge_row7";fun(name,s)
        test("actual merged row7 is corroboration only, never admitted",[
            "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
            f"assert replay_archive_prefix(seed,.{profile},[{names2[0]}(),{names2[1]}(),{name}()]) is .Err(.UnsupportedPrefix)"])
        test("actual multi-parent row7 fails direct sole-parent check",[
            "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
            f"let .Ok(p)=init_first(seed,.{profile},{names2[0]}()) else {{assert false;return}}",
            f"assert step_second(seed,p,{name}()) is .Err(.UnsupportedBranch)"])
        # Above direct parent differs from first child's tip; both are unsupported.
# Independently rehashed negative second-child fields. These are deliberately
# rejected before any proof digest calculation on the modified bytes.
rows,best,names2=prefixes["Goref5000"]
h0=rows[1]["header"];t0=rows[1]["transactions"][0]
import copy
cases=[
 ("wrong indirect parent levels",{"parentsByLevel":[h0["parentsByLevel"][0],h0["parentsByLevel"][0]]},None,"WrongParentLevels"),
 ("wrong DAA score",{"daaScore":2},None,"WrongScore"),
 ("wrong blue score",{"blueScore":3},None,"WrongScore"),
 ("wrong blue work",{"blueWork":"00"*24},None,"WrongScore"),
 ("wrong bits",{"bits":h0["bits"]+1},None,"WrongBits"),
 ("wrong timestamp",{"timestamp":rows[0]["header"]["timestamp"]},None,"WrongTimestamp"),
 ("wrong pruning point",{"pruningPoint":ZERO.hex()},None,"WrongPruning"),
 ("wrong sequence root",{"acceptedIdMerkleRoot":ZERO.hex()},None,"WrongSequence"),
 ("wrong UTXO root",{"utxoCommitment":ZERO.hex()},None,"WrongState"),
 ("wrong version",{"version":1},None,"WrongVersion"),
 ("wrong parent",{"parentsByLevel":[[g["genesis_hash"]]]},None,"UnsupportedBranch"),
 ("wrong payout amount",{},{"value":44000000001},"WrongPayout"),
 ("wrong payout script",{},{"scriptPublicKey":"000051"},"WrongPayout"),
]
for i,(name,changes,outchange,error) in enumerate(cases):
    h=copy.deepcopy(h0);h.update(changes)
    tx=copy.deepcopy(t0)
    if outchange:tx["outputs"][0].update(outchange)
    h["hashMerkleRoot"]=tx_bytes(tx)[1].hex()
    f,_,_=fixture(h,tx,False)
    test("rehashed negative "+name,["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
      "let .Ok(p)=init_first(seed,.Goref5000,Goref5000_row1()) else {assert false;return}",
      "let b=SourceBlock{"+",".join(k+":"+lit(v) for k,v in f.items())+"}",
      f"assert step_second(seed,p,b) is .Err(.{error})"])
# Public path network guard and archive identity control.
test("no default network replay",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
    "assert replay_archive_prefix(seed,.ConfiguredDefault,[Goref5000_row1()]) is .Err(.UnsupportedPrefix)"])
test("mainnet checkpoint cannot be used as an empty archive seed",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Mainnet) else {assert false;return}",
    "assert replay_archive_prefix(seed,.Goref5000,[Goref5000_row1()]) is .Err(.NeedsCheckpointImport)"])
test("TN10 cannot masquerade as skip-PoW archive Devnet",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Testnet10) else {assert false;return}",
    "assert replay_archive_prefix(seed,.Goref5000,[Goref5000_row1()]) is .Err(.WrongNetwork)"])
test("wrong claimed immutable block identity rejects",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
    "let b=Goref5000_row1()","b.id[0]=b.id[0]^1",
    "assert replay_archive_prefix(seed,.Goref5000,[b]) is .Err(.BadHeaderHash)"])

result="\n".join(parts)+"\n"
receipt={"upstream":PIN,"sources_sha256":{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in FILES},
 "prior_genesis_receipt_sha256":hashlib.sha256(genpath.read_bytes()).hexdigest(),
 "prior_first_child_receipt_sha256":hashlib.sha256(childpath.read_bytes()).hexdigest(),
 "independent_pow_oracle_source_sha256":hashlib.sha256(pow_oracle.read_bytes()).hexdigest(),
 "independent_muhash_oracle_source_sha256":hashlib.sha256(mu_oracle.read_bytes()).hexdigest(),
 "archives":records,"test_count":result.count('test "')}
parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");args=parser.parse_args()
for name,data in (("prefix_tests.blood",result),("source-receipt.json",json.dumps(receipt,indent=2)+"\n")):
    path=HERE/name
    if args.check:assert path.read_text()==data,f"diff: {name}"
    else:path.write_text(data)
print("tests",receipt["test_count"])
