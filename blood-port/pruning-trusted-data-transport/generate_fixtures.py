"""Independent actual pinned protoc encoding and synthetic/public identities."""
from pathlib import Path
import hashlib,json,shutil,subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
PROTO=ROOT/"protocol/p2p/proto"
exe=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
if not exe:raise SystemExit("protoc unavailable")
f=json.loads((HERE.parent/"pruning-point-ibd-coordinator"/"fixtures.json").read_text())
v={k:bytes.fromhex(x) for k,x in f["vectors"].items()}
def codec(action,kind,b):
    return subprocess.check_output([exe,f"-I{PROTO}",f"--{action}=protowire.{kind}","p2p.proto"],input=b)
def enc(kind,text):return codec("encode",kind,text.encode("ascii"))
def txt(kind,wire):return codec("decode",kind,wire).decode()
def q(x):return '"'+''.join(f"\\{b:03o}" for b in x)+'"'
def hashfield(name,b):return f"{name} {{ bytes:{q(b)} }}"
G,P,S=(v[x] for x in ("genesis_hash","pp_hash","sink_hash"))
O=bytes([254])*32;M=bytes([71])*32
def g(score,work,parent,blues=(),reds=(),sizes=()):
    return (f"blueScore:{score} blueWork:{q(work.to_bytes(24,'big').lstrip(bytes(1)))} "+hashfield("selectedParent",parent)+
        "".join(" "+hashfield("mergeSetBlues",h) for h in blues)+
        "".join(" "+hashfield("mergeSetReds",h) for h in reds)+
        "".join(" bluesAnticoneSizes { "+hashfield("blueHash",h)+f" anticoneSize:{n} }}" for h,n in sizes))
def daa(w,gh):return f"header {{ {txt('BlockHeader',w)} }} ghostdagData {{ {gh} }}"
def pair(h,gh):return f"{hashfield('hash',h)} ghostdagData {{ {gh} }}"
def wrap(key,text):return f"{key} {{ {text} }}"
gg=g(0,0,O);gp=g(1,100,G,(G,M),(),((G,0),(M,3)));gs=g(2,200,P,(P,),(),((P,2),))
dg=daa(v["genesis_wire"],gg);dp=daa(v["pp_wire"],gp);ds=daa(v["sink_wire"],gs)
def points(*args):return enc("PruningPointsMessage"," ".join(wrap("headers",txt("BlockHeader",v[a])) for a in args))
def chunk(*args):return enc("TrustedDataChunkMessage"," ".join(wrap("headers",a) for a in args))
def legacy(d,p):return enc("TrustedDataMessage"," ".join([wrap("daaWindow",a) for a in d]+[wrap("ghostdagData",a) for a in p]))
def entry(w,packed=True):
    fields=" daaWindowIndices:0 daaWindowIndices:128 daaWindowIndices:18446744073709551615 ghostdagDataIndices:1 ghostdagDataIndices:127" if packed else ""
    return enc("BlockWithTrustedDataV4Message",wrap("block",txt("BlockMessage",w))+fields)
def var(x):
    out=[]
    while x>=128:out.append((x&127)|128);x>>=7
    out.append(x);return bytes(out)
