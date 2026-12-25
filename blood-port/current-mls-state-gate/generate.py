#!/usr/bin/env python3
"""Observed official genesis wire + original archive206 snapshot composition.
Invalid cropped current candidate framing intentionally constructed only as negative control."""
from pathlib import Path
import hashlib,json,gzip,re,sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;ROOT=P.parent
sha=lambda b:hashlib.sha256(b).digest();le=lambda n,w=8:int(n).to_bytes(w,"little");hx=bytes.fromhex;blob=lambda b:le(len(b))+b
G=P/"peer-pruning-wire-sync";A=G/"ACTUAL-GENESIS-PROOF.json";R=G/"ACTUAL-GENESIS-REFUSALS.json"
assert sha(A.read_bytes()).hex()=="f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e"
assert sha(R.read_bytes()).hex()=="9316054909d53ad05b179c2fdf372a46c4d9b43e70114e3c11931d5ab54d1cd1"
a=json.load(open(A));r=json.load(open(R))
def actual(frames):
    b=[hx(x["wire_hex"])for x in frames];assert all(sha(x).hex()==v["wire_sha256"]for x,v in zip(b,frames));return b
pf=actual(a["frames"][:252]);uf=actual(a["frames"][252:])
def case(name):return actual(next(x for x in r["cases"]if x["mode"]==name)["actual_frames"])
tf=case("trusted-genesis");sf=case("smt-genesis");vf=case("v10-proof")
capture=sha(b"KBGPW001"+le(11)+le(71)+b"".join(le(len(g))+b"".join(map(blob,g))for g in (pf,uf,tf,sf,vf)))
prior=json.load(open(P/"genesis-wire-pruning-authority/source-receipt.json"))
assert capture.hex()==prior["capture_pin"]
g=json.load(open(P/"genesis-bootstrap/source-receipt.json"))["fixtures"]["Testnet10"]
gid=hx(g["genesis_hash"]);graw=hx(g["header_preimage"])
gsource=sha(b"KBSCUR01"+le(1)+gid+blob(graw));proof_seal=hx(prior["local_proof_seal"]);gpin=hx(prior["genesis_authority_pin"])
# Real original public header row7, exact canonical raw bytes and original
# protobuf header from previously verified relay (only the *proof roster*
# below is a deliberately invalid constructed negative).
relay=P/"tn10-frontier-relay-intake";rec=json.load(open(relay/"source-receipt.json"))
m=re.search(r'fn good7\(\)->Vec<u8>\{unhex\(b"([0-9a-f]+)"\)\}',(relay/"oracle_tests.blood").read_text()+"\n"+(relay/"native_full_tests.blood").read_text())
wire=hx(m[1]);assert sha(wire).hex()==rec["wire"]["good7"]["sha256"]
def fields(b):
    pos=0;d={}
    def var():
        nonlocal pos
        v=0
        for k in range(0,70,7):
            x=b[pos];pos+=1;v|=(x&127)<<k
            if x<128:return v
        raise ValueError("varint")
    while pos<len(b):
        key=var();v=var();kind=key&7
        if kind==2:v=b[pos:pos+v];pos+=len(v)
        else:assert kind==0
        d.setdefault(key>>3,[]).append(v)
    return d
hw=fields(fields(wire)[2][0])[1][0]
def var(v):
    b=bytearray()
    while v>=128:b.append((v&127)|128);v>>=7
    b.append(v);return bytes(b)
