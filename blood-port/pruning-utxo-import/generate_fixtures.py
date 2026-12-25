"""Independent protoc wire and exact snapshot/artifact byte oracle.
Reads only previous public/synthetic fixtures and pinned schema. No network.
"""
from pathlib import Path
import hashlib,struct,json,zlib,shutil,subprocess,re,ast
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SCHEMA=ROOT/"protocol/p2p/proto"
proto=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
if not proto:raise SystemExit("Pinned proto3 compiler required for fixture regeneration")
prior=json.loads((HERE.parent/"utxo-commitment"/"fixtures.json").read_text())
def decode_row(raw):
    data=bytes.fromhex(raw)
    i,daa,a,cb,v,n=struct.unpack('<IQQBHQ',data[32:63])
    cid=data[63+n:] or None
    assert cid is None or len(cid)==32
    return dict(id=data[:32],index=i,amount=a,daa=daa,cb=bool(cb),version=v,script=data[63:63+n],cid=cid)
A,B,C=[decode_row(prior["utxo_rows"][k]) for k in ("a","b","c")]
MAX=dict(id=bytes([88])*32,index=2**32-1,amount=2**64-1,daa=2**64-1,cb=True,version=65535,script=b'',cid=bytes(32))
def q(x):return '"'+''.join(f'\\{v:03o}' for v in x)+'"'
def pack(kind,text):
    return subprocess.check_output([proto,f"-I{SCHEMA}","--encode=protowire."+kind,"p2p.proto"],input=text.encode("ascii"))
def pair(r):
    fields=f'amount: {r["amount"]} scriptPublicKey {{ script: {q(r["script"])} version: {r["version"]} }} blockDaaScore: {r["daa"]} isCoinbase: {str(r["cb"]).lower()}'
    if r["cid"] is not None:fields+=f' covenantId {{ bytes: {q(r["cid"])} }}'
    return f'outpointAndUtxoEntryPairs {{ outpoint {{ transactionId {{ bytes: {q(r["id"])} }} index: {r["index"]} }} utxoEntry {{ {fields} }} }}'
def chunk(rows):return pack("PruningPointUtxoSetChunkMessage","\n".join(pair(r) for r in rows))
def arr(x):return "["+",".join(map(str,x))+"]"
def row_code(r):
    return f'kaspa.utxostate.Record {{tx_id:{arr(r["id"])},index:{r["index"]},amount:{r["amount"]},daa_score:{r["daa"]},coinbase:{str(r["cb"]).lower()},script_version:{r["version"]},script:{arr(r["script"])},covenant_id:'+(".None" if r["cid"] is None else ".Some("+arr(r["cid"])+")")+"}"
def hash32(k,x):return hashlib.blake2b(x,key=k,digest_size=32).digest()
def le(x,n):return x.to_bytes(n,'little')
def header(root):
    parent=bytes([17])*32; merkle=bytes([18])*32;seq=bytes([19])*32;prune=bytes([20])*32
    s=f'version:2 parents {{ parentHashes {{ bytes:{q(parent)} }} cumulativeLevel:1 }} hashMerkleRoot {{ bytes:{q(merkle)} }} acceptedIdMerkleRoot {{ bytes:{q(seq)} }} utxoCommitment {{ bytes:{q(root)} }} timestamp:12345 bits:545259519 nonce:7 daaScore:1000000 blueScore:100 blueWork:{q(bytes([101]))} pruningPoint {{ bytes:{q(prune)} }}'
    w=pack("BlockHeader",s)
    raw=le(2,2)+le(1,8)+le(1,8)+parent+merkle+seq+root+le(12345,8)+le(545259519,4)+le(7,8)+le(1000000,8)+le(100,8)+le(1,8)+bytes([101])+prune
    return w,hash32(b"BlockHash",raw)
