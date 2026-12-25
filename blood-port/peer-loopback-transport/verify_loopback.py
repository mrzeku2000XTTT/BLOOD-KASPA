#!/usr/bin/env python3
"""Source-contained independent protoc vectors; optional local-only native execution."""
import argparse, hashlib, os, shutil, struct, subprocess, tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
ROOT=D.parent.parent
SCHEMA=ROOT/"protocol/p2p/proto"
OUT=D/"live/protoc_vectors.blood"
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--blood",type=Path)
    a.add_argument("--write-fixtures",action="store_true")
    a.add_argument("--native",action="store_true",help="Explicitly permit local ephemeral loopback proof; no external host")
    args=a.parse_args()
    if not args.protoc: a.error("provide --protoc PATH")
    protoc=str(Path(args.protoc).resolve(strict=True))
    snapshots=(D/"SNAPSHOTS.sha256").read_text().splitlines()
    for line in snapshots:
        digest,cp,src=line.split("  ")
        actual=(D/cp).read_bytes()
        assert actual==(D/src).read_bytes() and hashlib.sha256(actual).hexdigest()==digest,cp
    print(f"{len(snapshots)} exact dependency snapshots",flush=True)
    lines=["namespace kaspa.loopback","",'test "protoc wire and gRPC record byte oracle" {']
    quote=lambda b: '"'+''.join('\\%03o'%x for x in b)+'"'
    def pack(txt):
        return subprocess.check_output([protoc,f"-I{SCHEMA}","--encode=protowire.KaspadMessage","messages.proto"],input=txt.encode("ascii"))
    def sample(name,text,expr,optional):
        raw=pack(text)
        framed=b"\x00"+struct.pack(">I",len(raw))+raw
        if optional:
            lines.append(f"    let .Some({name})={expr} else {{ assert false; return }}")
        else: lines.append(f"    let {name}={expr}")
        lines.extend((f"    assert {name}=={list(raw)}",
                      f"    let .Some({name}_record)=kaspa.grpc_record.frame_message({name},LIMIT) else {{ assert false; return }}",
                      f"    assert {name}_record=={list(framed)}"))
    for i in (1,2):
        sample(f"v{i}",f'version {{protocolVersion:11 timestamp:123 id:{quote(bytes([i])*16)} userAgent:"Blood-Lab" disableRelayTx:true network:"kaspa-testnet-10"}}',
               f"version({i},kaspa.peerhandshake.tn10_name())",True)
    sample("ack","verack {}","kaspa.peerhandshake.encode_verack()",False)
    sample("rdy","ready {}","kaspa.peerhandshake.encode_ready()",False)
    for i,n in enumerate((150,2**64-1)):
        for pong in (False,True):
            field="pong" if pong else "ping"
            sample(f"{field}{i}",f"{field} {{nonce:{n}}}",
                f"kaspa.p2pcodec.encode_keepalive(kaspa.p2pcodec.Keepalive {{pong:{str(pong).lower()},nonce:{n}}})",False)
    lines.extend(("}",""))
    result="\n".join(lines)
    if args.write_fixtures: OUT.write_text(result)
    else: assert OUT.read_text()==result
    print(subprocess.check_output([protoc,"--version"],text=True).strip(),flush=True)
    print("8 independent protobuf plus gRPC record vectors",flush=True)
    if args.blood:
        blood=str(args.blood.resolve(strict=True))
        with tempfile.TemporaryDirectory(prefix="peer-loopback-") as tmp:
            ws=Path(tmp)/"ws";ws.mkdir()
            shutil.copyfile(D/"workspace.blood",ws/"workspace.blood")
            dirs=["live"]+sorted({str(Path(l.split("  ")[1]).parent) for l in snapshots})
            for sub in dirs:
                dst=ws/sub;dst.mkdir(parents=True,exist_ok=True)
                for f in (D/sub).glob("*.blood"):
                    if f.is_file(): shutil.copyfile(f,dst/f.name)
            env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1")
            cmd=[blood,"--db",str(Path(tmp)/"db")]
            steps=[["check","."],["lint","."],["test",".","--engine","vm","-k","protoc wire"]]
            if args.native: steps.append(["test",".","--engine","native","--timeout","10"])
            for step in steps: subprocess.run(cmd+step,cwd=ws,env=env,check=True,timeout=45)
if __name__=="__main__": main()
