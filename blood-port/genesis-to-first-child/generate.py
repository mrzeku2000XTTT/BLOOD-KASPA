"""Independent public archive first-child/virtual metadata oracle.

Original source archive fixtures and explicitly synthetic default-profile
hash-preimage controls; no generation of a mined/authorized transaction.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,re,struct,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"transaction-codec"/"fixtures"))
from blake3_fixture import keyed
FILES=[
 "consensus/core/src/config/genesis.rs","consensus/core/src/config/params.rs","consensus/core/src/config/bps.rs",
 "consensus/src/processes/ghostdag/protocol.rs","consensus/src/processes/difficulty.rs",
 "consensus/src/processes/window.rs","consensus/src/processes/pruning.rs",
 "consensus/src/pipeline/header_processor/post_pow_validation.rs",
 "consensus/src/pipeline/virtual_processor/utxo_validation.rs","consensus/src/pipeline/virtual_processor/processor.rs",
 "consensus/src/processes/coinbase.rs","consensus/seq-commit/src/hashing.rs",
 "crypto/smt/src/tree.rs","crypto/hashes/src/hashers.rs",
]
sources={f:(ROOT/f).read_text() for f in FILES}
genesis_receipt=HERE.parent/"genesis-bootstrap/source-receipt.json"
gens=json.loads(genesis_receipt.read_text())["fixtures"]
ZERO=bytes(32)
CB=b"\1"+bytes(19)
def le(n,w=8):return n.to_bytes(w,"little")
def vec(b):return le(len(b))+b
def var(n):
    v=bytearray()
    while n>=128:v.append((n&127)|128);n>>=7
    v.append(n);return bytes(v)
def field(n,x):return var(n*8)+var(x)
def blob(n,b):return var(n*8+2)+var(len(b))+b
def b2(data,tag):return hashlib.blake2b(data,key=tag,digest_size=32).digest()
def b3(label,data):
    tag=re.search(r"struct "+label+r'\s*=>\s*b"([^"]+)"',sources[FILES[-1]])[1].encode()
    return keyed(data,tag)
def he(x):return bytes.fromhex(x)
def lit(v):
    if type(v) is bool:return str(v).lower()
    if isinstance(v,bytes):return "["+",".join(map(str,v))+"]"
    if isinstance(v,list):return "["+",".join(lit(x) for x in v)+"]"
    return str(v)
def tx_bytes(t):
    # Read-only fixture packer on provided public or invented test records.
    # The supported subset here is no inputs, optionally synthetic outputs for
    # negative controls. No usable signature or wallet state.
    version=t["version"];outs=t["outputs"];subnet=he(t["subnetworkId"]);payload=he(t["payload"])
    lock=t["lockTime"];gas=t["gas"];mass=t.get("storageMass",0)
    assert not t["inputs"]
    pre=le(version,2)+le(0)+le(len(outs))
    wire=field(1,version) if version else b""
    for o in outs:
        b=he(o["scriptPublicKey"])
        pre+=le(o["value"])+b[:2]+vec(b[2:])+(b"\0" if version else b"")
        wp=blob(1,b[2:])+(field(2,int.from_bytes(b[:2],"little")) if b[:2]!=b"\0\0" else b"")
        wire+=blob(3,field(1,o["value"])+blob(2,wp))
    pre+=le(lock)+subnet+le(gas)
    full=b2(pre+vec(payload)+(le(mass) if version or mass else b""),b"TransactionHash")
    if version:
        tid=b3("TransactionV1Id",b3("PayloadDigest",payload)+b3("TransactionRest",pre+vec(b"")))
    else:tid=b2(pre+vec(payload),b"TransactionID")
    if lock:wire+=field(4,lock)
    wire+=blob(5,blob(1,subnet))
    if gas:wire+=field(6,gas)
    if payload:wire+=blob(8,payload)
    if mass:wire+=field(9,mass)
    return wire,full,tid
def hbytes(h):
    b=le(h["version"],2)+le(len(h["parentsByLevel"]))
    for lev in h["parentsByLevel"]:b+=le(len(lev))+b"".join(he(x) for x in lev)
    b+=b"".join(he(h[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    b+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
    return b+vec(he(h["blueWork"]).lstrip(b"\0"))+he(h["pruningPoint"])
def body_root(txs):
    hashes=[tx_bytes(t)[1] for t in txs]
    while len(hashes)>1:hashes=[b2(hashes[i]+(hashes[i+1] if i+1<len(hashes) else ZERO),b"MerkleBranchHash") for i in range(0,len(hashes),2)]
    return hashes[0]
def body_bytes(txs):return b"".join(blob(1,tx_bytes(t)[0]) for t in txs)
def pack_fixture(h,txs):
    r=hbytes(h);hash=b2(r,b"BlockHash")
    assert body_root(txs).hex()==h["hashMerkleRoot"]
    if "hash" in h:assert h["hash"]==hash.hex()
    return dict(header=r,body=body_bytes(txs),hash=hash)
def default_tx(sub,**kwargs):
    tx=dict(version=1,inputs=[],outputs=[],lockTime=0,subnetworkId=CB.hex(),gas=0,
       payload=(struct.pack("<QQHB",1,sub,0,1)+b"\x51\x04").hex(),storageMass=0)
    tx.update(kwargs)
    return tx
def virtual_seq(g,h,t,hash):
    id=tx_bytes(t)[2];vc=h["daaScore"]+1
    ctx=b3("SeqCommitMergesetContext",le(h["timestamp"])+le(vc)+le(2))
    leaf=b3("SeqCommitActivityLeaf",id+le(t["version"],2)+le(0,4))
    lane=b3("SeqCommitLaneKey",CB)
    old_tip=he(g["sequence_seed"]["lane_tip"])
    tip=b3("SeqCommitLaneTip",old_tip+lane+leaf+ctx)
    active=b3("SeqCommitActiveLeaf",tip+le(2))
    root=b3("SeqCommitActiveCollapsedNode",lane+active)
    mpl=b3("SeqCommitMinerPayloadLeaf",hash+vec(he(h["blueWork"]).lstrip(b"\0"))+b3("PayloadDigest",he(t["payload"])))
    activity=b3("SeqCommitActivityRoot",ZERO+root)
    pd=b3("SeqCommitMerkleBranch",ctx+mpl)
    state=b3("SeqCommitMerkleBranch",activity+pd)
    commit=b3("SeqCommitMerkleBranch",he(h["acceptedIdMerkleRoot"])+state)
    return dict(context_hash=ctx,activity_leaf=leaf,lane_key=lane,previous_lane_tip=old_tip,
        next_lane_tip=tip,active_leaf=active,lanes_root=root,miner_payload_leaf=mpl,
        activity_root=activity,payload_and_context=pd,state_root=state,virtual_seq_commit=commit)
def metadata(g,h,t,hash,rules):
    txwire,full,id=tx_bytes(t)
    ps=he(t["payload"]);blue,sub,ver,n=struct.unpack_from("<QQHB",ps)
    parent=he(g["genesis_hash"]);genid=he(g["genesis_tx_id"]);root=he(h["utxoCommitment"])
    ts=int.from_bytes(he(g["header_preimage"])[106:114],"little")
    vdaa=h["daaScore"]+1
    vwork=(2*int(g["virtual_blue_work"],16)).to_bytes(24,"big")
    m=dict(pow_checked=False,genesis=parent,child_hash=hash,child_coinbase_id=id,child_coinbase_full_hash=full,
      child_coinbase_subsidy=sub,child_coinbase_outputs=0,child_selected_parent=parent,child_blues=[parent],
      child_non_daa=[parent],child_blue_score=1,child_blue_work=he(g["virtual_blue_work"]),
      child_daa_score=h["daaScore"],child_bits=h["bits"],child_past_median_time=ts,child_timestamp=h["timestamp"],
      child_pruning_point=parent,child_pruning_sample=parent,child_sequence_commit=he(h["acceptedIdMerkleRoot"]),
      child_accepted_block=parent,child_accepted_txid=genid,child_accepted_tx_index=0,
      child_utxo_commitment=root,child_utxo_count=0,virtual_selected_parent=hash,virtual_blues=[hash],virtual_non_daa=[],
      virtual_blue_score=2,virtual_blue_work=vwork,virtual_daa_score=vdaa,virtual_bits=h["bits"],virtual_past_median_time=h["timestamp"],
      virtual_daa_window_len=int(vdaa%rules["daa_sample_rate"]==0),virtual_pmt_window_len=int(vdaa%rules["pmt_sample_rate"]==0),
      virtual_accepted_block=hash,virtual_accepted_txid=id,virtual_accepted_tx_index=0,virtual_reward_subsidy=sub,
      virtual_reward_total_fees=0,virtual_reward_script_version=ver,virtual_reward_script=ps[19:19+n],
      virtual_utxo_commitment=root,virtual_utxo_count=0,virtual_pruning_point=parent)
    return m,virtual_seq(g,h,t,hash)

parts=["// Independent pinned public archive and synthetic first-child fixtures, no PoW search.\nnamespace kaspa.first_child\n"]
def test(name,lines):parts.append('test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n")
def fn(name,value):parts.append(f"fn {name}()->Vec<u8> {{ {lit(value)} }}\n")
def save_fixture(name,fixture):
    for k,v in fixture.items():fn(name+"_"+k,v)
def checks(prefix,items):return [f"assert {prefix}.{k}=={lit(v)}" for k,v in items.items()]
def accept(name,profile,net,source,m,seq,rules):
    call=f"verify_default(seed,{source}_header(),{source}_body(),{source}_hash())" if profile=="ConfiguredDefault" else f"verify_archive(seed,.{profile},{source}_header(),{source}_body())"
    test(name,[f"let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.{net}) else {{assert false;return}}",
        f"let .Ok(w)={call} else {{assert false;return}}","let m=evidence(w)",
        f"assert m.rules.profile is .{profile}",f"assert m.rules.network is .{net}"]+
        checks("m",m)+checks("m.next_sequence",seq)+checks("m.rules",rules)+[
        "let state=checked_empty_state(w)","assert kaspa.utxostate.count(kaspa.utxocommitment.current(state))==0",
        "let .Some(root)=kaspa.utxocommitment.root(state) else {assert false;return}","assert root==m.child_utxo_commitment"])
def from_override(conf):
    b=conf["blockrate"]
    return dict(target_time_per_block=b["target_time_per_block"],pre_crescendo_target_time_per_block=conf["pre_crescendo_target_time_per_block"],
      crescendo_activation=conf["crescendo_activation"],deflationary_score=conf["deflationary_phase_daa_score"],
      pre_deflationary_base_subsidy=conf["pre_deflationary_phase_base_subsidy"],skip_pow_configured=conf["skip_proof_of_work"],
      timestamp_deviation_tolerance=conf["timestamp_deviation_tolerance"],ghostdag_k=b["ghostdag_k"],
      max_block_parents=b["max_block_parents"],mergeset_size_limit=b["mergeset_size_limit"],merge_depth=b["merge_depth"],
      finality_depth=b["finality_depth"],pruning_depth=b["pruning_depth"],coinbase_maturity=b["coinbase_maturity"],
      max_block_level=conf["max_block_level"],pruning_proof_m=conf["pruning_proof_m"],daa_window_size=conf["difficulty_window_size"],
      daa_sample_rate=b["difficulty_sample_rate"],daa_min_size=conf["min_difficulty_window_size"],
      pmt_window_size=conf["past_median_time_window_size"],pmt_sample_rate=b["past_median_time_sample_rate"],
      max_coinbase_payload_len=conf["max_coinbase_payload_len"],max_coinbase_script_len=conf["coinbase_payload_script_public_key_max_len"],
      storage_mass_parameter=conf["storage_mass_parameter"])
def printable(d):
    return {k:(v.hex() if isinstance(v,bytes) else [x.hex() if isinstance(x,bytes) else x for x in v] if isinstance(v,list) else v) for k,v in d.items()}
archives={}
names={"goref-1060-tx-265-blocks":"Goref1060","goref-notx-5000-blocks":"Goref5000","goref_custom_pruning_depth":"GorefCustomPruning"}
for file in sorted((ROOT/"testing/integration/testdata/dags_for_json_tests").glob("*/blocks.json.gz")):
    with gzip.open(file,"rt") as f:
        conf=json.loads(next(f));gen=json.loads(next(f));first=json.loads(next(f))
        g=gens["Devnet"];h=first["header"];tx=first["transactions"][0]
        assert gen["header"]["hash"]==g["genesis_hash"]
        assert h["parentsByLevel"]==[[g["genesis_hash"]]]
        assert len(first["transactions"])==1 and tx["version"]==1 and tx["outputs"]==[]
        rules=from_override(conf)
        assert rules["target_time_per_block"]==1000 and rules["deflationary_score"]==0 and rules["crescendo_activation"]==0 and rules["skip_pow_configured"]
        assert struct.unpack_from("<Q",he(tx["payload"]),8)[0]==44000000000
        fixture=pack_fixture(h,[tx])
        profile=names[file.parent.name];src="archive_"+profile
        save_fixture(src,fixture)
        m,seq=metadata(g,h,tx,fixture["hash"],rules)
        accept(profile+" actual archive first-child checked with exact overrides",profile,"Devnet",src,m,seq,rules)
        successor=None
        for row,line in enumerate(f,2):
            nh=json.loads(line)["header"]
            if nh["parentsByLevel"][0]==[h["hash"]] and nh["blueScore"]==2 and nh["daaScore"]==1:
                assert seq["virtual_seq_commit"].hex()==nh["acceptedIdMerkleRoot"]
                successor=dict(row=row,hash=nh["hash"],accepted_id_merkle_root=nh["acceptedIdMerkleRoot"])
                test(profile+" virtual sequence corroborated by actual next child",[
                    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
                    f"let .Ok(w)=verify_archive(seed,.{profile},{src}_header(),{src}_body()) else {{assert false;return}}",
                    f"assert evidence(w).next_sequence.virtual_seq_commit=={lit(he(nh['acceptedIdMerkleRoot']))}"])
                break
            if row>50:break
    archives[profile]={"file":str(file.relative_to(ROOT)),"sha256":hashlib.sha256(file.read_bytes()).hexdigest(),
      "full_override_config":conf,"first_child_hash":h["hash"],"first_child_header_hex":fixture["header"].hex(),
      "first_child_body_hex":fixture["body"].hex(),"expected":printable(m),"virtual_sequence":printable(seq),
      "direct_successor_corroboration":successor}
    test(profile+" archive is not a default Devnet subsidy candidate",[
        "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
        f"assert verify_default(seed,{src}_header(),{src}_body(),{src}_hash()) is .Err(.WrongSubsidy)"])
    test(profile+" archive cannot masquerade as TN10",[
        "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Testnet10) else {assert false;return}",
        f"assert verify_archive(seed,.{profile},{src}_header(),{src}_body()) is .Err(.WrongNetwork)",
        f"assert verify_default(seed,{src}_header(),{src}_body(),{src}_hash()) is .Err(.UnsupportedShape)"])
    test(profile+" archive identity is pinned",[
        "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
        f"let h={src}_header()", "h[0]=3",f"assert verify_archive(seed,.{profile},h,{src}_body()) is .Err(.WrongArchiveIdentity)"])
assert len(archives)==3 and sum(x["direct_successor_corroboration"] is not None for x in archives.values())==2

# Explicit synthetic default fixtures, no actual PoW or live acceptance.
def make_default(net,t=None,changes=None,extra_txs=()):
    g=gens[net];raw=he(g["header_preimage"]);time=int.from_bytes(raw[106:114],"little")
    bits=int.from_bytes(raw[114:118],"little")
    tx=default_tx(g["ordinary_subsidy"]) if t is None else t
    txs=[tx]+list(extra_txs)
    parent=g["genesis_hash"]
    h=dict(version=2,parentsByLevel=[[parent]],hashMerkleRoot=body_root(txs).hex(),
      acceptedIdMerkleRoot=g["sequence_seed"]["virtual_seq_commit"],utxoCommitment=g["header_utxo_commitment"],
      timestamp=time+100,bits=bits,nonce=0,daaScore=g["genesis_daa_score"],blueWork=g["virtual_blue_work"],
      blueScore=1,pruningPoint=parent)
    if changes:h.update(changes)
    return h,tx,pack_fixture(h,txs) if not changes or "hashMerkleRoot" not in changes else dict(header=hbytes(h),body=body_bytes(txs),hash=b2(hbytes(h),b"BlockHash"))
def default_rule_subset(net):
    return dict(target_time_per_block=100,daa_sample_rate=40,pmt_sample_rate=100,
         daa_window_size=661,daa_min_size=150,pmt_window_size=27,
         max_coinbase_payload_len=204,max_coinbase_script_len=150,skip_pow_configured=net=="Simnet")
for net in ("Testnet10","Devnet","Simnet"):
    h,t,fixture=make_default(net)
    src="synthetic_"+net;save_fixture(src,fixture)
    rule=default_rule_subset(net)
    m,seq=metadata(gens[net],h,t,fixture["hash"],rule)
    accept(net+" synthetic default shape/subsidy/state subset no PoW claim","ConfiguredDefault",net,src,m,seq,rule)
    test(net+" checked empty state remains immutable through metadata copy",[
       f"let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.{net}) else {{assert false;return}}",
       f"let .Ok(w)=verify_default(seed,{src}_header(),{src}_body(),{src}_hash()) else {{assert false;return}}",
       "let e=evidence(w)","let original=e.child_hash.clone()","e.child_hash[0]=e.child_hash[0]^1",
       "assert evidence(w).child_hash==original","assert evidence(w).child_hash!=e.child_hash"])
test("Mainnet checkpoint without import cannot bootstrap first child",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Mainnet) else {assert false;return}",
    "assert verify_default(seed,[],[],[]) is .Err(.NeedsCheckpointImport)",
    "assert verify_archive(seed,.Goref5000,[],[]) is .Err(.NeedsCheckpointImport)"])
test("wrong expected digest fails even for valid default synthetic structure",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Testnet10) else {assert false;return}",
    "assert verify_default(seed,synthetic_Testnet10_header(),synthetic_Testnet10_body(),Vec.filled(32,0u8)) is .Err(.BadHeaderHash)"])
test("body mismatches actual hash-linked header root",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Testnet10) else {assert false;return}",
    "let b=synthetic_Testnet10_body()","b[b.len()-1]=b[b.len()-1]^1",
    "assert verify_default(seed,synthetic_Testnet10_header(),b,synthetic_Testnet10_hash()) is .Err(.BadBody)"])
test("cannot select default rule through archive selector",[
    "let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else {assert false;return}",
    "assert verify_archive(seed,.ConfiguredDefault,[],[]) is .Err(.WrongArchiveIdentity)"])
g=gens["Testnet10"];base_h,base_t,_=make_default("Testnet10")
sub=g["ordinary_subsidy"]
cases=[
 ("wrong header version",dict(changes={"version":1}),"WrongVersion"),
 ("wrong bits",dict(changes={"bits":base_h["bits"]+1}),"WrongBits"),
 ("wrong DAA increment for excluded genesis",dict(changes={"daaScore":1}),"WrongDaaScore"),
 ("wrong blue score",dict(changes={"blueScore":2}),"WrongBlueScore"),
 ("wrong work",dict(changes={"blueWork":(int(base_h["blueWork"],16)+1).to_bytes(24,"big").hex()}),"WrongBlueWork"),
 ("old timestamp equals genesis PMT",dict(changes={"timestamp":base_h["timestamp"]-100}),"WrongTimestamp"),
 ("wrong pruning point",dict(changes={"pruningPoint":ZERO.hex()}),"WrongPruningPoint"),
 ("wrong sequencing commitment",dict(changes={"acceptedIdMerkleRoot":ZERO.hex()}),"WrongSequenceCommit"),
 ("wrong UTXO commitment",dict(changes={"utxoCommitment":ZERO.hex()}),"WrongUtxoCommitment"),
 ("wrong parent",dict(changes={"parentsByLevel":[["01"*32]]}),"UnsupportedShape"),
 ("extra parent levels not supported",dict(changes={"parentsByLevel":[[g["genesis_hash"]],[g["genesis_hash"]]]}),"UnsupportedShape"),
 ("coinbase version zero not current",dict(t=default_tx(sub,version=0)),"WrongCoinbase"),
 ("coinbase lock time nonzero",dict(t=default_tx(sub,lockTime=1)),"WrongCoinbase"),
 ("coinbase gas nonzero",dict(t=default_tx(sub,gas=1)),"WrongCoinbase"),
 ("coinbase mass commitment nonzero",dict(t=default_tx(sub,storageMass=1)),"WrongCoinbase"),
 ("coinbase reserved subnet incorrect",dict(t=default_tx(sub,subnetworkId=ZERO[:20].hex())),"WrongCoinbase"),
 ("coinbase pays excluded genesis incorrectly",dict(t=default_tx(sub,outputs=[{"value":1,"scriptPublicKey":"000051"}])),"WrongCoinbase"),
 ("coinbase wrong blue payload",dict(t=default_tx(sub,payload=(struct.pack("<QQHB",2,sub,0,0)).hex())),"WrongCoinbasePayload"),
 ("coinbase wrong subsidy",dict(t=default_tx(sub+1)),"WrongSubsidy"),
 ("coinbase malformed payload",dict(t=default_tx(sub,payload="01")),"WrongCoinbasePayload"),
 ("body contains second transaction",dict(extra_txs=[default_tx(sub)]),"BadBody"),
 ("body root supplied wrong",dict(changes={"hashMerkleRoot":ZERO.hex()}),"BadBody"),
]
for i,(name,kw,error) in enumerate(cases):
    h,t,f=make_default("Testnet10",**kw)
    if "hashMerkleRoot" not in kw.get("changes",{}):assert body_root([t]+list(kw.get("extra_txs",())))==he(h["hashMerkleRoot"])
    test(name,["let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Testnet10) else {assert false;return}",
      f"let h:Vec<u8>={lit(f['header'])}",f"let b:Vec<u8>={lit(f['body'])}",
      f"assert verify_default(seed,h,b,{lit(f['hash'])}) is .Err(.{error})"])
result="\n".join(parts)+"\n"
receipt={"upstream":PIN,"sources_sha256":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in FILES},
"verified_genesis_receipt_sha256":hashlib.sha256(genesis_receipt.read_bytes()).hexdigest(),
"prior_blake3_oracle_sha256":hashlib.sha256((HERE.parent/"transaction-codec/fixtures/blake3_fixture.py").read_bytes()).hexdigest(),
"archives":archives,"synthetic_defaults_are_structural_only":True,"test_count":result.count('test "')}
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");args=ap.parse_args()
for name,value in [("first_child_tests.blood",result),("source-receipt.json",json.dumps(receipt,indent=2)+"\n")]:
    path=HERE/name
    if args.check:assert path.read_text()==value,f"diff: {name}"
    else:path.write_text(value)
print("tests",receipt["test_count"],"three actual first children + two actual direct-successor virtual sequence confirmations")
