"""Generate independent Blood parity vectors from bundled pinned Rust sources.

No Rust compilation, no executing source, no network. Integer expressions are
parsed with a constrained AST evaluator. Derived values use Python integers.
"""
from pathlib import Path
import argparse, ast, hashlib, json, operator, re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FILES=[
 "consensus/core/src/config/params.rs","consensus/core/src/config/constants.rs",
 "consensus/core/src/config/bps.rs","consensus/core/src/config/genesis.rs",
 "consensus/core/src/constants.rs","consensus/core/src/network.rs",
 "consensus/core/src/mass/mod.rs","crypto/muhash/src/lib.rs",
]
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
MAX=2**64-1

def source(p):
    s=(ROOT/p).read_text()
    s=re.sub(r"/\*.*?\*/","",s,flags=re.S)
    s=re.sub(r"//[^\n]*","",s)
    return re.sub(r"#\[rustfmt::skip\]","",s)

def block(src, pattern):
    m=re.search(pattern,src)
    if not m:raise ValueError(pattern)
    start=m.end()
    assert src[start-1]=="{"
    depth=1
    for i in range(start,len(src)):
        if src[i]=="{":depth+=1
        if src[i]=="}":depth-=1
        if depth==0:return src[start:i]
    raise ValueError("unbalanced body")

def fields(body):
    result={}
    start=0;stack=[]
    pairs={")":"(","]":"[","}":"{"}
    for i,c in enumerate(body):
        if c in "([{":stack.append(c)
        elif c in ")]}":assert stack.pop()==pairs[c]
        elif c=="," and not stack:
            s=body[start:i].strip()
            if s:
                k,v=s.split(":",1);result[k.strip()]=v.strip()
            start=i+1
    s=body[start:].strip()
    if s:
        k,v=s.split(":",1);result[k.strip()]=v.strip()
    assert not stack
    return result

OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.floordiv,
     ast.LShift:operator.lshift,ast.BitOr:operator.or_}
