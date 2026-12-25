"""Independent Python integer/DFS/set-coloring oracle; canonical fixed
header proofs use already captured public inputs and independently checked
prior PoW vectors. No nonce search, mining or networking.
"""
import argparse,ast,hashlib,json,random,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
OUT=HERE/"oracle_tests.blood"
CANON=HERE/"canonical_tests.blood"
NONE=65535
GENESIS_BITS=0x1d02ca33
EASY=0x207fffff
HARD=0x10010000

def wbytes(w):return list(w.to_bytes(24,"big"))
def hbytes(i):return i.to_bytes(32,"big")
def own_work(bits):
    e=bits>>24;m=bits&0xffffff
    if e<=3:target=m>>(8*(3-e))
    else:target=m<<(8*(e-3))
    assert 0<target<2**256
    result=2**256//(target+1);assert 0<result<2**192
    return result
def floor_work(l,top):return 0 if l==0 else 1<<min(128,l+256-top)
def dfs(parents,b):
    todo=[b];seen=set()
    while todo:
        x=todo.pop()
        if x in seen:continue
        seen.add(x);todo.extend(parents[x])
    return seen
def color(parents,hashes,own,k):
    n=len(parents);recs=[];contexts=[]
    past=[dfs(parents,r) for r in range(n)]
    for r in range(n):
        if not r:recs.append((NONE,[],[],0,0));contexts.append(set());continue
        rank=lambda p:(recs[p][4],hashes[p])
        sp=max(parents[r],key=rank)
        context=contexts[sp]|{sp};blue=[sp];red=[]
        for c in sorted(past[r]-{r}-past[sp],key=rank):
            tentative=context|{c}
            bad=any(sum(a not in past[b] and b not in past[a] for b in tentative)>k for a in tentative)
            if bad or len(blue)>=k+1:red.append(c)
            else:blue.append(c);context=tentative
        score=len(context);work=sum(own[x] for x in context)
        assert work<2**192
        recs.append((sp,blue,red,score,work));contexts.append(context)
    return recs

def header(hid,level,score,daa,work,parents,bits):
    return dict(id=hid,level=level,score=score,daa=daa,work=work,parents=parents,bits=bits)
def hdr_literal(h):
    off=[0];flat=[]
    for ps in h["parents"]:flat+=ps;off.append(len(flat))
    return f'HeaderMeta {{hash_id:{h["id"]},level:{h["level"]},blue_score:{h["score"]},daa_score:{h["daa"]},work_be:{wbytes(h["work"])},offsets:{off},parents:{flat}}}'

def derive(pool,hs,proof,genesis,max_level,m,k):
    def raw(h,l):
        if l<len(h["parents"]):return h["parents"][l]
        return [genesis] if h["parents"] else []
    levels=[];tips=[];roots=[];anchors=[NONE]*len(proof)
    pp=proof[0][-1]
    for l,rows in enumerate(proof):
        loc={hs[r]["id"]:i for i,r in enumerate(rows)}
        parents=[[loc[p] for p in raw(hs[r],l) if p in loc] for r in rows]
        assert not parents[0]
        assert all(parents[i] and all(p<i for p in parents[i]) for i in range(1,len(rows)))
        hashes=[pool[hs[r]["id"]] for r in rows]
        own=[max(own_work(hs[r]["bits"]),floor_work(l,max_level)) for r in rows]
        recs=color(parents,hashes,own,k)
        best=max(range(len(rows)),key=lambda r:(recs[r][4],hashes[r]))
        assert best==len(rows)-1
        if l<=hs[pp]["level"]:assert rows[best]==pp
        else:assert hs[rows[best]]["id"] in raw(hs[pp],l)
        assert hs[rows[0]]["id"]==genesis or recs[best][3]>=2*m
        mapped=[]
        for i,(sp,b,r,score,w) in enumerate(recs):
            mapped.append((rows[i],NONE if sp==NONE else rows[sp],[rows[x] for x in b],[rows[x] for x in r],score,w))
        levels.append(mapped);tips.append(rows[best]);roots.append(rows[0])
    for l in range(len(proof)-1):
        up={r[0]:r for r in levels[l+1]}
        high=up[tips[l+1]];chain=[high]
        while chain[-1][1]!=NONE:chain.append(up[chain[-1][1]])
        anchor=next((x[0] for x in chain if high[4]-x[4]>m),chain[-1][0])
        assert anchor in proof[l];anchors[l]=anchor
    return levels,pp,roots,tips,anchors

