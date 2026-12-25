"""Independent public genesis and GHOSTDAG fixture metadata witnesses,
synthetic multi-level shape/anchor cases. Uses raw bytes/integers and DFS
rather than Blood's interned-pool and incremental closure implementation.
"""
import argparse,copy,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
SOURCE=ROOT/"testing/integration/testdata"
OUT=HERE/"oracle_tests.blood"
NONE=65535
WORK=1539502703 # exact constant own work in six old GHOSTDAG fixtures
LIMIT=(2**64-1)//2

def work(w):return list(w.to_bytes(24,"big"))
def hbytes(i):return i.to_bytes(32,"big")
def record(hid,level,score,daa,globalwork,parents):
    return {"hash":hid,"level":level,"score":score,"daa":daa,"work":globalwork,"parents":parents}
def witness(rows,selected,scores,works):
    return {"rows":rows,"selected":selected,"scores":scores,"works":works}
def chain_witness(rows,scores=None,base=2**128):
    if scores is None:scores=list(range(len(rows)))
    return witness(rows,[NONE]+rows[:-1],scores,[base*v for v in scores])

def dfs(parents,node):
    todo=[node];seen=set()
    while todo:
        x=todo.pop()
        if x in seen:continue
        seen.add(x);todo.extend(parents[x])
    return seen

def oracle(pool,headers,levels,genesis,maxlevel,m,parentcap):
    assert 0<m<=LIMIT and 0<=maxlevel<256 and len(levels)==maxlevel+1 and len(set(pool))==len(pool)
    assert all(0<=h["score"]<LIMIT and 0<=h["daa"]<LIMIT for h in headers)
    def raw(h,l):
        if l<len(h["parents"]):return h["parents"][l]
        return [genesis] if h["parents"] else []
    pp=levels[0]["rows"][-1]
    tips=[None]*len(levels);anchors=[NONE]*len(levels)
    for l in reversed(range(len(levels))):
        lv=levels[l];ids=lv["rows"];assert ids and len(ids)==len(set(ids))
        loc={r:i for i,r in enumerate(ids)}
        # Rebuild graph by looking up raw hash references in whole proof
        # level. Omitted raw references outside the level are discarded.
        hp={headers[r]["hash"]:r for r in ids}
        parents={}
        score=dict(zip(ids,lv["scores"]));gdwork=dict(zip(ids,lv["works"]));selected=dict(zip(ids,lv["selected"]))
        rank=lambda row:(gdwork[row],pool[headers[row]["hash"]])
        for i,r in enumerate(ids):
            hdr=headers[r];assert hdr["level"]>=l and hdr["level"]<=maxlevel
            assert hdr["parents"] or hdr["hash"]==genesis
            assert len(raw(hdr,0))<=parentcap
            assert all(pool[p]!=bytes([254])*32 for ps in hdr["parents"] for p in ps)
            ps=[hp[p] for p in raw(hdr,l) if p in hp]
            assert all(loc[p]<i and headers[p]["work"]<hdr["work"] for p in ps)
            assert len(ps)==len(set(ps))
            parents[r]=ps
            for p in ps:
                assert not (set(ps)-{p})&dfs(parents,p)
            if not ps:
                assert i==0 and selected[r]==NONE and score[r]==0 and gdwork[r]==0
            else:
                sp=max(ps,key=rank);assert selected[r]==sp
                possible=dfs(parents,r)-dfs(parents,sp)|{sp}
                possible.discard(r)
                assert 0<score[r]-score[sp]<=len(possible) and gdwork[r]>gdwork[sp]
        tip=max(ids,key=rank);assert tip==ids[-1]
        if l<=headers[pp]["level"]:assert tip==pp
        else:assert headers[tip]["hash"] in raw(headers[pp],l)
        assert headers[ids[0]]["hash"]==genesis or score[tip]>=2*m
        if l+1<len(levels):
            upper=levels[l+1]
            us=dict(zip(upper["rows"],upper["scores"]));up=dict(zip(upper["rows"],upper["selected"]))
            high=tips[l+1];path=[high]
            while up[path[-1]]!=NONE:path.append(up[path[-1]])
            # First ancestor STRICTLY beyond requested score depth, else
            # origin child. This deliberately is not a node-count walk.
            anchor=next((r for r in path if us[high]-us[r]>m),path[-1])
            assert anchor in ids;anchors[l]=anchor
        tips[l]=tip
    return pp,[w["rows"][0] for w in levels],tips,[len(w["rows"]) for w in levels],anchors

