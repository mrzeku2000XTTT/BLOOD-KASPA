"""Independent all-target context/route-phase commitments over genuine
captured first-nine canonical headers and pinned storage extension oracle."""
from pathlib import Path
import gzip,json,hashlib,sys,tempfile,subprocess,re
HERE=Path(__file__).resolve().parent;P=HERE.parent
E=P/"tn10-native-catalog-extension";B=P/"tn10-header-bundle-context";D=P/"tn10-dependency-context-driver"
m=json.load(open(E/"fixture-manifest.json"));cap=json.load(gzip.open(B/"public-header-bundle.json.gz"))
b=json.load(open(B/"source-receipt.json"))
assert len(m["generations"])==16 and m["pools"][-1]["rows"]==list(range(9))
rows=cap["rows"];ids=[bytes.fromhex(x["id"]) for x in rows]
root=bytes.fromhex("f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370")
root_context=bytes.fromhex("3fd8411cf50d41a319050332f05b12a563b948dd1adc7202110ad699070e237b")
def sha(b):return hashlib.sha256(b).digest()
def h(b):return hashlib.blake2b(b,key=b"BlockHash",digest_size=32).digest()
def hx(x):return bytes.fromhex(x)
def le(n,w=8):return int(n).to_bytes(w,"little")
def raw(x):
    b=le(x["version"],2)+le(len(x["parents"]))
    for lev in x["parents"]:b+=le(len(lev["parentHashes"]))+b"".join(map(hx,lev["parentHashes"]))
    b+=b"".join(hx(x[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    b+=le(x["timestamp"])+le(x["bits"],4)+le(x["nonce"])+le(x["daaScore"])+le(x["blueScore"])
    w=int(x["blueWork"],16).to_bytes(24,"big").lstrip(b"\0");return b+le(len(w))+w+hx(x["pruningPoint"])
pre=[raw(x["header"]) for x in rows]
assert all(h(r)==i for r,i in zip(pre,ids))
assert sha((B/"public-header-bundle.json.gz").read_bytes()).hex()==b["projection_sha256"]
def pin(pool):return sha(b"KBTN1001"+le(len(pool))+b"".join(ids[i]+le(len(pre[i]))+pre[i] for i in pool))
for p in m["pools"]:assert pin(p["rows"]).hex()==p["pin"]
def roster(x):return le(len(x))+b"".join(x)
def target_context(pool,t):
    # Independent direct graph recursion using sets, compare no inferred
    # ancestor from higher sets or captured-but-invisible header roster.
    index={ids[i]:i for i in pool};seen={t};stack=[t];missing=set();higher=set();pruning=set()
    while stack:
        i=stack.pop();v=rows[i]["header"]
        for dep in map(hx,v["parents"][0]["parentHashes"]):
            if dep==root:continue
            if dep not in index:missing.add(dep)
            elif index[dep] not in seen:
                assert index[dep]<i;seen.add(index[dep]);stack.append(index[dep])
        for lev in v["parents"][1:]:
            higher.update(d for d in map(hx,lev["parentHashes"]) if d not in index and d!=root)
        pp=hx(v["pruningPoint"])
        if pp!=root:pruning.add(pp)
    rooted=set()
    for i in pool:
        if i in seen and all(dep==root or dep in index and index[dep] in rooted for dep in map(hx,rows[i]["header"]["parents"][0]["parentHashes"])):rooted.add(i)
    assert not rooted and missing
    needed=[ids[i] for i in pool if i in seen]
    missing=sorted(missing);higher=sorted(higher);pruning=sorted(pruning)
    digest=sha(b"KBDCTX01"+pin(pool)+ids[t]+root_context+b"".join(map(roster,[needed,[],missing,higher,pruning]))+le(0))
    return dict(target=ids[t],needed=needed,missing=missing,higher=higher,pruning=pruning,context=digest)
def record(gen,reference):
    pool=gen["source_rows"];targets=[target_context(pool,t) for t in pool]
    primary=next(x for x in targets if x["target"]==ids[8])
    direct=sorted({x for t in targets for x in t["missing"]});higher=sorted({x for t in targets for x in t["higher"]})
    pruning=sorted({x for t in targets for x in t["pruning"]})
    ref={ids[i] for i in reference};captured=[x for x in direct if x in ref];uncaptured=[x for x in direct if x not in ref]
    refpin=pin(reference);src=hx(gen["source_pin"]);target=ids[8]
    cb=b"KBMUXC01"+refpin+src+target+le(len(targets))+b"".join(t["target"]+t["context"] for t in targets)
    cb+=b"".join(map(roster,[direct,higher,pruning,captured,uncaptured]));cp=sha(cb)
    slots=[];prior=set()
    for q in gen["routes"]:
        x=hx(q["id"]);rr=q["route"];st=q["staged"]
        affected=[t["target"] for t in targets if x in t["missing"]];assert affected
        first=(not st and rr not in prior)
        if not st:prior.add(rr)
        slots.append(dict(route=rr,id=x,staged=st,captured=x in ref,primary=x in primary["missing"],first=first,affected=affected))
    assert {x["id"] for x in slots}==set(direct)
    pb=b"KBMUXP01"+cp+hx(gen["checkpoint_pin"])+le(gen["revision"]+1)+le(gen["high_water"])+le(gen["staged"])+le(len(slots))
    for z in slots:pb+=le(z["route"])+z["id"]+bytes([z["staged"],z["captured"],z["primary"],z["first"]])+roster(z["affected"])
    nexts=[z for z in slots if not z["staged"] and z["first"] and z["captured"]]
    primary_nexts=[z for z in nexts if z["primary"]];chosen=(primary_nexts or nexts or [None])[0]
    return dict(revision=gen["revision"],pool=pool,source_pin=src,checkpoint_pin=hx(gen["checkpoint_pin"]),target=target,
                reference_pin=refpin,closure_pin=cp,phase_pin=sha(pb),targets=targets,external_direct=direct,external_higher=higher,
                pruning=pruning,captured=captured,uncaptured=uncaptured,slots=slots,
                chosen_route=None if chosen is None else chosen["route"],chosen_id=b"" if chosen is None else chosen["id"],
                can_commit=gen["staged"]>0,staged=gen["staged"],high_water=gen["high_water"],events=gen["revision"]+1,
                awaiting_uncaptured=sum(not z["staged"] and not z["captured"] for z in slots),
                awaiting_blocked=sum(not z["staged"] and z["captured"] and not z["first"] for z in slots))
reports=[record(x,list(range(9))) for x in m["generations"]]
vm=record(m["generations"][0],[8])
assert [(r["revision"],r["chosen_route"]) for r in reports if r["revision"]>=6]==[(6,403),(7,404),(8,None),(9,405),(10,406),(11,407),(12,None),(13,411),(14,None),(15,None)]
def lit(x):return 'unhex(b"'+x.hex()+'")'
def arr(a):return "["+",".join(map(lit,a))+"]"
def expected(r):
    op=" .None" if r["chosen_route"] is None else " .Some("+str(r["chosen_route"])+")"
    # All relevant values committed above, plus independent individual
    # route ID/flags/target membership and context digest rosters.
    slots="["+",".join(f'ExpectedSlot{{route:{s["route"]},id:{lit(s["id"])},staged:{str(s["staged"]).lower()},captured:{str(s["captured"]).lower()},primary:{str(s["primary"]).lower()},first:{str(s["first"]).lower()},affected:{arr(s["affected"])}}}' for s in r["slots"])+"]"
    return f'Expected{{source:{lit(r["source_pin"])},checkpoint:{lit(r["checkpoint_pin"])},reference:{lit(r["reference_pin"])},closure:{lit(r["closure_pin"])},phase:{lit(r["phase_pin"])},target_pins:{arr([t["context"] for t in r["targets"]])},direct:{arr(r["external_direct"])},higher:{arr(r["external_higher"])},pruning:{arr(r["pruning"])},captured:{arr(r["captured"])},uncaptured:{arr(r["uncaptured"])},slots:{slots},next_route:{op},next_id:{lit(r["chosen_id"])},staged:{r["staged"]},high:{r["high_water"]},events:{r["events"]},outside:{r["awaiting_uncaptured"]},blocked:{r["awaiting_blocked"]}}}'
def write(p,s):
    f=HERE/p
    if "--check" in sys.argv:assert f.read_text()==s,p
    else:f.write_text(s)
vm_code="namespace kaspa.tn10_multiroute\n"
vm_code+=f'fn one()->Vec<kaspa.tn10_bundle.Input>{{[kaspa.tn10_bundle.Input{{id:{lit(ids[8])},preimage:{lit(pre[8])}}}]}}\nfn expected_vm()->Expected{{{expected(vm)}}}\n'
write("oracle_tests.blood",vm_code)
# Restore exact generated storage fixture from actual public source and
# independent official protoc construction. Verify storage manifest first.
with tempfile.TemporaryDirectory() as name:
    t=Path(name)
    subprocess.run([sys.executable,str(E/"generate.py"),"--check","--source",str(t),"--emit",str(t)],check=True,stdout=subprocess.DEVNULL)
    native=(t/"extended_oracle.blood").read_text().replace("namespace kaspa.tn10_native_catalog_extension","namespace kaspa.tn10_multiroute")
    for filename,info in m["files"].items():
        content=(t/filename).read_bytes()
        assert len(content)==info["bytes"] and sha(content).hex()==info["sha256"]
    body=(t/"body8.bin").read_bytes();assert body[:8]==b"KBNBODY1";size=int.from_bytes(body[8:10],"little");at=10;parts=[]
    for _ in range(size):
        length=int.from_bytes(body[at:at+4],"little");at+=4;parts.append(body[at:at+length]);at+=length
    assert at==len(body)
    native+=f'fn body8()->Vec<Vec<u8>>{{{arr(parts)}}}\n'
native+="fn expected_mux()->Vec<Expected>{[\n"+",\n".join(map(expected,reports))+"\n]}\n"
write("native_fixture_tests.blood",native)
def ser(x):
    if isinstance(x,bytes):return x.hex()
    if isinstance(x,dict):return {k:ser(v) for k,v in x.items()}
    if isinstance(x,list):return [ser(v) for v in x]
    return x
receipt=dict(scope="Actual independently captured canonical first-nine header inventory, strict offline route staging and immutable source expansion; no current status or transmission.",
             storage_manifest_sha256=sha((E/"fixture-manifest.json").read_bytes()).hex(),
             dependency_driver_sha256=sha((D/"driver.blood").read_bytes()).hex(),
             reference_pin=pin(list(range(9))).hex(),phase_reports=reports,vm_single_public_header=vm)
write("source-receipt.json",json.dumps(ser(receipt),sort_keys=True,indent=2)+"\n")
for r in reports:print(r["revision"],len(r["targets"]),len(r["external_direct"]),len(r["external_higher"]),len(r["captured"]),r["chosen_route"],r["phase_pin"].hex())