def gen():
    text="""// Independent integer/DFS/set coloring oracle.
namespace kaspa.pruningproofstructure

fn eq_rows(a:[u64],b:[u64])->bool {
    if a.len()!=b.len(){return false}
    for j in 0..a.len(){if a[j]!=b[j]{return false}}
    true
}
fn row_eq(actual:DerivedRow,h:u64,sp:u64,b:[u64],r:[u64],score:u64,w:[u8])->bool {
    if actual.header!=h||actual.selected_parent!=sp||actual.blue_score!=score
        ||!eq_rows(actual.blues,b)||!eq_rows(actual.reds,r)||actual.blue_work_be.len()!=w.len(){return false}
    for j in 0..w.len(){if actual.blue_work_be[j]!=w[j]{return false}}
    true
}
"""
    metrics=dict(cases=0,occurrences=0,anchors=0,blues=0,reds=0)
    def add(name,pool,hs,proof,genesis,top,m,k,comment=None):
        nonlocal text
        if comment:text+="\n// "+comment+"\n"
        levels,pp,roots,tips,anchors=derive(pool,hs,proof,genesis,top,m,k)
        text+=f'\ntest "{name}" {{\n    let pool:Vec<u8>={list(b"".join(pool))}\n    let headers:Vec<HeaderMeta>=[\n'
        text+="\n".join("        "+hdr_literal(h)+"," for h in hs)+"\n    ]\n"
        text+=f'    let bits:Vec<u32>={[h["bits"] for h in hs]}\n    let proof:Vec<ProofRows>=[]\n'
        q=0
        while q<len(proof):
            end=q+1
            while end<len(proof) and proof[end]==proof[q]:end+=1
            row=f"ProofRows {{headers:{proof[q]}}}"
            if end-q>1:text+=f"    for j in 0..{end-q} {{proof.push({row})}}\n"
            else:text+=f"    proof.push({row})\n"
            q=end
        text+=f"    let .Ok(d)=derive_trusted(pool,headers,bits,proof,{genesis},{top},{m},64,{k}) else {{assert false;return}}\n"
        text+=f"    assert !d.canonical_pow_checked&&d.structure.pruning_point=={pp}&&eq_rows(d.structure.roots,{roots})&&eq_rows(d.structure.tips,{tips})&&eq_rows(d.structure.next_level_anchors,{anchors})\n"
        q=0
        while q<len(levels):
            end=q+1
            while end<len(levels) and levels[end]==levels[q]:end+=1
            if end-q>1:text+=f"    for l in {q}..{end} {{\n";idx="l";prefix="        "
            else:idx=str(q);prefix="    "
            for j,rec in enumerate(levels[q]):
                h,sp,b,r,s,w=rec
                text+=f"{prefix}assert row_eq(d.levels[{idx}].rows[{j}],{h},{sp},{b},{r},{s},{wbytes(w)})\n"
            if end-q>1:text+="    }\n"
            q=end
        text+="}\n"
        metrics["cases"]+=1;metrics["occurrences"]+=sum(map(len,levels));metrics["anchors"]+=len(proof)-1
        metrics["blues"]+=sum(len(r[2]) for l in levels for r in l);metrics["reds"]+=sum(len(r[3]) for l in levels for r in l)
        print(name,len(proof),sum(map(len,levels)),sum(len(r[3]) for l in levels for r in l))
    for f in sorted((ROOT/"testing/integration/testdata/dags").glob("dag*.json")):
        raw=f.read_bytes();d=json.loads(raw);ids=[d["GenesisID"]]+[x["ID"] for x in d["Blocks"]];pos={v:i for i,v in enumerate(ids)}
        pool=[v.encode().ljust(32,b"\0") for v in ids]
        parents=[[]]+[[pos[p] for p in b["Parents"]] for b in d["Blocks"]]
        recs=color(parents,pool,[own_work(GENESIS_BITS)]*len(ids),d["K"])
        for i,b in enumerate(d["Blocks"],1):
            sp,blue,red,score,w=recs[i]
            assert sp==pos[b["ExpectedSelectedParent"]] and blue==[pos[x] for x in b["ExpectedBlues"]] and red==[pos[x] for x in b["ExpectedReds"]] and score==b["ExpectedScore"]
        tip=max(range(len(ids)),key=lambda i:(recs[i][4],pool[i]))
        kept=sorted(dfs(parents,tip))
        hs=[header(r,0,recs[r][3],r,recs[r][4],[parents[r]] if r else [],GENESIS_BITS) for r in kept]
        add("original_"+f.stem,pool,hs,[list(range(len(kept)))],0,0,3,d["K"],
            comment=f"{f.name} sha256 {hashlib.sha256(raw).hexdigest()}; original independent selected/blue/red/score checks")
    pool=[hbytes(i+1) for i in range(11)]
    # Work-floor changes selected-parent rank: B2 wins true work at L0,
    # A3 wins by three floor-valued predecessors at L1.
    ps=[[],[0],[0],[1],[2],[3],[4,5]]
    hs=[header(i,1,i,i,10*i,[p,p] if i else [],GENESIS_BITS if i==2 else EASY) for i,p in enumerate(ps)]
    add("level_floor_changes_selected_parent",pool,hs,[list(range(7))]*2,0,1,1,0)
    hs=[header(i,1,i,i,10*i,[p,p] if i else [],HARD if i==2 else EASY) for i,p in enumerate(ps)]
    add("actual_own_work_above_capped_floor",pool,hs,[list(range(7))]*2,0,1,1,2)
    # Unsaturated level floor: 2^(1+256-250)=128. High levels
    # omit raw parents and use configured genesis fallback.
    hs=[header(0,250,0,0,0,[],EASY)]+[header(i,1,i,i,10*i,[[i-1],[i-1]],EASY if i!=2 else GENESIS_BITS) for i in range(1,5)]
    add("unsaturated_floor_and_upper_genesis_fallback",pool,hs,[list(range(5))]*2+[[0]]*249,0,250,1,1)
    # Cropped roots at each level; high level uses PP parent rather than PP.
    hs=[header(0,2,0,0,0,[],EASY)]
    for i in range(1,4):hs.append(header(i,2,i,i,10*i,[[i-1]]*3,EASY))
    hs.append(header(4,1,4,4,40,[[3],[3],[3]],EASY))
    hs.append(header(5,1,5,5,50,[[4],[4],[3]],EASY))
    add("cropped_non_genesis_roots",pool,hs,[[1,2,3,4,5],[1,2,3,4,5],[1,2,3]],0,2,1,2)
    for sample in range(8):
        rng=random.Random(20261224+sample)
        ps=[[]];past=[{0}]
        n=11
        for i in range(1,n-1):
            candidates=list(range(i));rng.shuffle(candidates)
            pp=[];limit=rng.randint(1,3)
            for p in candidates:
                if all(p not in past[q] and q not in past[p] for q in pp):pp.append(p)
                if len(pp)==limit:break
            ps.append(pp);past.append({i}|set().union(*(past[p] for p in pp)))
        # Last block merges surviving tips: it is final selected tip in
        # both level projections despite possible rank differences.
        ps.append([j for j in range(n-1) if not any(j in past[q] for q in range(j+1,n-1))])
        hs=[header(i,1,i,i,10*i,[p,p] if i else [],rng.choice([EASY,GENESIS_BITS,HARD,0x11010000]))
            for i,p in enumerate(ps)]
        add(f"independent_multilevel_{sample}",pool,hs,[list(range(n))]*2,0,1,1,(0,1,2,4)[sample%4])
    print(json.dumps(metrics,sort_keys=True))
    return text

