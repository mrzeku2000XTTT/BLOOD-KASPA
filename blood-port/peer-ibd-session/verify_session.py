#!/usr/bin/env python3
"""Offline independent protoc fixtures from pinned genesis + clearly synthetic hashes."""
import argparse
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
D=Path(__file__).resolve().parent
PORT=D.parent
ROOT=PORT.parent
SCHEMA=ROOT/"protocol/p2p/proto"
OUT=D/"session/protoc_fixtures.blood"
# Same verified independent serializer used by previous peer-block-body oracle.
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("body_oracle",PORT/"peer-block-body-transport/verify_block.py")
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    parser.add_argument("--blood",type=Path)
    parser.add_argument("--native",action="store_true")
    parser.add_argument("--write-fixtures",action="store_true")
    args=parser.parse_args()
    if not args.protoc: parser.error("--protoc PATH is required")
    protoc=str(Path(args.protoc).resolve(strict=True))
    count=0
    for line in (D/"SNAPSHOTS.sha256").read_text().splitlines():
        expected,cp,src=line.split("  ")
        actual=(D/cp).read_bytes()
        assert actual==(D/src).read_bytes() and hashlib.sha256(actual).hexdigest()==expected,cp
        count+=1
    print(f"{count} exact dependency source snapshots",flush=True)
    def pack(kind,text):
        return subprocess.check_output([protoc,f"-I{SCHEMA}",f"--encode=protowire.{kind}","p2p.proto"],input=text.encode("ascii"))
    def hf(name,h):
        return f"{name} {{bytes:{oracle.quote(h)}}}"
    lines=["namespace kaspa.ibd",""]
    def add(name,val):
        lines.append(f"fn {name}()->Vec<u8> {{ {list(val)} }}")
    # Pinned genesis and synthetic block/header specimens; no fabricated public chain.
    g,root,gh,commitment,ts,bits,nonce=oracle.genesis_sources()
    assert oracle.b2(oracle.header_pre(root,commitment,ts,bits,nonce),b"BlockHash")==gh
    hashes=[]; headers=[]
    for i in range(3):
        t=dict(g)
        if i!=0: t["payload"]=(bytes.fromhex(g["payload"])+bytes([i])).hex()
        mr=oracle.b2(oracle.pre(t),b"TransactionHash")
        htext=oracle.header_text(mr,commitment,ts+i,bits,nonce+i)
        hh=oracle.b2(oracle.header_pre(mr,commitment,ts+i,bits,nonce+i),b"BlockHash")
        txtext=oracle.transaction_text(t)
        if i==0: assert hh==gh and mr==root
        hashes.append(hh);headers.append(htext)
        add(f"h{i}",hh)
        add(f"header{i}",pack("BlockHeader",htext))
        add(f"chunk{i}",pack("BlockHeadersMessage","blockHeaders {"+htext+"}"))
        add(f"body{i}",pack("BlockBodyMessage","transactions {"+txtext+"}"))
    low=b"l"*32
    add("known_low",low)
    add("locator_full",pack("IbdChainBlockLocatorMessage"," ".join(hf("blockLocatorHashes",h) for h in (hashes[1],hashes[0],low))))
    add("locator_zoom",pack("IbdChainBlockLocatorMessage"," ".join(hf("blockLocatorHashes",h) for h in (hashes[0],low))))
    add("locator_bad_bound",pack("IbdChainBlockLocatorMessage"," ".join(hf("blockLocatorHashes",h) for h in (hashes[2],low))))
    add("locator_cycle_a",pack("IbdChainBlockLocatorMessage"," ".join(hf("blockLocatorHashes",h) for h in (hashes[0],hashes[2],low))))
    add("locator_cycle_b",pack("IbdChainBlockLocatorMessage"," ".join(hf("blockLocatorHashes",h) for h in (hashes[2],hashes[0],low))))
    add("locator_known",pack("IbdChainBlockLocatorMessage",hf("blockLocatorHashes",hashes[1])))
    add("zoom_request",pack("RequestIBDChainBlockLocatorMessage",hf("lowHash", low)+" "+hf("highHash",hashes[0])))
    add("header_request",pack("RequestHeadersMessage",hf("lowHash",low)+" "+hf("highHash",hashes[1])))
    add("anti_request",pack("RequestAntipastMessage",hf("blockHash",hashes[1])+" "+hf("contextHash",hashes[2])))
    add("body_request",pack("RequestBlockBodiesMessage",hf("hashes",hashes[0])+" "+hf("hashes",hashes[1])))
    add("body_request_anti",pack("RequestBlockBodiesMessage",hf("hashes",hashes[2])))
    src="\n".join(lines)+"\n"
    if args.write_fixtures: OUT.write_text(src)
    else: assert OUT.read_text()==src
    print(subprocess.check_output([protoc,"--version"],text=True).strip(),flush=True)
    if args.blood:
        blood=str(args.blood.resolve(strict=True))
        with tempfile.TemporaryDirectory(prefix="peer-ibd-fixtures-") as tmp:
            ws=Path(tmp)/"ws"
            ws.mkdir()
            shutil.copyfile(D/"workspace.blood",ws/"workspace.blood")
            subdirs=["session"]+sorted({str(Path(line.split("  ")[1]).parent) for line in (D/"SNAPSHOTS.sha256").read_text().splitlines()})
            for sub in subdirs:
                dst=ws/sub;dst.mkdir(parents=True,exist_ok=True)
                for f in (D/sub).glob("*.blood"):
                    if f.is_file(): shutil.copyfile(f,dst/f.name)
            cmd=[blood,"--db",str(Path(tmp)/"db")]
            env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1")
            steps=[["check","."],["lint","."],["test",".","--engine","vm"]]
            if args.native: steps.append(["test",".","--engine","native"])
            for step in steps: subprocess.run(cmd+step,cwd=ws,env=env,check=True)
if __name__=="__main__": main()
