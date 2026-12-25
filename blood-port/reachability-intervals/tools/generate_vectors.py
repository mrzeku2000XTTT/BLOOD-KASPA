"""Independent fixed-root interval allocator + direct DFS relation oracle.

Matches pinned Rust supported algorithm using recursive subtree size and
preorder allocation, unlike Blood's reverse-ID sizing/topological propagation.
Future covering sets are independently extracted as minimal off-chain future
roots from complete ancestor closures, not derived by insertion/binary search.
"""
import argparse
import gzip
import hashlib
import json
import math
import random
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
SOURCE=HERE.parents[1]/"testing/integration/testdata"
OUT=HERE/"oracle_tests.blood"


def closure(parents,q):
    todo=[q];seen=set()
    while todo:
        i=todo.pop()
        if i in seen:continue
        seen.add(i);todo.extend(parents[i])
    return seen


def chain(selected,q):
    out={q}
    while q:
        q=selected[q];out.add(q)
    return out


def len_iv(iv):return iv[1]-iv[0]+1


def split_exp(iv,sizes):
    extra=len_iv(iv)-sum(sizes)
    assert extra>=0 and sum(sizes)>0
    biases=[]
    if extra:
        high=max(sizes)
        weights=[2.0**(s-high) for s in sizes]
        denom=sum(weights)
        left=extra
        for j,w in enumerate(weights):
            if j==len(weights)-1:a=left
            else:
                raw=extra*(w/denom)
                floor=math.floor(raw)
                a=min(left,floor+int(raw-floor>=0.5))
            biases.append(a);left-=a
    else:biases=[0]*len(sizes)
    start=iv[0];out=[]
    for size,bias in zip(sizes,biases):
        n=size+bias;out.append((start,start+n-1));start+=n
    assert start==iv[1]+1
    return out


