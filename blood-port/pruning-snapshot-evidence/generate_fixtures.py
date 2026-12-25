"""Actual pinned protoc plus independent exact combined artifact oracle."""
from pathlib import Path
import hashlib,json,shutil,struct,subprocess,zlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent;PROTO=ROOT/"protocol/p2p/proto"
exe=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
if not exe:raise SystemExit("protoc needed")
def load(p):return {k:bytes.fromhex(v) for k,v in json.loads((HERE.parent/p/"fixtures.json").read_text()).items()}
c=load("pruning-trusted-staging");u=load("pruning-utxo-import")
G,P,S,R=(c[x] for x in ("genesis_hash","pp_hash","sink_hash","root"))
def le(x,n):return x.to_bytes(n,"little")
def lp(b):return le(len(b),4)+b
def H(b):return hashlib.sha256(b).digest()
def q(b):return '"'+''.join(f"\\{x:03o}" for x in b)+'"'
def hf(field,b):return f"{field} {{ bytes:{q(b)} }}"
def codec(action,kind,b,file="p2p.proto"):
    return subprocess.check_output([exe,f"-I{PROTO}",f"--{action}=protowire.{kind}",file],input=b)
def txt(kind,b):return codec("decode",kind,b).decode()
def outer(field,body="",req=0,res=0):
    return codec("encode","KaspadMessage",(f"{field} {{ {body} }}"+(f" request_id:{req}" if req else "")+(f" response_id:{res}" if res else "")).encode("ascii"),"messages.proto")
pair=hf("lowHash",P)+" "+hf("highHash",S)
locator=outer("ibdChainBlockLocator",txt("IbdChainBlockLocatorMessage",c["locator"]))
zoom=outer("requestIBDChainBlockLocator",pair)
hdr=outer("requestHeaders",pair)
chunk=outer("blockHeaders",txt("BlockHeadersMessage",c["headers_chunk"]))
ack=outer("requestNextHeaders")
done=outer("DoneHeaders")
utxoreq=outer("requestPruningPointUTXOSet",hf("pruningPointHash",P))
u1=outer("pruningPointUtxoSetChunk",txt("PruningPointUtxoSetChunkMessage",c["chunk_a"]))
u2=outer("pruningPointUtxoSetChunk",txt("PruningPointUtxoSetChunkMessage",c["chunk_bc"]))
udone=outer("donePruningPointUtxoSetChunks")
bodyreq=outer("requestBlockBodies",hf("hashes",S),req=42)
body=outer("blockBody",txt("BlockBodyMessage",c["sink_body"]),res=42)
def event(kind,at,inbound=b"",aux=b"",outbound=b""):return (kind,at,inbound,aux,outbound)
records=[
 event(1,11,locator,bytes([0,1]),zoom),event(1,12,locator,bytes([0,1])),event(2,13,outbound=hdr),
 event(3,14,chunk),event(4,15,outbound=ack),event(3,16,done),event(5,17),
 event(6,18,aux=P),event(7,19,aux=P,outbound=utxoreq),event(8,20,u1,bytes([0])),
 event(8,21,u2,bytes([0])),event(8,22,udone,bytes([2])),
 event(10,23,aux=le(1,4)+lp(c["sink_wire"]),outbound=bodyreq),event(11,24,body,S),event(12,25),event(13,26,aux=P)]
def trace(r):return b"KBPPST01"+le(9,8)+le(10,8)+le(len(r),4)+b"".join(bytes([k])+le(at,8)+lp(i)+lp(y)+lp(o) for k,at,i,y,o in r)
raw_trace=trace(records)
# Independent original artifact layout from actual earlier golden sorted
# UTXO canonical chunk/image, substituting ONLY actual accepted proof PP
# header (different artificial header than standalone importer fixture).
h=c["pp_wire"];chunk=u["chunk_abc"];snap=u["snapshot_fixture"]
def utxo(h):
    b=b"KBPPRN01"+bytes([1])+le(len(h),4)+le(len(chunk),4)+le(len(snap),4)+h+chunk+snap
    return b+le(zlib.crc32(b)&0xffffffff,4)
assert utxo(u["header_wire"])==u["artifact_fixture"]
snapshot=utxo(h)
def bundle(tr,us,point=P,root=R):
    st=c["artifact"]
    b=b"KBPSNP01"+bytes([1])+c["binding"]+c["digest"]+point+root+H(tr)+le(len(st),4)+le(len(tr),4)+le(len(us),4)+st+tr+us
    return b+H(b)
b=bundle(raw_trace,snapshot)
wrong_order=list(records);wrong_order[3]=event(4,14,outbound=ack);wrong_order[4]=event(3,15,chunk)
bad_request=list(records);bad_request[8]=event(7,19,aux=P,outbound=outer("requestPruningPointUTXOSet",hf("pruningPointHash",S)))
# Use the *other* independently encoded full synthetic transaction body
# while retaining sink identity and correct route; actual Merkle mismatch.
ancestor=json.loads((HERE.parent/"pruning-point-ibd-coordinator"/"fixtures.json").read_text())
pp_body=bytes.fromhex(ancestor["fixed_synthetic_proofs"][0]["body"])
bad_body=list(records);bad_body[13]=event(11,24,outer("blockBody",txt("BlockBodyMessage",pp_body),res=42),S)
partial=records[:-1]
out={k:c[k] for k in ("genesis_hash","pp_hash","sink_hash","root","genesis_wire","pp_wire","sink_wire","base_digest","locator","binding","digest","artifact","record_0","record_1","record_2","record_3","record_4","record_5")}
out.update(trace=raw_trace,trace_digest=H(raw_trace),bundle=b,bundle_digest=b[-32:],snapshot=snapshot)
for name,r in (("wrong_order",wrong_order),("wrong_request",bad_request),("wrong_body",bad_body),("incomplete",partial)):
    tr=trace(r);out[name+"_trace"]=tr;out[name+"_trace_digest"]=H(tr);out[name+"_bundle_digest"]=bundle(tr,snapshot)[-32:]
wrong_snapshot=bundle(raw_trace,u["artifact_fixture"])
out["wrong_snapshot_bundle"]=wrong_snapshot;out["wrong_snapshot_digest"]=wrong_snapshot[-32:]
wrong_identity=bundle(raw_trace,snapshot,point=S)
out["wrong_identity_bundle"]=wrong_identity;out["wrong_identity_digest"]=wrong_identity[-32:]
# Checksummed physically malformed snapshot that keeps proof header but
# changes canonical image content cannot pass actual importer.
bad_snap=snapshot[:-5]+bytes([snapshot[-5]^1]);bad_snap+=le(zlib.crc32(bad_snap)&0xffffffff,4)
bad_bundle=bundle(raw_trace,bad_snap)
out["bad_physical_bundle"]=bad_bundle;out["bad_physical_digest"]=bad_bundle[-32:]
lines=["namespace kaspa.pruningsnapshot\n"]
for k,v in out.items():lines.append(f"priv fn f_{k}()->Vec<u8> {{ ["+",".join(map(str,v))+"] }")
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps({k:v.hex() for k,v in out.items()},indent=2)+"\n")
print(f"{len(out)} vectors; trace {len(raw_trace)}, UTXO {len(snapshot)}, bundle {len(b)} bytes")