def strip_comments(s):return re.sub(r"//[^\n]*","",s)
def from_hex(h):return bytes.fromhex(h)
def preimage(h):
    p=struct.pack("<HQ",h["version"],len(h["parents"]))
    for ps in h["parents"]:p+=struct.pack("<Q",len(ps))+b"".join(ps)
    p+=h["merkle"]+h["accepted"]+h["utxo"]
    p+=struct.pack("<QIQQQ",h["timestamp"],h["bits"],h["nonce"],h["daa"],h["score"])
    work=h["work"].to_bytes(24,"big").lstrip(b"\0")
    return p+struct.pack("<Q",len(work))+work+h["pruning"]
def digest(h):return hashlib.blake2b(preimage(h),key=b"BlockHash",digest_size=32).digest()
def canon_literal(h):
    fields={"version":h["version"],"level_counts":[len(ps) for ps in h["parents"]],"parents":list(b"".join(x for ps in h["parents"] for x in ps)),
      "hash_merkle_root":list(h["merkle"]),"accepted_id_merkle_root":list(h["accepted"]),"utxo_commitment":list(h["utxo"]),
      "timestamp":h["timestamp"],"bits":h["bits"],"nonce":h["nonce"],"daa_score":h["daa"],"blue_score":h["score"],"blue_work_be":wbytes(h["work"]),"pruning_point":list(h["pruning"])}
    return "kaspa.header.Header {"+", ".join(f"{k}:{v}" for k,v in fields.items())+"}"
