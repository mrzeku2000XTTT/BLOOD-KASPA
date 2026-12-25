"""Independent subsidy boundary, payload struct packing and reward oracle.

Reads bundled pinned Rust data; does not compile/execute Rust or contact a node.
"""
from pathlib import Path
import argparse, collections, hashlib, json, random, re, struct

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FILES=[
    "consensus/src/processes/coinbase.rs",
    "consensus/core/src/config/params.rs",
    "consensus/core/src/config/bps.rs",
    "consensus/core/src/config/genesis.rs",
    "consensus/src/pipeline/body_processor/body_validation_in_context.rs",
]
MAX=2**64-1
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
def plain(path):
    return re.sub(r"//[^\n]*","",re.sub(r"/\*.*?\*/","",(ROOT/path).read_text(),flags=re.S))
c,p,b,g,ctx=map(plain,FILES)
TABLE=[int(x) for x in re.search(r"const SUBSIDY_BY_MONTH_TABLE:\s*\[u64;\s*426\]\s*=\s*\[([^\]]+)\]",c,re.S)[1].split(",") if x.strip()]
assert len(TABLE)==426 and TABLE[0]==44000000000 and TABLE[-1]==0
SECONDS=int(re.search(r"const SECONDS_PER_MONTH:\s*u64\s*=\s*(\d+);",c)[1])
assert SECONDS==2629800
def intval(x):return int(x.strip().replace("_",""),0)
def deflation_literal(raw):
    if "-" in raw:
        x,y=raw.split("-")
        return intval(x)-intval(y)
    return intval(raw)
def parse_rate(s):
    return intval(re.search(r"BlockrateParams::new::<(\d+)>",s)[1])
profiles={}
for net,src,genesis_src in [("Mainnet","MAINNET","GENESIS"),("Testnet10","TESTNET","TESTNET_GENESIS"),("Devnet","DEVNET","DEVNET_GENESIS"),("Simnet","SIMNET","SIMNET_GENESIS")]:
    s=re.search(rf"pub const {src}_PARAMS:\s*Params\s*=\s*Params\s*\{{(.*?)\n\}};",p,re.S)[1]
    def val(name):return re.search(rf"\b{name}:\s*([^,\n]+)",s)[1].strip()
    bps=parse_rate(s)
    pre=val("pre_crescendo_target_time_per_block")
    pre_bps=bps if pre=="TenBps::target_time_per_block()" else 1000//intval(pre)
    a=val("crescendo_activation")
    activation=0 if a=="ForkActivation::always()" else intval(re.search(r"ForkActivation::new\(([^)]+)\)",a)[1])
    f=val("deflationary_phase_daa_score")
    if f=="TenBps::deflationary_phase_daa_score()":
        f=bps*deflation_literal(re.search(r"pub const fn deflationary_phase_daa_score\(\) -> u64\s*\{\s*BPS\s*\*\s*\(([^)]+)\)",b)[1])
    else:f=deflation_literal(f)
    x=val("pre_deflationary_phase_base_subsidy")
    if x=="TenBps::pre_deflationary_phase_base_subsidy()":
        x=intval(re.search(r"pub const fn pre_deflationary_phase_base_subsidy\(\) -> u64\s*\{\s*(\d+)\s*/\s*BPS",b)[1])//bps
    else:x=intval(x)
    gs=re.search(rf"pub const {genesis_src}:\s*GenesisBlock\s*=\s*GenesisBlock\s*\{{(.*?)\n\}};",g,re.S)[1]
    payload=bytes(intval(y) for y in re.search(r"coinbase_payload:\s*&\[([^\]]+)\]",gs,re.S)[1].split(",") if y.strip())
    profiles[net]=(f,x,activation,pre_bps,bps,payload, intval(val("max_coinbase_payload_len")),intval(val("coinbase_payload_script_public_key_max_len")))

def elapsed(net,daa):
    f,_,a,pre,post,*_=profiles[net]
    if daa<f:return None
    # Count disjoint intervals in each rate era, independently flooring
    # each interval as the consensus rules specify.
    old=max(0,min(daa,a)-f)//pre
    new=max(0,daa-max(f,a))//post
    return (old+new)//SECONDS