def header_literal(h):
    off=[0];flat=[]
    for ps in h["parents"]:flat+=ps;off.append(len(flat))
    return f'HeaderMeta {{hash_id:{h["hash"]},level:{h["level"]},blue_score:{h["score"]},daa_score:{h["daa"]},work_be:{work(h["work"])},offsets:{off},parents:{flat}}}'

def level_literal(l):
    return f'LevelWitness {{headers:{l["rows"]},selected:{l["selected"]},scores:{l["scores"]},work_be:{sum((work(w) for w in l["works"]),[])}}}'

def emit(name,pool,headers,levels,genesis,maxlevel,m,parentcap):
    pp,roots,tips,counts,anchors=oracle(pool,headers,levels,genesis,maxlevel,m,parentcap)
    t=f'\ntest "{name}" {{\n    let pool:Vec<u8>={list(b"".join(pool))}\n    let headers:Vec<HeaderMeta>=[\n'
    t+="\n".join("        "+header_literal(h)+"," for h in headers)+"\n    ]\n"
    t+="    let levels:Vec<LevelWitness>=[]\n"
    # Compress identical consecutive witness levels in generated source;
    # real genesis has 226/251 occurrences, not a fabricated low max.
    q=0
    while q<len(levels):
        end=q+1
        while end<len(levels) and levels[end]==levels[q]:end+=1
        if end-q>1:t+=f"    for j in 0..{end-q} {{levels.push({level_literal(levels[q])})}}\n"
        else:t+=f"    levels.push({level_literal(levels[q])})\n"
        q=end
    t+=f"    let .Ok(r)=inspect(pool,headers,levels,{genesis},{maxlevel},{m},{parentcap}) else {{assert false;return}}\n"
    t+=f"    assert r.pruning_point=={pp}&&same(r.roots,{roots})&&same(r.tips,{tips})&&same(r.counts,{counts})&&same(r.next_level_anchors,{anchors})\n}}\n"
    return t,sum(counts),len(headers),len(anchors)-1

