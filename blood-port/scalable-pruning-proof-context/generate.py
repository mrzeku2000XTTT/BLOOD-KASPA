#!/usr/bin/env python3
"""Exact reference fixture projection + independent per-level GHOSTDAG/MLS.
Uses actual original public Devnet archive known skip-PoW and previously measured fixed header levels. Never manufactures PoW or network proof."""
from pathlib import Path
import json,gzip,hashlib,base64,sys,subprocess,runpy
H=Path(__file__).resolve().parent;P=H.parent;ROOT=P.parent
sha=lambda b:hashlib.sha256(b).digest();le=lambda n,w=8:int(n).to_bytes(w,"little");hx=bytes.fromhex
blob=lambda b:le(len(b))+b;nums=lambda a:le(len(a))+b"".join(map(le,a))
F=P/"archive-continuous-pruning-full/source-receipt.json";A=P/"archive-context-windows/source-receipt.json"
if not F.exists():subprocess.run([sys.executable,str(F.parent/"materialize.py")],cwd=F.parent,check=True)
if "--check" in sys.argv and not (H/"archive-source.bin").exists():subprocess.run([sys.executable,str(H/"materialize.py")],cwd=H,check=True)
full=json.load(open(F));early=json.load(open(A));src=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
assert sha(src.read_bytes()).hex()==full["original_source_sha256"]==early["source_sha256"]
with gzip.open(src,"rt") as f:cfg=json.loads(next(f));heads=[json.loads(next(f))["header"] for _ in range(3056)]
assert cfg["skip_proof_of_work"] and cfg["max_block_level"]==254 and cfg["pruning_proof_m"]==16 and cfg["blockrate"]["ghostdag_k"]==20
ids=[hx(h["hash"]) for h in heads];idx={x:i for i,x in enumerate(ids)};genesis=ids[0]
levels=[254]+[x["block_level"]for x in early["frames"]]+[x["level"]for x in full["frames"][:3055-320]]
assert len(levels)==len(heads)
def raw(h):
    p=le(h["version"],2)+le(len(h["parentsByLevel"]))+b"".join(le(len(l))+b"".join(map(hx,l))for l in h["parentsByLevel"])
    p+=b"".join(hx(h[k])for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    p+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
    return p+blob(int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0"))+hx(h["pruningPoint"])
raws=list(map(raw,heads))
assert all(hashlib.blake2b(p,key=b"BlockHash",digest_size=32).digest()==i for p,i in zip(raws,ids))
for i in range(1,len(heads)):
    if i<=320:assert early["frames"][i-1]["id"]==ids[i].hex()
    else:assert full["frames"][i-321]["id"]==ids[i].hex()
pars=[[list(map(lambda x:idx[hx(x)],l))for l in h["parentsByLevel"]]for h in heads]
glob=[int(h["blueWork"],16)for h in heads]
def target(bits):
    e=bits>>24;m=bits&0xffffff
    return m>>(8*(3-e))if e<=3 else m<<(8*(e-3))
own=[(1<<256)//(target(h["bits"])+1)for h in heads]
def parents(i,l):
    return pars[i][l] if l<len(pars[i])else ([0]if pars[i]else [])
def bits(s):
    while s:
        l=s&-s;yield l.bit_length()-1;s-=l
def proof_at(point,relay):
    anc={point};stack=[point]
    while stack:
        i=stack.pop()
        for p in parents(i,0):
            if p not in anc:anc.add(p);stack.append(p)
    assert hx(heads[relay]["pruningPoint"])==ids[point]
    p=relay
    while p!=point and p:
        ps=parents(p,0);p=max(ps,key=lambda j:(glob[j],ids[j]))
    assert p==point
    rows=[]
    for l in range(255):
        chosen=sorted(i for i in anc if levels[i]>=l)
        rmap={i:j for j,i in enumerate(chosen)}
        past=[];colors=[];contexts=[]
        def rank(j):return colors[j]["work"],ids[chosen[j]]
        # Independent Python integer sets and dictionaries. The Blood
        # engine uses packed u64 bitsets with last-parent retention.
        for j,i in enumerate(chosen):
            ps=[rmap[p]for p in parents(i,l)if p in rmap]
            assert all(p<j for p in ps)
            assert all(not(past[b]>>a&1)for a in ps for b in ps if a!=b)
            assert j==0 or ps
            descendants=1<<j
            for p in ps:descendants|=past[p]
            past.append(descendants)
            if not ps:colors.append(dict(row=i,sp=None,blue=[],red=[],score=0,work=0));contexts.append({});continue
            sp=max(ps,key=rank)
            ctx=contexts[sp].copy();ctx[sp]=0;blue=[sp];red=[]
            diff=(descendants&~past[sp])&~(1<<j)
            for candidate in sorted(bits(diff),key=rank):
                if len(blue)>=21:red.append(candidate);continue
                affected=[b for b in ctx if not(past[b]>>candidate&1)and not(past[candidate]>>b&1)]
                if len(affected)>20 or any(ctx[b]>=20 for b in affected):red.append(candidate);continue
                for b in affected:ctx[b]+=1
                ctx[candidate]=len(affected);blue.append(candidate)
            score=colors[sp]["score"]+len(blue);assert score==len(ctx)
            floor=0 if l==0 else 1<<min(128,l+256-254)
            w=colors[sp]["work"]+sum(max(own[chosen[b]],floor)for b in blue);assert w<1<<192
            colors.append(dict(row=i,sp=chosen[sp],blue=[chosen[b]for b in blue],red=[chosen[b]for b in red],score=score,work=w))
            contexts.append(ctx)
        tip=max(range(len(chosen)),key=rank)
        want=chosen[tip]
        if l<=levels[point]:assert want==point,(point,l,want)
        else:assert want in parents(point,l),(point,l,want,parents(point,l))
        # Full retained ancestor proof candidate (not source's minimum
        # descriptor builder output). Maximal locally ranked tip is
        # terminal; make it last without changing topological order.
        r=colors.pop(tip);colors.append(r)
        assert len(colors)==len(chosen)
        rows.append(colors)
    for l in range(254):
        higher=rows[l+1];m={x["row"]:x for x in higher};tip=higher[-1];p=tip
        while p["score"]+16>=tip["score"] and p["sp"] is not None:p=m[p["sp"]]
        assert p["row"]in {x["row"]for x in rows[l]}
    return dict(point=point,relay=relay,rows=rows)
def geom_digest(p):
    b=b"KBSPL001"+le(p["point"])+le(len(p["rows"]))
    for rows in p["rows"]:
        b+=le(len(rows))
        for r in rows:b+=le(r["row"])+le((1<<64)-1 if r["sp"]is None else r["sp"])+nums(r["blue"])+nums(r["red"])+le(r["score"])+r["work"].to_bytes(24,"big")
    return sha(b)
def compare(d,c):
    dperiod=max(0,glob[d["relay"]]-glob[d["point"]]);cperiod=max(0,glob[c["relay"]]-glob[c["point"]])
    for l,(dl,cl)in enumerate(zip(d["rows"],c["rows"])):
        dt=dl[-1];ct=cl[-1]
        if ct["score"]<32:continue
        dm={r["row"]:r for r in dl};cm={r["row"]:r for r in cl};p=ct
        while p["row"]not in dm and p["sp"]is not None:p=cm[p["sp"]]
        if p["row"]not in dm:continue
        dw=max(0,dt["work"]-dm[p["row"]]["work"]);cw=max(0,ct["work"]-p["work"])
        return dict(level=l,common=p["row"],defender_period=dperiod,challenger_period=cperiod,defender_delta=dw,challenger_delta=cw,
            defender_total=min((1<<192)-1,dperiod+dw),challenger_total=min((1<<192)-1,cperiod+cw),superior=cperiod+cw>dperiod+dw)
    raise ValueError("fixture lacks decisive common level")
D=proof_at(2200,2653);C=proof_at(2604,3055)
assert D["rows"][0][-1]["score"]>=2000 and C["rows"][0][-1]["score"]>=2000
def apply(p):
    l=p["rows"][0];by={r["row"]:r for r in l};point=p["point"];context=by[point]["sp"];pcs=heads[context]["blueScore"];score=heads[point]["blueScore"]
    overrides={};chain=[];shortcut=None;j=point
    while True:
        chain.append(j);bs=heads[j]["blueScore"]
        if shortcut is None and (j==0 or (score>=201 and bs<=score-201)):shortcut=j
        if j==0 or bs+200<=pcs:cut=j;break
        q=by[j]["sp"];assert parents(j,0)[0]==q;overrides[j]=q;j=q
    assert shortcut is not None
    digest=b"KBSAPL01"+le(point)+le(len(l));past={}
    for row in sorted(by,key=lambda j:(glob[j],ids[j])):
        cand=set.union(set(),*(set(p)for p in pars[row]))
        if row and len(pars[row])<255:cand.add(0)
        maximal=sorted([x for x in cand if not any(x!=y and x in past[y]for y in cand)],key=lambda j:(glob[j],ids[j]),reverse=True)
        assert set(maximal)==set(parents(row,0))
        selected=overrides.get(row,maximal[0]if maximal else None);assert selected==by[row]["sp"]
        past[row]={row}.union(*(past[x]for x in maximal))
        digest+=le(row)+nums(maximal)+le((1<<64)-1 if selected is None else selected)+le(len(past[row])-1)+bytes([int(row in overrides)])
    seq=hx(heads[shortcut]["acceptedIdMerkleRoot"]);digest+=b"".join(map(le,[context,cut,shortcut,len(chain),len(overrides)]))+seq
    return dict(context=context,cutoff=cut,shortcut=shortcut,chain=len(chain),overrides=len(overrides),shortcut_sequence=seq.hex(),layout_digest=sha(digest).hex())
apply_c=apply(C)
print("apply2604",apply_c)
result=compare(D,C);reverse=compare(C,D);equal=compare(C,C);assert not equal["superior"]
for p in(D,C):
 print(p["point"],"level0",len(p["rows"][0]),p["rows"][0][-1]["score"],"total",sum(map(len,p["rows"])),"digest",geom_digest(p).hex())
print(result,reverse,equal)
# Native exact bounded binary source (materialized from source checkpoint).
s=b"KBSPS001"+le(len(ids))+b"".join(i+bytes([l])+le(len(p),4)+p for i,l,p in zip(ids,levels,raws))
# hard-bound honest source-specific level metadata alongside canonical raw.
sp=sha(s)
def emit(name,data):
    path=H/name
    if "--check" in sys.argv:assert path.read_bytes()==data,name
    else:path.write_bytes(data)
emit("archive-source.bin",s)
# ASCII chunk checkpoint transport: payload gzip exact mtime0, chunks <512KB
z=base64.b64encode(gzip.compress(s,mtime=0));ck=H/"checkpoints";ck.mkdir(exist_ok=True)
chunks=[]
for i,j in enumerate(range(0,len(z),400000)):
    name=f"archive.{i:03}.b64";ascii_chunk=z[j:j+400000];emit("checkpoints/"+name,ascii_chunk)
    chunks.append(dict(file=name,bytes=len(ascii_chunk),sha256=sha(ascii_chunk).hex()))
man=dict(raw_bytes=len(s),raw_sha256=sp.hex(),chunks=chunks)
emit("checkpoints/manifest.json",(json.dumps(man,indent=2)+"\n").encode())
def rec(p):return dict(point=p["point"],relay=p["relay"],digest=geom_digest(p).hex(),level0=len(p["rows"][0]),level0_tip=p["rows"][0][-1],counts=[len(x)for x in p["rows"]],tips=[x[-1]for x in p["rows"]])
out=dict(scope="Full known actual original Custom450 Devnet ancestor projection, explicit archival skip-PoW, not minimal builder output or current proof",source_hash=sp.hex(),source_rows=len(ids),archive_source_sha256=sha(src.read_bytes()).hex(),prior_full_receipt_sha256=sha(F.read_bytes()).hex(),prior_early_receipt_sha256=sha(A.read_bytes()).hex(),defender=rec(D),challenger=rec(C),comparison=result,reverse=reverse,equal=equal,application=apply_c)

# Exact frozen scalable generic GHOSTDAG copied byte-for-byte from
# the already verified full archive engine's staged source.
engine=P/"archive-continuous-pruning-full/engine.py"
color=runpy.run_path(str(engine),run_name="proof_stage")["transformed"]()[0]["coloring.blood"].encode()
assert sha(color).hex()=="935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8"
assert (H/"coloring.blood").read_bytes()==color
# Small genuine current test: original fixed non-skip TN10 capture
# rows6 and7, exact canonical bytes, independent previous measurements.
cap=P/"tn10-header-bundle-context/public-header-bundle.json.gz";pr=P/"tn10-header-bundle-context/source-receipt.json"
rc=json.load(open(pr));assert sha(cap.read_bytes()).hex()==rc["projection_sha256"]
rr=json.load(gzip.open(cap))["rows"];vv=[]
for i in (6,7):
    h=rr[i]["header"];a=dict(h,parentsByLevel=[x["parentHashes"]for x in h["parents"]])
    b=raw(a);id=hx(rr[i]["id"]);assert hashlib.blake2b(b,key=b"BlockHash",digest_size=32).digest()==id
    measured=rc["fixtures"]["actual_full"]["proofs"][i];assert measured["hash"]==id.hex() and int.from_bytes(hx(measured["pow"]),"little")<=target(h["bits"])
    vv.append((id,b))
cp=sha(b"KBSCUR01"+le(2)+b"".join(i+blob(b)for i,b in vv))
text='namespace kaspa.scalable_proof\npriv fn actual_current()->Vec<Raw>{['+','.join('Raw{id:unhex(b"'+i.hex()+'"),preimage:unhex(b"'+b.hex()+'")}'for i,b in vv)+']}\n'
text+='priv fn actual_current_pin()->Vec<u8>{unhex(b"'+cp.hex()+'")}\n'
emit("current_fixture.blood",text.encode())
out["current_source_pin"]=cp.hex();out["current_capture_projection_sha256"]=sha(cap.read_bytes()).hex();out["current_capture_proof_receipt_sha256"]=sha(pr.read_bytes()).hex()
out["coloring_source_sha256"]=sha(color).hex()
out["rust_sources"]={str(x.relative_to(ROOT)):sha(x.read_bytes()).hex()for x in [
    ROOT/"consensus/src/processes/pruning_proof/validate.rs",ROOT/"consensus/src/processes/pruning_proof/apply.rs",
    ROOT/"consensus/src/processes/pruning_proof/mod.rs",ROOT/"consensus/src/processes/ghostdag/protocol.rs",
    ROOT/"consensus/src/processes/parents_builder.rs",ROOT/"consensus/pow/src/lib.rs",ROOT/"consensus/core/src/config/bps.rs",
    ROOT/"consensus/core/src/config/params.rs",P/"block-work/work.blood",P/"pow-validation/pow.blood",engine]}
emit("source-receipt.json",(json.dumps(out,indent=2)+"\n").encode())
print("source",len(s),sp.hex(),"chunks",len(chunks))