def reward(net,daa):
    f,base,a,pre,post,*_=profiles[net]
    month=elapsed(net,daa)
    if month is None:return base
    raw=TABLE[min(len(TABLE)-1,month)]
    rate=pre if daa<a else post
    return -(-raw//rate)

def first_daa(net,m):
    f,_,a,pre,post,*_=profiles[net]
    old_seconds=max(0,a-f)//pre
    seconds=m*SECONDS
    if a>f and seconds<=old_seconds:return f+seconds*pre
    return max(a,f)+(seconds-old_seconds)*post

def literal(v):
    if v is None:return ".None"
    if type(v) is bool:return str(v).lower()
    if isinstance(v,(list,bytes,tuple)):return "["+",".join(literal(x) for x in v)+"]"
    return str(v)
def test(name,lines):
    parts.append('test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n")
parts=["// Generated pinned source and independent Python arithmetic/struct parity fixtures.\nnamespace kaspa.coinbase_reward\n"]
subsidy_count=0
for net,profile in profiles.items():
    f,base,a,pre,post,*_=profile
    cases={0,1,2,MAX,MAX-1,f,a,max(0,f-1),f+1,max(0,a-1),a+1,a+9,a+10,a+11}
    for month in range(427):
        daa=first_daa(net,month)
        assert elapsed(net,daa)==month, (net,month,daa,elapsed(net,daa))
        if daa>f:assert elapsed(net,daa-1)==month-1
        cases.update((max(0,daa-1),daa,daa+1))
    rng=random.Random(17)
    for _ in range(24):cases.add(rng.randrange(MAX+1))
    all_cases=sorted(cases)
    subsidy_count+=len(all_cases)
    for i in range(0,len(all_cases),64):
        subset=all_cases[i:i+64]
        values=[reward(net,d) for d in subset]
        months=[elapsed(net,d) for d in subset]
        valid=[m is not None for m in months]
        test(f"{net} subsidy boundary batch {i//64}",[
            f"let s=schedule(.{net})",
            f"let scores:Vec<u64>={literal(subset)}",
            f"let values:Vec<u64>={literal(values)}",
            f"let deflated:Vec<bool>={literal(valid)}",
            f"let months:Vec<u64>={literal([x if x is not None else 0 for x in months])}",
            "for j in 0..scores.len() {",
            "    assert subsidy_at(s,scores[j])==values[j]",
            "    let m=subsidy_month(s,scores[j])",
            "    if deflated[j] {",
            "        let .Some(v)=m else {assert false;return}",
            "        assert v==months[j]",
            "    } else {assert m is .None}",
            "}"
        ])
test("all 426 raw 1 BPS table entries",["let t=subsidy_table()",f"let expected:Vec<u64>={literal(TABLE)}","assert t==expected"])

def serialize(blue,subsidy,version,script,extra):
    return struct.pack("<QQHB",blue,subsidy,version,len(script))+bytes(script)+bytes(extra)
def decode(data,net):
    *_,max_len,max_script=profiles[net]
    if len(data)<19:return "BelowMinimum"
    if len(data)>max_len:return "AboveMaximum"
    blue,sub,v,n=struct.unpack_from("<QQHB",data)
    if n>max_script:return "ScriptAboveMaximum"
    if len(data)<19+n:return "TruncatedScript"
    return blue,sub,v,list(data[19:19+n]),list(data[19+n:])
def payload_cases(name,net,data):
    d=decode(data,net)
    assert not isinstance(d,str)
    blue,sub,v,script,extra=d
    test(name,[f"let wire:Vec<u8>={literal(data)}",f"let .Valid(p)=deserialize_payload(.{net},wire) else {{assert false;return}}",
        f"assert p.blue_score=={blue}",f"assert p.subsidy=={sub}",f"assert p.script_version=={v}",
        f"assert p.script_public_key=={literal(script)}",f"assert p.extra_data=={literal(extra)}",
        f"let .Some(encoded)=serialize_payload(.{net},p) else {{assert false;return}}","assert encoded==wire"])
for net,profile in profiles.items():payload_cases(net+" genesis public payload",net,profile[5])
payload_hex=re.search(r'let payload_hex\s*=\s*"([0-9a-f]+)"',c,re.S)[1]
payload_cases("upstream actual mainnet payload","Mainnet",bytes.fromhex(payload_hex))
payload_cases("upstream serialization fixture","Mainnet",serialize(56,44000000000,0,[33,255],[2,3]))
payload_cases("zero fields no script","Mainnet",serialize(0,0,65535,[],[]))
payload_cases("u64 and u16 extremes exactly maximum script","Testnet10",serialize(MAX,MAX,65535,list(range(150)),list(range(35))))
payload_cases("max payload zero script","Testnet10",serialize(1,2,42,[],list(range(185))))
rng=random.Random(875)
for i in range(18):
    sl=rng.randrange(151)
    el=rng.randrange(186-sl)
    payload_cases(f"independent packed payload {i}","Mainnet" if i%2 else "Testnet10",
        serialize(rng.randrange(MAX+1),rng.randrange(MAX+1),rng.randrange(65536),[rng.randrange(256) for _ in range(sl)],[rng.randrange(256) for _ in range(el)]))
for name,data in [("empty",b""),("18 bytes",bytes(18)),("205 bytes",bytes(205)),
                 ("script151 no actual script",bytes(18)+b"\x97"),
                 ("script150 with 149 bytes",bytes(18)+b"\x96"+bytes(149)),
                 ("one missing script byte",bytes(18)+b"\x01"),
                 ("too long precedes script cap",bytes(18)+b"\xff"+bytes(186))]:
    typ=decode(data,"Mainnet")
    assert isinstance(typ,str)
    test("parser rejection "+name,[f"let w:Vec<u8>={literal(data)}",f"let .Invalid(e)=deserialize_payload(.Mainnet,w) else {{assert false;return}}",f"assert e is .{typ}"])

def payload_expr(blue,sub,v,script,extra):
    return f"Payload{{blue_score:{blue},subsidy:{sub},script_version:{v},script_public_key:{literal(script)},extra_data:{literal(extra)}}}"
test("serializer rejects script length151",["let p=Payload{blue_score:1,subsidy:2,script_version:1,script_public_key:Vec.filled(151,2u8),extra_data:[]}",
    "assert serialize_payload(.Mainnet,p) is .None"])
test("upstream serializer allows overlong parser-invalid payload",[
    "let p="+payload_expr(1,2,9,[5],list(range(185))),
    "let .Some(w)=serialize_payload(.Mainnet,p) else {assert false;return}",
    f"assert w=={literal(serialize(1,2,9,[5],list(range(185))))}",
    "let .Invalid(e)=deserialize_payload(.Mainnet,w) else {assert false;return}","assert e is .AboveMaximum"])
test("serializer local allocation cap",[
    "let p=Payload{blue_score:1,subsidy:2,script_version:0,script_public_key:[],extra_data:Vec.filled(65518,3u8)}",
    "assert serialize_payload(.Mainnet,p) is .None"])
for name,old,v,script,e in [("replace miner fields",serialize(56345,44000000000,0,[33,255],[2,3,23,98]),0,[33,255,33],[2,3,23,98,34,34]),
                           ("replace from short prefix",b"\x01\x03",17,[22],[7,8]),
                           ("replace from empty prefix",b"",0,[],[]) ]:
    expected=old[:16]+struct.pack("<HB",v,len(script))+bytes(script)+bytes(e)
    test(name,[f"let w:Vec<u8>={literal(old)}",
        f"let .Some(new)=modify_payload(.Mainnet,w,{v},{literal(script)},{literal(e)}) else {{assert false;return}}",f"assert new=={literal(expected)}"])
test("modify rejects oversized script",["assert modify_payload(.Mainnet,[],0,Vec.filled(151,0u8),[]) is .None"])

for net in ("Mainnet","Testnet10"):
    f,_,a,*_=profiles[net]
    for daa in (0,f-1,f,a-1,a,a+1,MAX):
        val=reward(net,daa)
        proper=serialize(77,val,0,[1,2],[0,3])
        incorrect=serialize(77,val+1,0,[1,2],[0,3])
        test(f"{net} header context at {daa}",[
            f"let good:Vec<u8>={literal(proper)}",f"let bad:Vec<u8>={literal(incorrect)}",
            f"assert check_payload_context(.{net},good,77,{daa}) is .Valid",
            f"assert check_payload_context(.{net},good,78,{daa}) is .WrongBlueScore",
            f"assert check_payload_context(.{net},bad,77,{daa}) is .WrongSubsidy",
            f"assert check_payload_context(.{net},bad,78,{daa}) is .WrongBlueScore",
            f"let .PayloadInvalid(e)=check_payload_context(.{net},[],77,{daa}) else {{assert false;return}}",
            "assert e is .BelowMinimum"])

parts.append('''
fn reward_row(id:u64,sub:u64,fees:u64,non:bool)->RewardRecord {
    let h:Vec<u8>=Vec.filled(32,0u8)
    for i in 0..8 {h[i]=((id>>(8*i))&255).to_u8()}
    RewardRecord{block_id:move h,subsidy:sub,total_fees:fees,non_daa:non}
}
fn reward_ids(out:RewardAccounting)->Vec<u64> {
    let ids:Vec<u64>=[]
    for row in out.ordered_nonzero_blues {ids.push(read_le(row.block_id,0,8))}
    ids
}
fn reward_amounts(out:RewardAccounting)->Vec<u64> {
    let values:Vec<u64>=[]
    for row in out.ordered_nonzero_blues {values.push(row.amount)}
    values
}
''')
def row_expr(row):return "reward_row("+",".join(literal(x) for x in row)+")"
def vec_expr(rows):return "["+",".join(map(row_expr,rows))+"]"
def reward_case(name,net,daa,blues,reds):
    blue=[(i,s+f) for i,s,f,non in blues if not non and s+f]
    red=sum(f if non else s+f for i,s,f,non in reds)
    assert red<=MAX and all(x<=MAX for _,x in blue)
    test(name,[f"let b:Vec<RewardRecord>={vec_expr(blues)}",f"let r:Vec<RewardRecord>={vec_expr(reds)}",
        f"let .Some(out)=account_rewards(.{net},{daa},b,r) else {{assert false;return}}",
        f"assert reward_ids(out)=={literal([i for i,_ in blue])}",f"assert reward_amounts(out)=={literal([s for _,s in blue])}",
        f"assert out.combined_red_reward=={red}",f"assert out.has_red_reward=={literal(red>0)}",
        f"assert out.current_block_subsidy=={reward(net,daa)}"])
reward_case("empty reward accounting","Mainnet",1,[],[])
reward_case("blue order zeros non-DAA blue and red fees","Testnet10",88657000,
            [(9,3,4,False),(4,5,6,True),(3,0,0,False),(7,0,10,False),(8,5,0,False)],
            [(31,10,5,False),(32,7,2,True),(33,0,0,False),(34,0,4,True)])
reward_case("ignored non-DAA subsidy never added","Mainnet",MAX,
            [(1,MAX,MAX,True),(2,MAX,0,False)],[(3,MAX,5,True)])
for i in range(12):
    n=i*7;nr=i*5
    blues=[(x+1,rng.randrange(100000),rng.randrange(100),bool(rng.randrange(2))) for x in range(n)]
    reds=[(1000+x,rng.randrange(100000),rng.randrange(100),bool(rng.randrange(2))) for x in range(nr)]
    reward_case("synthetic mergeset accounting "+str(i),"Mainnet" if i%2 else "Testnet10",rng.randrange(110165000-10000,110165000+10000),blues,reds)
reward_case("maximum 248 rows, stable blue order","Testnet10",1,
    [(i+1,10+(i%4),i%3,i%5==0) for i in range(124)],[(200+i,2+i%4,i%6,i%3==0) for i in range(124)])
for name,blue,red in [
 ("duplicate within blue",[(1,5,0,False),(1,6,0,False)],[]),
 ("duplicate across excluded blue and red",[(1,7,0,True)],[(1,0,1,True)]),
 ("duplicate within red",[],[(1,5,6,False),(1,3,1,False)]),
 ("blue amount overflow",[(1,MAX,1,False)],[]),
 ("red contribution overflow",[],[(1,MAX,1,False)]),
 ("red aggregate overflow",[],[(1,MAX,0,False),(2,0,1,True)]),
]:
    test(name,[f"let b:Vec<RewardRecord>={vec_expr(blue)}",f"let r:Vec<RewardRecord>={vec_expr(red)}", "assert account_rewards(.Mainnet,0,b,r) is .None"])
test("malformed block id",["let b:Vec<RewardRecord>=[RewardRecord{block_id:[],subsidy:1,total_fees:2,non_daa:false}]","assert account_rewards(.Mainnet,0,b,[]) is .None"])
test("over mergeset size limit",["let b:Vec<RewardRecord>=[]","for i in 0..249 {b.push(reward_row(i+1,1,0,false))}","assert account_rewards(.Mainnet,0,b,[]) is .None"])

result="\n".join(parts)
receipts={path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in FILES}
copies={name:hashlib.sha256((HERE.parent/"consensus-params-activation"/name).read_bytes()).hexdigest() for name in ("params.blood","genesis.blood")}
assert all(hashlib.sha256((HERE/name).read_bytes()).hexdigest()==digest for name,digest in copies.items())
record=json.dumps({"upstream":PIN,"sources_sha256":receipts,"byte_identical_params_dependency_sha256":copies},indent=2)+"\n"
ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true");args=ap.parse_args()
for name,contents in (("coinbase_tests.blood",result),("source-receipt.json",record)):
    path=HERE/name
    if args.check:assert path.read_text()==contents,f"diff: {name}"
    else:path.write_text(contents)
print("profiles",len(profiles),"distinct subsidy/DAA fixtures",subsidy_count,"table entries",len(TABLE),"tests",result.count('test "'))
