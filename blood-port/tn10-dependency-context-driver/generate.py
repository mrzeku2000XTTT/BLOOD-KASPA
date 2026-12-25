"""Independently derive target closure and missing references from genuine
public source projections, using existing exact routed wire fixtures."""
import json,gzip,hashlib,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;P=HERE.parent
if "--check" in sys.argv:subprocess.run([sys.executable,str(HERE/"materialize.py")],cwd=HERE,check=True)
B=P/"tn10-header-bundle-context";A=P/"tn10-window-acquisition";N=P/"tn10-nonlinear-header-authority"
G=P/"genesis-bootstrap/source-receipt.json";S=P/"tn10-sync-progress-store/oracle.json"
capture=json.load(gzip.open(B/"public-header-bundle.json.gz"));bundle=json.load(open(B/"source-receipt.json"))
a=json.load(open(A/"source-receipt.json"));g=json.load(open(G))["fixtures"]["Testnet10"]
root=hxroot=bytes.fromhex(g["genesis_hash"]);root_context=bytes.fromhex("3fd8411cf50d41a319050332f05b12a563b948dd1adc7202110ad699070e237b")
def h(b):return hashlib.blake2b(b,key=b"BlockHash",digest_size=32).digest()
def sha(b):return hashlib.sha256(b).digest()
def hx(x):return bytes.fromhex(x)
def le(v,n=8):return int(v).to_bytes(n,"little")
def raw(x):
    b=le(x["version"],2)+le(len(x["parents"]))
    for level in x["parents"]:
        ps=level["parentHashes"];b+=le(len(ps))+b"".join(map(hx,ps))
    b+=b"".join(hx(x[k]) for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    b+=le(x["timestamp"])+le(x["bits"],4)+le(x["nonce"])+le(x["daaScore"])+le(x["blueScore"])
    w=int(x["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
    return b+le(len(w))+w+hx(x["pruningPoint"])
rows=capture["rows"];ids=[hx(x["id"]) for x in rows];pre=[raw(x["header"]) for x in rows]
assert all(h(p)==i for p,i in zip(pre,ids))
assert sha((B/"public-header-bundle.json.gz").read_bytes()).hex()==bundle["projection_sha256"]
def pin(indices):return sha(b"KBTN1001"+le(len(indices))+b"".join(ids[i]+le(len(pre[i]))+pre[i] for i in indices))
def roster(xs):return le(len(xs))+b"".join(xs)
def closure(indices,target):
    local=set(indices);idx={ids[i]:i for i in indices};needed={target};missing=set();higher=set();pruning=set();stack=[target]
    while stack:
        i=stack.pop();v=rows[i]["header"]
        for dep in map(hx,v["parents"][0]["parentHashes"]):
            if dep==root:continue
            if dep not in idx:missing.add(dep)
            elif idx[dep] not in needed:
                assert idx[dep]<i;needed.add(idx[dep]);stack.append(idx[dep])
        for level in v["parents"][1:]:
            for dep in map(hx,level["parentHashes"]):
                if dep!=root and dep not in idx:higher.add(dep)
        if hx(v["pruningPoint"])!=root:pruning.add(hx(v["pruningPoint"]))
    ready=set()
    for i in indices:
        if i in needed and all(x==root or x in idx and idx[x] in ready for x in map(hx,rows[i]["header"]["parents"][0]["parentHashes"])):ready.add(i)
    required=[ids[i] for i in indices if i in needed];rooted=[ids[i] for i in indices if i in ready]
    assert not ready and missing # current public source not rooted at genesis
    p=pin(indices)
    groups=[required,rooted,sorted(missing),sorted(higher),sorted(pruning)]
    c=sha(b"KBDCTX01"+p+ids[target]+root_context+b"".join(map(roster,groups))+le(0))
    return dict(source_pin=p.hex(),target=ids[target].hex(),target_original_row=target,original_pool_rows=indices,closure_pin=c.hex(),
                needed=[i.hex() for i in required],rooted=[i.hex() for i in rooted],missing_direct=[i.hex() for i in sorted(missing)],
                missing_higher=[i.hex() for i in sorted(higher)],declared_non_genesis_pruning=[i.hex() for i in sorted(pruning)])
reports={}
for k in ("initial8","expanded78","expanded678","initial2","expanded012"):
    f=a["fixtures"][k];r=closure(f["rows"],f["target_row"]);assert r["source_pin"]==f["source_pin"]
    assert sorted(f["conditional_context"]["frontier"])==r["missing_direct"];reports[k]=r
for target in (250,2,0):
    reports["full"+str(target)]=closure(list(range(len(rows))),target)
    assert reports["full"+str(target)]["source_pin"]==bundle["fixtures"]["actual_full"]["pin"]
def lit(x):return 'unhex(b"'+x+'")'
def arr(xs):return "["+",".join(map(lit,xs))+"]"
def write(name,s):
    p=HERE/name
    if "--check" in sys.argv:assert p.read_text()==s,name
    else:p.write_text(s)
code="namespace kaspa.dependency_context\n"
base=(A/"oracle_tests.blood").read_text();full=(A/"native_fixture_tests.blood").read_text()
for name in ["initial8_source","initial8_checkpoint_pin","initial8_rows","good7"]:
    code+=next(l for l in base.splitlines() if l.startswith("fn "+name+"("))+"\n"
native="namespace kaspa.dependency_context\n"
for name in ["expanded78_source","expanded78_checkpoint_pin","expanded78_rows","expanded678_source","expanded678_checkpoint_pin","expanded678_rows",
             "initial2_source","initial2_checkpoint_pin","initial2_rows","expanded012_source","expanded012_checkpoint_pin","expanded012_rows","old_route6","new_route6","multi0","multi1"]:
    native+=next(l for l in full.splitlines() if l.startswith("fn "+name+"("))+"\n"
node=(P/"tn10-node-pipeline/fixtures_tests.blood").read_text()
native+=next(l for l in node.splitlines() if l.startswith("fn body8("))+"\n"
progress=json.load(open(S));native+=f'fn expected_generations()->Vec<Vec<u8>>{{{arr([x["generation"] for x in progress])}}}\n'
native+=f'fn expected_catalogs()->Vec<Vec<u8>>{{{arr([x["catalog"] for x in progress])}}}\n'
native+=f'fn expected_checkpoints()->Vec<Vec<u8>>{{{arr([x["checkpoint_pin"] for x in progress])}}}\n'
native+="fn full_inputs()->Vec<kaspa.tn10_bundle.Input>{\n let v:Vec<kaspa.tn10_bundle.Input>=[]\n"
for i,p in zip(ids,pre):native+=f' v.push(kaspa.tn10_bundle.Input{{id:unhex(b"{i.hex()}"),preimage:unhex(b"{p.hex()}")}})\n'
native+=" v}\n"
for k,r in reports.items():
    text=f'fn ex_{k}()->Expected{{Expected{{closure:{lit(r["closure_pin"])},source:{lit(r["source_pin"])},target:{lit(r["target"])},count:{len(r["original_pool_rows"])},needed:{arr(r["needed"])},missing:{arr(r["missing_direct"])},higher:{arr(r["missing_higher"])},pruning:{arr(r["declared_non_genesis_pruning"])}}}}}\n'
    if k=="initial8":code+=text
    else:native+=text
write("oracle_tests.blood",code);write("native_fixture_tests.blood",native)
receipt=dict(scope="Offline genuine routed Progress + independently walked target ancestor closure; no live transmission, no accepted current historical bridge, no header or UTXO status promotion.",
 projection_sha256=bundle["projection_sha256"],acquisition_receipt_sha256=sha((A/"source-receipt.json").read_bytes()).hex(),
 progress_oracle_sha256=sha(S.read_bytes()).hex(),nonlinear_authority_sha256=sha((N/"authority.blood").read_bytes()).hex(),
 exact_configured_genesis=root.hex(),root_context_pin=root_context.hex(),reports=reports,durable_generations=progress)
write("source-receipt.json",json.dumps(receipt,sort_keys=True,indent=2)+"\n")
for k,r in reports.items():print(k,len(r["needed"]),len(r["missing_direct"]),len(r["missing_higher"]),len(r["declared_non_genesis_pruning"]),r["closure_pin"])
