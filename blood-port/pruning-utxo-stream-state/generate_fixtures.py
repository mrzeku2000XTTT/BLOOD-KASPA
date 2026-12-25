"""Independent protoc envelope + public-data MuHash for synthetic windows.
No live peers, keys, network, or mining. Uses exact pinned proto schema.
"""
from pathlib import Path
import json,hashlib,struct,shutil,subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1];SCHEMA=ROOT/"protocol/p2p/proto"
p=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
if not p:raise SystemExit("protoc required")
prior=json.loads((HERE.parent/"pruning-utxo-import"/"fixtures.json").read_text())
P=(1<<3072)-1103717;U32=(1<<32)-1
def q(b):return '"'+''.join(f'\\{v:03o}' for v in b)+'"'
def pack(kind,text,file):
    return subprocess.check_output([p,f"-I{SCHEMA}","--encode=protowire."+kind,file],input=text.encode("ascii"))
def var(n):
    r=bytearray()
    while n>=128:r.append((n&127)|128);n>>=7
    r.append(n);return bytes(r)
def blob(i,b):return var(i*8+2)+var(len(b))+b
def enveloped(field,body):return blob(field,body)
def envelope(text):return pack("KaspadMessage",text,"messages.proto")
def arr(b):return "["+",".join(map(str,b))+"]"
def h(k,b):return hashlib.blake2b(b,key=k,digest_size=32).digest()
def chacha(s,n):
    initial=list(struct.unpack('<4I',b'expand 32-byte k'))+list(struct.unpack('<8I',s))+[n,0,0,0]
    x=initial.copy()
    def qr(a,b,c,d):
        def rot(v,r):return ((v<<r)|(v>>(32-r)))&U32
        x[a]=(x[a]+x[b])&U32;x[d]=rot(x[d]^x[a],16)
        x[c]=(x[c]+x[d])&U32;x[b]=rot(x[b]^x[c],12)
        x[a]=(x[a]+x[b])&U32;x[d]=rot(x[d]^x[a],8)
        x[c]=(x[c]+x[d])&U32;x[b]=rot(x[b]^x[c],7)
    for _ in range(10):
        for k in range(4):qr(k,k+4,k+8,k+12)
        for k in range(4):qr(k,4+(k+1)%4,8+(k+2)%4,12+(k+3)%4)
    return struct.pack('<16I',*((a+b)&U32 for a,b in zip(initial,x)))
def factor(data):
    seed=h(b'MuHashElement',data)
    return int.from_bytes(b''.join(chacha(seed,i) for i in range(6)),'little')%P
def root(n):
    x=1
    for i in range(n):
        data=bytes([77])*32+struct.pack('<IQQBHQ',i,100,10000+i,False,0,1)+b'\x51'
        x=x*factor(data)%P
    return h(b'MuHashFinalize',x.to_bytes(384,'little'))
assert root(0).hex()=="544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0"
def le(n,k):return n.to_bytes(k,'little')
def header(commitment):
    pa=bytes([21])*32;merkle=bytes([22])*32;seq=bytes([23])*32;prune=bytes([24])*32
    text=f'version:2 parents {{ parentHashes {{ bytes:{q(pa)} }} cumulativeLevel:1 }} hashMerkleRoot {{ bytes:{q(merkle)} }} acceptedIdMerkleRoot {{ bytes:{q(seq)} }} utxoCommitment {{ bytes:{q(commitment)} }} timestamp:123456 bits:545259519 nonce:8 daaScore:500 blueScore:6 blueWork:{q(bytes([7]))} pruningPoint {{ bytes:{q(prune)} }}'
    raw=le(2,2)+le(1,8)+le(1,8)+pa+merkle+seq+commitment+le(123456,8)+le(545259519,4)+le(8,8)+le(500,8)+le(6,8)+le(1,8)+bytes([7])+prune
    return pack("BlockHeader",text,"p2p.proto"),h(b"BlockHash",raw)
def many_chunk(i):
    return pack("PruningPointUtxoSetChunkMessage",f'outpointAndUtxoEntryPairs {{ outpoint {{ transactionId {{ bytes:{q(bytes([77])*32)} }} index:{i} }} utxoEntry {{ amount:{10000+i} scriptPublicKey {{ script:{q(bytes([81]))} }} blockDaaScore:100 }} }}',"p2p.proto")
v={k:bytes.fromhex(prior[k]) for k in ["header_wire","header_id","expected_root","chunk_a","chunk_bc","artifact_fixture","bad_header_wire","bad_header_id","bad_root","genesis_wire","genesis_hash"]}
for n in (98,100):
    r=root(n);wire,hid=header(r)
    v[f"window_root_{n}"]=r;v[f"window_header_{n}"]=wire;v[f"window_hash_{n}"]=hid
v["request_wire"]=envelope(f'requestPruningPointUTXOSet {{ pruningPointHash {{ bytes:{q(v["header_id"])} }} }}')
v["next_wire"]=envelope("requestNextPruningPointUtxoSetChunk {}")
v["done_wire"]=envelope("donePruningPointUtxoSetChunks {}")
v["unexpected_wire"]=envelope("unexpectedPruningPoint {}")
v["empty_chunk_wire"]=envelope("pruningPointUtxoSetChunk {}")
v["chunk_a_outer"]=enveloped(25,v["chunk_a"])
v["chunk_bc_outer"]=enveloped(25,v["chunk_bc"])
# Cross-check independently generated envelope for one actual protoc row.
check_many=pack("KaspadMessage",f'pruningPointUtxoSetChunk {{ outpointAndUtxoEntryPairs {{ outpoint {{ transactionId {{ bytes:{q(bytes([77])*32)} }} }} utxoEntry {{ amount:10000 scriptPublicKey {{ script:{q(bytes([81]))} }} blockDaaScore:100 }} }} }}',"messages.proto")
assert check_many==enveloped(25,many_chunk(0))
many=[many_chunk(i) for i in range(100)]
lines=["namespace kaspa.pruningstream\n"]
for name,wire in v.items():
    lines.append(f"priv fn fixture_{name}()->Vec<u8> {{ {arr(wire)} }}")
lines.append("priv fn window_chunk(i:u64)->Vec<u8> {\n    match i {")
for i,w in enumerate(many):lines.append(f"        {i}=>{arr(w)},")
lines.append("        _=>[]\n    }\n}")
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps(dict(vectors={k:x.hex() for k,x in v.items()},window_chunks=[x.hex() for x in many]),indent=2)+"\n")
print(subprocess.check_output([p,"--version"],text=True).strip(),len(v),"exact outer/header vectors + 100 synthetic wire chunks")
