#!/usr/bin/env python3
"""Generate/check offline P2P transaction/body/block tests using pinned public fixtures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

D = Path(__file__).resolve().parent
PORT = D.parent
ROOT = PORT.parent
SCHEMA = ROOT / "protocol/p2p/proto"
GEN = D / "body/protoc_vectors.blood"
Z = bytes(32)
SUBNET = bytes([1]) + bytes(19)

def le(n, w):
    return int(n).to_bytes(w, "little")

def var(b):
    return le(len(b), 8) + b

def hb(s):
    return bytes.fromhex(s or "")

def quote(b):
    return '"' + "".join("\\%03o" % x for x in b) + '"'

def b2(b, tag):
    return hashlib.blake2b(b, key=tag, digest_size=32).digest()

def pre(t, mode=0, mass=0):
    """Independent implementation of pinned tx.rs serializer, no covenant support."""
    version = t["version"]
    buf = le(version, 2) + le(len(t["inputs"]), 8)
    for i in t["inputs"]:
        p = i["previousOutpoint"]
        buf += hb(p["transactionId"]) + le(p["index"], 4)
        buf += var(hb(i["signatureScript"]) if mode == 0 else b"")
        if mode == 0 and version == 0:
            buf += le(i["sigOpCount"] or 0, 1)
        buf += le(i["sequence"] or 0, 8)
        if mode == 0 and version == 1:
            buf += le(i["computeBudget"] or 0, 2)
    buf += le(len(t["outputs"]), 8)
    for o in t["outputs"]:
        assert o["covenant"] is None
        s = o["scriptPublicKey"]
        buf += le(o["amount"], 8) + le(s["version"], 2) + var(hb(s["scriptPublicKey"]))
        if version == 1:
            buf += b"\x00"
    buf += le(t["lockTime"] or 0, 8) + hb(t["subnetworkId"]) + le(t["gas"] or 0, 8)
    buf += var(hb(t["payload"]) if mode != 2 else b"")
    if mode == 0 and (version == 1 or mass != 0):
        buf += le(mass, 8)
    return buf

def transaction_text(t, mass=0):
    rows = [f'version:{t["version"]}', f'lockTime:{t["lockTime"] or 0}',
            'subnetworkId {bytes:%s}' % quote(hb(t["subnetworkId"])),
            f'gas:{t["gas"] or 0}', 'payload:%s' % quote(hb(t["payload"])),
            f'storage_mass:{mass}']
    for i in t["inputs"]:
        p = i["previousOutpoint"]
        cc = i["sigOpCount"] if t["version"] == 0 else i["computeBudget"]
        rows.append(f'inputs {{ previousOutpoint {{ transactionId {{bytes:{quote(hb(p["transactionId"]))}}} index:{p["index"]} }} '
                    f'signatureScript:{quote(hb(i["signatureScript"]))} sequence:{i["sequence"] or 0} compute_commit:{cc or 0} }}')
    for o in t["outputs"]:
        assert o["covenant"] is None
        s = o["scriptPublicKey"]
        rows.append(f'outputs {{value:{o["amount"]} scriptPublicKey {{script:{quote(hb(s["scriptPublicKey"]))} version:{s["version"]}}} }}')
    return " ".join(rows)

def merkle(leaves):
    leaves = list(leaves)
    assert leaves
    while len(leaves) > 1:
        if len(leaves) % 2:
            leaves.append(Z)
        leaves = [b2(leaves[i] + leaves[i+1], b"MerkleBranchHash") for i in range(0, len(leaves), 2)]
    return leaves[0]

def genesis_sources():
    text = (ROOT / "consensus/core/src/config/genesis.rs").read_text().split("pub const TESTNET_GENESIS:", 1)[1].split("pub const SIMNET_GENESIS:", 1)[0]
    def hexfield(field, text=text):
        match = re.search(rf"{field}:\s*(?:Hash::from_bytes\()?&?\[(.*?)\]", text, re.S)
        assert match, field
        clean = re.sub(r"//[^\n]*", "", match.group(1))
        return bytes(int(h, 16) for h in re.findall(r"0x([0-9a-fA-F]+)", clean))
    def scalar(field):
        return int(re.search(rf"{field}:\s*(0x[0-9a-fA-F]+|\d+)", text).group(1), 0)
    m = (ROOT / "crypto/muhash/src/lib.rs").read_text()
    empty = m.split("pub const EMPTY_MUHASH:", 1)[1].split("]);", 1)[0]
    commitment = bytes(int(h, 16) for h in re.findall(r"0x([0-9a-fA-F]+)", empty))
    obj = dict(version=0, inputs=[], outputs=[], lockTime=0, subnetworkId=SUBNET.hex(),
               gas=0, payload=hexfield("coinbase_payload").hex())
    root = hexfield("hash_merkle_root")
    assert b2(pre(obj), b"TransactionHash") == root
    return obj, root, hexfield("hash"), commitment, scalar("timestamp"), scalar("bits"), scalar("nonce")

def header_text(root, commitment, timestamp, bits, nonce):
    return f'hashMerkleRoot {{bytes:{quote(root)}}} acceptedIdMerkleRoot {{bytes:{quote(Z)}}} utxoCommitment {{bytes:{quote(commitment)}}} timestamp:{timestamp} bits:{bits} nonce:{nonce} pruningPoint {{bytes:{quote(Z)}}}'

def header_pre(root, commitment, timestamp, bits, nonce):
    return struct.pack("<HQ", 0, 0) + root + Z + commitment + struct.pack("<QIQQQQ", timestamp, bits, nonce, 0, 0, 0) + Z

def snapcheck():
    count=0
    for line in (D/"SNAPSHOTS.sha256").read_text().splitlines():
        digest, cp, src = line.split("  ")
        data=(D/cp).read_bytes()
        assert data==(D/src).read_bytes() and hashlib.sha256(data).hexdigest()==digest, cp
        count += 1
    return count

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--protoc", default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--blood", type=Path)
    a.add_argument("--native", action="store_true")
    a.add_argument("--write-fixtures", action="store_true", help="Regenerate checked-in source-contained tests")
    args=a.parse_args()
    if not args.protoc: a.error("provide --protoc PATH")
    proto=str(Path(args.protoc).resolve(strict=True))
    print("Exact dependency source snapshots:", snapcheck(), flush=True)
    def pack(kind, text):
        return subprocess.check_output([proto, f"-I{SCHEMA}", f"--encode=protowire.{kind}", "p2p.proto"], input=text.encode("ascii"))
    lines=["namespace kaspa.peerblockbody", ""]
    count=0
    def test(name,*body):
        nonlocal count
        lines.extend([f'test "{name}" {{', *("    "+s for s in body), "}", ""])
        count+=1
    arr=lambda b: str(list(b))
    def fixture(name,t,mass,expected_id=b"",advertised=None):
        wire=pack("TransactionMessage",transaction_text(t,mass))
        raw=pre(t,0,mass)
        digest=b2(raw,b"TransactionHash")
        if t["version"]==0:
            ident=b2(pre(t,1,mass),b"TransactionID")
            assert not expected_id or expected_id==ident
            expected_id=ident
        body=[f"let wire:Vec<u8>={arr(wire)}",f"assert fixture(wire,{arr(raw)},{arr(digest)},{arr(expected_id)})"]
        if advertised is not None:
            if advertised!=digest:
                body.extend((f"let .Some(w)=decode_transaction(wire) else {{ assert false; return }}",
                             f"assert w.full_hash!={arr(advertised)}"))
                wrapped=pack("BlockBodyMessage","transactions {"+transaction_text(t,mass)+"}")
                body.append(f"assert !matches_body_root({arr(wrapped)},{arr(advertised)})")
        test(name,*body)
        return digest
    genesis, root, block_hash, commitment, ts, bits, nonce=genesis_sources()
    fixture("pinned TN10 genesis coinbase",genesis,0,advertised=root)
    text=transaction_text(genesis,0)
    htext=header_text(root,commitment,ts,bits,nonce)
    assert b2(header_pre(root,commitment,ts,bits,nonce),b"BlockHash")==block_hash
    full=pack("BlockMessage","header {"+htext+"} transactions {"+text+"}")
    body=pack("BlockBodyMessage","transactions {"+text+"}")
    test("pinned TN10 full genesis block hash and original transaction merkle",
         f"let .Some(w)=decode_block({arr(full)}) else {{ assert false; return }}",
         f"assert w.header.hash=={arr(block_hash)}",
         f"assert w.body.hash_merkle_root=={arr(root)}",
         f"assert w.body.transactions.len()==1",
         f"assert matches_body_root({arr(body)},{arr(root)})")
    # Known previously archived public REST data. Never infer missing storage commitment.
    archive=json.loads((PORT/"live-transaction-fixtures/fixtures/capture.json").read_text())
    previous=json.loads((PORT/"live-transaction-fixtures/fixtures/oracle-results.json").read_text())
    assert archive["networkName"]=="kaspa-testnet-10" and archive["originalTransactionCount"]==110
    assert len(archive["transactions"])==14 and len(previous)==14
    matching=[]
    projected=0
    for i,t in enumerate(archive["transactions"]):
        expected=hb(t["verboseData"]["hash"])
        ident=hb(t["verboseData"]["transactionId"])
        assert previous[i]["transactionId"]==ident.hex()
        digest=fixture(f"archived TN10 transaction {i} v{t['version']} mass-zero candidate",t,0,ident,expected)
        assert previous[i]["zeroStorageMassHash"]==digest.hex()
        if digest==expected:
            matching.append((t,digest))
        else:
            projected+=1
            assert (t["mass"] or 0)>0
            also=fixture(f"archived TN10 projection {i} REST mass not committed storage mass",t,t["mass"],ident,expected)
            assert also!=expected and previous[i]["reportedMassAsStorageHash"]==also.hex()
    # Build a synthetic three-member body from public hash-complete examples. This is
    # NOT the actual archived 110-transaction block, so never use its published header.
    selected=matching[:3]
    texts=[transaction_text(t) for t,_ in selected]
    digests=[h for _,h in selected]
    mroot=merkle(digests)
    body=pack("BlockBodyMessage"," ".join("transactions {"+t+"}" for t in texts))
    wrong_body=pack("BlockBodyMessage"," ".join("transactions {"+t+"}" for t in reversed(texts)))
    assert merkle(reversed(digests))!=mroot
    test("three public digest specimens in synthetic order zero-right merkle branch",
         f"let wire:Vec<u8>={arr(body)}",
         f"let .Some(w)=decode_body(wire) else {{ assert false; return }}",
         f"assert w.hash_merkle_root=={arr(mroot)}",
         "assert w.transactions.len()==3",
         *[f"assert w.transactions[{i}].full_hash=={arr(h)}" for i,h in enumerate(digests)],
         f"assert !matches_body_root({arr(wrong_body)},{arr(mroot)})")
    htext=header_text(mroot,commitment,ts,bits,nonce)
    block=pack("BlockMessage","header {"+htext+"} "+" ".join("transactions {"+t+"}" for t in texts))
    badroot=pack("BlockMessage","header {"+header_text(Z,commitment,ts,bits,nonce)+"} "+" ".join("transactions {"+t+"}" for t in texts))
    synthetic_hash=b2(header_pre(mroot,commitment,ts,bits,nonce),b"BlockHash")
    test("synthetic full block independently binds header to ordered member hashes",
         f"let .Some(w)=decode_block({arr(block)}) else {{ assert false; return }}",
         f"assert w.header.hash=={arr(synthetic_hash)}",
         f"assert w.body.hash_merkle_root=={arr(mroot)}",
         f"assert decode_block({arr(badroot)}).is_none()")
    # Boundary scalar semantics, v0 sigop vs v1 budget, and actual storage mass.
    maxid=bytes(range(32))
    common=dict(inputs=[dict(previousOutpoint=dict(transactionId=maxid.hex(),index=2**32-1),
                             signatureScript="6162",sequence=2**64-1,sigOpCount=255,computeBudget=65535)],
                outputs=[dict(amount=2**64-1,scriptPublicKey=dict(version=65535,scriptPublicKey="abcd"),covenant=None)],
                lockTime=2**64-1,subnetworkId=bytes(20).hex(),gas=2**64-1,payload="7879")
    for version in (0,1):
        t=dict(common,version=version)
        fixture(f"synthetic version {version} width maxima and nonzero storage commitment",t,2**64-1)
    valid_sub='subnetworkId {bytes:'+quote(bytes(20))+'}'
    valid_id='previousOutpoint {transactionId {bytes:'+quote(Z)+'}}'
    negatives=[
        valid_sub+' version:2',
        valid_sub+' inputs {}',
        valid_sub+' outputs {}',
        valid_sub+' inputs {previousOutpoint {}}',
        valid_sub+' inputs {previousOutpoint {transactionId {bytes:"x"}}}',
        valid_sub+' inputs {'+valid_id+' compute_commit:256}',
        valid_sub+' version:1 inputs {'+valid_id+' compute_commit:65536}',
        valid_sub+' outputs {scriptPublicKey {version:65536}}',
        valid_sub+' outputs {scriptPublicKey {} covenant {}}',
        valid_sub+' version:1 outputs {scriptPublicKey {} covenant {authorizingInput:7 covenantId {bytes:'+quote(Z)+'}}}',
        'subnetworkId {bytes:"short"}',
    ]
    for i,txt in enumerate(negatives):
        wire=pack("TransactionMessage",txt)
        test(f"protoc malformed or unsupported transaction {i}",f"assert decode_transaction({arr(wire)}).is_none()")
    result="\n".join(lines)
    if args.write_fixtures: GEN.write_text(result)
    else: assert GEN.read_text()==result, "protoc fixture source changed"
    print(subprocess.check_output([proto,"--version"],text=True).strip(), flush=True)
    print(f"{len(matching)} matching public transaction hashes, {projected} incomplete REST projections, {count} generated tests", flush=True)
    if args.blood:
        blood=str(args.blood.resolve(strict=True))
        with tempfile.TemporaryDirectory(prefix="peer-block-body-") as tmp:
            ws=Path(tmp)/"ws"
            ws.mkdir()
            shutil.copyfile(D/"workspace.blood",ws/"workspace.blood")
            files=["body","deps/transaction-codec","deps/merkle","deps/peer-header/transport","deps/peer-header/deps/header-parser"]
            for sub in files:
                target=ws/sub
                target.mkdir(parents=True)
                for f in (D/sub).glob("*.blood"):
                    if f.is_file(): shutil.copyfile(f,target/f.name)
            cmd=[blood,"--db",str(Path(tmp)/"db")]
            env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1")
            steps=[["check","."],["lint","."],["test",".","--engine","vm"]]
            if args.native: steps.append(["test",".","--engine","native"])
            for step in steps: subprocess.run(cmd+step,cwd=ws,env=env,check=True)

if __name__=="__main__":
    main()