env={"MAX_U64":MAX,"true":True,"false":False}
def evaluate(s):
    s=s.strip().replace("u64::MAX","MAX_U64")
    s=re.sub(r"\s+as\s+(?:usize|u64|u8|u16)","",s)
    m=re.fullmatch(r"(.+)\.div_ceil\(([^)]+)\)",s,flags=re.S)
    if m:
        a,b=(evaluate(x) for x in m.groups())
        return -(-a//b)
    def ev(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):return node.value
        if isinstance(node,ast.Name):return env[node.id]
        if isinstance(node,ast.BinOp):return OPS[type(node.op)](ev(node.left),ev(node.right))
        raise ValueError(ast.dump(node))
    return ev(ast.parse(s,mode="eval").body)

p,c,b,g,core,n,mass,mu=map(source,FILES)
cs=block(c,r"pub mod consensus\s*\{")
for src in (p,cs,core):
    for name,kind,val in re.findall(r"\bconst ([A-Z][A-Z_0-9]*):\s*(u64|u16|usize|f64)\s*=\s*([^;]+);",src):
        # params.rs sentinel constants ALWAYS and NEVER also parse fine.
        env[name]=evaluate(val)
assert env["NEVER"]==MAX and env["ALWAYS"]==0

def byte_array(expr):
    xx=re.search(r"\[([^\]]*)\]",expr,re.S)
    assert xx,expr
    return list(bytes(evaluate(x) for x in xx[1].split(",") if x.strip()))

target_expr=re.search(r"const MAX_DIFFICULTY_TARGET:\s*Uint256\s*=\s*Uint256\(\[([^\]]+)\]\)",cs)[1]
limbs=[evaluate(x) for x in target_expr.split(",") if x.strip()]
target=sum(x<<(64*i) for i,x in enumerate(limbs))
assert target==(1<<255)-1 and len(limbs)==4
target_be=list(target.to_bytes(32,"big"))
empty=byte_array(re.search(r"const EMPTY_MUHASH:\s*Hash\s*=\s*(.*?);",mu,re.S)[1])
assert len(empty)==32
kg=block(b,r"pub const fn ghostdag_k\(\) -> KType\s*\{")
ks={int(x):int(y) for x,y in re.findall(r"(\d+)\s*=>\s*(\d+)",kg)}
assert len(ks)==32
def bps_profile(bps, override=None):
    # Parse K and rate constants; independently reproduce integer min/max rules.
    k=ks[bps]
    mp=min(16,max(10,(k//2)%256))
    merge=min(512,max(180,2*k))
    md=bps*env["MERGE_DEPTH_DURATION"]
    fd=bps*env["FINALITY_DURATION"]
    pd=max(fd+2*md+4*merge*k+2*k+2,bps*env["PRUNING_DURATION"])
    return dict(target_time_per_block=1000//bps,ghostdag_k=k,
      past_median_time_sample_rate=bps*env["PAST_MEDIAN_TIME_SAMPLE_INTERVAL"],
      difficulty_sample_rate=bps*env["DIFFICULTY_WINDOW_SAMPLE_INTERVAL"],
      max_block_parents=max(mp,override or 0),mergeset_size_limit=merge,
      merge_depth=md,finality_depth=fd,pruning_depth=pd,
      coinbase_maturity=bps*env["COINBASE_MATURITY_SECONDS"])

def scalar(s):
    if s=="TenBps::pre_deflationary_phase_base_subsidy()":
        raw=block(b,r"pub const fn pre_deflationary_phase_base_subsidy\(\) -> u64\s*\{")
        env["BPS"]=10;return evaluate(raw)
    if s=="TenBps::deflationary_phase_daa_score()":
        raw=block(b,r"pub const fn deflationary_phase_daa_score\(\) -> u64\s*\{")
        env["BPS"]=10;return evaluate(raw)
    if s=="TenBps::target_time_per_block()":return 1000//10
    if s=="ForkActivation::always()":return env["ALWAYS"]
    mt=re.fullmatch(r"ForkActivation::new\((.*)\)",s)
    if mt:return evaluate(mt[1])
    return evaluate(s)

TABLES={}
for net,rname in [("Mainnet","MAINNET"),("Testnet10","TESTNET"),("Devnet","DEVNET"),("Simnet","SIMNET")]:
    pa=fields(block(p,rf"pub const {rname}_PARAMS:\s*Params\s*=\s*Params\s*\{{"))
    ge=fields(block(g,rf"pub const {pa['genesis']}:\s*GenesisBlock\s*=\s*GenesisBlock\s*\{{"))
    gd={}
    for key,val in ge.items():
        gd[key]=empty if val=="EMPTY_MUHASH" else byte_array(val) if val.startswith(("Hash::","&[")) else evaluate(val)
    assert len(gd)==9 and all(len(gd[k])==32 for k in ("hash","hash_merkle_root","utxo_commitment"))
    br=re.fullmatch(r"BlockrateParams::new::<(\d+)>\(\)(?:\.increase_max_block_parents\((\d+)\))?",pa["blockrate"])
    assert br
    brp=bps_profile(int(br[1]),int(br[2]) if br[2] else None)
    ml={}
    for k in ("block_mass_limits","block_lane_limits"):
        for x,y in fields(pa[k][pa[k].index("{")+1:-1]).items():ml[x]=evaluate(y)
    out={k:scalar(v) for k,v in pa.items() if k not in (
        "dns_seeders","net","genesis","max_difficulty_target","blockrate","block_mass_limits","block_lane_limits")}
    assert pa["max_difficulty_target"]=="MAX_DIFFICULTY_TARGET"
    out["max_difficulty_target_be"]=target_be
    out["crescendo_activation.daa_score"]=out.pop("crescendo_activation")
    out.update({"block_limits."+k:v for k,v in ml.items()})
    out.update({"blockrate."+k:v for k,v in brp.items()})
    brms=brp["target_time_per_block"]
    dd=brp["difficulty_sample_rate"]*out["difficulty_window_size"]
    derived={
        "bps":1000//brms,"finality_duration_ms":brms*brp["finality_depth"],"difficulty_window_block_units":dd,
        "expected_difficulty_window_duration_ms":brms*dd,
        "anticone_finalization_depth":min(brp["pruning_depth"],brp["finality_depth"]+brp["merge_depth"]+4*brp["mergeset_size_limit"]*brp["ghostdag_k"]+2*brp["ghostdag_k"]+2),
    }
    history=[1000//out["pre_crescendo_target_time_per_block"],1000//brms,out["crescendo_activation.daa_score"]]
    TABLES[net]=(pa,out,gd,derived,history,ml)
    assert len(out)==38, len(out)

def literal(v):
    if type(v) is bool:return str(v).lower()
    if isinstance(v,list):return "["+",".join(str(x) for x in v)+"]"
    return str(v)

def test(name,lines):
    return 'test "'+name+'" {\n'+"\n".join("    "+line for line in lines)+"\n}\n"

def checks(prefix,obj):
    return [f"assert {prefix}.{k}=={literal(v)}" for k,v in obj.items()]

parts=["// Generated from source-only independent Python oracle; do not edit.\nnamespace kaspa.consensus_params\n"]
for net,(pa,out,gd,derived,history,ml) in TABLES.items():
    for group,matcher in [("scalar configuration",lambda k:". " not in k and not k.startswith(("blockrate.","block_limits."))),
                          ("blockrate configuration",lambda k:k.startswith("blockrate.")),
                          ("mass/lane limits",lambda k:k.startswith("block_limits."))]:
        parts.append(test(net+" "+group,["let p=parameters(."+net+")","assert p.network is ."+net]+checks("p",{k:v for k,v in out.items() if matcher(k)})))
    parts.append(test(net+" genesis constant fields",["let p=parameters(."+net+")"]+checks("p.genesis",gd)))
    lines=["let p=parameters(."+net+")"]+[f"assert {k}(p)=={v}" for k,v in derived.items()]
    lines += ["let m=block_mass_cofactors(p)",f"assert m.reference=={ml['compute']}",
              f"assert m.storage=={ml['compute']/ml['storage']}",
              f"assert m.transient=={ml['compute']/ml['transient']}"]
    parts.append(test(net+" derived configuration",lines))
    pre,post,a=history
    lines=["let p=parameters(."+net+")","let h=bps_history(p)",f"assert h.pre=={pre}",f"assert h.post=={post}",f"assert h.activation.daa_score=={a}"]
    points=sorted({0,1,max(0,a-1),a,min(MAX,a+1),MAX})
    for daa in points:
        lines.append(f"assert forked_get(h,{daa})=={post if daa>=a else pre}")
        lines.append(f"assert active(p.crescendo_activation,{daa})=={literal(daa>=a)}")
    lines.extend([f"assert forked_before(h)=={post if a==0 else pre}",f"assert forked_after(h)=={pre if a==MAX else post}"])
    parts.append(test(net+" Crescendo history and activation",lines))
    mt=re.search(r"NetworkType::(\w+)(?:, (\d+))?\)",pa["net"])
    assert mt
    typename,suffix=mt.groups()
    lower=typename.lower()
    assert re.search(r'NetworkType::'+typename+r'\s*=>\s*"'+lower+'"',n)
    name="kaspa-"+lower+("-"+suffix if suffix else "")
    parts.append(test(net+" exact network name",["let .Some(net)=network_from_name("+literal(list(name.encode()))+") else {assert false;return}","assert net is ."+net]))

corekeys={
 "block_version":"BLOCK_VERSION","tx_version":"TX_VERSION","tx_version_toccata":"TX_VERSION_TOCCATA","lock_time_threshold":"LOCK_TIME_THRESHOLD",
 "max_script_public_key_version":"MAX_SCRIPT_PUBLIC_KEY_VERSION","sompi_per_kaspa":"SOMPI_PER_KASPA","transient_byte_to_mass_factor":"TRANSIENT_BYTE_TO_MASS_FACTOR",
 "max_sompi":"MAX_SOMPI","max_tx_in_sequence_num":"MAX_TX_IN_SEQUENCE_NUM","sequence_lock_time_mask":"SEQUENCE_LOCK_TIME_MASK",
 "sequence_lock_time_disabled":"SEQUENCE_LOCK_TIME_DISABLED","unaccepted_daa_score":"UNACCEPTED_DAA_SCORE","network_delay_bound":"NETWORK_DELAY_BOUND",
 "ghostdag_tail_delta":"GHOSTDAG_TAIL_DELTA","median_time_sample_interval":"PAST_MEDIAN_TIME_SAMPLE_INTERVAL",
 "difficulty_window_duration":"DIFFICULTY_WINDOW_DURATION","difficulty_window_sample_interval":"DIFFICULTY_WINDOW_SAMPLE_INTERVAL",
 "finality_duration":"FINALITY_DURATION","pruning_duration":"PRUNING_DURATION","merge_depth_duration":"MERGE_DEPTH_DURATION",
 "coinbase_maturity_seconds":"COINBASE_MATURITY_SECONDS"
}
parts.append(test("core constants source parity",["let c=core_constants()"]+checks("c",{k:env[v] for k,v in corekeys.items()})))
for name in ("","kaspa-testnet","kaspa-testnet-11","kaspa-testnet-12","kaspa-mainnet-1","mainnet","kaspa-testnet-010","KASPA-MAINNET"):
    parts.append(test("unsupported network name "+repr(name),["assert network_from_name("+literal(list(name.encode()))+") is .None"]))

for a in (0,1,2,88657000,110165000,MAX-1,MAX):
    for delta in (0,1,2,MAX-1,MAX):
        delayed=a if a in (0,MAX) else min(MAX,a+delta)
        early=a if a in (0,MAX) else max(0,a-delta)
        lines=[f"let a=fork_at({a})",f"assert delayed_by(a,{delta}).daa_score=={delayed}",f"assert early_by(a,{delta}).daa_score=={early}",
               f"let f=ForkedU64{{pre:7,post:2,activation:a}}",f"let d=forked_delayed_by(f,{delta})",
               "assert d.pre==7 && d.post==2",f"assert d.activation.daa_score=={delayed}"]
        parts.append(test(f"activation saturating shift {a} {delta}",lines))
for a in (0,1,88657000,110165000,MAX-1,MAX):
    for reversed_order in (False,True):
        pre,post=(10,1) if reversed_order else (1,10)
        low=post if a==0 else pre if a==MAX else min(pre,post)
        high=post if a==0 else pre if a==MAX else max(pre,post)
        lines=[f"let f=ForkedU64{{pre:{pre},post:{post},activation:fork_at({a})}}"]
        lines.extend(f"assert {fn}(f)=={value}" for fn,value in (
            ("forked_before",post if a==0 else pre),("forked_after",pre if a==MAX else post),
            ("forked_raw_post",post),("lower_bound",low),("upper_bound",high)))
        for daa in sorted({0,max(a-1,0),a,min(MAX,a+1),MAX}):
            lines.append(f"assert forked_get(f,{daa})=={post if daa>=a else pre}")
        parts.append(test(f"forked bounds {a} {pre} {post}",lines))
parts.append(test("constant fork never sentinel",["let f=forked_constant(123)","assert f.pre==123 && f.post==123",
    "assert f.activation.daa_score==never().daa_score","assert forked_get(f,0)==123",f"assert forked_get(f,{MAX})==123"]))
# Checked range helper boundary: match exact Rust short-circuit for in-range
# and return an explicit overflow rather than build-profile-dependent addition.
count=0
for a in (0,1,88657000,110165000,MAX-1,MAX):
    for daa in sorted({0,max(a-1,0),a,min(MAX,a+1),MAX}):
        checks1=[f"let a=fork_at({a})"]
        for r in (0,1,2,MAX):
            if a==0 or daa<a:result=False
            elif a+r>MAX:result=None
            else:result=daa<a+r
            if result is None:checks1.append(f"assert within_range_from_activation(a,{daa},{r}) is .None")
            else:
                checks1 +=[f"let .Some(x{r})=within_range_from_activation(a,{daa},{r}) else {{assert false;return}}",f"assert x{r}=={literal(result)}"]
            if daa>=a:typ="Outside"
            elif daa+r>MAX:typ="Overflow"
            elif daa+r<=a:typ="Outside"
            else:typ="Within"
            if typ=="Within":
                checks1 +=[f"let .Within(y{r})=within_range_before_activation(a,{daa},{r}) else {{assert false;return}}",f"assert y{r}=={a-daa}"]
            else:checks1.append(f"assert within_range_before_activation(a,{daa},{r}) is .{typ}")
            count+=1
        parts.append(test(f"activation range {a} {daa}",checks1))

result="\n".join(parts)
receipts={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in FILES}
record=json.dumps({"upstream":PIN,"sources_sha256":receipts},indent=2)+"\n"
ap=argparse.ArgumentParser()
ap.add_argument("--check",action="store_true")
args=ap.parse_args()
for file,value in [("params_tests.blood",result),("source-receipt.json",record)]:
    path=HERE/file
    if args.check:assert path.read_text()==value,f"diff: {file}"
    else:path.write_text(value)
print("Source profiles",len(TABLES),"tests",result.count('test "'),"assert statements",result.count("assert "), "range cases",count)
