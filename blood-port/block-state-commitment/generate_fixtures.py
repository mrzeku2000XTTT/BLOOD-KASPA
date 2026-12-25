"""Fixed offline synthetic block/header fixtures; independent public proof oracle.
No nonce search, no mining, no external requests, no real UTXOs or signing.
"""
from pathlib import Path
import json,hashlib,runpy,sys,re,ast,struct
HERE=Path(__file__).resolve().parent
parents=HERE.parent
fixtures={f["name"]:f for f in json.loads((parents/"accepted-tx-state"/"fixtures.json").read_text())}
committed=json.loads((parents/"committed-utxo-replay"/"fixtures.json").read_text())
src=parents/"pow-validation"/"generate.py"
old=sys.argv
try:
    # Existing independent CPU proof oracle --check reads its known public
    # artifacts only; it does not write files or access the network.
    sys.argv=[str(src),"--check"]
    oracle=runpy.run_path(str(src),run_name="fixed_block_fixture_oracle")
finally:sys.argv=old
hb=oracle["header_bytes"]
proof=oracle["pow_value"]
decode=oracle["decode"]
def hash32(k,x):return hashlib.blake2b(x,key=k,digest_size=32).digest()
def var(n):
    out=bytearray()
    while n>=128:out.append((n&127)|128);n>>=7
    out.append(n)
    return bytes(out)
def u(i,v):return var(i<<3)+var(v)
def b(i,s):return var((i<<3)|2)+var(len(s))+s
def fh(i,s):return b(i,b(1,bytes.fromhex(s)))
def arr(x):return "["+",".join(map(str,x))+"]"
def merkle(names):
    leaves=[bytes.fromhex(fixtures[k]["full"]) for k in names]
    if len(leaves)==1:return leaves[0].hex()
    assert len(leaves)==2
    return hash32(b"MerkleBranchHash",b"".join(leaves)).hex()
anchor=(bytes([33])*32).hex()
# Near-max declared target for fixed synthetic proofs. Explicitly NOT the
# TN10 difficulty target or a mineable network template. Nonce fixed at 0.
bits=0x2100ffff
def make(name,pa,body,utxo,daa,score,work,ts,seq):
    h=dict(version=2,parents=[dict(parentHashes=pa)],hashMerkleRoot=merkle(body),
        acceptedIdMerkleRoot=(bytes([seq])*32).hex(),utxoCommitment=utxo,timestamp=ts,
        bits=bits,nonce=0,daaScore=daa,blueScore=score,blueWork=hex(work)[2:],pruningPoint=anchor)
    pre=hash32(b"BlockHash",hb(h,True))
    pow_le,_=proof(pre,ts,0)
    assert int.from_bytes(pow_le,"little")<=decode(bits),(name,"fixed synthetic proof unexpectedly missed target")
    hid=hash32(b"BlockHash",hb(h)).hex()
    run=b"".join(fh(1,x) for x in pa)+u(2,1)
    wire=u(1,2)+fh(3,h["hashMerkleRoot"])+fh(4,h["acceptedIdMerkleRoot"])+fh(5,utxo)+u(6,ts)+u(7,bits)+u(9,daa)+b(10,work.to_bytes(24,"big").lstrip(b"\0"))+b(12,run)+u(13,score)+fh(14,anchor)
    block=b(1,wire)+b"".join(b(2,bytes.fromhex(fixtures[k]["wire"])) for k in body)
    return dict(name=name,hash=hid,header=h,pow_le=pow_le.hex(),wire=block.hex(),header_wire=wire.hex(),body=body)
sp=make("sp",[anchor],["cb","a"],committed["old_root"],1990,50,100,100000,90)
merge=make("merge",[anchor],["other_coinbase","b"],(bytes([77])*32).hex(),1991,49,90,100100,89)
target=make("target",[sp["hash"],merge["hash"]],["other_coinbase"],committed["new_root"],2000,52,120,100200,91)
wrong=make("wrong",[sp["hash"],merge["hash"]],["other_coinbase"],(bytes([88])*32).hex(),2000,52,120,100200,91)
# Header unchanged, substitute a different valid tx. The actual body root
# deliberately fails. Independent malformed first-tx body with valid root
# separately verifies body isolation gate.
bad_body=b(1,bytes.fromhex(target["header_wire"]))+b(2,bytes.fromhex(fixtures["a"]["wire"]))
bad_order=make("body_gate",[sp["hash"],merge["hash"]],["a"],committed["new_root"],2000,52,120,100200,91)
# Public immutable genesis specimen from previous verified protoc vectors.
text=(parents/"peer-block-body-transport/body/protoc_vectors.blood").read_text()
g=re.search(r'test "pinned TN10 full genesis block hash and original transaction merkle"\s*\{\s*let \.Some\(w\)=decode_block\((\[[^]]+\])\)',text)
genesis=bytes(ast.literal_eval(g.group(1)))
out=["namespace kaspa.blockstate\n"]
for thing in [sp,merge,target,wrong,bad_order]:
    for key,n in [("hash","id"),("wire","wire")]:
        out.append(f'priv fn {thing["name"]}_{n}()->Vec<u8> {{ {arr(bytes.fromhex(thing[key]))} }}')
for name,value in [("anchor_id",bytes.fromhex(anchor)),("prior_root",bytes.fromhex(committed["old_root"])),("next_root",bytes.fromhex(committed["new_root"])),("target_merkle",bytes.fromhex(target["header"]["hashMerkleRoot"])),("target_seq",bytes.fromhex(target["header"]["acceptedIdMerkleRoot"])),("bad_body_wire",bad_body),("genesis_wire",genesis),("genesis_id",bytes.fromhex("f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370"))]:
    out.append(f'priv fn {name}()->Vec<u8> {{ {arr(value)} }}')
# Import only fixture function *source strings* and rename namespace; no code
# execution or mutation of old packages. These functions were independently
# generated in the prior package and are still public artificial specimens.
prior=(parents/"committed-utxo-replay"/"fixtures.blood").read_text().splitlines()
out.extend(x for x in prior if x.startswith("priv fn row_") or x.startswith("priv fn fixture_"))
(HERE/"fixtures.blood").write_text("\n".join(out)+"\n")
(HERE/"fixtures.json").write_text(json.dumps(dict(fixed_synthetic_blocks=[sp,merge,target,wrong,bad_order],prior_root=committed["old_root"],next_root=committed["new_root"],public_genesis_wire=genesis.hex(),declared_target="0x2100ffff (synthetic only)"),indent=2)+"\n")
print("verified 5 fixed synthetic declared-target proofs and independent canonical hashes, no searching")
