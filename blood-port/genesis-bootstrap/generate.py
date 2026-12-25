"""Independent pinned genesis/header/body/empty-state and seqcommit oracle.

Public constants only. No Rust execution, transaction generation or PoW
search. Verify configured identity using standard keyed BLAKE2b and already
independent one-chunk public-domain BLAKE3 fixture verifier.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,re,struct,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"transaction-codec"/"fixtures"))
from blake3_fixture import keyed
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
FILES=[
 "consensus/core/src/config/genesis.rs","consensus/core/src/config/params.rs",
 "consensus/core/src/config/bps.rs","consensus/core/src/hashing/header.rs",
 "consensus/core/src/hashing/tx.rs","consensus/core/src/blockhash.rs","crypto/muhash/src/lib.rs",
 "crypto/hashes/src/hashers.rs","consensus/src/pipeline/header_processor/processor.rs",
 "consensus/src/pipeline/body_processor/processor.rs",
 "consensus/src/pipeline/virtual_processor/processor.rs",
 "consensus/src/model/stores/virtual_state.rs","consensus/src/model/stores/selected_chain.rs",
 "consensus/src/processes/ghostdag/protocol.rs","consensus/src/processes/difficulty.rs",
 "consensus/seq-commit/src/hashing.rs","crypto/smt/src/tree.rs","crypto/smt/build.rs",
]
raw={f:(ROOT/f).read_text() for f in FILES}
def plain(s):return re.sub(r"//[^\n]*","",re.sub(r"/\*.*?\*/","",s,flags=re.S))
g,p,b=map(lambda f:plain(raw[f]),FILES[:3])
mu=plain(raw[FILES[6]])
def num(x):return int(x.strip().replace("_",""),0)
def array(s):return bytes(num(x) for x in s.split(",") if x.strip())
def hexfield(s,n):return array(re.search(rf"{n}:\s*Hash::from_bytes\(\[([^\]]*)\]\)",s,re.S)[1])
def scalar(s,n):return num(re.search(rf"\b{n}:\s*([^,\n]+)",s)[1])
def expr(x):
    if "-" in x:
        a,b=x.split("-")
        return num(a)-num(b)
    return num(x)
EMPTY=array(re.search(r"const EMPTY_MUHASH:\s*Hash\s*=\s*Hash::from_bytes\(\[([^\]]*)\]",mu,re.S)[1])
def b2(data,tag):return hashlib.blake2b(data,key=tag,digest_size=32).digest()
local_raw=(1).to_bytes(384,"little")
assert b2(local_raw,b"MuHashFinalize")==EMPTY
ZERO=bytes(32);ORIGIN=bytes([254])*32
assert re.search(r"pub const ORIGIN:\s*Hash\s*=\s*Hash::from_bytes\(\[0xfe; HASH_SIZE\]\)",raw[FILES[5]])
def le(x,n=8):return x.to_bytes(n,"little")
def vec(x):return le(len(x))+x
def var(x):
    out=bytearray()
    while x>=128:out.append((x&127)|128);x>>=7
    out.append(x);return bytes(out)
def blob(n,b):return var(n*8+2)+var(len(b))+b
def arr(l):return "["+",".join(str(x) for x in l)+"]"
def lit(x):
    if type(x) is bool:return str(x).lower()
    if isinstance(x,bytes):return arr(x)
    if isinstance(x,list):return "["+",".join(lit(y) for y in x)+"]"
    return str(x)
def pack(f):return " ".join(f.split())
HASHERS=raw[FILES[7]]
def b3(label,data):
    # Tags read back from primary upstream hasher declarations.
    tag=re.search(r"struct "+label+r'\s*=>\s*b"([^"]+)"',HASHERS)[1].encode()
    return keyed(data,tag)
cb_subnet=bytes([1])+bytes(19)
lane=b3("SeqCommitLaneKey",cb_subnet)
assert lane==array(re.search(r"pub const COINBASE_LANE_KEY:[^=]+=\s*Hash::from_bytes\(\[([^\]]+)\]",raw[FILES[15]],re.S)[1])
assert '("SeqCommitActiveNode", b"SeqCommitActiveNode", "SeqCommitActiveCollapsedNode")' in raw[FILES[17]]
assert "NodeResult::Collapsed(cl) => Ok(hash_node::<H::CollapsedHasher>(cl.lane_key, cl.leaf_hash))" in raw[FILES[16]]
def seq_seed(hash,tid,pay,time,daa):
    ctx=b3("SeqCommitMergesetContext",le(time)+le(daa)+le(1))
    activity_leaf=b3("SeqCommitActivityLeaf",tid+le(0,2)+le(0,4))
    tip=b3("SeqCommitLaneTip",ZERO+lane+activity_leaf+ctx)
    active=b3("SeqCommitActiveLeaf",tip+le(1))
    lanes_root=b3("SeqCommitActiveCollapsedNode",lane+active)
    payload_leaf=b3("SeqCommitMinerPayloadLeaf",hash+le(0)+b3("PayloadDigest",pay))
    activity=b3("SeqCommitActivityRoot",ZERO+lanes_root)
    pd=b3("SeqCommitMerkleBranch",ctx+payload_leaf)
    state=b3("SeqCommitMerkleBranch",activity+pd)
    commit=b3("SeqCommitMerkleBranch",ZERO+state)
    return dict(context_hash=ctx,activity_leaf=activity_leaf,lane_key=lane,lane_tip=tip,active_leaf=active,
        singleton_lanes_root=lanes_root,miner_payload_leaf=payload_leaf,activity_root=activity,payload_and_context=pd,state_root=state,virtual_seq_commit=commit)
CB=bytes([1])+bytes(19)
F=15778800-259200
table=plain((ROOT/"consensus/src/processes/coinbase.rs").read_text())
month0=int(re.search(r"const SUBSIDY_BY_MONTH_TABLE: \[u64; 426\] = \[\s*(\d+)",table)[1])
def ordinary_at_genesis(net,daa):
    s=re.search(rf"pub const {dict(Mainnet='MAINNET',Testnet10='TESTNET',Simnet='SIMNET',Devnet='DEVNET')[net]}_PARAMS:\s*Params\s*=\s*Params\s*\{{(.*?)\n\}};",p,re.S)[1]
    def field(name):return re.search(rf"{name}:\s*([^,\n]+)",s)[1].strip()
    rate=int(re.search(r"BlockrateParams::new::<(\d+)>",s)[1])
    pre=field("pre_deflationary_phase_base_subsidy")
    pre=50000000000//rate if pre=="TenBps::pre_deflationary_phase_base_subsidy()" else num(pre)
    f=field("deflationary_phase_daa_score")
    f=rate*F if f=="TenBps::deflationary_phase_daa_score()" else expr(f)
    if daa<f:return pre
    assert daa==f==0  # default devnet only, first deflation month
    return -(-month0//rate)
fixtures={}
parts=["// Generated pinned public source constants, independent header/body/MuHash/sequence oracle.\nnamespace kaspa.genesis_bootstrap\n"]
def test(name,lines):parts.append('test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n")
def fn(name,typ,body):parts.append("fn "+name+"()->"+typ+" { "+body+" }\n")
for net,ref in (("Mainnet","GENESIS"),("Testnet10","TESTNET_GENESIS"),("Devnet","DEVNET_GENESIS"),("Simnet","SIMNET_GENESIS")):
    s=re.search(rf"pub const {ref}:\s*GenesisBlock\s*=\s*GenesisBlock\s*\{{(.*?)\n\}};",g,re.S)[1]
    hsh=hexfield(s,"hash");merkle=hexfield(s,"hash_merkle_root")
    u=EMPTY if re.search(r"utxo_commitment:\s*EMPTY_MUHASH",s) else hexfield(s,"utxo_commitment")
    version=scalar(s,"version");time=scalar(s,"timestamp");bits=scalar(s,"bits");nonce=scalar(s,"nonce");daa=scalar(s,"daa_score")
    pay=array(re.search(r"coinbase_payload:\s*&\[([^\]]+)\]",s,re.S)[1])
    assert version==0 and pay[:20]==struct.pack("<QQHB",0,100000000,0,1)+b"\0"
    hraw=le(version,2)+le(0)+merkle+ZERO+u+le(time)+le(bits,4)+le(nonce)+le(daa)+le(0)+le(0)+ZERO
    assert b2(hraw,b"BlockHash")==hsh
    tx_pre=le(0,2)+le(0)+le(0)+le(0)+CB+le(0)+vec(pay)
    assert b2(tx_pre,b"TransactionHash")==merkle
    txid=b2(tx_pre,b"TransactionID")
    transaction_fixture=blob(5,blob(1,CB))+blob(8,pay)
    body=blob(1,transaction_fixture)
    # For TN10 check independent packing against prior protoc-generated
    # exact public transaction fixture too.
    if net=="Testnet10":
        fixture_text=(HERE.parent/"peer-block-body-transport/body/protoc_vectors.blood").read_text()
        pinned=array(re.search(r'test "pinned TN10 genesis coinbase" \{\s*let wire:Vec<u8>=\[([^\]]+)\]',fixture_text)[1])
        assert pinned==transaction_fixture
    exp=bits>>24;mantissa=bits&0x7fffff
    assert exp>=3
    work=(2**256//((mantissa<<(8*(exp-3)))+1)).to_bytes(24,"big")
    verify=u==EMPTY
    assert verify==(net!="Mainnet")
    seq=seq_seed(hsh,txid,pay,time,daa)
    m=dict(genesis_hash=hsh,genesis_header_version=version,genesis_tx_version=0,genesis_tx_id=txid,
        genesis_tx_full_hash=merkle,header_utxo_commitment=u,local_empty_commitment=EMPTY,
        local_muhash_serialized=local_raw,local_utxo_count=0,header_matches_local_empty=verify,
        genesis_payload_subsidy=100000000,ordinary_schedule_subsidy_at_genesis=ordinary_at_genesis(net,daa),
        genesis_output_count=0,genesis_daa_score=daa,genesis_bits=bits,genesis_timestamp=time,
        genesis_blue_score=0,genesis_blue_work=bytes(24),genesis_header_accepted_root=ZERO,
        genesis_header_pruning_point=ZERO,genesis_stored_selected_parent=ORIGIN,genesis_stored_parents=[ORIGIN],
        genesis_acceptance_count=0,genesis_utxo_diff_add_count=0,genesis_utxo_diff_remove_count=0,
        genesis_pruning_sample=ZERO,virtual_selected_parent=hsh,virtual_parents=[hsh],virtual_blue_score=1,
        virtual_blue_work=work,virtual_blues=[hsh],virtual_reds=[],virtual_non_daa=[hsh],virtual_reward_count=0,
        virtual_daa_score=daa,virtual_bits=bits,virtual_past_median_time=time,selected_chain_index=0,
        selected_chain_hash=hsh,local_pruning_point=hsh,local_retention_checkpoint=hsh,
        local_retention_period_root=hsh,local_utxoset_position=hsh)
    fn("h_"+net,"Vec<u8>",arr(hraw))
    fn("b_"+net,"Vec<u8>",arr(body))
    test(net+" exact configured header/body/hash and bootstrap metadata",[
        f"let .Some(seed)=bootstrap(.{net}) else {{assert false;return}}",
        f"assert header_preimage(seed)==h_{net}()",f"assert body_fixture(seed)==b_{net}()",
        "let m=metadata(seed)",f"assert m.network is .{net}",
        "assert m.trust is ."+("VerifiedEmptyGenesis" if verify else "CheckpointHeaderOnlyNeedsImport")
    ]+[f"assert m.{k}=={lit(v)}" for k,v in m.items()])
    test(net+" exact singleton virtual sequence seed intermediate fields",[
        f"let .Some(seed)=verify_fixture(.{net},h_{net}(),b_{net}()) else {{assert false;return}}",
        "let s=metadata(seed).sequence"
    ]+[f"assert s.{k}=={arr(v)}" for k,v in seq.items()])
    checks=[f"let .Some(seed)=bootstrap(.{net}) else {{assert false;return}}"]
    if verify:
        checks +=["let .Some(local)=verified_initial_utxo(seed) else {assert false;return}",
                   "assert kaspa.utxostate.count(kaspa.utxocommitment.current(local))==0",
                   "let .Some(root)=kaspa.utxocommitment.root(local) else {assert false;return}",
                   f"assert root=={arr(EMPTY)}"]
    else:checks +=["assert verified_initial_utxo(seed) is .None"]
    checks += ["let m=metadata(seed)","assert m.genesis_payload_subsidy!=m.ordinary_schedule_subsidy_at_genesis","assert m.genesis_output_count==0"]
    test(net+" verified empty state or header-only checkpoint",checks)
    test(net+" exact fixture immutable against edited header or body",[
        f"let h=h_{net}()",f"let b=b_{net}()",
        "let changed=h.clone()","changed[0]=1",
        f"assert verify_fixture(.{net},changed,b) is .None",
        "let changed=h.clone()","changed[106]=changed[106]^1",
        f"assert verify_fixture(.{net},changed,b) is .None",
        "let changed=b.clone()","changed[changed.len()-1]=changed[changed.len()-1]^1",
        f"assert verify_fixture(.{net},h,changed) is .None",
        "let changed=b.clone()","changed.push(0)",
        f"assert verify_fixture(.{net},h,changed) is .None",
        f"assert verify_fixture(.{net},[],b) is .None",
        f"assert verify_fixture(.{net},h,[]) is .None",
        f"let .Some(seed)=verify_fixture(.{net},h,b) else {{assert false;return}}",
        "let copy=header_preimage(seed)","copy[0]=1","assert copy!=h","assert header_preimage(seed)==h",
        "let copy=metadata(seed)","copy.genesis_hash[0]=copy.genesis_hash[0]^1",
        "assert metadata(seed).genesis_hash!=copy.genesis_hash",
        "let copy=body_fixture(seed)","copy[0]=0","assert copy!=b","assert body_fixture(seed)==b",
    ])
    fixtures[net]={"header_preimage":hraw.hex(),"body_fixture":body.hex(),"genesis_hash":hsh.hex(),"genesis_tx_id":txid.hex(),"genesis_tx_full_hash":merkle.hex(),"header_utxo_commitment":u.hex(),"empty_local_muhash":EMPTY.hex(),"authenticates_empty":verify,"genesis_daa_score":daa,"virtual_blue_work":work.hex(),"ordinary_subsidy":m["ordinary_schedule_subsidy_at_genesis"],"sequence_seed":{k:v.hex() for k,v in seq.items()}}
for first in fixtures:
    for second in fixtures:
        if first!=second:
            test(f"{first} rejects {second} configured identity",[f"assert verify_fixture(.{first},h_{second}(),b_{second}()) is .None",
                    f"assert verify_fixture(.{first},h_{first}(),b_{second}()) is .None"])
# Corroborate the independently derived seed with the first child of the
# SAME configured devnet genesis in three actual public Go-origin corpora.
# The corpora have custom blockrates; this does not prove default-chain sync.
archives={}
for path in sorted((ROOT/"testing/integration/testdata/dags_for_json_tests").glob("*/blocks.json.gz")):
    with gzip.open(path,"rt") as f:
        conf=json.loads(next(f));next(f);child=json.loads(next(f))["header"]
    assert child["parentsByLevel"][0][0]==fixtures["Devnet"]["genesis_hash"]
    expected=child["acceptedIdMerkleRoot"]
    assert expected==fixtures["Devnet"]["sequence_seed"]["virtual_seq_commit"]
    archives[str(path.relative_to(ROOT))]={"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"row":1,
       "child_hash":child["hash"],"parent":child["parentsByLevel"][0][0],
       "accepted_id_merkle_root":expected,"target_time_ms":conf["blockrate"]["target_time_per_block"]}
assert len(archives)==3
test("Devnet sequence seed corroborated by three public archived first children",[
    "let .Some(seed)=bootstrap(.Devnet) else {assert false;return}",
    "let c=metadata(seed).sequence.virtual_seq_commit"
]+[f"assert c=={arr(bytes.fromhex(a['accepted_id_merkle_root']))}" for a in archives.values()])
result="\n".join(parts)+"\n"
receipt={"upstream":PIN,"sources_sha256":{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in FILES},"prior_tn10_protoc_fixture_sha256":hashlib.sha256((HERE.parent/"peer-block-body-transport/body/protoc_vectors.blood").read_bytes()).hexdigest(),"prior_python_blake3_oracle_sha256":hashlib.sha256((HERE.parent/"transaction-codec/fixtures/blake3_fixture.py").read_bytes()).hexdigest(),"public_devnet_seed_corroboration":archives,"fixtures":fixtures,"test_count":result.count('test "')}
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");args=ap.parse_args()
for name,data in (("bootstrap_tests.blood",result),("source-receipt.json",json.dumps(receipt,indent=2)+"\n")):
    path=HERE/name
    if args.check:assert path.read_text()==data,f"diff: {name}"
    else:path.write_text(data)
print("profiles",len(fixtures),"tests",receipt["test_count"],"pinned header/tx digest and independent sequence-state seed")
