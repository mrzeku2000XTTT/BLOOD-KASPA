"""Independent offline source header/body hash and reward-state fixtures.

Uses prior synthetic accepted-state fixture bytes with invented outpoints only,
recomputes integer fee expectations, and adds a public archived negative
control. Test-only immutable bytes; never submit or authorize transactions.
"""
from pathlib import Path
import argparse, hashlib, gzip, json, re, struct, sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"transaction-codec"/"fixtures"))
from blake3_fixture import keyed
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
FILES=["consensus/src/pipeline/virtual_processor/utxo_validation.rs","consensus/core/src/acceptance_data.rs","consensus/src/model/stores/ghostdag.rs","consensus/src/processes/coinbase.rs","consensus/core/src/config/params.rs","consensus/core/src/hashing/header.rs","consensus/core/src/hashing/tx.rs","consensus/src/processes/ghostdag/protocol.rs","consensus/src/processes/difficulty.rs"]
c=(ROOT/FILES[3]).read_text()
p=(ROOT/FILES[4]).read_text()
F=15778800-259200
A=int(re.search(r"crescendo_activation: ForkActivation::new\(([\d_]+)\)",p.split("pub const TESTNET_PARAMS")[1])[1])
MONTH=int(re.search(r"const SECONDS_PER_MONTH:\s*u64\s*=\s*(\d+)",c)[1])
TABLE=list(map(int,re.findall(r"\d+",re.search(r"const SUBSIDY_BY_MONTH_TABLE: \[u64; 426\] = \[([^\]]+)\]",c,re.S)[1])))
POV=A+2000
DERIVED_IDS=(bytes([37])*32,bytes([38])*32,bytes([40])*32)
def subsidy(daa):
    if daa<F:return 50000000000
    m=(min(daa,A)-F+max(0,daa-A)//10)//MONTH
    return -(-TABLE[min(m,len(TABLE)-1)]//(1 if daa<A else 10))
def le(n,w=8):return n.to_bytes(w,"little")
def var(n):
    a=bytearray()
    while n>=128:a.append((n&127)|128);n>>=7
    a.append(n);return bytes(a)
def field(i,n):return var(i<<3)+var(n)
def blob(i,b):return var((i<<3)|2)+var(len(b))+b
def vec(b):return le(len(b))+b
def digest(b,domain):return hashlib.blake2b(b,key=domain,digest_size=32).digest()
def merkle(leaves):
    leaves=list(leaves)
    while len(leaves)>1:
        leaves=[digest(leaves[i]+(leaves[i+1] if i+1<len(leaves) else bytes(32)),b"MerkleBranchHash") for i in range(0,len(leaves),2)]
    return leaves[0]
def arr(b):return "["+",".join(map(str,b))+"]"
CB=b"\1"+bytes(19)
def coinbase(blue,daa,script,outs=(),extra=b"",sub=None):
    # Synthetic canonical hash and protobuf body fixture for prior read-only
    # decoder; no signing, mining, wallet or network operations.
    sub=subsidy(daa) if sub is None else sub
    pay=struct.pack("<QQHB",blue,sub,0,len(script))+script+extra
    pre=le(1,2)+le(0)+le(len(outs))
    wire=field(1,1)
    for amount,spk in outs:
        pre+=le(amount)+le(0,2)+vec(spk)+b"\0"
        wire+=blob(3,field(1,amount)+blob(2,blob(1,spk)))
    post=le(0)+CB+le(0)
    full=digest(pre+post+vec(pay)+le(0),b"TransactionHash")
    tid=keyed(keyed(pay,b"PayloadDigest")+keyed(pre+post+vec(b""),b"TransactionRest"),b"TransactionV1Id")
    wire+=blob(5,blob(1,CB))+blob(8,pay)
    return dict(wire=wire,id=tid,full=full,fee=0,payload=pay)
def header(blue,daa,work,root,parents,tag):
    # Immutable synthetic header preimage only, fixed nonce; no PoW search.
    w=work.to_bytes((work.bit_length()+7)//8,"big")
    b=le(2,2)+le(1)+le(len(parents))+b"".join(parents)+root+bytes([tag])*32+bytes([tag+1])*32+le(1700000000000+tag)+le(0x1e7fffff,4)+le(0)+le(daa)+le(blue)+vec(w)+bytes([tag+2])*32
    return b,digest(b,b"BlockHash")
def source(blue,daa,work,txs,parents,tag):
    root=merkle(t["full"] for t in txs)
    raw,id=header(blue,daa,work,root,parents,tag)
    return dict(header=raw,id=id,body=b"".join(blob(1,t["wire"]) for t in txs))
def record(ident,amount,score,index=0,cb=False):
    return dict(id=ident,amount=amount,score=score,index=index,cb=cb)
def record_code(row):
    return f'kaspa.utxostate.Record{{tx_id:{arr(row["id"])},index:{row["index"]},amount:{row["amount"]},script_version:0,script:[81],daa_score:{row["score"]},coinbase:{str(row["cb"]).lower()},covenant_id:.None}}'
prior=json.loads((HERE.parent/"accepted-tx-state/fixtures.json").read_text())
txs={t["name"]:{**t,**{k:bytes.fromhex(t[k]) for k in ("wire","id","full")}} for t in prior}
a,b,seq=(txs[n] for n in ("a","b","seq"))
old=record(DERIVED_IDS[0],1000000,1000,index=256,cb=True)
untouched=record(DERIVED_IDS[1],700000,900)
seq_old=record(DERIVED_IDS[2],1000000,1000)
newa=record(a["id"],900000,POV)
# The earlier independently encoded transactions consume these test-only
# UTXOs and produce 900000,800000,900000 sompi respectively.
assert a["fee"]==old["amount"]-900000 and b["fee"]==newa["amount"]-800000 and seq["fee"]==seq_old["amount"]-900000
p_cb=coinbase(50000,POV-2,b"\x52",[(3000000,b"\x51")],b"P")
r_cb=coinbase(10000,A-20,b"\x53",[],b"R")
b_cb=coinbase(30000,A-1,b"\x54",[],b"B")
x_cb=coinbase(20000,A+2,b"\x55",[],b"X")
parent=source(50000,POV-2,100,[p_cb,a],[bytes([11])*32],20)
red=source(10000,A-20,70,[r_cb,b],[bytes([12])*32],24)
blue=source(30000,A-1,80,[b_cb,a],[bytes([13])*32],28) # tx a not accepted a second time
excluded=source(20000,A+2,90,[x_cb,seq],[bytes([14])*32],32)
members=[parent,red,blue,excluded]
p_sub,r_sub,b_sub,x_sub=map(subsidy,(POV-2,A-20,A-1,A+2))
# Actual derived accepted fee receipt order is CB,a,b,seq; blue a is not
# accepted again. Non-DAA red pays fees only, non-DAA blue entirely omitted.
assert p_sub!=b_sub
out=[(p_sub+a["fee"],b"\x52"),(b_sub,b"\x54"),(b["fee"],b"\x56")]
current_cb=coinbase(50003,POV,b"\x56",out,b"C")
current=source(50003,POV,120,[current_cb],[parent["id"],red["id"],blue["id"],excluded["id"]],40)
wrong_cb=coinbase(50003,POV,b"\x56",[(out[0][0]+1,out[0][1])]+out[1:],b"C")
wrong=source(50003,POV,120,[wrong_cb],[parent["id"]],41)
wrong_script_cb=coinbase(50003,POV,b"\x56",out[:-1]+[(out[-1][0],b"\x57")],b"C")
wrong_script=source(50003,POV,120,[wrong_script_cb],[parent["id"]],42)
wrong_parent=source(50003,POV,120,[current_cb],[red["id"],parent["id"]],43)
bad_blue_score_cb=coinbase(50004,POV,b"\x56",out,b"C")
bad_blue_score=source(50004,POV,121,[bad_blue_score_cb],[parent["id"]],44)
bad_daa_score_cb=coinbase(50003,POV+1,b"\x56",out,b"C")
bad_daa_score=source(50003,POV+1,121,[bad_daa_score_cb],[parent["id"]],45)
bad_meta_cb=coinbase(10000,A-20,b"\x53",[],b"R",sub=r_sub+1)
bad_meta=source(10000,A-20,70,[bad_meta_cb,b],[bytes([12])*32],25)
chained=source(50000,POV-2,100,[p_cb,a,b],[bytes([11])*32],21)
def source_code(s):
    return "BlockSource{block_id:"+arr(s["id"])+",header_preimage:"+arr(s["header"])+",body_wire:"+arr(s["body"])+"}"
def claim(t,inputs):
    return "kaspa.acceptedstate.Accepted{wire:"+arr(t["wire"])+",id:"+arr(t["id"])+",full_hash:"+arr(t["full"])+",inputs:["+",".join(record_code(r) for r in inputs)+"],fee:"+str(t["fee"])+"}"
def slot(i,t,inputs):return "{index:"+str(i)+",tx:"+claim(t,inputs)+"}"
parts=["// Generated reproducible read-only fixture bytes and independent reward/state expectations.\nnamespace kaspa.coinbase_reward_state\n"]
def method(name,typ,expr):parts.append("fn "+name+"()->"+typ+" { "+expr+" }\n")
for name,s in (("parent_source",parent),("red_source",red),("blue_source",blue),("excluded_source",excluded),("current_source",current),("wrong_current",wrong),("wrong_script_current",wrong_script),("wrong_parent_current",wrong_parent),("bad_meta_source",bad_meta),("chained_source",chained),("wrong_blue_score_current",bad_blue_score),("wrong_daa_score_current",bad_daa_score)):
    method(name,"BlockSource",source_code(s))
for name,record0 in (("old_input",old),("untouched_input",untouched),("sequence_input",seq_old)):
    method(name,"kaspa.utxostate.Record",record_code(record0))
for name,i,t,ins in (("p_slot",0,p_cb,[]),("a_slot",1,a,[old]),("b_slot",1,b,[newa]),("seq_slot",1,seq,[seq_old])):
    method(name,"AcceptedSlot","AcceptedSlot"+slot(i,t,ins))
parts.append('''
fn base()->Result<kaspa.utxostate.State,kaspa.utxostate.Error> {
    kaspa.utxostate.from_rows([old_input(),untouched_input(),sequence_input()])
}
fn context()->MergesetContext {
    let p=parent_source()
    let r=red_source()
    let b=blue_source()
    let x=excluded_source()
    MergesetContext{complete_membership:true,selected_parent:copied(p.block_id),ghostdag_blue_score:50003,
        consensus_order:[copied(p.block_id),copied(r.block_id),copied(b.block_id),copied(x.block_id)],
        blue_order:[copied(p.block_id),copied(b.block_id),copied(x.block_id)],red_order:[copied(r.block_id)],
        non_daa:[copied(r.block_id),copied(x.block_id)],
        // Deliberately shuffled context record order.
        members:[MemberContext{source:move x,complete_acceptance:true,accepted_slots:[seq_slot()]},
            MemberContext{source:move b,complete_acceptance:true,accepted_slots:[]},
            MemberContext{source:move p,complete_acceptance:true,accepted_slots:[p_slot(),a_slot()]},
            MemberContext{source:move r,complete_acceptance:true,accepted_slots:[b_slot()]}]}
}
fn replace_member(mut m:MergesetContext,i:u64,new:BlockSource) {
    let original=copied(m.members[i].source.block_id)
    for j in 0..m.consensus_order.len(){if m.consensus_order[j]==original {m.consensus_order[j]=copied(new.block_id)}}
    for j in 0..m.blue_order.len(){if m.blue_order[j]==original {m.blue_order[j]=copied(new.block_id)}}
    for j in 0..m.red_order.len(){if m.red_order[j]==original {m.red_order[j]=copied(new.block_id)}}
    for j in 0..m.non_daa.len(){if m.non_daa[j]==original {m.non_daa[j]=copied(new.block_id)}}
    if m.selected_parent==original {m.selected_parent=copied(new.block_id)}
    m.members[i].source=new.clone()
}
''')
parts.append(f'''
test "linked full accepted replay derives per-member fees and current payouts" {{
    let .Ok(base_state)=base() else {{assert false;return}}
    let m=context()
    let .Ok(receipt)=replay_and_validate(.Testnet10,base_state,current_source(),m) else {{assert false;return}}
    assert receipt.state.total_fees==300000
    assert receipt.state.receipts.len()==4
    assert receipt.ordered_rewards.len()==4
    let want_fees:Vec<u64>=[100000,100000,0,100000]
    let want_subsidy:Vec<u64>=[{p_sub},{r_sub},{b_sub},{x_sub}]
    let want_count:Vec<u64>=[2,1,0,1]
    for i in 0..4 {{
        let r=receipt.ordered_rewards[i]
        assert r.block_id==m.consensus_order[i]
        assert r.total_fees==want_fees[i]
        assert r.subsidy==want_subsidy[i]
        assert r.accepted_count==want_count[i]
        assert r.script==[82u8+i.to_u8()]
        assert r.non_daa==(i==1 || i==3)
    }}
    assert receipt.coinbase.full_hash=={arr(current_cb["full"])}
    assert receipt.coinbase.output_count==3
    assert receipt.coinbase.combined_red_reward==100000
    assert receipt.coinbase.subsidy=={subsidy(POV)}
    assert kaspa.utxostate.count(receipt.state.state)==4
    assert kaspa.utxostate.get(receipt.state.state,{arr(a["id"])},0).is_none()
    assert kaspa.utxostate.get(receipt.state.state,old_input().tx_id,256).is_none()
    let .Some(b)=kaspa.utxostate.get(receipt.state.state,{arr(b["id"])},0) else {{assert false;return}}
    assert b.amount==800000 && b.daa_score=={POV}
    let .Some(s)=kaspa.utxostate.get(receipt.state.state,{arr(seq["id"])},0) else {{assert false;return}}
    assert s.amount==900000 && s.daa_score=={POV}
    let .Some(cb)=kaspa.utxostate.get(receipt.state.state,{arr(p_cb["id"])},0) else {{assert false;return}}
    assert cb.amount==3000000 && cb.coinbase
    let .Ok(undo)=kaspa.utxostate.revert(receipt.state.state,receipt.state.net) else {{assert false;return}}
    assert kaspa.utxostate.equal(undo,base_state)
}}
''')
def neg(name,mutate,err,current_call="current_source()",base_call="base()"):
    lines=[f"let .Ok(s)={base_call} else {{assert false;return}}","let m=context()"]+mutate
    lines += [f"let result=replay_and_validate(.Testnet10,s,{current_call},m)",
              f"assert result is .Err(.{err})","assert kaspa.utxostate.get(s,old_input().tx_id,256).is_some()"]
    parts.append('test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n")
neg("incomplete mergeset",["m.complete_membership=false"],"IncompleteContext")
neg("incomplete source acceptance",["m.members[0].complete_acceptance=false"],"IncompleteContext")
neg("duplicate context identity",["m.members[0]=m.members[1].clone()"],"Membership")
neg("missing member",["m.members.pop()?"],"Membership")
neg("duplicate consensus identity",["m.consensus_order[2]=copied(m.consensus_order[1])"],"Membership")
neg("duplicate non DAA membership",["m.non_daa[1]=copied(m.non_daa[0])"],"Membership")
neg("unknown non DAA member",["m.non_daa[1]=Vec.filled(32,99u8)"],"Membership")
neg("blue and red overlap",["m.red_order[0]=copied(m.blue_order[1])"],"Membership")
neg("selected parent must be first",["let v=copied(m.consensus_order[0])","m.consensus_order[0]=copied(m.consensus_order[1])","m.consensus_order[1]=move v"],"Order")
neg("blue list ordering agrees with full order",["let v=copied(m.blue_order[1])","m.blue_order[1]=copied(m.blue_order[2])","m.blue_order[2]=move v"],"Order")
neg("mergeset tail work order",["let v=copied(m.consensus_order[1])","m.consensus_order[1]=copied(m.consensus_order[2])","m.consensus_order[2]=move v"],"Order")
neg("selected parent cannot omit accepted transaction",["m.members[2].accepted_slots.pop()?"],"AcceptedMissing")
neg("nonselected coinbase slot prohibited",["m.members[3].accepted_slots[0].index=0"],"AcceptedSlot")
neg("wrong accepted slot id",["m.members[3].accepted_slots[0].tx.id[0]=1"],"AcceptedSlot")
neg("wrong accepted slot full hash",["m.members[3].accepted_slots[0].tx.full_hash[0]=1"],"AcceptedSlot")
neg("out of bounds accepted transaction slot",["m.members[3].accepted_slots[0].index=2"],"AcceptedSlot")
neg("duplicate accepted slot",["m.members[3].accepted_slots.push(b_slot())"],"AcceptedSlot")
neg("source header hash mismatch",["m.members[1].source.header_preimage[0]=3"],"BlockHash")
neg("source body hash malformed",["m.members[1].source.body_wire.push(255)"],"BodyHash")
neg("source valid header and body but invalid subsidy",["replace_member(mut m,3,bad_meta_source())"],"SourceSubsidy")
neg("current selected parent not first header parent",[],"CurrentParent",current_call="wrong_parent_current()")
neg("ghostdag blue score differs",["m.ghostdag_blue_score=50004"],"Order")
neg("header and ghostdag agree but parent blue count conflicts",["m.ghostdag_blue_score=50004"],"Order",current_call="wrong_blue_score_current()")
neg("header DAA score disagrees with parent plus eligible count",[],"DaaScore",current_call="wrong_daa_score_current()")
neg("valid member but incorrect DAA exclusion",["m.non_daa[0]=copied(m.blue_order[1])"],"DaaMembership")
# A malformed same-block dependency is rejected even before acceptance replay.
parts.append('''
test "linked body refuses same-block chaining before replay" {
    assert linked(chained_source(),.Testnet10) is .Err(.AcceptedChained)
}
test "trusted fee attestation cannot override actual consumed and produced amounts" {
    let .Ok(s)=base() else {assert false;return}
    let m=context()
    m.members[3].accepted_slots[0].tx.fee=100001
    let .Err(e)=replay_and_validate(.Testnet10,s,current_source(),m) else {assert false;return}
    let .Replay(r)=e else {assert false;return}
    assert r is .FeeMismatch
    assert kaspa.utxostate.get(s,old_input().tx_id,256).is_some()
}
test "accepted entry input mismatch rejects at linked replay" {
    let .Ok(s)=base() else {assert false;return}
    let m=context()
    m.members[3].accepted_slots[0].tx.inputs[0].amount=899999
    let .Err(e)=replay_and_validate(.Testnet10,s,current_source(),m) else {assert false;return}
    let .Replay(r)=e else {assert false;return}
    assert r is .WitnessMismatch
}
test "wrong current payout amount survives hash checks but rejects derived rewards" {
    let .Ok(s)=base() else {assert false;return}
    let .Err(e)=replay_and_validate(.Testnet10,s,wrong_current(),context()) else {assert false;return}
    let .CurrentCoinbase(r)=e else {assert false;return}
    let .WrongOutputValue(i)=r else {assert false;return}
    assert i==0
    assert kaspa.utxostate.get(s,old_input().tx_id,256).is_some()
}
test "wrong current aggregated red script with independently matching hash rejects" {
    let .Ok(s)=base() else {assert false;return}
    let .Err(e)=replay_and_validate(.Testnet10,s,wrong_script_current(),context()) else {assert false;return}
    let .CurrentCoinbase(r)=e else {assert false;return}
    let .WrongOutputScript(i)=r else {assert false;return}
    assert i==2
}
''')
# Public actual archived custom 1-BPS body/header, not a default-network
# acceptance-state fixture; no inferred UTXO inputs or acceptance witnesses.
archive_path=ROOT/"testing/integration/testdata/dags_for_json_tests/goref-notx-5000-blocks/blocks.json.gz"
with gzip.open(archive_path,"rt") as f:
    cfg=json.loads(next(f));next(f);d=json.loads(next(f))
assert cfg["blockrate"]["target_time_per_block"]==1000 and cfg["deflationary_phase_daa_score"]==0
h=d["header"];t=d["transactions"][0];assert t["version"]==1 and not t["inputs"] and not t["outputs"]
pay=bytes.fromhex(t["payload"])
full=digest(le(1,2)+le(0)+le(0)+le(0)+CB+le(0)+vec(pay)+le(0),b"TransactionHash")
assert full.hex()==h["hashMerkleRoot"]
raw=le(h["version"],2)+le(len(h["parentsByLevel"]))
for lev in h["parentsByLevel"]:raw+=le(len(lev))+b"".join(bytes.fromhex(x) for x in lev)
raw+=b"".join(bytes.fromhex(h[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
raw+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
raw+=vec(bytes.fromhex(h["blueWork"]).lstrip(b"\0"))+bytes.fromhex(h["pruningPoint"])
assert digest(raw,b"BlockHash").hex()==h["hash"]
public=dict(header=raw,id=bytes.fromhex(h["hash"]),body=blob(1,field(1,1)+blob(5,blob(1,CB))+blob(8,pay)))
method("archived_source","BlockSource",source_code(public))
parts.append('''
test "real public archived source hash body and coinbase parse linked but default subsidy differs" {
    let .Ok(l)=linked(archived_source(),.Testnet10) else {assert false;return}
    assert l.header.daa_score==0 && l.header.blue_score==1
    assert l.body.transactions.len()==1
    assert check_coinbase_payload(.Testnet10,l) is .Err(.SourceSubsidy)
}
''')
result="\n".join(parts)+"\n"
receipt={"upstream":PIN,"sources_sha256":{path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in FILES},
         "previous_synthetic_fixture_sha256":hashlib.sha256((HERE.parent/"accepted-tx-state/fixtures.json").read_bytes()).hexdigest(),
         "public_custom_archive":{"file":str(archive_path.relative_to(ROOT)),"sha256":hashlib.sha256(archive_path.read_bytes()).hexdigest(),"row":1,"header_hash":h["hash"],"coinbase_full_hash":full.hex(),"target_time_ms":1000},
         "synthetic":{"ordered_block_ids":[s["id"].hex() for s in members],"current_hash":current["id"].hex(),"current_coinbase_full_hash":current_cb["full"].hex(),"reward_fees":[100000,100000,0,100000],"source_subsidies":[p_sub,r_sub,b_sub,x_sub],"current_outputs":[v for v,_ in out],"total_accepted_fee":300000,"POV_DAA":POV},"test_count":result.count('test "')}
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");args=ap.parse_args()
for name,data in (("reward_state_tests.blood",result),("source-receipt.json",json.dumps(receipt,indent=2)+"\n")):
    path=HERE/name
    if args.check:assert path.read_text()==data,f"diff: {name}"
    else:path.write_text(data)
print("tests",receipt["test_count"],"full source header and body linkage, synthetic + one public archive")
