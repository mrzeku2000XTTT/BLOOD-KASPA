"""Independent synthetic hash-preimage fixtures and archived public source-body controls.

No transaction wire serializer, SDK, network, node, keys or signing.
"""
from pathlib import Path
import argparse, gzip, hashlib, json, random, re, struct
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
FILES=[
 "consensus/core/src/hashing/tx.rs","consensus/core/src/config/params.rs",
 "consensus/core/src/config/bps.rs","consensus/core/src/constants.rs",
 "consensus/src/processes/coinbase.rs","consensus/src/pipeline/virtual_processor/utxo_validation.rs",
 "consensus/src/pipeline/body_processor/body_validation_in_context.rs",
 "consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs",
 "consensus/core/src/subnets.rs","crypto/hashes/src/hashers.rs",
]
source={x:(ROOT/x).read_text() for x in FILES}
coinbase=source[FILES[4]]
params=source[FILES[1]]
const=source[FILES[3]]
MAX=2**64-1
SOMPI=int(re.search(r"SOMPI_PER_KASPA:\s*u64\s*=\s*([\d_]+)",const)[1])
SUPPLY=int(re.search(r"MAX_SOMPI:\s*u64\s*=\s*([\d_]+)\s*\*",const)[1])*SOMPI
VERSION=int(re.search(r"TX_VERSION_TOCCATA:\s*u16\s*=\s*(\d+)",const)[1])
K=int(re.search(r"\b10\s*=>\s*(\d+)",source[FILES[2]])[1]);COUNT=K+2
assert "self.ghostdag_k as u64 + 2" in source[FILES[7]]
MAX_PAYLOAD=int(re.search(r"max_coinbase_payload_len:\s*(\d+),",params)[1])
MAX_SCRIPT=int(re.search(r"coinbase_payload_script_public_key_max_len:\s*(\d+),",params)[1])
HASH_DOMAIN=re.search(r'struct TransactionHash\s*=>\s*b"([^"]+)"',source[FILES[-1]])[1].encode()
assert VERSION==1 and COUNT==126 and MAX_PAYLOAD==204 and MAX_SCRIPT==150
CB=bytes([1])+bytes(19)
MONTH=int(re.search(r"const SECONDS_PER_MONTH:\s*u64\s*=\s*(\d+)",coinbase)[1])
TABLE=list(map(int,re.findall(r"\d+",re.search(r"const SUBSIDY_BY_MONTH_TABLE: \[u64; 426\] = \[([^\]]+)\]",coinbase,re.S)[1])))
F=15778800-259200
BASE=50000000000
A={n:int(re.search(r"crescendo_activation:\s*ForkActivation::new\(([\d_]+)\)",re.search(rf"pub const {s}_PARAMS:\s*Params\s*=\s*Params\s*\{{(.*?)\n\}};",params,re.S)[1])[1]) for n,s in (("Mainnet","MAINNET"),("Testnet10","TESTNET"))}
def subsidy(net,daa):
    if daa<F:return BASE
    fork=A[net]
    month=(max(0,min(daa,fork)-F)+max(0,daa-fork)//10)//MONTH
    return -(-TABLE[min(month,len(TABLE)-1)]//(1 if daa<fork else 10))
def digest(raw):return hashlib.blake2b(raw,key=HASH_DOMAIN,digest_size=32).digest()
def q(n):return struct.pack("<Q",n)
def var(b):return q(len(b))+bytes(b)
def payload(blue,sub,ver=0,script=(1,),extra=(7,8)):
    return struct.pack("<QQHB",blue,sub,ver,len(script))+bytes(script)+bytes(extra)
def preimage(pay,outputs=(),v=VERSION,lock=0,subnet=CB,gas=0,mass=0,ni=0,no=None,tail=b""):
    # Canonical HASH PREIMAGE fixture only, no transaction serialization.
    b=struct.pack("<HQ",v,ni)+q(len(outputs) if no is None else no)
    for value,script_version,script,*covenant in outputs:
        b+=struct.pack("<QH",value,script_version)+var(script)
        if v>=1:b+=bytes([covenant[0] if covenant else 0])
    b+=q(lock)+bytes(subnet)+q(gas)+var(pay)
    if v>=1 or mass:b+=q(mass)
    return b+tail
def ids(i):return i.to_bytes(8,"little")+bytes(24)
def lit(v):
    if type(v) is bool:return str(v).lower()
    if isinstance(v,(tuple,list,bytes)):return "["+",".join(lit(x) for x in v)+"]"
    return str(v)
# Blue witness tuple (identity, subsidy, fees, non-DAA, script_version, script).
# Red tuple (identity, subsidy, fees, non-DAA); scripts ignored by reference.
def expected(blues,reds,miner_version,miner_script):
    out=[(s+f,v,sc) for i,s,f,non,v,sc in blues if not non and s+f]
    red=sum(f if non else s+f for i,s,f,non in reds)
    if red:out.append((red,miner_version,miner_script))
    return out,red

parts=['''// Generated independent Python hash-preimage fixtures; actual public archived controls.
namespace kaspa.coinbase_context

fn reward(id:u64,sub:u64,fees:u64,non:bool)->kaspa.coinbase_reward.RewardRecord {
    let h:Vec<u8>=Vec.filled(32,0u8)
    for i in 0..8 {h[i]=((id>>(8*i))&255).to_u8()}
    kaspa.coinbase_reward.RewardRecord{block_id:move h,subsidy:sub,total_fees:fees,non_daa:non}
}
fn blue(id:u64,sub:u64,fees:u64,non:bool,version:u16,script:Vec<u8>)->BlueWitness {
    BlueWitness{reward:reward(id,sub,fees,non),script_version:version,script_public_key:copy_bytes(script)}
}
''']
stats={"accepted":0,"rejected":0,"archived_public":0,"public_payload_synthetic_context":0}
def fixture(name,raw,net="Testnet10",daa=A["Testnet10"],blue_score=321,blues=(),reds=(),red=0,outputs=0,
            reject=None,ctx_hash=None,complete=True,ghostdag=None):
    h=digest(raw)
    expected_hash=ctx_hash if ctx_hash is not None else h
    bs="["+",".join("blue("+",".join(lit(x) for x in row)+")" for row in blues)+"]"
    rs="["+",".join("reward("+",".join(lit(x) for x in row)+")" for row in reds)+"]"
    lines=[f"let raw:Vec<u8>={lit(raw)}",f"let h:Vec<u8>={lit(expected_hash)}",
           f"let b:Vec<BlueWitness>={bs}",f"let r:Vec<kaspa.coinbase_reward.RewardRecord>={rs}",
           f"let ctx=TrustedContext{{complete_reward_context:{lit(complete)},header_blue_score:{blue_score},ghostdag_blue_score:{blue_score if ghostdag is None else ghostdag},daa_score:{daa},expected_full_hash:move h}}",
           f"let result=validate(.{net},raw,ctx,b,r)"]
    if reject is None:
        stats["accepted"]+=1
        lines+=["let .Accepted(x)=result else {assert false;return}",f"assert x.full_hash=={lit(h)}",
                f"assert x.blue_score=={blue_score}",f"assert x.subsidy=={subsidy(net,daa)}",
                f"assert x.output_count=={outputs}",f"assert x.combined_red_reward=={red}",f"assert x.has_red_reward=={lit(red>0)}"]
    else:
        stats["rejected"]+=1
        lines+=["let .Rejected(e)=result else {assert false;return}"]
        if isinstance(reject,tuple):
            kind,val=reject
            lines += [f"let .{kind}(x)=e else {{assert false;return}}",f"assert x=={val}" if isinstance(val,int) else f"assert x is .{val}"]
        else:lines +=[f"assert e is .{reject}"]
    parts.append('test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n")

def positive(name,net,daa,blues,reds,miner_version=0,miner_script=(1,2),extra=(3,4),blue_score=321,pay=None):
    out,red=expected(blues,reds,miner_version,miner_script)
    pay=payload(blue_score,subsidy(net,daa),miner_version,miner_script,extra) if pay is None else pay
    fixture(name,preimage(pay,out),net,daa,blue_score,blues,reds,red,len(out))
    return out,pay

for net in ("Mainnet","Testnet10"):
    for daa in (0,F-1,F,F+1,A[net]-1,A[net],A[net]+1,MAX):
        positive(f"{net} exact subsidy context {daa}",net,daa,[],[])
blues=[(9,3,4,False,0,(11,12)),(4,5,6,True,0,(2,)),(3,0,0,False,9,(3,)),
       (7,0,10,False,1,(7,)),(8,5,0,False,0,(8,9))]
reds=[(31,10,5,False),(32,7,2,True),(33,0,0,False),(34,0,4,True)]
net="Testnet10";daa=A[net];pay=payload(321,subsidy(net,daa),42,(99,98),(0,2,3))
out,red=expected(blues,reds,42,(99,98))
raw=preimage(pay,out)
fixture("mixed rewards source order red fees and payload miner",raw,blues=blues,reds=reds,red=red,outputs=len(out))
positive("all excluded or zero blue red outputs omitted",net,daa,[(1,33,4,True,0,(1,)),(2,0,0,False,0,(2,))],[(3,4,0,True)])
positive("red fees only with no eligible subsidy",net,daa,[],[(1,123456,8,True)],miner_version=65535,miner_script=())
positive("maximum valid script and payload length",net,daa,[(1,1,2,False,65535,tuple(range(150)))],[(2,2,0,False)],miner_version=0,miner_script=tuple(range(150)),extra=tuple(range(35)))
positive("maximum K+2 outputs",net,daa,[(i+1,10,3,False,0,(i,)) for i in range(125)],[(180,20,3,False)])
positive("reward amount max sompi inclusive",net,daa,[(1,SUPPLY,0,False,0,(0,))],[])
positive("aggregate max sompi inclusive",net,daa,[(1,SUPPLY-15,0,False,0,(1,))],[(2,10,5,False)])
rng=random.Random(41)
for i in range(14):
    b=[(x+1,rng.randrange(500000),rng.randrange(20),bool(rng.randrange(2)),rng.randrange(65536),tuple(rng.randrange(256) for _ in range(rng.randrange(0,12)))) for x in range(i*3)]
    r=[(1000+x,rng.randrange(450000),rng.randrange(20),bool(rng.randrange(2))) for x in range(i*2)]
    positive(f"synthetic independent accounting {i}",net,daa,b,r)
# Public actual payload but *synthetic* current-version surrounding preimage
# and chosen historical DAA parameter, not a sourced historical block.
real_pay=bytes.fromhex(re.search(r'let payload_hex\s*=\s*"([0-9a-f]+)"',coinbase)[1])
rblue,rsub,rver,rlen=struct.unpack_from("<QQHB",real_pay)
month=TABLE.index(rsub)
rdaa=F+month*MONTH
assert subsidy("Mainnet",rdaa)==rsub
positive("public mainnet payload in synthetic v1 context","Mainnet",rdaa,[],[(1,5,1,False)],rver,tuple(real_pay[19:19+rlen]),blue_score=rblue,pay=real_pay)
stats["public_payload_synthetic_context"]+=1

def bad(name,raw=raw,reject="Malformed",**kw):
    settings=dict(blues=blues,reds=reds)
    settings.update(kw)
    fixture(name,raw,reject=reject,**settings)
bad("expected hash mismatch",reject="FullHashMismatch",ctx_hash=bytes(32))
bad("expected hash wrong length",reject="FullHashMismatch",ctx_hash=bytes(31))
bad("incomplete reward context",reject="MissingTrustedContext",complete=False)
bad("header ghostdag score disagree",reject="HeaderGhostdagDisagree",ghostdag=320)
bad("valid hash but wrong blue score",preimage(payload(322,subsidy(net,daa),42,(99,98)),out),reject="WrongBlueScore")
bad("valid hash but wrong current subsidy",preimage(payload(321,subsidy(net,daa)+1,42,(99,98)),out),reject="WrongSubsidy")
bad("wrong amount before red",preimage(pay,[(out[0][0]+1,*out[0][1:])]+out[1:]),reject=("WrongOutputValue",0))
bad("swap blue order even with valid hash",preimage(pay,[out[1],out[0]]+out[2:]),reject=("WrongOutputValue",0))
bad("wrong blue script version",preimage(pay,[(out[0][0],1,out[0][2])]+out[1:]),reject=("WrongOutputScriptVersion",0))
bad("wrong blue script bytes",preimage(pay,[(out[0][0],0,(9,9))]+out[1:]),reject=("WrongOutputScript",0))
bad("omit non-DAA red fees",preimage(pay,out[:-1]+[(out[-1][0]-2,*out[-1][1:])]),reject=("WrongOutputValue",len(out)-1))
bad("wrong red recipient script bytes",preimage(pay,out[:-1]+[(out[-1][0],42,(1,))]),reject=("WrongOutputScript",len(out)-1))
bad("wrong red recipient version",preimage(pay,out[:-1]+[(out[-1][0],43,out[-1][2])]),reject=("WrongOutputScriptVersion",len(out)-1))
bad("missing red output",preimage(pay,out[:-1]),reject="WrongOutputCount")
bad("extra output",preimage(pay,out+[(1,0,(2,))]),reject="WrongOutputCount")
bad("duplicate trusted witness",reject="InvalidRewardContext",blues=blues+[blues[0]])
bad("duplicate witness across reds and blues",reject="InvalidRewardContext",reds=reds+[(4,1,0,False)])
bad("blue amount overflow",reject="InvalidRewardContext",blues=[(77,MAX,1,False,0,(1,))])
bad("red amount overflow",reject="InvalidRewardContext",reds=[(77,MAX,1,False)])
bad("red aggregate overflow",reject="InvalidRewardContext",reds=[(77,MAX,0,False),(78,1,1,True)])
bad("witness count over mergeset limit",reject="InvalidRewardContext",blues=[(i+1000,1,0,False,0,(1,)) for i in range(249)],reds=[])
# Independent malformed hash-preimage controls, all rehashed except explicitly
# named mismatch tests; no result can be accepted by a claimed old digest.
for name,sample,reject in [
    ("unknown version 2",preimage(pay,out,v=2),"UnsupportedVersion"),
    ("old version 0 excluded",preimage(pay,out,v=0),"UnsupportedVersion"),
    ("nonzero input count",preimage(pay,out,ni=1),"NonzeroInputCount"),
    ("excess K+3 output count",preimage(pay,[(1,0,(1,))]*127),"TooManyOutputs"),
    ("oversized script",preimage(pay,[(1,0,tuple(range(151)))]),("OutputScriptTooLong",0)),
    ("output covenant",preimage(pay,[(1,0,(1,),1)]),("OutputHasCovenant",0)),
    ("output invalid boolean flag",preimage(pay,[(1,0,(1,),2)]),("OutputHasCovenant",0)),
    ("zero output value",preimage(pay,[(0,0,(1,))]),("OutputValueRange",0)),
    ("output above max sompi",preimage(pay,[(SUPPLY+1,0,(1,))]),("OutputValueRange",0)),
    ("aggregate above max sompi",preimage(pay,[(SUPPLY,0,(1,)),(1,0,(1,))]),"TotalOutputValueRange"),
    ("nonzero lock",preimage(pay,out,lock=1),"NonzeroLockTime"),
    ("native subnetwork",preimage(pay,out,subnet=bytes(20)),"NotCoinbaseSubnetwork"),
    ("lane subnetwork",preimage(pay,out,subnet=bytes([1,1,0,0])+bytes(16)),"NotCoinbaseSubnetwork"),
    ("nonzero gas",preimage(pay,out,gas=1),"NonzeroGas"),
    ("nonzero mass",preimage(pay,out,mass=1),"NonzeroStorageMass"),
    ("missing v1 mass",raw[:-8],"Malformed"),
    ("trailing byte",raw+b"\0","Malformed"),
    ("payload length under min",preimage(bytes(18),out),("PayloadInvalid","BelowMinimum")),
    ("payload length above max",preimage(bytes(205),out),("PayloadInvalid","AboveMaximum")),
    ("payload script length above max",preimage(bytes(18)+b"\x97",out),("PayloadInvalid","ScriptAboveMaximum")),
    ("payload script truncated",preimage(bytes(18)+b"\x01",out),("PayloadInvalid","TruncatedScript")),
]:
    bad(name,sample,reject=reject)

# Exhaustive prefix truncation test over a single mixed fixture. It bypasses
# digest comparison to exercise all parser truncation boundaries directly.
parts.append('test "every strict prefix truncation rejected by canonical parser" {\n'
    f"    let raw:Vec<u8>={lit(raw)}\n"
    "    let prefix:Vec<u8>=[]\n"
    "    for b in raw {\n"
    "        assert parse(.Testnet10,prefix) is .Rejected\n"
    "        prefix.push(b)\n"
    "    }\n}\n")
stats["prefix_truncations"]=len(raw)

archives={}
for f in sorted((ROOT/"testing/integration/testdata/dags_for_json_tests").glob("*/blocks.json.gz")):
    with gzip.open(f,"rt") as inp:
        conf=json.loads(next(inp));next(inp)
        assert conf["blockrate"]["target_time_per_block"]==1000 and conf["deflationary_phase_daa_score"]==0 and conf["crescendo_activation"]==0
        selected=[]
        for row,line in enumerate(inp,1):
            d=json.loads(line)
            if row==1 or (len(d["transactions"])==1 and d["transactions"][0]["outputs"]):
                selected.append((row,d))
            if len(selected)==2:break
    archive_rows=[]
    for row,line in selected:
        assert len(line["transactions"])==1
        tx=line["transactions"][0]
        assert tx["version"]==1 and len(tx["inputs"])==0 and bytes.fromhex(tx["subnetworkId"])==CB
        outs=[]
        for o in tx["outputs"]:
            assert o.get("covenant") is None
            spk=bytes.fromhex(o["scriptPublicKey"])
            outs.append((o["value"],int.from_bytes(spk[:2],"little"),spk[2:]))
        archived=preimage(bytes.fromhex(tx["payload"]),outs,v=1,lock=tx["lockTime"],subnet=CB,gas=tx["gas"],mass=tx.get("storageMass",0))
        h=bytes.fromhex(line["header"]["hashMerkleRoot"])
        assert digest(archived)==h
        blue,sub,version,script_len=struct.unpack_from("<QQHB",bytes.fromhex(tx["payload"]))
        daa0=line["header"]["daaScore"]
        assert blue==line["header"]["blueScore"] and sub!=subsidy("Mainnet",daa0)
        # The public corpus uses custom 1 BPS parameters. Parse/digest as
        # recorded and reject trying to validate under default mainnet.
        # Do not infer or replace its actual historical consensus context.
        checks=[
            f"let raw:Vec<u8>={lit(archived)}",f"assert full_hash(raw)=={lit(h)}",
            "let .Parsed(parsed)=parse(.Mainnet,raw) else {assert false;return}",
            f"assert parsed.payload.blue_score=={blue}",f"assert parsed.payload.subsidy=={sub}",
            f"assert parsed.outputs.len()=={len(outs)}",
        ]
        for i,(value,ver,script) in enumerate(outs):
            checks.extend([f"assert parsed.outputs[{i}].value=={value}",f"assert parsed.outputs[{i}].version=={ver}",
                           f"assert parsed.outputs[{i}].script=={lit(script)}"])
        checks.extend([
            f"let ctx=TrustedContext{{complete_reward_context:true,header_blue_score:{blue},ghostdag_blue_score:{blue},daa_score:{daa0},expected_full_hash:{lit(h)}}}",
            "let .Rejected(e)=validate(.Mainnet,raw,ctx,[],[]) else {assert false;return}",
            "assert e is .WrongSubsidy"])
        name=f.parent.name
        parts.append('test "archived public '+name+' row '+str(row)+'" {\n'+"\n".join("    "+x for x in checks)+"\n}\n")
        stats["archived_public"]+=1
        archive_rows.append({"row":row,"coinbase_full_hash":h.hex(),"header_daa_score":daa0,"header_blue_score":blue,"output_count":len(outs),"payload_subsidy":sub,"default_mainnet_subsidy":subsidy("Mainnet",daa0)})
    archives[str(f.relative_to(ROOT))]={"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"override_target_time_ms":conf["blockrate"]["target_time_per_block"],"override_deflation_daa":conf["deflationary_phase_daa_score"],"override_crescendo_activation":conf["crescendo_activation"],"rows":archive_rows}

parts.append('''test "malformed reward identity rejected" {
    let b:Vec<BlueWitness>=[BlueWitness{reward:kaspa.coinbase_reward.RewardRecord{block_id:[],subsidy:1,total_fees:2,non_daa:false},script_version:0,script_public_key:[1]}]
'''+f"    let raw:Vec<u8>={lit(raw)}\n"+
  f"    let ctx=TrustedContext{{complete_reward_context:true,header_blue_score:321,ghostdag_blue_score:321,daa_score:{daa},expected_full_hash:{lit(digest(raw))}}}\n"+
  '''    let .Rejected(e)=validate(.Testnet10,raw,ctx,b,[]) else {assert false;return}
    assert e is .InvalidRewardContext
}
''')
stats["rejected"]+=1

result="\n".join(parts)
copies={}
for file in ("coinbase.blood","subsidies.blood","params.blood","genesis.blood"):
    copies[file]=hashlib.sha256((HERE.parent/"coinbase-reward"/file).read_bytes()).hexdigest()
    assert copies[file]==hashlib.sha256((HERE/file).read_bytes()).hexdigest()
receipt=json.dumps({"upstream":PIN,"sources_sha256":{x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in FILES},"archive_controls":archives,"copied_dependencies_sha256":copies,"cases":stats},indent=2)+"\n"
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");args=ap.parse_args()
for name,val in (("context_tests.blood",result),("source-receipt.json",receipt)):
    path=HERE/name
    if args.check:assert path.read_text()==val,f"diff: {path}"
    else:path.write_text(val)
print("tests",result.count('test "'),stats)