def blob(i,x):return var(i*8+2)+var(len(x))+x
pbody=v["pp_block"]
sbody=bytes.fromhex(f["fixed_synthetic_proofs"][1]["block"])
tail=enc("BlockMessage",wrap("header",txt("BlockHeader",v["sink_wire"])))
out={
 "genesis_hash":G,"pp_hash":P,"sink_hash":S,"commitment":v["root"],"origin":O,
 "missing_hash":M,"points":points("genesis_wire","pp_wire"),"bad_points":points("pp_wire","genesis_wire"),"dup_points":points("genesis_wire","genesis_wire"),
 "ghost":enc("GhostdagData",gp),"ghost_bad_size":enc("GhostdagData",g(1,100,G,sizes=((G,65536),))),
 "ghost_padding":enc("GhostdagData",f"selectedParent {{ bytes:{q(G)} }} blueWork:{q(bytes(23)+bytes([100]))} blueScore:1"),
 "ghost_overwork":enc("GhostdagData",f"selectedParent {{ bytes:{q(G)} }} blueWork:{q(bytes(25))}"),
 "ghost_duplicate":enc("GhostdagData",g(1,100,G,(G,G))),
 "ghost_dup_size":enc("GhostdagData",g(1,100,G,sizes=((G,1),(G,2)))),
 "daa":enc("DaaBlockV4",dp),"daa_missing_ghost":enc("DaaBlockV4",wrap("header",txt("BlockHeader",v["pp_wire"]))),
 "pair":enc("BlockGhostdagDataHashPair",pair(P,gp)),
 "chunk_a":chunk(ds,dg),"chunk_b":chunk(dp),"chunk_both":chunk(ds,dg,dp),
 "chunk_only_genesis":chunk(dg),
 "chunk_bad_work":chunk(dg,daa(v["pp_wire"],g(1,101,G))),
 "chunk_bad_parent":chunk(dg,ds,daa(v["pp_wire"],g(1,100,S))),
 "chunk_parent_missing":chunk(dg,ds,daa(v["pp_wire"],g(1,100,M))),
 "legacy":legacy((ds,dg),(pair(P,gp),)),
 "legacy_override_bad":legacy((ds,dg,dp),(pair(P,g(1,100,M)),)),
 "entry_pp":entry(pbody),"entry_pp_emptyindex":entry(pbody,False),"entry_tail":entry(tail),
 "entry_sink":entry(sbody),"entry_only_header_pp":entry(blob(1,v["pp_wire"]),False),
 "entry_missing":b"","entry_pp_unpacked":entry(pbody,False)+b"\x10\x00\x10\x80\x01\x10"+var(2**64-1)+b"\x18\x01\x18\x7f",
 "entry_bad_packed":entry(pbody,False)+b"\x12\x01\x80",
 "entry_bad_root":entry(blob(1,v["pp_wire"])+sbody[len(blob(1,v["sink_wire"])):],False),
 "sink_wire":v["sink_wire"]
}
# Boundary tail entries are independently encoded by protoc using nonce
# fields 1..100; compare selected samples against the lightweight test
# constructor and independent canonical hash. No PoW/nonce search.
canonical=bytes.fromhex(f["fixed_synthetic_proofs"][1]["canonical"])
offset=2+8+8+32+32*3+8+4
assert canonical[offset:offset+8]==bytes(8)
def bh(n):
    pre=canonical[:offset]+n.to_bytes(8,'little')+canonical[offset+8:]
    return hashlib.blake2b(pre,digest_size=32,key=b"BlockHash").digest()
for n in (1,98,99):
    wire=enc("BlockHeader",txt("BlockHeader",v["sink_wire"])+f"nonce:{n}")
    # Proto field 8 normally appears before later fields, so canonical
    # hash equality (not raw wire equality) validates appended-field form.
    out[f"boundary_{n}"]=entry(enc("BlockMessage",wrap("header",txt("BlockHeader",wire))),False)
    out[f"boundary_hash_{n}"]=bh(n)
def envelope(name,kind=None,payload=b"",route=0):
    body=txt(kind,payload) if kind else ""
    text=wrap(name,body)+(f" response_id:{route}" if route else "")
    return subprocess.check_output([exe,f"-I{PROTO}","--encode=protowire.KaspadMessage","messages.proto"],input=text.encode("ascii"))
out["outer_points"]=envelope("pruningPoints","PruningPointsMessage",out["points"])
out["outer_chunk"]=envelope("trustedDataChunk","TrustedDataChunkMessage",out["chunk_a"])
out["outer_next"]=envelope("requestNextPruningPointAndItsAnticoneBlocks")
out["outer_wrong_route"]=envelope("trustedDataChunk","TrustedDataChunkMessage",out["chunk_a"],42)
lines=["namespace kaspa.trustedwire\n"]
for name,data in out.items():lines.append(f"priv fn f_{name}()->Vec<u8> {{ ["+",".join(map(str,data))+"] }")
(HERE/"fixtures.blood").write_text("\n".join(lines)+"\n")
(HERE/"fixtures.json").write_text(json.dumps({k:x.hex() for k,x in out.items()},indent=2)+"\n")
print(f"{len(out)} independent pinned protobuf/public/synthetic vectors")
