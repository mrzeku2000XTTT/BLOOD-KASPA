"""Integrated DAG verifier. The independent moving-root oracle supplies
intervals; DFS parent closures and minimal off-chain future roots supply
exact ancestry/covering expectations without using insertion/search.
"""
import argparse,copy,gzip,hashlib,json,random
from pathlib import Path
from reference_tree import Model
HERE=Path(__file__).resolve().parents[1]
SOURCE=HERE.parents[1]/"testing/integration/testdata"
OUT=HERE/"oracle_tests.blood"

def ancestors(ps,v):
    seen=set();todo=[v]
    while todo:
        x=todo.pop()
        if x in seen:continue
        seen.add(x);todo.extend(ps[x])
    return seen

def selected_by_height(parents):
    selected=[-1];height=[0]
    for ps in parents[1:]:
        _,p=max(enumerate(ps),key=lambda pair:(height[pair[1]],pair[0]))
        selected.append(p);height.append(height[p]+1)
    return selected

def expected(m,ps):
    n=len(m.p);dag=[ancestors(ps,b) for b in range(n)]
    chains=[set(m.chain(b)) for b in range(n)]
    covers=[]
    for a in range(n):
        # Roots of the selected-tree subforest of off-chain DAG future.
        # No search, insertion, or copied implementation covering state.
        cs={b for b in range(n) if a in dag[b] and a not in chains[b]}
        roots=[b for b in cs if not ((chains[b]-{b})&cs)]
        covers.append(sorted(roots,key=lambda b:m.iv[b][0]))
    return dag,chains,covers

