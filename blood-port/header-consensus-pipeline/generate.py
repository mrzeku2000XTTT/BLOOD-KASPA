"""Offline independent header serialization/hash and anchored fork arithmetic.
Uses only supplied archive, no network and no proof search.
"""
from pathlib import Path
import argparse, hashlib, json
HERE=Path(__file__).resolve().parent
def le(v,n): return int(v).to_bytes(n,"little")
def arr(v): return "["+",".join(map(str,v))+"]"
def digest(b): return hashlib.blake2b(b,digest_size=32,key=b"BlockHash").digest()
def encode(h):
    levels=h["parents"]
    w=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
    return (le(h["version"],2)+le(len(levels),8)
        +b"".join(le(len(l["parentHashes"]),8)+b"".join(bytes.fromhex(x) for x in l["parentHashes"]) for l in levels)
        +b"".join(bytes.fromhex(h[k]) for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"])
        +le(h["timestamp"],8)+le(h["bits"],4)+le(h["nonce"],8)+le(h["daaScore"],8)+le(h["blueScore"],8)
        +le(len(w),8)+w+bytes.fromhex(h["pruningPoint"]))
def synth(stamp,nonce):
    return dict(version=2,parents=[dict(parentHashes=[(le(1,8)+bytes(24)).hex()])],timestamp=stamp,
        bits=0x207fffff,nonce=nonce,daaScore=88657099,blueScore=90000001,blueWork=hex(1002),
        hashMerkleRoot="00"*32,acceptedIdMerkleRoot="00"*32,utxoCommitment="00"*32,pruningPoint="00"*32)
def generate():
    source=HERE.parent/"live-header-fixtures"/"fixtures"/"tn10-getblocks.json"
    records=json.loads(source.read_text())["capture"]["response"]["blocks"]
    lines=["// Generated from pinned public archive, independent canonical hash and fixed values.",
           "namespace kaspa.header_pipeline",""]
    info=[]
    for block in records:
        h=block["header"]; preimage=encode(h); identity=digest(preimage)
        assert identity.hex()==block["verboseData"]["hash"]
        ms=int(h["timestamp"])-132000
        lines.append(f'''test "public TN10 {identity.hex()[:12]} passes isolation but missing bounded context fails closed" {{
    let bytes:Vec<u8>={arr(preimage)}
    let identity:Vec<u8>={arr(identity)}
    let .Some(h)=kaspa.header.parse_preimage(bytes) else {{assert false;return}}
    let a=genesis_anchor()
    assert check_tn10(h,identity,{ms},a,[],id32(genesis())) is .ContextFailure(.Unavailable(.MissingParent))
}}''')
        info.append(dict(id=identity.hex(),now_ms=ms,expected="candidate isolation succeeds, required ancestors unavailable"))
    b,c=[digest(encode(synth(ts,i))) for i,ts in enumerate([10100,10200])]
    w=max(b,c); pm=10100 if w==b else 10200
    lines.append(f'''test "independent Python fork digest and selected-parent witness" {{
    let a=anchor()
    let b=header([ident(1)],90000001,1002,88657099,10100,0x207fffff,0)
    let c=header([ident(1)],90000001,1002,88657099,10200,0x207fffff,1)
    let bid:Vec<u8>={arr(b)}
    let cid:Vec<u8>={arr(c)}
    assert kaspa.hash.header_hash(b)==.Some(bid.clone())
    assert kaspa.hash.header_hash(c)==.Some(cid.clone())
    let h=header([bid,cid],90000003,1006,88657101,10300,0x207fffff,2)
    let .PartialPass(r)=derive_context(h,a,[b,c],id32(ident(1))) else {{assert false;return}}
    assert r.selected_parent==id32({arr(w)})
    assert r.median_time=={pm} && r.blue_score==90000003 && r.blue_work_be==work24(be(1006))
    assert r.daa_score==88657101 && r.mergeset_size==2 && r.median_window_size==1
}}''')
    report=dict(source=str(source.relative_to(HERE.parent.parent)),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        archive=info,synthetic_fork=dict(b=b.hex(),c=c.hex(),selected=w.hex(),expected_pmt_ms=pm,
        expected_blue_score=90000003,expected_blue_work=1006,expected_daa=88657101))
    return "\n\n".join(lines)+"\n",json.dumps(report,indent=2)+"\n"
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");args=p.parse_args()
    for name,data in zip(["fixture_tests.blood","fixture-manifest.json"],generate()):
        path=HERE/name
        if args.check:
            if path.read_text()!=data: raise SystemExit("fixture drift: "+name)
        else: path.write_text(data)
    print("ok: five canonical public archive records and independent synthetic fork")