def genesis_vectors():
    src=strip_comments((ROOT/"consensus/core/src/config/genesis.rs").read_text())
    mu=strip_comments((ROOT/"crypto/muhash/src/lib.rs").read_text())
    empty=bytes(int(x,16) for x in re.findall(r"0x[0-9a-fA-F]+",re.search(r"const EMPTY_MUHASH: Hash = Hash::from_bytes\(\[(.*?)\]\)",mu,re.S).group(1)))
    out=[]
    for name,const,top in [("mainnet","GENESIS",225),("testnet","TESTNET_GENESIS",250),("simnet","SIMNET_GENESIS",250),("devnet","DEVNET_GENESIS",250)]:
        body=re.search(rf"pub const {const}: GenesisBlock = GenesisBlock \{{(.*?)\n\}};",src,re.S).group(1)
        def raw(k):return bytes(int(x,16) for x in re.findall(r"0x[0-9a-fA-F]+",re.search(rf"{k}: Hash::from_bytes\(\[(.*?)\]\)",body,re.S).group(1)))
        def number(k):return int(re.search(rf"{k}: ([\w]+),",body).group(1).replace("_",""),0)
        claim=raw("hash");assert len(claim)==32
        h=dict(version=number("version"),parents=[],merkle=raw("hash_merkle_root"),accepted=bytes(32),
            utxo=empty if "utxo_commitment: EMPTY_MUHASH" in body else raw("utxo_commitment"),
            timestamp=number("timestamp"),bits=number("bits"),nonce=number("nonce"),daa=number("daa_score"),
            score=0,work=0,pruning=bytes(32))
        assert digest(h)==claim,(name,digest(h).hex(),claim.hex())
        out.append((name,h,claim,top))
    return out
def rest_header(h):
    return dict(version=int(h["version"]),parents=[[from_hex(p) for p in ps["parentHashes"]] for ps in h["parents"]],
        merkle=from_hex(h["hashMerkleRoot"]),accepted=from_hex(h["acceptedIdMerkleRoot"]),utxo=from_hex(h["utxoCommitment"]),
        timestamp=int(h["timestamp"]),bits=int(h["bits"]),nonce=int(h["nonce"]),daa=int(h["daaScore"]),score=int(h["blueScore"]),
        work=int(h["blueWork"],16),pruning=from_hex(h["pruningPoint"]))