def mask(xs,n):
    bits=[0]*((n+7)//8)
    for x in xs:bits[x//8]|=1<<(x%8)
    return bits

def snapshot(m,ps):
    dag,chains,fcs=expected(m,ps)
    n=len(m.p)
    flat=[x for pair in m.iv for x in pair]
    result=f"    assert snapshot_is(s,{m.root},{flat},{m.stats})\n"
    for a in range(n):
        result+=f"    assert cover_is(s,{a},{fcs[a]})\n"
        result+=f"    assert ancestry_is(s,{a},{mask(dag[a],n)},{mask(chains[a],n)})\n"
    return result, n*n,n,sum(len(x) for x in fcs)

def emit(name,parents,selected,capacity,depth,slack,hint_policy='best'):
    n=len(parents)
    m=Model(capacity,depth,slack)
    out=f'\ntest "{name}" {{\n    let .Some(s)=dag_initialize(Interval {{start:1,end:{capacity}}},{depth},{slack}) else {{assert false;return}}\n'
    totals={"pairs_each":0,"rows":0,"cover_entries":0,"snapshots":0,"hints":0,"accepted_hints":0,"cover_rows_active":0}
    for row in range(1,n):
        actual=m.append(selected[row])
        assert actual==row,(name,row,actual)
        out+=f"    assert dag_append(mut s,{selected[row]},{parents[row]})==.Some({row})\n"
        # Use highest current tip (last tie, never assume finality) or
        # newest candidate. This is only a hint, not consensus election.
        h=max(range(row+1),key=lambda j:(m.h[j],j)) if hint_policy=='best' else row
        d=m.decision(h)
        result=m.hint(h)
        totals["hints"]+=1
        if d is None:out+=f"    assert dag_next_root(s,{h}).is_none()\n"
        else:out+=f"    assert decision_is(s,{h},{d[0]},{d[1]})\n"
        if result is None:out+=f"    assert dag_hint(mut s,{h}).is_none()\n"
        else:
            totals["accepted_hints"]+=1
            out+=f"    assert dag_hint(mut s,{h})==.Some({result})\n"
        if row==n//2 or row==n-1:
            text,pairs,rows,covers=snapshot(m,parents[:row+1])
            out+=text
            totals["pairs_each"]+=pairs;totals["rows"]+=rows;totals["cover_entries"]+=covers;totals["snapshots"]+=1
    if n==128:
        out+=f"    assert dag_append(mut s,0,[0]).is_none()\n    assert dag_count(s)==128&&dag_verify_all(s)\n"
    out+="}\n"
    return out,totals,m.stats

def generate():
    text="""// Regenerate from pinned upstream fixtures and independent Python oracles.
namespace kaspa.reachabilityintegrated

fn snapshot_is(s:DagIndex,root:u64,iv:[u64],expect:[u64])->bool {
    if dag_root(s)!=root||dag_count(s)*2!=iv.len()||!dag_verify_all(s){return false}
    let q=dag_stats(s)
    if q.normal!=expect[0]||q.before!=expect[1]||q.after!=expect[2]||q.root_reclaim!=expect[3]
        ||q.shifts!=expect[4]||q.moved!=expect[5]{return false}
    for row in 0..dag_count(s) {
        let .Some(i)=dag_interval(s,row) else {return false}
        if i.start!=iv[row*2]||i.end!=iv[row*2+1]{return false}
    }
    true
}
fn cover_is(s:DagIndex,row:u64,want:[u64])->bool {
    let .Some(rows)=dag_cover(s,row) else {return false}
    if rows.len()!=want.len(){return false}
    for j in 0..rows.len(){if rows[j]!=want[j]{return false}}
    true
}
fn ancestry_is(s:DagIndex,b:u64,dag:[u8],chain:[u8])->bool {
    for a in 0..dag_count(s) {
        let d=((dag[a/8].to_u64()>>(a%8))&1)!=0
        let c=((chain[a/8].to_u64()>>(a%8))&1)!=0
        if dag_ancestor(s,a,b)!=.Some(d)||dag_chain_ancestor(s,a,b)!=.Some(c)||dag_strict_chain_ancestor(s,a,b)!=.Some(c&&a!=b){return false}
    }
    true
}
fn decision_is(s:DagIndex,h:u64,a:u64,b:u64)->bool {
    let .Some((start,next))=dag_next_root(s,h) else {return false}
    start==a&&next==b
}
"""
    total={"cases":0,"inserts":0,"pairs_each":0,"rows":0,"cover_entries":0,"snapshots":0,"hints":0,"accepted_hints":0}
    stats=[0]*6
    def add(name,parents,selected,capacity,depth,slack,policy='best',comment=None):
        nonlocal text
        if comment:text+="\n// "+comment+"\n"
        out,t,s=emit(name,parents,selected,capacity,depth,slack,policy)
        text+=out;total["cases"]+=1;total["inserts"]+=len(parents)-1
        for k in total.keys() & t.keys():total[k]+=t[k]
        for j,v in enumerate(s):stats[j]+=v
        print(name,len(parents),t,s)
    for p in sorted((SOURCE/"dags").glob("dag*.json")):
        raw=p.read_bytes();d=json.loads(raw)
        ids=["origin",d["GenesisID"]]+[b["ID"] for b in d["Blocks"]]
        pos={v:i for i,v in enumerate(ids)}
        parents=[[],[0]]+[[pos[x] for x in b["Parents"]] for b in d["Blocks"]]
        selected=[-1,0]+[pos[b["ExpectedSelectedParent"]] for b in d["Blocks"]]
        add("upstream_"+p.stem,parents,selected,65536,2,3,comment=p.name+" SHA256 "+hashlib.sha256(raw).hexdigest())
    for p in sorted((SOURCE/"reachability").glob("*.json.gz")):
        raw=p.read_bytes();full=json.loads(gzip.decompress(raw))
        prefix=64 if "2^12" in p.name else 96 if "2^13" in p.name else 128
        blocks=full[:prefix-1]
        ids=["origin"]+[b["id"] for b in blocks];pos={v:i for i,v in enumerate(ids)}
        parents=[[],[0]]+[[pos[x] for x in b["parents"]] for b in blocks[1:]]
        assert len(parents)==prefix and len(set(ids))==prefix
        add("historical_"+p.name[:-8],parents,selected_by_height(parents),2**24,3,5,
            comment=p.name+" SHA256 "+hashlib.sha256(raw).hexdigest()+f"; first {prefix-1} blocks + ORIGIN")
    # Deliberately compress two sibling branches of a deep active chain;
    # later append onto both while merging old off-chain ancestry.
    selected=[-1,0,0,0,2]+list(range(4,15))+[1]*4+[3]*4
    parents=[[]]
    for row,sp in enumerate(selected[1:],1):
        ps=[sp]
        for p in sorted(range(row),reverse=True):
            if p!=sp and all(p not in ancestors(parents,q) and q not in ancestors(parents,p) for q in ps):
                ps.append(p)
                if len(ps)==3:break
        parents.append(ps)
    add("both_reclaims_with_offchain_merge",parents,selected,65536,2,3)
    # Independent varied antichain DAGs, random selected parent and
    # newest-candidate hints. Use large enough finite interval domain.
    for seed in range(10):
        rng=random.Random(20261224+seed);n=33
        parents=[[]];selected=[-1]
        for row in range(1,n):
            candidates=list(range(row));rng.shuffle(candidates)
            # Mix long-chain choices and earlier forks.
            if rng.random()<0.5:candidates.insert(0,row-1)
            limit=rng.randint(1,4);ps=[]
            for x in candidates:
                if all(x not in ancestors(parents,y) and y not in ancestors(parents,x) for y in ps):ps.append(x)
                if len(ps)>=limit:break
            parents.append(ps);selected.append(ps[0])
        add(f"synthetic_{seed:02}",parents,selected,262144,2+seed%2,2+seed%3,'newest')
    print(json.dumps({**total,"stats":stats},sort_keys=True))
    return text

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args();text=generate()
    if args.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
