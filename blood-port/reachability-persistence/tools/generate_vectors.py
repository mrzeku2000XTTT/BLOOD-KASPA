"""Independent snapshot bytes from Python struct packing + SHA256 and
recursive selected-tree/DFS DAG witnesses. Verify exact byte digests,
restore, and continue in Blood from historical/synthetic histories.
"""
import argparse,copy,gzip,hashlib,json,random,struct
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

def covers(m,ps):
    n=len(m.p)
    g=[ancestors(ps,b) for b in range(n)]
    chains=[set(m.chain(b)) for b in range(n)]
    out=[]
    for a in range(n):
        cs={b for b in range(n) if a in g[b] and a not in chains[b]}
        roots=[b for b in cs if not ((chains[b]-{b})&cs)]
        out.append(sorted(roots,key=lambda b:m.iv[b][0]))
    return out

def wire(m,parents,events,start=1):
    w=bytearray(struct.pack("<8sHQQHI",b"KBRCH001",len(events),start,start+m.cap-1,m.depth,m.slack))
    for opcode,row,ps in events:
        w.extend(struct.pack("<BB",opcode,row))
        if opcode==1:
            w.extend(bytes([len(ps)]+ps))
    w.extend(struct.pack("<BB6Q",len(m.p),m.root,*m.stats))
    cs=covers(m,parents)
    for row,(iv,cs_) in enumerate(zip(m.iv,cs)):
        p=255 if row==0 else m.p[row]
        w.extend(struct.pack("<BBQQB",p,m.h[row],*iv,len(cs_)))
        w.extend(bytes(cs_))
    w.extend(hashlib.sha256(w).digest())
    return bytes(w)