def canon_gen():
    text="// Fixed canonical header oracles; no nonce search.\nnamespace kaspa.pruningproofstructure\n"
    gene=genesis_vectors();tn=gene[1][2]
    for name,h,claim,top in gene:
        text+=f'''
test "canonical {name} genesis full levels" {{
    let h={canon_literal(h)}
    let claim:Vec<u8>={list(claim)}
    let proof:Vec<ProofRows>=[]
    for j in 0..{top+1}{{proof.push(ProofRows {{headers:[0]}})}}
    let .Ok(d)=derive_canonical([ClaimedHeader {{header:move h,claimed_hash:claim.clone()}}],proof,claim,{top},1000,64,4) else {{assert false;return}}
    assert d.canonical_pow_checked&&d.levels.len()=={top+1}&&d.structure.pruning_point==0
    for j in 0..{top+1} {{
        assert row_eq(d.levels[j].rows[0],0,ORIGIN_PARENT,[],[],0,{wbytes(0)})
        if j<{top}{{assert d.structure.next_level_anchors[j]==0}}
    }}
    assert d.structure.next_level_anchors[{top}]==ORIGIN_PARENT
}}
'''
    base=ROOT/"blood-port/live-header-fixtures/fixtures"
    entries=json.loads((base/"tn10-getblocks.json").read_text())["capture"]["response"]["blocks"]
    prior=(ROOT/"blood-port/pow-validation/pow_tests.blood").read_text()
    # Independent fixed PoW vectors generated previously by Nettle/SP800-185,
    # not derived from this Blood implementation. Check header identity
    # again via stdlib here and derive level via independent integer bit length.
    seen=set();count=0
    for b in entries:
        claim=from_hex(b["verboseData"]["hash"])
        if claim in seen:continue
        seen.add(claim);h=rest_header(b["header"]);assert digest(h)==claim
        block=re.search(rf'test "archive header {count}" \{{(.*?)\n\}}',prior,re.S).group(1)
        pow_le=bytes(ast.literal_eval(re.search(r"assert p.pow_le == (\[[^\n]*\])",block).group(1)))
        level=max(0,250-int.from_bytes(pow_le,"little").bit_length())
        count+=1
        print("canonical captured",claim.hex(),level)
        text+=f'''
test "canonical supplied archived header {count-1}" {{
    let h={canon_literal(h)}
    let claim:Vec<u8>={list(claim)}
    let .Ok(r)=check_canonical_headers([ClaimedHeader {{header:move h,claimed_hash:claim.clone()}}],{list(tn)},250,64) else {{assert false;return}}
    assert r.headers[0].level=={level}&&r.headers[0].blue_score=={h["score"]}&&r.headers[0].daa_score=={h["daa"]}
    assert r.bits[0]=={h["bits"]}&&r.pow_digests_le[0].bytes=={list(pow_le)}
    assert proof_hash(r.pool,r.headers[0].hash_id)==claim
    assert r.headers[0].parents.len()=={sum(map(len,h["parents"]))}
    assert r.headers[0].offsets.len()=={len(h["parents"])+1}
}}
'''
        if count==1:
            changed=dict(h,timestamp=h["timestamp"]+1)
            text+=f'''
test "canonical predetermined timestamp mutation invalid PoW" {{
    let h={canon_literal(changed)}
    let claim:Vec<u8>={list(digest(changed))}
    assert check_canonical_headers([ClaimedHeader {{header:move h,claimed_hash:claim}}],{list(tn)},250,64) is .Err(.InvalidPow(0))
}}
test "canonical valid isolated non-genesis cannot form complete proof" {{
    let h={canon_literal(h)}
    let proof:Vec<ProofRows>=[]
    for j in 0..251{{proof.push(ProofRows {{headers:[0]}})}}
    assert derive_canonical([ClaimedHeader {{header:move h,claimed_hash:{list(claim)}}}],proof,{list(tn)},250,1000,64,4) is .Err(.Shape(.WrongBlockLevel))
}}
'''
    incomplete=json.loads((base/"tn10-headers.json").read_text())["blocks"]
    for n,entry in enumerate(incomplete[:2]):
        b=entry["response"];h=rest_header(b["header"]);claim=from_hex(b["verboseData"]["hash"]);assert digest(h)!=claim
        text+=f'''
test "canonical incomplete REST projection {n}" {{
    let h={canon_literal(h)}
    assert check_canonical_headers([ClaimedHeader {{header:move h,claimed_hash:{list(claim)}}}],{list(tn)},250,64) is .Err(.InvalidClaimedIdentity(0))
}}
'''
    return text
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args()
    for path,text in [(OUT,gen()),(CANON,canon_gen())]:
        if args.check:assert path.read_text()==text
        else:path.write_text(text)
