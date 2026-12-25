#!/usr/bin/env python3
"""Compose exact independently observed isolated official genesis streams.
Never launch a node, query a public peer, synthesize a positive frame or mine."""
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent;P=HERE.parent;ROOT=P.parent
R=P/"peer-pruning-wire-sync";proof_path=R/"ACTUAL-GENESIS-PROOF.json"
sha=lambda b:hashlib.sha256(b).digest();le=lambda n,w=8:int(n).to_bytes(w,"little");hx=bytes.fromhex
blob=lambda b:le(len(b))+b
assert sha(proof_path.read_bytes()).hex()=="f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e"
proof=json.load(open(proof_path))
assert proof["protocol"]==11 and proof["proof_route"]==71 and proof["reference_tag"]=="v2.3.0" and proof["proof_levels_descending"]==list(range(250,-1,-1))
G=json.load(open(P/"genesis-bootstrap/source-receipt.json"))["fixtures"]["Testnet10"]
local=json.load(open(P/"pruning-trusted-history-gate/source-receipt.json"))
genesis=hx(G["genesis_hash"]);canonical=hx(G["header_preimage"]);root=hx(G["empty_local_muhash"])
assert hashlib.blake2b(canonical,key=b"BlockHash",digest_size=32).digest()==genesis
assert proof["configured_genesis"]==G["genesis_hash"] and G["header_utxo_commitment"]==G["empty_local_muhash"]
gp=sha(b"KBPGEN01"+genesis+root+blob(canonical)+blob(hx(G["body_fixture"])))
assert gp.hex()==local["genesis_pin"]
# Previous independently derived exact KBAUT001 local MLS seal,
# known canonical configured genesis at all levels. Compare actual
# wire-derived challenge against this anchor, not against itself.
nums=lambda xs:le(len(xs))+b"".join(map(le,xs))
# Independent exact local proof fingerprint/anchor encoding from the
# pinned prior proof authentication source. Genesis bits are exact.
g_bits=511705087
fingerprint=sha(b"KBPRF001"+le(0)+blob(genesis)+le(1)+b"".join(map(le,[0,250,0,0,g_bits]))+
    blob(bytes(24))+nums([0])+nums([])+le(251)+nums([0])*251)
expected_proof=sha(b"KBAUT001"+blob(genesis)+b"".join(map(le,[250,1000,16,124]))+b"\0"+blob(fingerprint)+blob(bytes(24))+le(0))
prior=json.load(open(P/"tn10-local-predecessor-authority/source-receipt.json"))
assert expected_proof.hex()=="f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e"==prior["genesis_proof_pin"]
def fields(b,types):
    p=0;d={}
    def var():
        nonlocal p
        n=0
        for j in range(0,70,7):
            assert p<len(b)
            x=b[p];p+=1;n|=(x&127)<<j
            if x<128:
                assert j==0 or x!=0
                return n
        raise ValueError("varint")
    while p<len(b):
        k=var();f=k>>3;typ=k&7
        assert f in types and typ==types[f]
        v=var()
        if typ==2:
            assert v<=len(b)-p
            v=b[p:p+v];p+=len(v)
        d.setdefault(f,[]).append(v)
    return d
def one(d,k,default=None):
    a=d.get(k,[])
    if not a:return default
    assert len(a)==1;return a[0]
def hfield(x):
    d=fields(x,{1:2});v=one(d,1);assert len(v)==32;return v
def genesis_header(w):
    d=fields(w,{1:0,3:2,4:2,5:2,6:0,7:0,8:0,9:0,10:2,12:2,13:0,14:2})
    assert 12 not in d
    c=le(one(d,1,0),2)+le(0)
    c+=b"".join(hfield(one(d,k))for k in (3,4,5))
    c+=le(one(d,6,0))+le(one(d,7,0),4)+le(one(d,8,0))+le(one(d,9,0))+le(one(d,13,0))
    c+=blob(one(d,10,b"").lstrip(b"\0"))+hfield(one(d,14))
    assert c==canonical
    return c
def extract(items,allowed):
    out=[]
    for f in items:
        x=hx(f["wire_hex"]);assert sha(x).hex()==f["wire_sha256"] 
        assert f["field"] in allowed
        out.append(x)
    return out
frames=proof["frames"];assert [x["field"] for x in frames]==[64]*251+[65,25,34]
assert all(x["protoc_semantic_match"] for x in frames)
pframes=extract(frames[:252],{64,65});uframes=extract(frames[252:],{25,34})
for level,m in zip(range(250,-1,-1),pframes):
    d=fields(m,{64:2,101:0});assert one(d,101)==71
    chunk=fields(one(d,64),{1:2,2:0})
    assert one(chunk,2,0)==level
    genesis_header(one(chunk,1))
