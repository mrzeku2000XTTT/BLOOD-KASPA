"""Independent virtual projection oracle for six original GHOSTDAG DAGs.

Selection scans the complete inclusive past of supplied synthetic tips,
filtering on pre-certified status and finality on selected chain. It does not
reimplement the Blood frontier search. Selected parent and score data are
taken from independent upstream fixture answers, never passed to admission.
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parents[1]/"testing/integration/testdata/dags"
OUT = HERE/"fixture_tests.blood"
COPIES = [
    (HERE.parent/"dag-state-replay/coloring_dependency.blood",HERE/"coloring_dependency.blood"),
    (HERE.parent/"dag-state-replay/state.blood",HERE/"dag_state_dependency.blood"),
]

def chain(sp, row):
    result = [row]
    while row:
        row=sp[row]; result.append(row)
    return list(reversed(result))


def chain_path(sp, old, new, limit=None):
    a,b=chain(sp,old),chain(sp,new)
    common=0
    while common<min(len(a),len(b)) and a[common]==b[common]:
        common+=1
    added=b[common:]
    return a[common-1],list(reversed(a[common:])),added if limit is None else added[:limit]


def dag_closures(parents):
    past=[]
    for row,ps in enumerate(parents):
        past.append({row}|set().union(*(past[p] for p in ps)))
    return past


def tipset(parents):
    return sorted(set(range(len(parents)))-{p for ps in parents for p in ps})


def choose(sp, work, hashes, tips, statuses, finality, past):
    usable=set().union(*(past[t] for t in tips))
    candidates=[r for r in usable if statuses[r]==1 and finality in chain(sp,r)]
    assert candidates
    return max(candidates,key=lambda r:(work[r],hashes[r]))


def expected_path(expr, sp, prev, target, limit=None):
    common,removed,added=chain_path(sp,prev,target,limit)
    return f'    assert matches_path({expr},{common},{removed},{added})\n'


def generated():
    result='''// Generated from upstream fixtures; virtual results independently derived in Python.
namespace kaspa.virtualchain

fn fixture_hash(name: str) -> Vec<u8> {
    let h: Vec<u8>=[]
    for i in 0..32 {
        if i<name.len() {h.push(name.byte(i))} else {h.push(0)}
    }
    move h
}
fn fixture_parents(names: [str]) -> Vec<u8> {
    let out: Vec<u8>=[]
    for name in names {for x in fixture_hash(name) {out.push(x)}}
    move out
}
fn fixture_work() -> Vec<u8> {
    // All fixture DAGs are below pinned short-window cutoff. Own work exactly
    // floor(2^256/(182835<<208 + 1)) = 1539502703.
    let target=std.bigint.BigInt.from_u64(182835).shl(208)
    let q=try {std.bigint.BigInt.div(std.bigint.BigInt.one().shl(256),std.bigint.BigInt.add(target,std.bigint.BigInt.one()))?}
        catch {std.DivByZero {} => std.bigint.BigInt.zero()}
    let out: Vec<u8>=[]
    for i in 0..24 {out.push((q.shr(8*i).to_u64_wrapping()&255).to_u8())}
    move out
}
fn matches_path(p: ChainPath,common:u64,removed:[u64],added:[u64]) -> bool {
    if p.common!=common || p.removed.len()!=removed.len() || p.added.len()!=added.len() {return false}
    for i in 0..removed.len() {if p.removed[i]!=removed[i] {return false}}
    for i in 0..added.len() {if p.added[i]!=added[i] {return false}}
    true
}
'''
    rng=random.Random(20261224)
    files=[]
    for p in sorted(SOURCE.glob("dag*.json")):
        raw=p.read_bytes()
        dag=json.loads(raw)
        ids=[dag["GenesisID"]]+[b["ID"] for b in dag["Blocks"]]
        n=len(ids);rows={h:i for i,h in enumerate(ids)}
        parents=[[]]+[[rows[x] for x in b["Parents"]] for b in dag["Blocks"]]
        sp=[-1]+[rows[b["ExpectedSelectedParent"]] for b in dag["Blocks"]]
        work=[0]+[1539502703*b["ExpectedScore"] for b in dag["Blocks"]]
        hashes=[s.encode().ljust(32,b"\0") for s in ids]
        past=dag_closures(parents)
        sha=hashlib.sha256(raw).hexdigest()
        result+=f'\n// {p.name} SHA256 {sha}\ntest "{p.stem} original incremental virtual chain and independent sink path oracle" {{\n'
        result+=f'    let work=fixture_work()\n    let .Some(s)=kaspa.dagstate.initialize({dag["K"]},fixture_hash({json.dumps(ids[0])}),work) else {{assert false;return}}\n'
        result+='    let .Some(v)=initialize(s,0) else {assert false;return}\n'
        old=0
        for i,b in enumerate(dag["Blocks"],1):
            h=json.dumps(b["ID"]);pp=json.dumps(b["Parents"])
            status=[1]*(i+1)
            tips=tipset(parents[:i+1])
            target=choose(sp,work,hashes,tips,status,0,past)
            result+=f'    assert admitted(kaspa.dagstate.admit(mut s,fixture_hash({h}),work,fixture_parents({pp})),{i})\n'
            result+=f'    assert structural_tips(s)==.Some({tips})\n'
            result+=f'    let .Some(u{i})=advance(mut v,s,0,{tips},{status}) else {{assert false;return}}\n'
            result+=f'    assert u{i}.sink=={target} && current_sink(v)=={target} && selected_chain(v)=={chain(sp,target)}\n'
            result+=expected_path(f'u{i}.path',sp,old,target)
            old=target
            if i==len(dag["Blocks"])//2:
                result+='    let .Some(reopened)=kaspa.dagstate.restore(kaspa.dagstate.snapshot(s)) else {assert false;return}\n    s=move reopened\n'
        # Independent synthetic UTXO certificates and finality *inputs*. The
        # fixture contains topology/score, not real UTXO or finality claims.
        tips=tipset(parents)
        for j in range(20):
            prev=rng.randrange(n);finality=rng.choice(chain(sp,prev))
            certified=set(chain(sp,prev))
            for r in range(n):
                if rng.randrange(3)==0: certified.update(chain(sp,r))
            status=[1 if r in certified else rng.choice([0,2]) for r in range(n)]
            shuffled=tips[:];rng.shuffle(shuffled)
            target=choose(sp,work,hashes,tips,status,finality,past)
            result+=f'    let .Some(q{j})=resolve(s,{prev},{finality},{shuffled},{status}) else {{assert false;return}}\n    assert q{j}.sink=={target}\n'
            result+=expected_path(f'q{j}.path',sp,prev,target)
        for j in range(12):
            a,b=rng.randrange(n),rng.randrange(n)
            limit=rng.choice([None,0,1,3,128])
            lim=".None" if limit is None else f".Some({limit})"
            result+=f'    let .Some(p{j})=chain_path(s,{a},{b},{lim}) else {{assert false;return}}\n'
            result+=expected_path(f'p{j}',sp,a,b,limit)
        result+='}\n';files.append((p.name,n-1,sha))
    assert len(files)==6 and sum(n for _,n,_ in files)==84
    return result,files

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true")
    args=parser.parse_args();text,files=generated()
    for src,dest in COPIES:
        if args.check: assert src.read_bytes()==dest.read_bytes(),f"dependency drift: {dest}"
        else: dest.write_bytes(src.read_bytes())
        print(dest.name,hashlib.sha256(src.read_bytes()).hexdigest())
    # Original standalone GHOSTDAG and v0.10 vendored dependency must agree.
    assert COPIES[0][0].read_bytes()==(HERE.parent/"ghostdag-coloring/coloring.blood").read_bytes()
    if args.check:assert OUT.read_text()==text
    else: OUT.write_text(text)
    for name,n,sha in files:print(name,n,sha)
    print("6 original DAGs; 84 incremental virtual transitions; 120 status/finality oracle selections; 72 exact chain paths")
