#!/usr/bin/env python3
"""Independent immutable public archive/capture topology & cutoff oracle.
No nonce search, generated proof, network, or accepted-current-state claim."""
from pathlib import Path
import gzip,json,hashlib,re,sys
HERE=Path(__file__).resolve().parent;P=HERE.parent;ROOT=P.parent
sha=lambda x:hashlib.sha256(x).digest();le=lambda n,w=8:int(n).to_bytes(w,"little");hx=bytes.fromhex
blob=lambda b:le(len(b))+b
ORIGIN=b"\xfe"*32;zero=b"\0"*32
G=json.load(open(P/"genesis-bootstrap/source-receipt.json"))["fixtures"]
A=json.load(open(P/"archive-context-windows/source-receipt.json"))
CAP=P/"tn10-header-bundle-context/public-header-bundle.json.gz"
R=json.load(open(P/"tn10-header-bundle-context/source-receipt.json"))
C=json.load(gzip.open(CAP))
assert sha(CAP.read_bytes()).hex()==R["projection_sha256"]
assert C["original_batch_sha256"]==R["original_batch_sha256"]
src=ROOT/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
assert sha(src.read_bytes()).hex()==A["source_sha256"]
with gzip.open(src,"rt") as f:cfg=json.loads(next(f));AH=[json.loads(next(f))["header"] for _ in range(321)]
assert cfg["skip_proof_of_work"] and cfg["blockrate"]["finality_depth"]==200
def header(h,arch):
    lev=h["parentsByLevel"] if arch else [x["parentHashes"] for x in h["parents"]]
    levels=[[hx(y) for y in l] for l in lev]
    i=hx(h["hash"]) if arch else None
    p=le(h["version"],2)+le(len(levels))+b"".join(le(len(l))+b"".join(l) for l in levels)
    p+=b"".join(hx(h[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    p+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
    p+=blob(int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0"))+hx(h["pruningPoint"])
    actual=hashlib.blake2b(p,key=b"BlockHash",digest_size=32).digest()
    return dict(id=actual,raw=p,lev=levels,score=int(h["blueScore"]),work=int(h["blueWork"],16),seq=hx(h["acceptedIdMerkleRoot"]),header_root=hx(h["hashMerkleRoot"]))
a=[header(h,True) for h in AH];c=[header(x["header"],False) for x in C["rows"]]
for i,x in enumerate(a):
    assert x["id"]==hx(AH[i]["hash"])
    if i:assert x["raw"]==hx(A["source_rows"][i-1]["header_preimage"]) and x["id"]==hx(A["source_rows"][i-1]["id"])
for i,x in enumerate(c):
    assert x["id"]==hx(C["rows"][i]["id"])
gtn=hx(G["Testnet10"]["genesis_hash"]);gdev=hx(G["Devnet"]["genesis_hash"])
def source_pin(rows):
    return sha(b"KBTN1001"+le(len(rows))+b"".join(x["id"]+blob(x["raw"]) for x in rows))
assert source_pin(c).hex()==R["fixtures"]["actual_full"]["pin"]
def chain(rows,point,f,genesis,arch=True,eligible=None):
    by={x["id"]:x for x in rows};p=by[point];walk=[p];state=sha(b"KBPSCS01"+bytes([int(arch)])+le(f)+genesis+point)
    if eligible is None:eligible=set(by)
    ctx=None;cut=None;shortcut=None
    first=p["lev"][0][0] if p["lev"] else p["id"]
    if point==genesis:ctx=0;cut=p;shortcut=p
    else:
        while True:
            x=walk[-1]
            if not x["lev"]:break
            n=x["lev"][0][0]
            if n not in eligible:break
            y=by[n];walk.append(y)
            assert x["score"]>y["score"] and x["work"]>y["work"]
            if ctx is None:ctx=y["score"]
            if shortcut is None and ((p["score"]<f+1 and n==genesis) or (p["score"]>=f+1 and (y["score"]<=p["score"]-f-1 or n==genesis))):shortcut=y
            if n==genesis or min(2**64-1,y["score"]+f)<=ctx:cut=y;break
    for x in walk:state=sha(b"KBPSCR01"+state+x["id"]+blob(x["raw"]))
    expect=b"" if cut else walk[-1]["lev"][0][0]
    return dict(point=point,point_score=p["score"],context_parent=first,context_score=ctx,steps=len(walk),ids=[x["id"] for x in walk],complete=cut is not None,
      cutoff=cut["id"] if cut else b"",cutoff_score=cut["score"] if cut else None,shortcut=shortcut["id"] if shortcut else b"",shortcut_score=shortcut["score"] if shortcut else None,
      shortcut_seq=shortcut["seq"] if shortcut else b"",expected_next=expect,transcript=state)
def layout(rows,point,f,genesis,arch,trusted,tail,bodies):
    by={x["id"]:x for x in rows};s=chain(rows,point,f,genesis,arch,set(trusted)|set(tail))
    order=sorted(rows,key=lambda x:(x["work"],x["id"]))
    # Generate a wholly independent set-based ancestry oracle, whereas
    # implementation uses row-indexed bitsets and ordered maxima.
    past={};out=[];absd=[];absh=[]
    overrides=dict(zip(s["ids"][:-1],s["ids"][1:]))
    def uniq(l,x):
        if x not in l:l.append(x)
    for x in order:
        ids=[];missing=[]
        for l,lev in enumerate(x["lev"]):
            for y in lev:
                uniq(ids,y)
                if y not in by:uniq(missing,y);uniq(absd if l==0 else absh,y)
        if x["lev"] and len(x["lev"])<(255 if arch else 251) and genesis in by:uniq(ids,genesis)
        known=sorted((by[y] for y in ids if y in by),key=lambda y:(y["work"],y["id"]),reverse=True)
        assert all(y["work"]<x["work"] for y in known)
        tops=[y["id"] for y in known if not any(y["id"]!=z["id"] and y["id"] in past[z["id"]] for z in known)]
        related={(m,n) for m in x["lev"][0] if m in by for n in x["lev"][0] if n in by and m!=n and m in past[n]} if x["lev"] else set()
        assert not related
        past[x["id"]]={x["id"]}.union(*(past[y] for y in tops))
        chosen=overrides.get(x["id"],tops[0] if tops else ORIGIN)
        assert x["id"] not in overrides or chosen in tops
        out.append(dict(id=x["id"],retained_parents=tops or [ORIGIN],selected=chosen,override=x["id"] in overrides,anc=len(past[x["id"]])-1,missing=missing))
    p=[i for i in trusted if i in past[point]];future=[i for i in trusted if i!=point and point in past[i]]
    anti=[i for i in trusted if i not in p and i not in future]
    def roster(ids):return le(len(ids))+b"".join(ids)
    digest=sha(b"KBPLT001"+le(len(out))+b"".join(x["id"]+roster(x["retained_parents"])+x["selected"]+bytes([x["override"]])+le(x["anc"])+roster(x["missing"]) for x in out)+roster(absd)+roster(absh)+roster(p)+roster(future)+roster(anti)+roster([i for i in anti if i not in bodies]))
    return dict(chain=s,rows=out,abs_direct=absd,abs_higher=absh,past=p,future=future,anticone=anti,missing_bodies=[i for i in anti if i not in bodies],digest=digest)
# Actual original archive selected-parent chain. Prove every first-parent
# link matches known original highest-work direct parent independently.
am={x["id"]:x for x in a}
def scoped_arch(i):
    s=chain(a,a[i]["id"],200,gdev)
    for j in s["ids"][:-1]:
        ps=am[j]["lev"][0];assert ps[0]==max(ps,key=lambda y:(am[y]["work"],y))
    # Target and selected parent supplied as trusted; remaining exact
    # chain rows in header-only tail. This is a *lab* input projection,
    # not a new network proof or archive pruning adoption.
    roles=s["ids"];rr=[am[x] for x in roles]
    trusted=roles[:2];tail=roles[2:];body=hx(A["source_rows"][i-1]["body_wire"])
    out=layout(rr,a[i]["id"],200,gdev,True,trusted,tail,{a[i]["id"]})
    assert out["chain"]==s
    return rr,trusted,tail,body,out
arc320=scoped_arch(320)
arc283=scoped_arch(283)
# Existing independently pinned actual route400 body for original row7.
relay=P/"tn10-frontier-relay-intake";rr=json.load(open(relay/"source-receipt.json"))
m=re.search(r'fn good7\(\)->Vec<u8>\{unhex\(b"([0-9a-f]+)"\)\}',(relay/"oracle_tests.blood").read_text()+"\n"+(relay/"native_full_tests.blood").read_text())
assert m;wire=hx(m[1]);assert sha(wire).hex()==rr["wire"]["good7"]["sha256"]
def varint(v):
    a=bytearray()
    while v>=128:a.append((v&127)|128);v>>=7
    a.append(v);return bytes(a)
def fields(b):
    p=0;d={}
    def var():
        nonlocal p
        x=0
        for k in range(0,70,7):
            v=b[p];p+=1;x|=(v&127)<<k
            if v<128:return x
        raise ValueError("varint")
    while p<len(b):
        key=var();v=var()
        if key&7==2:v=b[p:p+v];p+=len(v)
        else:assert key&7==0
        d.setdefault(key>>3,[]).append(v)
    return d
outer=fields(wire);assert outer[101]==[400]
inner=fields(outer[2][0]);body7=b"".join(b"\x0a"+varint(len(t))+t for t in inner[2]);assert len(inner[2])==1
def current(indices):
    rows=[c[i] for i in indices];point=c[7]["id"];trusted=[x["id"] for x in rows]
    out=layout(rows,point,432000,gtn,False,trusted,[],{point})
    proof=R["fixtures"]["actual_full"]["proofs"];levs=[proof[i]["level"] for i in indices]
    assert all(proof[i]["hash"]==c[i]["id"].hex() for i in indices)
    return rows,trusted,[],body7,out,source_pin(rows),levs
cur2=current([6,7]);cur10=current(list(range(10)))
gen=G["Testnet10"];graw=hx(gen["header_preimage"]);gb=hx(gen["body_fixture"]);groot=hx(gen["empty_local_muhash"])
gpin=sha(b"KBPGEN01"+gtn+groot+blob(graw)+blob(gb))
# Serializable exact source and independent result; no giant fixture JSON.
def js(x):
    if isinstance(x,bytes):return x.hex()
    if isinstance(x,(tuple,list)):return [js(y) for y in x]
    if isinstance(x,dict):return {k:js(v) for k,v in x.items()}
    return x
def b(x):return 'unhex(b"'+x.hex()+'")'
def rows(xs):return "["+",".join("Raw{id:"+b(x["id"])+",preimage:"+b(x["raw"])+"}" for x in xs)+"]"
def ids(xs):return "["+",".join(b(x) for x in xs)+"]"
def fn(name,x):return f'priv fn {name}()->Vec<u8>{{{b(x)}}}\n'
def fixture(name,fx):
    xs,tr,tail,body,out=fx[:5];point=out["chain"]["point"]
    req="Request{point:"+b(point)+",source:"+rows(xs)+",proof_ids:"+ids([x["id"] for x in xs if x["id"]==point] if name.startswith("arc") else [x["id"] for x in xs if x["id"] not in (c[8]["id"],c[9]["id"])])+",trusted:["+",".join("Member{id:"+b(x)+",body:"+(".Some("+b(body)+")" if x==point else ".None")+"}" for x in tr)+"],tail:"+ids(tail)+"}"
    return f"priv fn {name}_q()->Request{{{req}}}\n"+fn(name+"_digest",out["digest"])+fn(name+"_chain_pin",out["chain"]["transcript"])+fn(name+"_next",out["chain"]["expected_next"])+fn(name+"_shortcut",out["chain"]["shortcut"])+fn(name+"_cutoff",out["chain"]["cutoff"])+fn(name+"_seq",out["chain"]["shortcut_seq"])
def write(n,t):
    p=HERE/n
    if "--check" in sys.argv:assert p.read_text()==t,n
    else:p.write_text(t)
small="namespace kaspa.pruning_history\n"+fn("genesis_pin",gpin)+fn("genesis_root",groot)+fixture("cur2",cur2)+fn("cur2_pin",cur2[5])
small+="priv fn cur2_input()->Vec<kaspa.tn10_bundle.Input>{let q=cur2_q();let a:Vec<kaspa.tn10_bundle.Input>=[];for x in q.source{a.push(kaspa.tn10_bundle.Input{id:x.id.clone(),preimage:x.preimage.clone()})};a}\n"
native="namespace kaspa.pruning_history\n"+fixture("arc320",arc320)+fixture("arc283",arc283)+fixture("cur10",cur10)+fn("cur10_pin",cur10[5])
write("fixture_small.blood",small);write("native_full_tests.blood",native+Path(HERE/"native-tests.template").read_text())
sources={str(x.relative_to(ROOT)):sha(x.read_bytes()).hex() for x in [src,CAP,P/"tn10-header-bundle-context/source-receipt.json",P/"genesis-bootstrap/source-receipt.json",P/"archive-context-windows/source-receipt.json",relay/"source-receipt.json",ROOT/"consensus/src/processes/pruning_proof/apply.rs",ROOT/"consensus/src/processes/pruning_proof/mod.rs",ROOT/"consensus/src/processes/pruning_proof/validate.rs",ROOT/"consensus/src/model/services/seq_commit_accessor.rs",ROOT/"consensus/src/pipeline/virtual_processor/processor.rs",ROOT/"consensus/core/src/config/bps.rs",ROOT/"consensus/core/src/config/params.rs"]}
report=dict(scope="Bounded archival/pinned genuine-current canonical structural evidence only; no current historical admission",sources=sources,genesis_pin=gpin.hex(),genesis_root=groot.hex(),current_body7_sha256=sha(body7).hex(),current_body7_wire_sha256=sha(wire).hex(),archive320=js(arc320[4]),archive283=js(arc283[4]),current2=js(cur2[4]),current10=js(cur10[4]),current2_pin=cur2[5].hex(),current10_pin=cur10[5].hex(),current2_measured_levels=cur2[6],current10_measured_levels=cur10[6])
write("source-receipt.json",json.dumps(report,indent=2)+"\n")
for k,x in [("arc320",arc320),("arc283",arc283),("cur2",cur2),("cur10",cur10)]:
    o=x[4];s=o["chain"]
    print(k,"chain",s["steps"],s["point_score"],s["context_score"],s["cutoff_score"],s["shortcut_score"],"missing",len(o["abs_direct"]),len(o["abs_higher"]),"future",len(o["future"]),"ant",len(o["anticone"]),"digest",o["digest"].hex())
print("genesis",gpin.hex())
