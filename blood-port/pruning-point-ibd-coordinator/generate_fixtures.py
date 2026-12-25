"""Independent protoc and fixed public/synthetic proof fixtures.
No nonce search, no live network, no keys or real funds. Prior oracle --check
revalidates only its immutable public vector source.
"""
from pathlib import Path
import json,hashlib,struct,sys,runpy,shutil,subprocess
HERE=Path(__file__).resolve().parent
PORT=HERE.parent
SCHEMA=PORT.parent/"protocol/p2p/proto"
proto=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
if not proto:raise SystemExit("protoc needed")
prune=json.loads((PORT/"pruning-utxo-import"/"fixtures.json").read_text())
transactions={x["name"]:x for x in json.loads((PORT/"accepted-tx-state"/"fixtures.json").read_text())}
src=PORT/"pow-validation"/"generate.py"
old=sys.argv
try:
    sys.argv=[str(src),"--check"]
    oracle=runpy.run_path(str(src),run_name="pruning_coordinator_fixed_pow")
finally:sys.argv=old
hb=oracle["header_bytes"];proof=oracle["pow_value"];decode=oracle["decode"]
def h(k,d):return hashlib.blake2b(d,digest_size=32,key=k).digest()
def le(x,n):return x.to_bytes(n,'little')
def var(n):
    out=bytearray()
    while n>=128:out.append((n&127)|128);n>>=7
    out.append(n);return bytes(out)
def blob(i,x):return var(i*8+2)+var(len(x))+x
def q(x):return '"'+''.join(f'\\{v:03o}' for v in x)+'"'
def pack(kind,text):return subprocess.check_output([proto,f"-I{SCHEMA}","--encode=protowire."+kind,"p2p.proto"],input=text.encode("ascii"))
def arr(x):return "["+",".join(map(str,x))+"]"
genesis=bytes.fromhex(prune["genesis_hash"])
genesis_wire=bytes.fromhex(prune["genesis_wire"])
root=bytes.fromhex(prune["expected_root"])
target=0x2100ffff # near max *synthetic declared target*, NOT actual TN10 DAA
genesis_bits=0x1e7fffff
def fixed(name,pa,tx,utxo,daa,score,work,stamp):
    merkle=bytes.fromhex(transactions[tx]["full"])
    seq=bytes([66 if name=="pp" else 67])*32
    hdict=dict(version=2,parents=[dict(parentHashes=[pa.hex()])],hashMerkleRoot=merkle.hex(),
        acceptedIdMerkleRoot=seq.hex(),utxoCommitment=utxo.hex(),timestamp=stamp,bits=target,
        nonce=0,daaScore=daa,blueScore=score,blueWork=hex(work)[2:],pruningPoint=genesis.hex())
    canonical=hb(hdict);ident=h(b"BlockHash",canonical)
    pow_le,_=proof(h(b"BlockHash",hb(hdict,True)),stamp,0)
    assert int.from_bytes(pow_le,"little")<=decode(target)
    text=f'version:2 parents {{ parentHashes {{ bytes:{q(pa)} }} cumulativeLevel:1 }} hashMerkleRoot {{ bytes:{q(merkle)} }} acceptedIdMerkleRoot {{ bytes:{q(seq)} }} utxoCommitment {{ bytes:{q(utxo)} }} timestamp:{stamp} bits:{target} daaScore:{daa} blueScore:{score} blueWork:{q(work.to_bytes(24,"big").lstrip(bytes(1)))} pruningPoint {{ bytes:{q(genesis)} }}'
    wire=pack("BlockHeader",text)
    body=blob(1,bytes.fromhex(transactions[tx]["wire"]))
    block=blob(1,wire)+blob(2,bytes.fromhex(transactions[tx]["wire"]))
    return dict(id=ident,header=wire,block=block,body=body,canonical=canonical,pow=pow_le)
pp=fixed("pp",genesis,"other_coinbase",root,1000000,1,100,1630000000000)
sink=fixed("sink",pp["id"],"cb",bytes([71])*32,1000001,2,200,1630000000100)
# Defender ProofInput representation from the *known public genesis* row,
# max_level=0 lab parameters and a one-element level. Compute separately
# using exact length and integer format of prior proof_digest.
def lp(b):return le(len(b),8)+b
def lps(seq):return le(len(seq),8)+b"".join(le(n,8) for n in seq)
base_rep=b"KBPRF001"+le(0,8)+lp(genesis)+le(1,8)+b"".join(le(n,8) for n in (0,0,0,0,genesis_bits))+lp(bytes(24))+lps([0])+lps([])+le(1,8)+lps([0])
base_digest=hashlib.sha256(base_rep).digest()
v=dict(genesis_hash=genesis,genesis_wire=genesis_wire,root=root,pp_hash=pp["id"],pp_wire=pp["header"],pp_block=pp["block"],sink_hash=sink["id"],sink_wire=sink["header"],sink_body=sink["body"],base_digest=base_digest,headers_chunk=blob(1,sink["header"]),chunk_a=bytes.fromhex(prune["chunk_a"]),chunk_bc=bytes.fromhex(prune["chunk_bc"]))
v["locator"]=pack("IbdChainBlockLocatorMessage",f'blockLocatorHashes {{ bytes:{q(sink["id"])} }} blockLocatorHashes {{ bytes:{q(pp["id"])} }}')
# Verify nested locator wire bytes independent of local encoder.
assert v["locator"]==blob(1,blob(1,sink["id"]))+blob(1,blob(1,pp["id"]))
lines=["namespace kaspa.pruningcoordinator\n"]
for name,data in v.items():lines.append(f"priv fn fixture_{name}()->Vec<u8> {{ {arr(data)} }}")
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps(dict(vectors={k:x.hex() for k,x in v.items()},fixed_synthetic_proofs=[{k:x.hex() for k,x in pp.items()},{k:x.hex() for k,x in sink.items()}],target="0x2100ffff artificial declared target",genesis_bits=genesis_bits),indent=2)+"\n")
print("independent fixed public genesis and two synthetic header proofs, all no nonce search")
