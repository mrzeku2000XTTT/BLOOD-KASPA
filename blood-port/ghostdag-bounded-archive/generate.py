"""Independent set-based GHOSTDAG oracle on complete immutable public DAGs."""
from pathlib import Path
import argparse,gzip,hashlib,json,struct
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
def le(x,n=8):return x.to_bytes(n,"little")
def hbytes(h):
    raw=le(h["version"],2)+le(len(h["parentsByLevel"]))
    for lev in h["parentsByLevel"]:
        raw+=le(len(lev))+b"".join(bytes.fromhex(x) for x in lev)
    raw+=b"".join(bytes.fromhex(h[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    raw+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
    work=bytes.fromhex(h["blueWork"]).lstrip(b"\0")
    return raw+le(len(work))+work+bytes.fromhex(h["pruningPoint"])
def own_work(bits):
    exp=bits>>24;man=bits&0xffffff
    if exp<=3:man>>=8*(3-exp);target=man
    else:target=(man<<(8*(exp-3)))&((1<<256)-1)
    assert 0<target<(1<<256)-1 and man<=0x7fffff
    return (1<<256)//(target+1)
def lit(x):
    if isinstance(x,bytes):return "["+",".join(map(str,x))+"]"
    if isinstance(x,(list,tuple)):return "["+",".join(lit(v) for v in x)+"]"
    return str(x)
def oracle(ids,work,parents,k):
    n=len(ids);anc=[];contexts=[];out=[]
    for row,ps in enumerate(parents):
        if row==0:
            assert not ps;anc.append({0});contexts.append(set());out.append((n,[],[],0,0));continue
        assert ps and all(p<row for p in ps)
        assert all(a not in anc[b] for a in ps for b in ps if a!=b)
        anc.append({row}.union(*(anc[p] for p in ps)))
        key=lambda a:(out[a][4],ids[a])
        selected=max(ps,key=key)
        # Use Python sets and recompute affected blue anticone counts,
        # intentionally not using the Blood bitpacked/cached-count representation.
        current=contexts[selected]|{selected}
        blues=[selected];reds=[]
        def anti(a,b):return a not in anc[b] and b not in anc[a]
        for candidate in sorted(anc[row]-anc[selected]-{row},key=key):
            peers={p for p in current if anti(p,candidate)}
            if len(blues)==k+1 or len(peers)>k or any(sum(anti(p,q) for q in current)>=k for p in peers):
                reds.append(candidate)
            else:
                blues.append(candidate);current.add(candidate)
        assert all(sum(anti(p,q) for q in current)<=k for p in current)
        score=out[selected][3]+len(blues)
        cumul=out[selected][4]+sum(work[p] for p in blues)
        assert score==len(current) and cumul<1<<192
        contexts.append(current);out.append((selected,blues,reds,score,cumul))
    return out
def arrays(ids,work,parents):
    offsets=[0];edges=[]
    for ps in parents:edges+=ps;offsets.append(len(edges))
    return dict(hashes=b"".join(ids),work=b"".join(w.to_bytes(24,"little") for w in work),offsets=offsets,edges=edges)
common='''namespace kaspa.ghostdag_archive

fn read_keys(h:[u8],w:[u8])->Vec<BlockKey> {
    let keys:Vec<BlockKey>=[]
    for i in 0..h.len()/32 {
        let id:Vec<u8>=[];let work:Vec<u8>=[]
        for j in 0..32 {id.push(h[i*32+j])}
        for j in 0..24 {work.push(w[i*24+j])}
        keys.push(BlockKey{hash:move id,own_work_le:move work})
    }
    keys
}
'''
def fixture_test(name,ids,work,parents,k,rows):
    a=arrays(ids,work,parents)
    lines=["let keys=read_keys("+lit(a["hashes"])+","+lit(a["work"])+")",
        "let .Some(out)=color_dag(keys,"+lit(a["offsets"])+","+lit(a["edges"])+f",{k}) else {{assert false;return}}",
        f"assert out.len()=={len(rows)}"]
    # Compact flat expected arrays avoid definition nesting limits for
    # hundreds of rows while comparing every field for every output.
    sp=[r[0] for r in rows];scores=[r[3] for r in rows]
    cw=b"".join(r[4].to_bytes(24,"little") for r in rows)
    bo=[0];be=[];ro=[0];re=[]
    for r in rows:
        be+=r[1];bo.append(len(be));re+=r[2];ro.append(len(re))
    for vn,vals,typ in [("sp",sp,"u64"),("score",scores,"u64"),("cw",cw,"u8"),("bo",bo,"u64"),("be",be,"u64"),("ro",ro,"u64"),("re",re,"u64")]:
        lines.append(f"let {vn}:Vec<{typ}>={lit(vals)}")
    lines+=["for i in 0..out.len() {",
            "    assert out[i].selected_parent==sp[i] && out[i].blue_score==score[i]",
            "    assert out[i].blues==be[bo[i]..bo[i+1]] && out[i].reds==re[ro[i]..ro[i+1]]",
            "    assert out[i].blue_work_le==cw[i*24..i*24+24]",
            "}"]
    return 'test "'+name+'" {\n'+"\n".join("    "+x for x in lines)+"\n}\n"
cases=[
 ("GorefCustom", "goref_custom_pruning_depth",220),
 ("Goref1060","goref-1060-tx-265-blocks",265),
 ("Goref5000","goref-notx-5000-blocks",511),
]
receipt={};vm=[common];native=["namespace kaspa.ghostdag_archive\n"]
for name,dirname,limit in cases:
    p=ROOT/"testing/integration/testdata/dags_for_json_tests"/dirname/"blocks.json.gz"
    with gzip.open(p,"rt") as f:
        conf=json.loads(next(f));data=[json.loads(next(f)) for _ in range(limit+1)]
    hs=[d["header"] for d in data];ids=[bytes.fromhex(h["hash"]) for h in hs];known={v:i for i,v in enumerate(ids)}
    assert all(hashlib.blake2b(hbytes(h),key=b"BlockHash",digest_size=32).digest()==ids[i] for i,h in enumerate(hs))
    work=[own_work(h["bits"]) for h in hs]
    parents=[[]]+[[known[bytes.fromhex(x)] for x in h["parentsByLevel"][0]] for h in hs[1:]]
    k=conf["blockrate"]["ghostdag_k"]
    rows=oracle(ids,work,parents,k)
    for i,r in enumerate(rows):
        assert hs[i]["blueScore"]==r[3] and int(hs[i]["blueWork"],16)==r[4],(name,i)
    print(name,"vertices",len(rows),"reds",sum(len(r[2]) for r in rows),"last score",rows[-1][3],"work",rows[-1][4])
    native.append(fixture_test(f"{name} complete archived {len(rows)} vertices and source header work",ids,work,parents,k,rows))
    n=41 if name=="GorefCustom" else 25
    pref=oracle(ids[:n],work[:n],parents[:n],k)
    assert pref[1:]==rows[1:n]
    vm.append(fixture_test(f"{name} bounded VM prefix {n}",ids[:n],work[:n],parents[:n],k,pref))
    receipt[name]=dict(source=str(p.relative_to(ROOT)),source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
        config=conf,vertices=len(rows),k=k,hashes=[x.hex() for x in ids],parents=parents,own_work=[str(x) for x in work],
        expected=[dict(selected_parent=r[0],blues=r[1],reds=r[2],blue_score=r[3],blue_work_le=r[4].to_bytes(24,'little').hex()) for r in rows],
        original_ordinary_tx_rows=[i for i,d in enumerate(data) if len(d["transactions"])>1])
# Small deliberately red synthetic DAG, varied work (raw hash tiebreak).
ids=[(i+1).to_bytes(32,"big") for i in range(12)]
parents=[[],[0],[0],[0],[1,2,3],[1,2],[4,5],[5],[6,7],[6,7],[8,9],[10]]
work=[1,3,2,1,1,8,1,5,1,2,1,1]
for k in [0,1,2,4,20]:
    rows=oracle(ids,work,parents,k)
    vm.append(fixture_test(f"independent synthetic red/blue K={k}",ids,work,parents,k,rows))
    receipt[f"synthetic K{k}"]=[dict(selected_parent=r[0],blues=r[1],reds=r[2],blue_score=r[3],blue_work_le=r[4].to_bytes(24,"little").hex()) for r in rows]
# Bitset word-boundary and exact max vertices independent test.
ids=[(i+1).to_bytes(32,"big") for i in range(512)]
work=[(i%7)+1 for i in range(512)];parents=[[]]+[[i-1] for i in range(1,512)]
rows=oracle(ids,work,parents,0)
native.append(fixture_test("exact max512 vertices and every bitset word boundary",ids,work,parents,0,rows))
# Generator only output sources and public metadata.
source_files=["consensus/src/processes/ghostdag/protocol.rs","consensus/src/processes/ghostdag/ordering.rs","consensus/src/processes/difficulty.rs","consensus/src/model/stores/ghostdag.rs"]
receipts=dict(pin=PIN,files={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in source_files},fixtures=receipt,
    scopes="topology and known compact work only; no proof/body/ordinary transaction admission; max512 public/synthetic vertices")
outputs={"oracle_tests.blood":"\n".join(vm),"native_full_tests.blood":"\n".join(native),"source-receipt.json":json.dumps(receipts,indent=2,sort_keys=True)+"\n"}
a=argparse.ArgumentParser();a.add_argument("--check",action="store_true");opt=a.parse_args()
for p,s in outputs.items():
    if opt.check:assert (HERE/p).read_text()==s,p
    else:(HERE/p).write_text(s)