def gen():
    text="""// Independently generated structure metadata from pinned genesis and
// original GHOSTDAG fixtures plus synthetic multi-level witnesses.
namespace kaspa.pruningproofstructure

fn same(a:[u64],b:[u64])->bool {
    if a.len()!=b.len(){return false}
    for j in 0..a.len(){if a[j]!=b[j]{return false}}
    true
}
"""
    totals={"cases":0,"occurrences":0,"unique_headers":0,"anchors":0}
    def add(name,pool,headers,levels,genesis,maxlevel,m,parentcap,comment=None):
        nonlocal text
        if comment:text+="\n// "+comment+"\n"
        body,occ,uniq,anch=emit(name,pool,headers,levels,genesis,maxlevel,m,parentcap)
        text+=body;totals["cases"]+=1;totals["occurrences"]+=occ;totals["unique_headers"]+=uniq;totals["anchors"]+=anch
        print(name,occ,uniq,anch)
    genesis=re.sub(r"//[^\n]*","",(ROOT/"consensus/core/src/config/genesis.rs").read_text())
    configs=(ROOT/"consensus/core/src/config/params.rs").read_text()
    for const,network in [("GENESIS","MAINNET"),("TESTNET_GENESIS","TESTNET"),("SIMNET_GENESIS","SIMNET"),("DEVNET_GENESIS","DEVNET")]:
        match=re.search(rf"pub const {const}: GenesisBlock = GenesisBlock \{{(.*?)\n\}};",genesis,re.S)
        block=match.group(1)
        raw=re.search(r"hash: Hash::from_bytes\(\[(.*?)\]\)",block,re.S).group(1)
        h=bytes(int(v,16) for v in re.findall(r"0x[0-9a-fA-F]+",raw))
        assert len(h)==32,"genesis hash metadata must be exactly Hash32"
        daa=int(re.search(r"daa_score: ([\d_]+),",block).group(1).replace("_",""))
        conf=re.search(rf"pub const {network}_PARAMS: Params = Params \{{(.*?)\n\}};",configs,re.S).group(1)
        maxlevel=int(re.search(r"max_block_level: (\d+),",conf).group(1))
        add("pinned_"+network.lower()+"_genesis_structure",[h],[record(0,maxlevel,0,daa,0,[])],
            [witness([0],[NONE],[0],[0])]*(maxlevel+1),0,maxlevel,1000,255,
            comment=f"pinned config/genesis.rs {const}, hash {h.hex()}; metadata-only genesis proof")
    for path in sorted((SOURCE/"dags").glob("dag*.json")):
        raw=path.read_bytes();d=json.loads(raw)
        ids=[d["GenesisID"]]+[x["ID"] for x in d["Blocks"]];pos={v:i for i,v in enumerate(ids)}
        pool=[v.encode().ljust(32,b"\0") for v in ids]
        parents=[[]]+[[pos[p] for p in b["Parents"]] for b in d["Blocks"]]
        scores=[0]+[b["ExpectedScore"] for b in d["Blocks"]]
        chosen=[NONE]+[pos[b["ExpectedSelectedParent"]] for b in d["Blocks"]]
        tip=max(range(len(ids)),key=lambda i:(scores[i]*WORK,pool[i]))
        old=sorted(dfs(parents,tip));mapping={r:i for i,r in enumerate(old)}
        headers=[record(r,0,scores[r],r,scores[r]*WORK,[parents[r]] if r else []) for r in old]
        l=witness(list(range(len(old))),[mapping[chosen[r]] if r else NONE for r in old],[scores[r] for r in old],[scores[r]*WORK for r in old])
        add("public_"+path.stem+"_selected_past",pool,headers,[l],0,0,3,64,
            comment=f"{path.name} SHA256 {hashlib.sha256(raw).hexdigest()}; old expected score and constant fixture work, synthetic level 0 proof view")
    # Multi-level chain with PP level 1 and higher tip as PP's L2 parent.
    pool=[hbytes(i+1) for i in range(7)]
    hs=[record(0,2,0,0,0,[])]
    for i in range(1,4):hs.append(record(i,2,i,i,2**130*i,[[i-1]]*3))
    hs.append(record(4,1,4,4,2**130*4,[[3],[3],[3]]))
    hs.append(record(5,1,5,5,2**130*5,[[4],[4],[3]]))
    add("multilevel_genesis_anchored",pool,hs,[chain_witness([0,1,2,3,4,5]),chain_witness([0,1,2,3,4,5]),chain_witness([0,1,2,3])],0,2,1,16)
    add("multilevel_pruned_non_genesis_roots",pool,hs,[chain_witness([1,2,3,4,5]),chain_witness([1,2,3,4,5]),chain_witness([1,2,3])],0,2,1,16)
    # Missing explicit high parents maps to genesis for non-genesis
    # headers; the high proof can consist solely of genesis and clamp.
    h=[record(0,2,0,0,0,[]),record(1,0,1,1,1,[[0]])]
    add("implicit_genesis_parent_fallback",pool,h,[chain_witness([0,1]),chain_witness([0]),chain_witness([0])],0,2,3,16)
    # score jump of 2 (one extra merge blue); selected parent by work, not
    # header sequence, compare 192-bit work/tie in same level.
    h=[record(0,0,0,0,0,[]),record(1,0,1,1,2**191,[[0]]),record(2,0,1,2,2**191,[[0]]),record(3,0,3,3,2**191+99,[[1,2]])]
    l=witness([0,1,2,3],[NONE,0,0,2],[0,1,1,3],[0,2**191,2**191,2**191+1])
    add("equal_work_hash_tie_u192",pool,h,[l],0,0,1,16)
    # Non-unit score crosses a cross-level M boundary on a selected path,
    # with a color witness using 2 mergeset blues in higher level.
    h=[record(0,1,0,0,0,[]),record(1,1,1,1,10,[[0],[0]]),
       record(2,1,1,2,10,[[0],[0]]),record(3,1,3,3,30,[[1,2],[1,2]]),
       record(4,1,4,4,40,[[3],[3]]),record(5,1,5,5,50,[[4],[4]])]
    l=witness([0,1,2,3,4,5],[NONE,0,0,2,3,4],[0,1,1,3,4,5],[0,10,10,30,40,50])
    add("nonunit_score_cross_level",pool,h,[l,l],0,1,2,16)
    print(totals)
    return text

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args();text=gen()
    if args.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