def emit(name,parents,selected,cap,depth,slack,policy='best',start=1):
    m=Model(cap,depth,slack,start);events=[];n=len(parents)
    text=f'\ntest "{name}" {{\n    let .Some(s)=create(Interval {{start:{start},end:{start+cap-1}}},{depth},{slack}) else {{assert false;return}}\n'
    counts={"rows":0,"events":0,"bytes":0,"snapshots":0,"accepted_hints":0,"root_changes":0,"inserts":n-1,"reopens":0}
    for row in range(1,n):
        assert m.append(selected[row])==row
        events.append((1,selected[row],sorted(parents[row])))
        # Supply original declaration order, verify normalization in bytes.
        text+=f"    assert insert(mut s,{selected[row]},{parents[row]})==.Some({row})\n"
        h=max(range(row+1),key=lambda j:(m.h[j],j)) if policy=='best' else row
        prior=m.root;result=m.hint(h)
        if result is None:text+=f"    assert advance(mut s,{h}).is_none()\n"
        else:
            text+=f"    assert advance(mut s,{h})==.Some({result})\n";counts["accepted_hints"]+=1
            if prior!=m.root:events.append((2,h,[]));counts["root_changes"]+=1
        if row in (n//2,n-1):
            w=wire(m,parents[:row+1],events,start)
            digest=list(hashlib.sha256(w).digest())
            text+=f"    assert exact_snapshot(s,{row+1},{m.root},{len(events)},{len(w)},{digest})\n"
            counts["snapshots"]+=1;counts["rows"]+=row+1;counts["events"]+=len(events);counts["bytes"]+=len(w)
            if row==n//2:
                text+="    let saved=snapshot(s)\n    let .Some(reopened)=restore(saved) else {assert false;return}\n    assert same(snapshot(reopened),saved)\n    s=move reopened\n"
                counts["reopens"]+=1
    # Final snapshot already independently checked byte-for-byte by digest;
    # reopen it too for smaller groups (larger tests replay midpoint+tail).
    if n<=64:
        text+="    let final_wire=snapshot(s)\n    let .Some(end)=restore(final_wire) else {assert false;return}\n    assert same(snapshot(end),final_wire)\n    assert validate_store(end)\n"
        counts["reopens"]+=1
    if n==128:
        text+="    let before=snapshot(s)\n    assert insert(mut s,0,[0]).is_none()\n    assert same(snapshot(s),before)\n"
    text+="}\n"
    return text,counts,m.stats

def generate():
    text="""// Independent byte oracle from local pinned historical/synthetic fixtures.
namespace kaspa.reachabilitypersistence

fn same(a:[u8],b:[u8])->bool {
    if a.len()!=b.len(){return false}
    for j in 0..a.len(){if a[j]!=b[j]{return false}}
    true
}
fn exact_snapshot(s:Store,n:u64,root:u64,events:u64,bytes:u64,expected:[u8])->bool {
    if row_count(s)!=n||current_root(s)!=root||event_count(s)!=events||!validate_store(s){return false}
    let w=snapshot(s)
    if w.len()!=bytes{return false}
    same(std.crypto.sha256(w),expected)
}
"""
    total={"cases":0,"rows":0,"events":0,"bytes":0,"snapshots":0,"accepted_hints":0,"root_changes":0,"inserts":0,"reopens":0};stats=[0]*6
    def add(name,parents,selected,cap,depth,slack,policy='best',start=1,comment=None):
        nonlocal text
        if comment:text+="\n// "+comment+"\n"
        t,counts,st=emit(name,parents,selected,cap,depth,slack,policy,start)
        text+=t;total["cases"]+=1
        for k,v in counts.items():total[k]+=v
        for j,v in enumerate(st):stats[j]+=v
        print(name,len(parents),counts,st)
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
        add("historical_"+p.name[:-8],parents,selected_by_height(parents),2**24,3,5,
            comment=p.name+" SHA256 "+hashlib.sha256(raw).hexdigest()+f"; first {prefix-1} blocks + ORIGIN")
    # Synthetic irregular antichain graphs, including high-u64 coordinate
    # offset. Independent wire oracle includes exact initial positions.
    for seed in range(6):
        rng=random.Random(20261224+seed);parents=[[]];selected=[-1]
        n=33;cap=262144
        for row in range(1,n):
            candidates=list(range(row));rng.shuffle(candidates)
            if rng.random()<.5:candidates.insert(0,row-1)
            limit=rng.randint(1,4);ps=[]
            for x in candidates:
                if all(x not in ancestors(parents,y) and y not in ancestors(parents,x) for y in ps):ps.append(x)
                if len(ps)==limit:break
            parents.append(ps);selected.append(ps[0])
        start=2**64-1-cap if seed==5 else 1
        add(f"synthetic_{seed}",parents,selected,cap,2+seed%2,2+seed%3,'newest',start)
    print(json.dumps({**total,"stats":stats},sort_keys=True))
    # Independent entire tiny golden snapshot (not just digest). 
    m=Model(64,1,2);parents=[[],[0],[0],[1,2]];events=[]
    for r,sp in enumerate([0,0,1],1):
        assert m.append(sp)==r
        events.append((1,sp,parents[r]))
    assert m.hint(3)==1;events.append((2,3,[]))
    w=list(wire(m,parents,events))
    text+=f"""
test "independent complete golden bytes" {{
    let .Some(s)=create(Interval {{start:1,end:64}},1,2) else {{assert false;return}}
    assert insert(mut s,0,[0])==.Some(1)
    assert insert(mut s,0,[0])==.Some(2)
    assert insert(mut s,1,[2,1])==.Some(3)
    assert advance(mut s,3)==.Some(1)
    let expected:Vec<u8>={w}
    assert same(snapshot(s),expected)
    let .Some(reopened)=restore(expected) else {{assert false;return}}
    assert same(snapshot(reopened),expected)
    assert ancestry(reopened,2,3)==.Some(true)
    assert chain_ancestry(reopened,2,3)==.Some(false)
}}
"""
    return text

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args();text=generate()
    if args.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