def f(n,p):return var(n*8+2)+var(len(p))+p
crop=f(64,f(1,hw))+var(101*8)+var(71)
rawrow=json.load(gzip.open(P/"tn10-header-bundle-context/public-header-bundle.json.gz"))["rows"][7];id7=hx(rawrow["id"])
def header(h):
    b=le(h["version"],2)+le(len(h["parents"]))
    for ps in h["parents"]:
        l=ps["parentHashes"];b+=le(len(l))+b"".join(map(hx,l))
    b+=b"".join(hx(h[k])for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
    b+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
    w=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
    return b+blob(w)+hx(h["pruningPoint"])
raw7=header(rawrow["header"]);assert hashlib.blake2b(raw7,key=b"BlockHash",digest_size=32).digest()==id7
crop_pin=sha(b"KBSCUR01"+le(2)+gid+blob(graw)+id7+blob(raw7))
# Original archived pruning point206 exact typed 198-row UTXO snapshot
# from prior original state verification + exact generated official-proto
# chunk. Execute only known read-only --check oracle; no network.
lc=P/"archive-pruning-checkpoint-lifecycle";before=sys.argv[:];sys.argv=[str(lc/"generate.py"),"--check"]
a206=runpy.run_path(str(lc/"generate.py"),run_name="archive_state_oracle")
sys.argv=before
chunk=a206["chunk"];lcr=json.load(open(lc/"source-receipt.json"));assert sha(chunk).hex()==lcr["canonical_chunk_sha256"]
smtfile=P/"kip21-smt-proof-stream/ACTUAL-ARCHIVE-P206.json"
assert sha(smtfile.read_bytes()).hex()=="91785ac1c378b3dc4a9e77d0e2d8fec3444e4cc9025dcd9594398e114f52ec0e"
sm=json.load(open(smtfile))["case"]
body=json.load(open(P/"archive-pruning-body-authority/source-receipt.json"))
assert sm["point"]==body["id"] and sm["sequence"]==body["sequence"] and lcr["root"]==body["root"] and lcr["row_count"]==198
headers=[hx(sm[k])for k in ("point_wire","parent_wire","shortcut_wire")]
utxo=[f(25,chunk),f(34,b"")];smt=[f(60,hx(sm["metadata"]))]+[f(61,hx(c))for c in sm["chunks"]]
aspin=sha(b"KBASW001"+b"".join(le(len(g))+b"".join(map(blob,g))for g in (headers,utxo,smt)))
def b(x):return 'unhex(b"'+x.hex()+'")'
def arr(g):return "["+",".join(map(b,g))+"]"
def fn(n,x):return f'priv fn {n}()->Vec<u8>{{{b(x)}}}\n'
out='namespace kaspa.scalable_proof\n'
out+='priv fn real_genesis_capture()->kaspa.genesis_wire_pruning.Capture{kaspa.genesis_wire_pruning.Capture{protocol:11,proof_route:71,proof_frames:'+arr(pf)+',utxo_frames:'+arr(uf)+',trusted_probe_frames:'+arr(tf)+',smt_probe_frames:'+arr(sf)+',v10_proof_probe_frames:'+arr(vf)+'}}\n'
for k,v in {"capture_pin_expected":capture,"genesis_pin_expected":gpin,"proof_seal_expected":proof_seal,"genesis_source_expected":gsource,
    "genesis_raw_expected":graw,"genesis_id_expected":gid,"crop_wire":crop,"crop_id":id7,"crop_source_expected":crop_pin}.items():out+=fn(k,v)
def write(n,data):
    p=H/n
    if "--check" in sys.argv:assert p.read_text()==data,n
    else:p.write_text(data)
write("wire_fixture.blood",out)
native='namespace kaspa.scalable_proof\npriv fn archive_snapshot()->ArchiveSnapshotInput{ArchiveSnapshotInput{point_wire:'+b(headers[0])+',parent_wire:'+b(headers[1])+',shortcut_wire:'+b(headers[2])+',utxo:'+arr(utxo)+',smt:'+arr(smt)+'}}\n'
for k,v in {"archive_snapshot_pin_expected":aspin,"archive_point_expected":hx(body["id"]),"archive_root_expected":hx(body["root"]),"archive_seq_expected":hx(body["sequence"]),"archive_shortcut_expected":hx(sm["shortcut"]),"archive_smt_root_expected":hx(sm["root"])}.items():native+=fn(k,v)
write("native_fixture.blood",native)
sources={str(x.relative_to(ROOT)):sha(x.read_bytes()).hex()for x in (A,R,relay/"source-receipt.json",P/"genesis-wire-pruning-authority/source-receipt.json",lc/"source-receipt.json",P/"archive-pruning-body-authority/source-receipt.json",smtfile,P/"kip21-smt-proof-stream/core/smt.blood",P/"scalable-pruning-proof-context/context.blood",P/"scalable-pruning-proof-context/apply.blood",P/"scalable-pruning-proof-context/coloring.blood",ROOT/"consensus/src/processes/pruning_proof/validate.rs")}
receipt=dict(scope="Actual isolated genesis proof wire mapped into scaled current geometry; actual archive206 skip-PoW snapshot wire reconstruction, no current historical status or import",
 source_hashes=sources,genesis_capture=capture.hex(),genesis_source=gsource.hex(),invalid_crop_source=crop_pin.hex(),archive_snapshot_pin=aspin.hex(),archive_utxo_rows=198,
 archive_point=body["id"],archive_utxo_root=body["root"],archive_sequence=body["sequence"],archive_shortcut=sm["shortcut"],archive_smt_root=sm["root"],archive_smt_lanes=sm["count"],
 current_ordinary_authority=False)
write("source-receipt.json",json.dumps(receipt,indent=2)+"\n")
print("Actual isolated genesis source",gsource.hex(),"invalid actual-header crop",crop_pin.hex(),"actual archive206 snapshot wire",aspin.hex())
