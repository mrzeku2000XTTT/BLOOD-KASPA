"""Independent local seal bytes + DAA arithmetic oracle.

Actual canonical TN10 genesis and captured fixed public headers. Non-genesis
positive comparisons use a distinctly lab-only level-zero projection with
synthetic sealed DAA records (not actual network history). No mining/search.
"""
import argparse,copy,hashlib,json,struct
from pathlib import Path
from header_oracle import genesis_vectors,rest_header,canon_literal,digest
HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
OUT=HERE/"oracle_tests.blood"
GEN=genesis_vectors()[1]
GENHASH=GEN[2]
PINNED=(250,1000,16,124,False)
LAB=(0,1,16,1,True)
MAX=(1<<192)-1

def work(v):return list(v.to_bytes(24,"big"))
def pack_u64(v):return struct.pack("<Q",v)
def data(b):return pack_u64(len(b))+bytes(b)
def nums(a):return pack_u64(len(a))+b"".join(pack_u64(n) for n in a)
def record(h,claim):
    return dict(hash=claim,work=h["work"],score=h["score"],daa=h["daa"],timestamp=h["timestamp"],bits=h["bits"])
def rec_bytes(r):
    return data(r["hash"])+data(work(r["work"]))+b"".join(pack_u64(r[k]) for k in ("score","daa","timestamp","bits"))
def rec_literal(r):
    return ("kaspa.daa_consensus.TrustedRecord {block_id:"+str(list(r["hash"]))+",blue_work_be:"+str(work(r["work"]))+
        f',blue_score:{r["score"]},daa_score:{r["daa"]},timestamp_ms:{r["timestamp"]},bits:{r["bits"]}'+"}")
def context_literal(d):
    return ("DaaContext {header_hash:"+str(list(d["hash"]))+f',reconstructed_global_blue_score:{d["score"]},selected_parent:'+rec_literal(d["parent"])+
        ",mergeset:["+setlit(d["merge"])+ "],parent_cache:["+setlit(d["cache"])+"],cache_complete:"+str(d["complete"]).lower()+"}")
def setlit(rs):return ",".join(rec_literal(r) for r in rs)
def proof_fingerprint(bundle,policy):
    top,m,pc,k,lab=policy;pool=[GENHASH];meta=[]
    def intern(h):
        if h not in pool:pool.append(h)
        return pool.index(h)
    for item in bundle["headers"]:
        h,claim,actual_level=item
        assert digest(h)==claim
        hid=intern(claim)
        offsets=[0];parents=[]
        for ps in h["parents"]:
            parents.extend(intern(p) for p in ps);offsets.append(len(parents))
        level=top if not h["parents"] else (0 if lab else actual_level)
        meta.append((hid,h,level,offsets,parents))
    out=bytearray(b"KBPRF001")
    out.extend(pack_u64(0));out.extend(data(b"".join(pool)));out.extend(pack_u64(len(meta)))
    for hid,h,level,off,parents in meta:
        for n in [hid,level,h["score"],h["daa"],h["bits"]]:out.extend(pack_u64(n))
        out.extend(data(work(h["work"])));out.extend(nums(off));out.extend(nums(parents))
    out.extend(pack_u64(len(bundle["proof"])))
    for p in bundle["proof"]:out.extend(nums(p))
    return hashlib.sha256(out).digest()
def seal(bundle,policy):
    top,m,pc,k,lab=policy
    out=bytearray(b"KBAUT001")
    out.extend(data(GENHASH))
    for n in (top,m,pc,k):out.extend(pack_u64(n))
    out.append(int(lab));out.extend(data(proof_fingerprint(bundle,policy)))
    out.extend(data(work(bundle["relay"])))
    out.extend(pack_u64(len(bundle["contexts"])))
    for d in bundle["contexts"]:
        out.extend(data(d["hash"]));out.extend(pack_u64(d["score"]));out.append(int(d["complete"]))
        out.extend(rec_bytes(d["parent"]))
        for rs in (d["merge"],d["cache"]):
            out.extend(pack_u64(len(rs)))
            for r in rs:out.extend(rec_bytes(r))
    return list(hashlib.sha256(out).digest())