# Prior independent Python MuHash oracle of the actual decoded fixture
# full rows, not a hash supplied by the Blood implementation.
root=bytes.fromhex(prior["root_before"])
head,id=header(root)
wrong_root=bytes([89])*32
badhead,badid=header(wrong_root)
# Independently compute current canonical physical keys, bincode values and
# local snapshot/outer artifact bytes; no Blood-generated data is read.
def key(r):
    i=r["index"];return bytes([27])+r["id"]+i.to_bytes(max(1,(i.bit_length()+7)//8),"little")
def val(r):
    return struct.pack('<QHQ',r["amount"],r["version"],len(r["script"]))+r["script"]+struct.pack('<QB',r["daa"],r["cb"])+(b'\x01'+r["cid"] if r["cid"] is not None else b'\0')
def seal(data):return data+struct.pack('<I',zlib.crc32(data)&0xffffffff)
order=sorted([A,B,C],key=key)
encoded=chunk(order)
snap=seal(b"KBP10DB!"+b"\1"+le(0,8)+le(len(order),4)+b"".join(struct.pack('<HI',len(key(r)),len(val(r)))+key(r)+val(r) for r in order))
artifact=seal(b"KBPPRN01"+b"\1"+struct.pack('<III',len(head),len(encoded),len(snap))+head+encoded+snap)
# Public pinned TN10 genesis proof is a known header, not actual proof
# authentication in this importer. Extract its *exact* header protobuf.
src=(HERE.parent/"peer-block-body-transport/body/protoc_vectors.blood").read_text()
g=re.search(r'test "pinned TN10 full genesis block hash and original transaction merkle"\s*\{\s*let \.Some\(w\)=decode_block\((\[[^]]+\])\)',src)
genesis_block=bytes(ast.literal_eval(g.group(1)))
def readvar(b,p):
    n=0;i=0
    while True:
        x=b[p];p+=1;n|=(x&127)<<(7*i);i+=1
        if x<128:return n,p
n,p=readvar(genesis_block,1)
genesis=genesis_block[p:p+n]
genesis_id=bytes.fromhex("f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370")
empty_root=bytes.fromhex(prior["empty"])
# Verify public header contains exact nested field #5 with empty MuHash.
assert b'\x2a\x22\x0a\x20'+empty_root in genesis
lines=["namespace kaspa.pruningimport\n"]
for label,r in [("a",A),("b",B),("c",C),("max",MAX)]:
    lines.append(f"priv fn row_{label}()->kaspa.utxostate.Record {{ {row_code(r)} }}")
vectors=dict(chunk_a=chunk([A]),chunk_bc=chunk([B,C]),chunk_abc=chunk([A,B,C]),chunk_cba=chunk([C,B,A]),chunk_dup=chunk([A,A]),chunk_max=chunk([MAX]),header_wire=head,header_id=id,expected_root=root,bad_header_wire=badhead,bad_header_id=badid,bad_root=wrong_root,snapshot_fixture=snap,artifact_fixture=artifact,genesis_wire=genesis,genesis_hash=genesis_id,empty_root_fixture=empty_root)
# A self-consistent smaller inner snapshot and canonical chunk, with both
# checksums valid, must still fail against the independently pinned old root.
small_order=[A]
small_chunk=chunk(small_order)
small_snap=seal(b"KBP10DB!"+b"\1"+le(0,8)+le(1,4)+struct.pack('<HI',len(key(A)),len(val(A)))+key(A)+val(A))
vectors["forged_missing_artifact"]=seal(b"KBPPRN01"+b"\1"+struct.pack('<III',len(head),len(small_chunk),len(small_snap))+head+small_chunk+small_snap)
# Actual protoc can encode structurally invalid nested fields and widths;
# pinned Rust conversion rejects these. Blood strict parser must also refuse.
pt=f'outpoint {{ transactionId {{ bytes:{q(A["id"])} }} }}'
normal=f'utxoEntry {{ amount:1 scriptPublicKey {{}} }}'
for i,text in enumerate([
    f'outpointAndUtxoEntryPairs {{ {normal} }}',
    f'outpointAndUtxoEntryPairs {{ {pt} }}',
    f'outpointAndUtxoEntryPairs {{ outpoint {{}} {normal} }}',
    f'outpointAndUtxoEntryPairs {{ outpoint {{ transactionId {{ bytes:{q(bytes(31))} }} }} {normal} }}',
    f'outpointAndUtxoEntryPairs {{ {pt} utxoEntry {{ amount:1 }} }}',
    f'outpointAndUtxoEntryPairs {{ {pt} utxoEntry {{ scriptPublicKey {{ version:65536 }} }} }}',
    f'outpointAndUtxoEntryPairs {{ {pt} utxoEntry {{ scriptPublicKey {{}} covenantId {{ bytes:{q(bytes(31))} }} }} }}',
]):
    vectors[f"bad_{i}"]=pack("PruningPointUtxoSetChunkMessage",text)
for label,wire in vectors.items():
    lines.append(f"priv fn {label}()->Vec<u8> {{ {arr(wire)} }}")
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps({k:v.hex() for k,v in vectors.items()},indent=2)+"\n")
print(subprocess.check_output([proto,"--version"],text=True).strip(),len(vectors),"exact fixture byte vectors")