def allocate(selected,capacity):
    n=len(selected);children=[[] for _ in selected]
    intervals=[(1,capacity)];reindexes=0;receipts={}
    def subtree(x):return 1+sum(subtree(c) for c in children[x])
    def redistribute(x):
        if not children[x]:return
        a,b=intervals[x]
        parts=split_exp((a,b-1),[subtree(c) for c in children[x]])
        for child,iv in zip(children[x],parts):
            intervals[child]=iv
            redistribute(child)
    for row in range(1,n):
        sp=selected[row];a,b=intervals[sp]
        left=intervals[children[sp][-1]][1]+1 if children[sp] else a
        remaining=(left,b-1);children[sp].append(row)
        k=len_iv(remaining)
        assert k>=0
        if k:
            intervals.append((left,left+(k+1)//2-1))
        else:
            intervals.append(remaining)
            cur=row
            while len_iv(intervals[cur])<subtree(cur):
                assert cur!=0,"root capacity too small"
                cur=selected[cur]
            redistribute(cur);reindexes+=1
        if row==n//2:receipts[row]=(intervals[:],reindexes)
    receipts[n-1]=(intervals[:],reindexes)
    return intervals,reindexes,receipts


def masks(rows,n):
    bits=[0]*((n+7)//8)
    for x in rows:bits[x//8]|=1<<(x%8)
    return bits


def expected(parents,selected,intervals):
    n=len(parents)
    dag=[closure(parents,q) for q in range(n)]
    chains=[chain(selected,q) for q in range(n)]
    fcs=[]
    for a in range(n):
        # Minimal selected-tree roots in the off-chain DAG future of a;
        # no actual future-cover insertion/search algorithm.
        cs={x for x in range(n) if a in dag[x] and a not in chains[x]}
        roots=[x for x in cs if not ((chains[x]-{x}) & cs)]
        fcs.append(sorted(roots,key=lambda x:intervals[x][0]))
    return dag,chains,fcs


def emit(name,parents,selected,capacity):
    n=len(parents)
    intervals,reindexes,receipts=allocate(selected,capacity)
    dag,chains,fcs=expected(parents,selected,intervals)
    text=f'\ntest "{name}" {{\n    let .Some(s)=initialize(Interval {{start:1,end:{capacity}}}) else {{assert false;return}}\n'
    for row in range(1,n):
        text+=f'    assert append(mut s,{selected[row]},{parents[row]})==.Some({row})\n'
        if row in receipts and row!=n-1:
            ivs,rs=receipts[row]
            for i,(a,b) in enumerate(ivs):text+=f'    assert row_is(s,{i},{a},{b})\n'
            text+=f'    assert reindex_count(s)=={rs}\n    assert verify_all(s)\n'
    text+=f'    assert count(s)=={n} && reindex_count(s)=={reindexes} && verify_all(s)\n'
    for i,(a,b) in enumerate(intervals):
        text+=f'    assert row_is(s,{i},{a},{b})\n'
        text+=f'    assert row_height(s,{i})==.Some({len(chains[i])-1})\n'
        text+=f'    assert cover_is(s,{i},{fcs[i]})\n'
        text+=f'    assert match_masks(s,{i},{masks(dag[i],n)},{masks(chains[i],n)})\n'
    if n==128:
        text+=f'    assert append(mut s,0,[0]).is_none()\n    assert count(s)=={n} && reindex_count(s)=={reindexes} && verify_all(s)\n'
    text+='}\n'
    return text,n*n,n,reindexes


def selected_by_height(parents):
    # Historical Rust DagBuilder::add_block test selects max parent height,
    # last supplied parent on equal heights (Iterator.max_by_key).
    selected=[-1];height=[0]
    for ps in parents[1:]:
        _,p=max(enumerate(ps),key=lambda pair:(height[pair[1]],pair[0]))
        selected.append(p);height.append(height[p]+1)
    return selected


def generate():
    text='''// Generated from local pinned upstream source datasets and fixed-root oracle.
namespace kaspa.intervals

fn cover_is(s:Index,row:u64,expected:[u64])->bool {
    let .Some(v)=covering_set(s,row) else {return false}
    if v.len()!=expected.len(){return false}
    for j in 0..v.len(){if v[j]!=expected[j]{return false}}
    true
}
fn match_masks(s:Index,desc:u64,dag:[u8],chain:[u8])->bool {
    for a in 0..count(s) {
        let in_dag=((dag[a/8].to_u64()>>(a%8))&1)!=0
        let in_chain=((chain[a/8].to_u64()>>(a%8))&1)!=0
        if is_dag_ancestor(s,a,desc)!=.Some(in_dag){return false}
        if is_chain_ancestor(s,a,desc)!=.Some(in_chain){return false}
        if is_strict_chain_ancestor(s,a,desc)!=.Some(in_chain&&a!=desc){return false}
    }
    true
}
'''
    files=[];counts={"pairs_each":0,"rows":0,"reindexes":0}
    for p in sorted((SOURCE/"dags").glob("dag*.json")):
        raw=p.read_bytes();d=json.loads(raw)
        ids=["origin",d["GenesisID"]]+[b["ID"] for b in d["Blocks"]]
        pos={v:i for i,v in enumerate(ids)}
        parents=[[],[0]]+[[pos[x] for x in b["Parents"]] for b in d["Blocks"]]
        selected=[-1,0]+[pos[b["ExpectedSelectedParent"]] for b in d["Blocks"]]
        sha=hashlib.sha256(raw).hexdigest()
        text+=f'\n// {p.name} SHA256 {sha}\n'
        out,pairs,n,rs=emit(f"original {p.stem} fixed-root intervals and exhaustive graph oracle",parents,selected,len(ids)*2+3)
        text+=out;files.append((p.name,sha,n))
        counts["pairs_each"]+=pairs;counts["rows"]+=n;counts["reindexes"]+=rs
    for p in sorted((SOURCE/"reachability").glob("*.json.gz")):
        raw=p.read_bytes()
        full=json.loads(gzip.decompress(raw))
        prefix=64 if "2^12" in p.name else 96 if "2^13" in p.name else 128
        blocks=full[:prefix-1]
        ids=["origin"]+[b["id"] for b in blocks];pos={v:i for i,v in enumerate(ids)}
        parents=[[],[0]]+[[pos[x] for x in b["parents"]] for b in blocks[1:]]
        assert len(parents)==prefix and len(set(ids))==prefix
        selected=selected_by_height(parents)
        sha=hashlib.sha256(raw).hexdigest()
        text+=f'\n// {p.name} SHA256 {sha}; first {prefix-1} blocks + ORIGIN.\n'
        out,pairs,n,rs=emit(f"historical {p.name[:-8]} fixed-root prefix {prefix}",parents,selected,prefix*2+3)
        text+=out;files.append((p.name,sha,n))
        counts["pairs_each"]+=pairs;counts["rows"]+=n;counts["reindexes"]+=rs
    rng=random.Random(20261224)
    for i in range(8):
        n=22;parents=[[]];selected=[-1]
        for row in range(1,n):
            order=list(range(row));rng.shuffle(order)
            limit=1+rng.randrange(4);ps=[]
            for x in order:
                if all(x not in closure(parents,y) and y not in closure(parents,x) for y in ps):ps.append(x)
                if len(ps)>=limit:break
            parents.append(ps);selected.append(rng.choice(ps))
        out,pairs,n,rs=emit(f"independent synthetic DAG {i:02}",parents,selected,n+i)
        text+=out;counts["pairs_each"]+=pairs;counts["rows"]+=n;counts["reindexes"]+=rs
    assert len(files)==12
    return text,files,counts


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true")
    opt=parser.parse_args();text,files,counts=generate()
    if opt.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
    for name,sha,n in files:print(name,n,sha)
    print("12 public fixture cases + 8 synthetic DAGs; independent coverage",counts)