def decode(bits):
    exp=bits>>24;m=bits&0x7fffff
    return m>>(8*(3-exp)) if exp<=3 else m<<(8*(exp-3))
def compact(target):
    n=(target.bit_length()+7)//8
    a=target<<(8*(3-n)) if n<=3 else target>>(8*(n-3))
    if a&0x800000:a>>=8;n+=1
    return (n<<24)|a
def daa_oracle(d):
    th=max(0,d["score"]-26440)
    rows=[d["parent"]]+sorted(d["merge"],key=lambda r:(r["work"],r["hash"]),reverse=True)
    eligible=[r for r in rows if r["score"]>=th]
    samples=[r for i,r in enumerate(eligible,1) if (d["parent"]["daa"]+i)%40==0]
    window=sorted(d["cache"]+samples,key=lambda r:(r["work"],r["hash"]),reverse=True)[:661]
    score=d["parent"]["daa"]+len(eligible)
    if len(window)<150:return score,d["parent"]["bits"],True,len(window)
    low=min(window,key=lambda r:(r["timestamp"],r["work"],r["hash"]))
    others=[r for r in window if r["hash"]!=low["hash"]]
    avg=sum(decode(r["bits"]) for r in others)//len(others)
    measured=max(1,max(r["timestamp"] for r in window)-low["timestamp"])
    adjusted=min((1<<255)-1,avg*measured//(4000*len(others)))
    return score,compact(adjusted),False,len(window)
def make_bundles():
    genesis_h=GEN[1]
    def genesis(top):return dict(headers=[(genesis_h,GENHASH,250)],proof=[[0]]*(top+1),contexts=[],relay=0)
    entries=json.loads((ROOT/"blood-port/live-header-fixtures/fixtures/tn10-getblocks.json").read_text())["capture"]["response"]["blocks"]
    vv=[(rest_header(b["header"]),bytes.fromhex(b["verboseData"]["hash"]),l) for b,l in zip(entries,[17,17,15,20,15])]
    assert len(vv)==5
    A,B,C,D,E=vv
    # Canonical A/C/E headers form a bounded known-parent chain when
    # omitted B/D and older parents are not proof members. Synthetic
    # external selected-parent window for A only; B/D records come from
    # actual captured canonical metadata, but are not all historical
    # proof/cache context. Independent seal deliberately lab-only.
    ah,aid,_=A;ch,cid,_=C;eh,eid,_=E
    p0,p1,p2=ah["parents"][0]
    parent=dict(hash=p0,work=ah["work"]-1000,score=ah["score"]-5,daa=ah["daa"]-3,timestamp=ah["timestamp"]-100,bits=ah["bits"])
    others=[dict(hash=p,work=parent["work"]-i-1,score=parent["score"]-i-1,daa=parent["daa"]-i-1,timestamp=parent["timestamp"]-i-1,bits=parent["bits"])
            for i,p in enumerate([p1,p2])]
    # Complete sealed SYNTHETIC sample cache. The selected parent is DAA
    # index 600 (mod40), joins 150 existing rows with equal bits and
    # timestamps spaced 4000ms. Retarget exactly reproduces declared bits.
    cache=[dict(hash=hashlib.sha256(f"offline synthetic cache {i}".encode()).digest(),
        work=parent["work"]-10000-i,score=parent["score"]-100-i,daa=parent["daa"]-40*i,
        timestamp=parent["timestamp"]-4000*i,bits=parent["bits"]) for i in range(1,151)]
    aa=dict(hash=aid,score=ah["score"],parent=parent,merge=others,cache=cache,complete=True)
    cc=dict(hash=cid,score=ch["score"],parent=record(ah,aid),merge=[record(B[0],B[1])],cache=[],complete=True)
    ee=dict(hash=eid,score=eh["score"],parent=record(ch,cid),merge=[record(D[0],D[1])],cache=[],complete=True)
    audit=[daa_oracle(d) for d in (aa,cc,ee)]
    for actual,expected in zip((A,C,E),audit):
        assert (actual[0]["daa"],actual[0]["bits"])==expected[:2],(actual,expected)
    assert not audit[0][2] and audit[0][3]==151
    assert all(x[2] for x in audit[1:])
    real=dict(headers=[A,C,E],proof=[[0,1,2]],contexts=[aa,cc,ee],relay=eh["work"])
    return genesis(250),genesis(0),real,audit
def gen():
    gp,gl,r,audit=make_bundles()
    gh,gclaim,_=gp["headers"][0]
    t="""// Generated from pinned TN10 genesis + captured canonical fixed headers.
// Non-gen contextual records below are synthetic sealed lab test fixtures,
// not historical DAA windows.
namespace kaspa.pruningproofstructure
"""
    t+=f'''
fn genesis_bundle(top:u64)->Bundle {{
    let proof:Vec<ProofRows>=[]
    for j in 0..top+1{{proof.push(ProofRows {{headers:[0]}})}}
    Bundle {{headers:[ClaimedHeader {{header:{canon_literal(gh)},claimed_hash:{list(gclaim)}}}],
        proof:move proof,daa_contexts:[],relay_work_be:{work(0)}}}
}}
fn projected_bundle()->Bundle {{
    let headers:Vec<ClaimedHeader>=[
'''
    t+="\n".join(f"        ClaimedHeader {{header:{canon_literal(h)},claimed_hash:{list(claim)}}}," for h,claim,_ in r["headers"])
    t+="\n    ]\n    let ctx:Vec<DaaContext>=[\n"+"\n".join("        "+context_literal(d)+"," for d in r["contexts"])+"\n    ]\n"
    t+=f"    Bundle {{headers:move headers,proof:[ProofRows {{headers:[0,1,2]}}],daa_contexts:move ctx,relay_work_be:{work(r['relay'])}}}\n}}\n"
    t+=f'''
fn audit_is(r:AuthenticationReceipt)->bool {{
    if r.challenger_daa.len()!=3||r.import_allowed||!r.lab_projection{{return false}}
'''
    for i,(score,bits,fallback,count) in enumerate(audit):
        t+=f"    if r.challenger_daa[{i}].expected_daa_score!={score}||r.challenger_daa[{i}].expected_bits!={bits}||r.challenger_daa[{i}].used_fallback!={str(fallback).lower()}||r.challenger_daa[{i}].window_count!={count}{{return false}}\n"
    t+="    true\n}\n"
    pin_gp=seal(gp,PINNED);pin_gl=seal(gl,LAB);pin_r=seal(r,LAB)
    higher=copy.deepcopy(r);higher["relay"]+=123;pin_high=seal(higher,LAB)
    missing=copy.deepcopy(r);missing["contexts"].pop()
    wrong_score=copy.deepcopy(r);wrong_score["contexts"][0]["parent"]["daa"]-=1
    # Cache-complete false; even re-sealed metadata cannot produce DAA.
    incomplete=copy.deepcopy(r);incomplete["contexts"][0]["complete"]=False
    wrong_bits=copy.deepcopy(r);wrong_bits["contexts"][0]["parent"]["bits"]=0x1e07302f
    # Force fallback with empty cache so differing selected parent bits
    # independently produce a mismatch rather than accidental retarget.
    wrong_bits["contexts"][0]["cache"]=[]
    wrong_direct=copy.deepcopy(r);wrong_direct["contexts"][0]["parent"]["hash"]=bytes([77])*32
    wrong_known=copy.deepcopy(r);wrong_known["contexts"][1]["parent"]["timestamp"]+=1
    conflict=copy.deepcopy(r);conflict["contexts"][0]["parent"]["timestamp"]+=1
    # Actual captured proof does not satisfy full pinned network levels.
    full=copy.deepcopy(r);full["proof"]=[[0,1,2]]*251
    t+=f'''
test "canonical pinned TN10 genesis anchored both sides" {{
    let a=genesis_bundle(250)
    let p=pinned_tn10()
    assert bundle_pin(a,p)==.Some({pin_gp})
    let .Ok(r)=authenticate_compare(.Some(move a),genesis_bundle(250),p,.Some(.Genesis),.Some(.Genesis)) else {{assert false;return}}
    assert r.comparison.superior&&r.comparison.reason is .DefenderGenesis
    assert !r.lab_projection&&!r.import_allowed
    assert r.defender_pin=={pin_gp}&&r.challenger_pin==r.defender_pin
    assert r.defender_daa.len()==1&&r.defender_daa[0].genesis&&r.defender_daa[0].expected_bits==0x1e7fffff
}}
test "externally pinned canonical genesis seal" {{
    let p=pinned_tn10()
    let .Ok(r)=authenticate_compare(.Some(genesis_bundle(250)),genesis_bundle(250),p,.Some(.Sealed({pin_gp})),.Some(.Genesis)) else {{assert false;return}}
    assert r.comparison.superior&&!r.import_allowed&&!r.lab_projection
}}
test "lab canonical captured chain and sealed independent DAA retarget" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    let .Ok(r)=authenticate_compare(.Some(genesis_bundle(0)),b,p,.Some(.Genesis),.Some(.Sealed({pin_r}))) else {{assert false;return}}
    assert r.comparison.superior&&r.comparison.reason is .DefenderGenesis
    assert r.defender_pin=={pin_gl}&&r.challenger_pin=={pin_r}
    assert audit_is(r)
}}
test "independent exact projected bundle seal" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    assert bundle_pin(projected_bundle(),p)==.Some({pin_r})
}}
test "lab sealed defender and challenger, exact relay period comparison" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    b.relay_work_be={work(higher["relay"])}
    let .Ok(r)=authenticate_compare(.Some(projected_bundle()),b,p,.Some(.Sealed({pin_r})),.Some(.Sealed({pin_high}))) else {{assert false;return}}
    assert r.comparison.superior&&r.comparison.reason is .SuperiorCommonWork
    assert r.comparison.common_hash=={list(r["headers"][-1][1])}
    assert r.comparison.defender_total=={work(0)}&&r.comparison.challenger_total=={work(123)}
    assert r.defender_pin=={pin_r}&&r.challenger_pin=={pin_high}
    assert audit_is(r)
}}
test "equal sealed derived work not superior" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let .Ok(r)=authenticate_compare(.Some(projected_bundle()),projected_bundle(),p,.Some(.Sealed({pin_r})),.Some(.Sealed({pin_r}))) else {{assert false;return}}
    assert !r.comparison.superior&&r.comparison.reason is .InsufficientBlueWork
    assert audit_is(r)
}}
test "anchors required and exact pin binds relay and proof rows" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    assert authenticate_compare(.None,genesis_bundle(0),p,.None,.None) is .Err(.MissingDefender)
    assert authenticate_compare(.Some(genesis_bundle(0)),genesis_bundle(0),p,.None,.Some(.Genesis)) is .Err(.MissingDefenderAnchor)
    assert authenticate_compare(.Some(genesis_bundle(0)),genesis_bundle(0),p,.Some(.Genesis),.None) is .Err(.MissingChallengerAnchor)
}}
test "canonical genesis anchor rejects non-genesis proof" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    assert authenticate_compare(.Some(genesis_bundle(0)),projected_bundle(),p,.Some(.Genesis),.Some(.Genesis)) is .Err(.GenesisShape)
}}
test "relay alteration changes authenticated pin" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    b.relay_work_be={work(higher["relay"])}
    assert authenticate_compare(.Some(genesis_bundle(0)),b,p,.Some(.Genesis),.Some(.Sealed({pin_r}))) is .Err(.AnchorMismatch)
}}
test "proof row alteration changes authenticated pin" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    b.proof[0].headers=[0,1]
    assert authenticate_compare(.Some(genesis_bundle(0)),b,p,.Some(.Genesis),.Some(.Sealed({pin_r}))) is .Err(.AnchorMismatch)
}}
test "missing incomplete or numeric DAA mismatch rejects despite new pin" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    b.daa_contexts.truncate(2)
    assert authenticate_compare(.Some(genesis_bundle(0)),b,p,.Some(.Genesis),.Some(.Sealed({seal(missing,LAB)}))) is .Err(.ContextMissing)
}}
test "incomplete cache fails closed despite matching seal" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let c=projected_bundle()
    c.daa_contexts[0].cache_complete=false
    assert authenticate_compare(.Some(genesis_bundle(0)),c,p,.Some(.Genesis),.Some(.Sealed({seal(incomplete,LAB)}))) is .Err(.InvalidDaa)
}}
test "independent DAA score mismatch fails despite matching seal" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let d=projected_bundle()
    d.daa_contexts[0].selected_parent.daa_score-=1
    assert authenticate_compare(.Some(genesis_bundle(0)),d,p,.Some(.Genesis),.Some(.Sealed({seal(wrong_score,LAB)}))) is .Err(.DaaMismatch)
}}
test "independent expected bits mismatch despite matching seal" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let e=projected_bundle()
    e.daa_contexts[0].selected_parent.bits=0x1e07302f
    e.daa_contexts[0].parent_cache=[]
    assert authenticate_compare(.Some(genesis_bundle(0)),e,p,.Some(.Genesis),.Some(.Sealed({seal(wrong_bits,LAB)}))) is .Err(.DaaMismatch)
}}
test "bound context records reject direct parent and canonical metadata conflicts" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    b.daa_contexts[0].selected_parent.block_id={list(bytes([77])*32)}
    assert authenticate_compare(.Some(genesis_bundle(0)),b,p,.Some(.Genesis),.Some(.Sealed({seal(wrong_direct,LAB)}))) is .Err(.ContextConflict)
}}
test "canonical known parent metadata contradiction" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let c=projected_bundle()
    c.daa_contexts[1].selected_parent.timestamp_ms+=1
    assert authenticate_compare(.Some(genesis_bundle(0)),c,p,.Some(.Genesis),.Some(.Sealed({seal(wrong_known,LAB)}))) is .Err(.ContextConflict)
}}
test "shared externally sealed parent metadata conflict" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let d=projected_bundle()
    d.daa_contexts[0].selected_parent.timestamp_ms+=1
    assert authenticate_compare(.Some(projected_bundle()),d,p,.Some(.Sealed({pin_r})),.Some(.Sealed({seal(conflict,LAB)}))) is .Err(.ContextConflict)
}}
test "captured partial proof cannot be imported under pinned parameters" {{
    let p=pinned_tn10()
    let b=projected_bundle()
    assert authenticate_compare(.Some(genesis_bundle(250)),b,p,.Some(.Genesis),.Some(.Sealed({pin_r}))) is .Err(.ProofShape)
}}
test "padded archived proof still fails actual pinned block levels" {{
    let p=pinned_tn10()
    let b=projected_bundle()
    b.proof=[]
    for j in 0..251{{b.proof.push(ProofRows {{headers:[0,1,2]}})}}
    assert authenticate_compare(.Some(genesis_bundle(250)),b,p,.Some(.Genesis),.Some(.Sealed({seal(full,PINNED)}))) is .Err(.Compare(.ChallengerInvalid(.Shape(.WrongBlockLevel))))
}}
'''
    h=copy.deepcopy(r["headers"][0][0]);h["timestamp"]+=1
    t+=f'''
test "canonical claimed identity corruption refuses before comparison" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    b.headers[0].claimed_hash[0]=b.headers[0].claimed_hash[0]^1
    assert authenticate_compare(.Some(genesis_bundle(0)),b,p,.Some(.Genesis),.Some(.Sealed({pin_r}))) is .Err(.Canonical(.InvalidClaimedIdentity(0)))
}}
test "canonical predetermined timestamp mutation fails supplied PoW" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=projected_bundle()
    b.headers[0].header.timestamp+=1
    b.headers[0].claimed_hash={list(digest(h))}
    assert authenticate_compare(.Some(genesis_bundle(0)),b,p,.Some(.Genesis),.Some(.Sealed({pin_r}))) is .Err(.Canonical(.InvalidPow(0)))
}}
'''
    print("pinned genesis seal",bytes(pin_gp).hex(),"lab synthetic seal",bytes(pin_r).hex())
    print("synthetic independent DAA oracle",audit)
    return t
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args();text=gen()
    if args.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
