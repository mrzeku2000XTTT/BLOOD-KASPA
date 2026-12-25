"""Independent protoc/public synthetic proof/transcript artifact oracle."""
from pathlib import Path
import hashlib,json,shutil,struct,subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
PROTO=ROOT/"protocol/p2p/proto"
exe=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
if not exe:raise SystemExit("protoc unavailable")
prior=json.loads((HERE.parent/"pruning-point-ibd-coordinator"/"fixtures.json").read_text())
c={k:bytes.fromhex(x) for k,x in prior["vectors"].items()}
t={k:bytes.fromhex(x) for k,x in json.loads((HERE.parent/"pruning-trusted-data-transport"/"fixtures.json").read_text()).items()}
def codec(action,kind,b,filename="p2p.proto"):
    return subprocess.check_output([exe,f"-I{PROTO}",f"--{action}=protowire.{kind}",filename],input=b)
def enc(kind,text,filename="p2p.proto"):return codec("encode",kind,text.encode("ascii"),filename)
def txt(kind,wire):return codec("decode",kind,wire).decode()
def outer(field,kind=None,payload=b""):
    body=txt(kind,payload) if kind else ""
    return enc("KaspadMessage",f"{field} {{ {body} }}","messages.proto")
def H(b):return hashlib.sha256(b).digest()
def le(x,n):return x.to_bytes(n,"little")
def lp(b):return le(len(b),4)+b
G=c["genesis_hash"];P=c["pp_hash"];R=c["root"];S=c["sink_hash"]
AH=c["genesis_wire"];PH=c["pp_wire"];SH=c["sink_wire"]
def work(n):return n.to_bytes(24,"big")
def daa(rows):return le(len(rows),4)+b"".join(h+le(bits,4) for h,bits in rows)
def proof(headers,rows):
    return le(len(headers),4)+b"".join(h+lp(w) for h,w in headers)+le(len(rows),4)+b"".join(le(len(r),4)+b"".join(le(i,8) for i in r) for r in rows)
binding=H(b"KBPRBND1"+G+G+c["base_digest"]+P+R+S+lp(SH)+work(0)+work(200)+b"".join(le(v,8) for v in (0,1,16,1))+
    daa([(G,0x1e7fffff)])+daa([(G,0x1e7fffff),(P,0x2100ffff)])+proof([(G,AH)],[[0]])+proof([(G,AH),(P,PH)],[[0,1]]))
chunk_txt=txt("TrustedDataChunkMessage",t["chunk_both"])
assert chunk_txt.count("anticoneSize: 2")==1
good_chunk=enc("TrustedDataChunkMessage",chunk_txt.replace("anticoneSize: 2","anticoneSize: 1"))
trace=[
    (0,3,t["outer_points"]),
    (0,4,outer("trustedDataChunk","TrustedDataChunkMessage",good_chunk)),
    (0,5,outer("trustedDataChunksEnd")),
    (0,6,outer("blockWithTrustedDataV4","BlockWithTrustedDataV4Message",t["entry_pp"])),
    (0,7,outer("blockWithTrustedDataV4","BlockWithTrustedDataV4Message",t["entry_tail"])),
    (0,8,outer("doneBlocksWithTrustedData"))
]
def artifact(records,root=R):
    raw=b"KBTRST01"+bytes([1])+binding+G+P+root+le(2,8)+le(0,4)+le(len(records),4)
    raw+=b"".join(bytes([kind])+le(now,8)+lp(wire) for kind,now,wire in records)
    return raw+H(raw)
a=artifact(trace)
wrong_order=artifact([trace[1],trace[0],*trace[2:]])
# Keep chronological times but reorder message identities for stronger check.
wrong_order=artifact([(0,3,trace[1][2]),(0,4,trace[0][2]),*trace[2:]])
bad_root=artifact(trace,root=bytes([R[0]^1])+R[1:])
# Same exact pin but internally invalid entry body matches other block root.
wrong_body_trace=list(trace)
wrong_body_trace[3]=(0,6,outer("blockWithTrustedDataV4","BlockWithTrustedDataV4Message",t["entry_bad_root"]))
wrong_body=artifact(wrong_body_trace)
raw_bad_metadata=outer("trustedDataChunk","TrustedDataChunkMessage",t["chunk_both"]) # sizes=2 > coordinator k=1
bad_metadata=artifact([trace[0],(0,4,raw_bad_metadata),*trace[2:]])
out={k:c[k] for k in ("genesis_hash","pp_hash","sink_hash","root","genesis_wire","pp_wire","sink_wire","base_digest","locator","headers_chunk","chunk_a","chunk_bc","sink_body")}
out.update({f"record_{i}":w for i,(_,_,w) in enumerate(trace)})
out.update(binding=binding,artifact=a,digest=a[-32:],wrong_order=wrong_order,wrong_order_digest=wrong_order[-32:],
    wrong_root=bad_root,wrong_root_digest=bad_root[-32:],wrong_body=wrong_body,wrong_body_digest=wrong_body[-32:],
    bad_metadata=raw_bad_metadata,bad_metadata_digest=bad_metadata[-32:],bad_body=wrong_body_trace[3][2])
lines=["namespace kaspa.trustedstaging\n"]
for k,v in out.items():lines.append(f"priv fn f_{k}()->Vec<u8> {{ ["+",".join(map(str,v))+"] }")
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps({k:v.hex() for k,v in out.items()},indent=2)+"\n")
print(f"{len(out)} independent exact digest/protobuf/public synthetic vectors, artifact {len(a)} bytes")