assert fields(pframes[-1],{65:2,101:0})=={65:[b""],101:[71]}
assert fields(uframes[0],{25:2})=={25:[b""]} and fields(uframes[1],{34:2})=={34:[b""]}
# Actual isolated negative reference streams, separately pinned.
refuse_path=R/"ACTUAL-GENESIS-REFUSALS.json"
assert sha(refuse_path.read_bytes()).hex()=="9316054909d53ad05b179c2fdf372a46c4d9b43e70114e3c11931d5ab54d1cd1"
refusals=json.load(open(refuse_path))
assert refusals["reference_commit"]==proof["reference_commit"] and refusals["reference_binary_sha256"]==proof["reference_binary_sha256"]
cases=refusals["cases"]
def actual(mode):
    c=next(x for x in cases if x["mode"]==mode)
    assert c.get("passed",True)
    return c["actual_frames"]
tframes=extract(actual("trusted-genesis"),{47,22});sframes=extract(actual("smt-genesis"),{22});vframes=extract(actual("v10-proof"),{22})
assert len(tframes)==2 and len(sframes)==len(vframes)==1
d=fields(tframes[0],{47:2,101:0});assert one(d,101)==73
partial=fields(one(d,47),{1:2})
genesis_header(one(partial,1))
for wire,reason in [(tframes[1],b"local pruning point is genesis "+genesis.hex().encode()),(sframes[0],b"cannot export SMT metadata: pruning point is genesis"),(vframes[0],b"pruning-proof IBD requires P2P protocol v11 or later because v10 does not support chunked proofs")]:
    assert one(fields(one(fields(wire,{22:2}),22),{1:2}),1)==reason
groups=(pframes,uframes,tframes,sframes,vframes)
pin=sha(b"KBGPW001"+le(11)+le(71)+b"".join(le(len(g))+b"".join(map(blob,g))for g in groups))
def b(x):return 'unhex(b"'+x.hex()+'")'
def arr(g):return "["+",".join(map(b,g))+"]"
def fn(n,x):return f'priv fn {n}()->Vec<u8>{{{b(x)}}}\n'
text='namespace kaspa.genesis_wire_pruning\n'
text+='priv fn unhex(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for j in 0..v.len()/2{let a=v[2*j];let z=v[2*j+1];o.push((if a<=57{a-48}else{a-87})*16+(if z<=57{z-48}else{z-87}))};o}\n'
text+='priv fn exact_capture()->Capture{Capture{protocol:11,proof_route:71,proof_frames:'+arr(pframes)+',utxo_frames:'+arr(uframes)+',trusted_probe_frames:'+arr(tframes)+',smt_probe_frames:'+arr(sframes)+',v10_proof_probe_frames:'+arr(vframes)+'}}\n'
text+=fn("expected_capture",pin)+fn("expected_genesis",gp)+fn("expected_proof",expected_proof)+fn("expected_root",root)+fn("expected_id",genesis)
def write(name,t):
    p=HERE/name
    if "--check" in sys.argv:assert p.read_text()==t,name
    else:p.write_text(t)
write("fixture.blood",text)
files=[proof_path,refuse_path,P/"genesis-bootstrap/source-receipt.json",P/"pruning-trusted-history-gate/source-receipt.json",P/"pruning-trusted-history-gate/segment.blood",P/"pruning-trusted-history-gate/layout.blood",P/"pruning-trusted-history-gate/gate.blood",R/"core/wire.blood",P/"pruning-proof-authentication/auth.blood",P/"pruning-proof-authentication/compare.blood",P/"tn10-local-predecessor-authority/source-receipt.json",ROOT/"protocol/p2p/src/common.rs",ROOT/"protocol/p2p/proto/messages.proto",ROOT/"protocol/p2p/proto/p2p.proto",ROOT/"protocol/flows/src/v10/request_pp_proof.rs",ROOT/"protocol/flows/src/v10/request_pruning_point_utxo_set.rs",ROOT/"protocol/flows/src/v10/request_pruning_point_and_anticone.rs",ROOT/"protocol/flows/src/v10/request_pruning_point_smt_state.rs",ROOT/"consensus/src/processes/pruning_proof/mod.rs",ROOT/"consensus/src/pipeline/virtual_processor/processor.rs"]
receipt=dict(scope="Actual observed isolated configured TN10 genesis wire evidence only; no current admission or state import",sources={str(x.relative_to(ROOT)):sha(x.read_bytes()).hex() for x in files},capture_pin=pin.hex(),configured_genesis=genesis.hex(),genesis_authority_pin=gp.hex(),local_proof_fingerprint=fingerprint.hex(),local_proof_seal=expected_proof.hex(),empty_utxo_root=root.hex(),actual_frames=[dict(count=len(g),bytes=sum(map(len,g)),ordered_wire_digest=sha(b"".join(map(blob,g))).hex())for g in groups],proof_levels=251,unique_headers=1,utxo_rows=0,official_trusted_complete=False,official_smt_complete=False,current_ordinary_import_allowed=False)
write("source-receipt.json",json.dumps(receipt,indent=2)+"\n")
print("Actual isolated reference proof/UTXO/refusals",[len(g)for g in groups],"capture",pin.hex())
