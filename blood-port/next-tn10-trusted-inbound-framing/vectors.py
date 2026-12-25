"""Pinned actual protoc, genuine captured negative plus synthetic wire vectors."""
from pathlib import Path
import hashlib, json, shutil, subprocess, tempfile, sys
D=Path(__file__).resolve().parent
UP=Path(sys.argv[1]).resolve()
G="2607c4629fe3eddad4e957247c6955358fc96e04"
PROTO=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
assert PROTO
PIN={"protocol/p2p/proto/p2p.proto":"6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4", "protocol/p2p/proto/messages.proto":"d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3", "protocol/flows/src/v10/request_pruning_point_and_anticone.rs":"b268e892344bea95a4386d558f2e10867af30bcb8281ade3452d06dccb823361", "protocol/flows/src/ibd/trusted_data.rs":"05bfa33a2ed7e6b84256141e4967ec06310d617f39ff024caf3647bd26b9a425", "protocol/flows/src/ibd/streams.rs":"3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8", "protocol/flows/src/ibd/flow.rs":"c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7", "protocol/p2p/src/common.rs":"d3624c8823f3d08bc2e584e9473154ebda327b9ff401a470bde92e106043c9a6"}
sha=lambda b:hashlib.sha256(b).hexdigest()
oldp=D.parent/"pruning-trusted-data-transport/fixtures.json"
observedp=D.parent/"peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json"
old={k:bytes.fromhex(v) for k,v in json.loads(oldp.read_text()).items()}
observed=next(c for c in json.loads(observedp.read_text())["cases"] if c["mode"]=="trusted-genesis")
with tempfile.TemporaryDirectory(prefix="trusted-proto-") as tmp:
    t=Path(tmp)
    for p,digest in PIN.items():
        content=subprocess.check_output(["git","-C",str(UP),"show",f"{G}:{p}"])
        assert sha(content)==digest,p
        if p.endswith(".proto"):(t/Path(p).name).write_bytes(content)
    def codec(action,kind,data,proto="p2p.proto"):
        return subprocess.check_output([PROTO,f"-I{t}",f"--{action}=protowire.{kind}",proto],input=data)
    def enc(kind,text,proto="p2p.proto"):return codec("encode",kind,text.encode(),proto)
    def dec(kind,data,proto="p2p.proto"):return codec("decode",kind,data,proto).decode()
    def env(name,body="",route=0,request=0):
        return enc("KaspadMessage",f"{name} {{ {body} }}"+(f" response_id:{route}" if route else "")+(f" request_id:{request}" if request else ""),"messages.proto")
    vv={"genesis":old["genesis_hash"],"point":old["pp_hash"],"sink":old["sink_hash"],
        "request0":env("requestPruningPointAndItsAnticone"),"request73":env("requestPruningPointAndItsAnticone",request=73),
        "requestwrong":env("requestPruningPointAndItsAnticone",route=73),
        "credit":env("requestNextPruningPointAndItsAnticoneBlocks"),
        "creditbad":env("requestNextPruningPointAndItsAnticoneBlocks",request=73)}
    cases=[("history","pruningPoints","PruningPointsMessage","points"),
           ("history_bad","pruningPoints","PruningPointsMessage","bad_points"),
           ("history_dup","pruningPoints","PruningPointsMessage","dup_points"),
           ("chunk_a","trustedDataChunk","TrustedDataChunkMessage","chunk_a"),
           ("chunk_b","trustedDataChunk","TrustedDataChunkMessage","chunk_b"),
           ("pp","blockWithTrustedDataV4","BlockWithTrustedDataV4Message","entry_pp_emptyindex"),
           ("tail","blockWithTrustedDataV4","BlockWithTrustedDataV4Message","entry_tail"),
           ("sinkbody","blockWithTrustedDataV4","BlockWithTrustedDataV4Message","entry_sink"),
           ("header_pp","blockWithTrustedDataV4","BlockWithTrustedDataV4Message","entry_only_header_pp"),
           ("bad_merkle","blockWithTrustedDataV4","BlockWithTrustedDataV4Message","entry_bad_root"),
           ("legacy","trustedData","TrustedDataMessage","legacy")]
    for label,name,kind,key in cases:
        for route in (0,73):
            vv[f"{label}{route}"]=env(name,dec(kind,old[key]),route)
    for route in (0,73):
        for label,name in [("meta_end","trustedDataChunksEnd"),("done","doneBlocksWithTrustedData"),("empty_chunk","trustedDataChunk")]:
            vv[f"{label}{route}"]=env(name,route=route)
    for n,frame in enumerate(observed["actual_frames"]):
        raw=bytes.fromhex(frame["wire_hex"])
        assert sha(raw)==frame["wire_sha256"]
        assert dec("KaspadMessage",raw,"messages.proto")==frame["protoc_decoded"]
        vv[f"real_{n}"]=raw
    # 98 distinct synthetic header-only tail entries; no PoW or mining.
    hdr=dec("BlockHeader",old["sink_wire"])
    assert "nonce:" not in hdr
    for n in range(1,99):
        vv[f"tail_batch_{n}"]=env("blockWithTrustedDataV4",f"block {{ header {{ {hdr} nonce:{n} }} }}",73)
    vv["tail_batch_99"]=env("blockWithTrustedDataV4",f"block {{ header {{ {hdr} nonce:99 }} }}",73)
    # Protoc can't construct malformed payload by design. Truncated outer varint.
    vv["malformed_outer"]=bytes([0xfa,2,128])
    # independently encoded 99-entry stream (1 full block + 98 distinct synthetic tails)
    lines=["namespace kaspa.trustedcapture"]
    for label,vec in vv.items():
        lines.append("priv fn v_"+label+"()->Vec<u8> { ["+",".join(map(str,vec))+"] }")
    lines.append("priv fn batch_data()->Vec<Vec<u8>> { [ "+",".join("v_tail_batch_"+str(n)+"()" for n in range(1,99))+" ] }")
    content="\n".join(lines)+"\n"
    meta={"scope":"Exact captured official configured TN10 genesis refusal is real; every positive candidate/metadata/tail sequence is synthetic structural test only. No new network actions or chain authority.",
          "upstream":G,"upstream_sources":PIN,"protoc":subprocess.check_output([PROTO,"--version"],text=True).strip(),
          "prior_fixture_sha256":sha(oldp.read_bytes()),"real_refusal_sha256":sha(observedp.read_bytes()),
          "vectors":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in vv.items()}}
    result=json.dumps(meta,indent=2)+"\n"
    if "--verify" in sys.argv:
        assert (D/"vectors.blood").read_text()==content
        assert (D/"VECTORS.json").read_text()==result
    else:
        (D/"vectors.blood").write_text(content);(D/"VECTORS.json").write_text(result)
    print(len(vv),"actual or independently encoded pinned-protoc vectors")
