#!/usr/bin/env python3
"""Offline checkpoint/session replay from actual captured genesis and synthetic public fixtures."""
import argparse,hashlib,importlib.util,json,os,re,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent
SCHEMA=PORT.parent/"protocol/p2p/proto"
GEN=D/"session/fixtures.blood"
MANIFEST=D/"fixtures/synthetic-progression.json"
sys.dont_write_bytecode=True

def source_verify():
    paths=[]
    for line in (D/"SESSION-SOURCE-SHA256.txt").read_text().splitlines():
        sha,rel=line.split("  ")
        path=(D/rel).resolve()
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha,rel
        paths.append(path)
    for folder in (PORT/"peer-message-stream",PORT/"peer-ibd-session"):
        for line in (folder/"SNAPSHOTS.sha256").read_text().splitlines():
            sha,cp,src=line.split("  ")
            data=(folder/cp).read_bytes()
            assert data==(folder/src).read_bytes() and hashlib.sha256(data).hexdigest()==sha,cp
    sha,rel=(D/"CAPTURE-FIXTURE-SHA256.txt").read_text().strip().split("  ")
    assert hashlib.sha256((D/rel).read_bytes()).hexdigest()==sha
    print(f"{len(paths)} exact session source fingerprints and actual capture SHA256 verified",flush=True)
    spec=importlib.util.spec_from_file_location("genesis_oracle",PORT/"peer-block-body-transport/verify_block.py")
    oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
    return paths,oracle

def fixtures(oracle,protoc):
    c=json.loads((D/"fixtures/genesis-capture.json").read_text())
    assert c["source"].startswith("Actual isolated local official Rusty Kaspa v2.3.0")
    assert c["reference_shutdown_rc"]==c["client_rc"]==0 and c["protocol"]==11
    assert c["isolation"]["interfaces"]==["lo"] and c["isolation"]["pid_namespace_init"]==1
    assert c["isolation"]["isolation_reverified_after_children"] and all(c["reference_log_evidence"].values())
    frames={}
    for row in c["frames"]:
        raw=bytes.fromhex(row["wire_hex"])
        assert row["wire_bytes"]==len(raw) and hashlib.sha256(raw).hexdigest()==row["sha256"] and row["protoc_identical"]
        frames[(row["field"],row["route"])]=raw
    assert list(frames)==[(54,0),(43,0),(13,23),(57,24)]
    g,root,gh,commitment,ts,bits,nonce=oracle.genesis_sources()
    def pack(text):
        return subprocess.check_output([protoc,f"-I{SCHEMA}","--encode=protowire.KaspadMessage","messages.proto"],input=text.encode("ascii"))
    q=oracle.quote(gh);gtxt=oracle.transaction_text(g)
    htxt=oracle.header_text(root,commitment,ts,bits,nonce)
    assert frames[(54,0)]==pack(f"ibdChainBlockLocator {{blockLocatorHashes {{bytes:{q}}}}}")
    assert frames[(43,0)]==pack("DoneHeaders {}")
    assert frames[(13,23)]==pack("ibdBlock {header {"+htxt+"} transactions {"+gtxt+"}} response_id:23")
    assert frames[(57,24)]==pack("blockBody {transactions {"+gtxt+"}} response_id:24")
    lines=["namespace kaspa.checkpoint",""]
    def add(name,b):
        lines.append(f"priv fn {name}()->Vec<u8> {{ {list(b)} }}")
    lines.append("priv fn actual_capture()->Capture { Capture {"+", ".join(f"{n}:{list(frames[k])}" for n,k in [("locator",(54,0)),("done",(43,0)),("block",(13,23)),("body",(57,24))])+"} }")
    add("genesis_hash",gh)
    # These new fixtures are constructed from public genesis data, with a
    # conspicuous synthetic message suffix. No nonce search, real validation,
    # mining, tx authorization or insertion. Work zero and fictitious context.
    prev=gh; htexts=[]; txtexts=[]; records=[]
    Z=bytes(32)
    for i in range(1,6):
        payload=bytes.fromhex(g["payload"])+f"/EVIDENCE-ONLY-{i}".encode()
        tx=dict(g,payload=payload.hex())
        full=oracle.b2(oracle.pre(tx,0,0),b"TransactionHash")
        tid=oracle.b2(oracle.pre(tx,1,0),b"TransactionID")
        pre=(struct.pack("<HQQ",0,1,1)+prev+full+Z+commitment+
             struct.pack("<QIQQQQ",ts+i,bits,nonce+i,i,i,0)+Z)
        hh=oracle.b2(pre,b"BlockHash")
        ht=oracle.header_text(full,commitment,ts+i,bits,nonce+i)
        # Exactly one level-zero parent, no proof claimed (blue work=zero).
        ht+=f" parents {{parentHashes {{bytes:{oracle.quote(prev)}}} cumulativeLevel:1}} daaScore:{i} blueScore:{i}"
        route=199+i
        txtext=oracle.transaction_text(tx)
        header_env=pack("blockHeaders {blockHeaders {"+ht+"}}")
        body_env=pack("blockBody {transactions {"+txtext+"}} response_id:"+str(route))
        request=pack(f"requestBlockBodies {{hashes {{bytes:{oracle.quote(hh)}}}}} request_id:{route}")
        add(f"hash_{i}",hh);add(f"header_{i}",header_env)
        # Fifth is the rejected capacity boundary; no body/route request retained.
        if i<=4:
            add(f"body_{i}",body_env)
            if i<=2:add(f"request_{i}",request)
        htexts.append(ht);txtexts.append(txtext)
        records.append(dict(index=i,parent=prev.hex(),header_hash=hh.hex(),root=full.hex(),txid=tid.hex(),body_route=route,
                            scope="synthetic evidence fixture, not mined, not consensus-admitted",canonical_header_bytes=len(pre)))
        prev=hh
    add("header_multi",pack("blockHeaders {blockHeaders {"+htexts[0]+"} blockHeaders {"+htexts[1]+"}}"))
    add("wrong_route_body",pack("blockBody {transactions {"+txtexts[0]+"}} response_id:201"))
    add("wrong_merkle_body",pack("blockBody {transactions {"+txtexts[1]+"}} response_id:200"))
    return "\n".join(lines)+"\n",dict(scope="explicit synthetic non-admitted branch rooted in published actual captured genesis, not valid blocks or an actual chain",genesis_hash=gh.hex(),records=records)

def stage(root,paths):
    # All verified source bytes copied unchanged; only sequence-commit workspace
    # toolchain metadata relocated as its existing genesis-bootstrap harness does.
    members=["session"]
    shutil.copytree(D/"session",root/"session",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    for path in paths:
        rel=path.relative_to(PORT)
        if rel.suffix!=".blood":continue
        if rel.parts[0]=="peer-message-stream":dst=Path("msg",*rel.parts[1:])
        elif rel.parts[0]=="peer-ibd-session":dst=Path("ibd",*rel.parts[1:])
        else:dst=rel
        f=root/dst;f.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,f)
        if f.name=="package.blood":
            members.append(str(dst.parent))
            if dst.parent==Path("sequence-commit"):
                old=f.read_text();assert old.count('  toolchain: "0.0.22"\n')==1
                f.write_text(old.replace('  toolchain: "0.0.22"\n',''))
    (root/"workspace.blood").write_text("Workspace { members: "+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--blood",type=Path,required=True)
    a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--write-fixtures",action="store_true")
    a.add_argument("--native",action="store_true")
    args=a.parse_args()
    paths,oracle=source_verify()
    if not args.protoc:a.error("--protoc required")
    text,manifest=fixtures(oracle,str(Path(args.protoc).resolve(strict=True)))
    encoded=json.dumps(manifest,indent=2)+"\n"
    if args.write_fixtures:GEN.write_text(text);MANIFEST.write_text(encoded)
    else:assert GEN.read_text()==text and MANIFEST.read_text()==encoded
    print("Actual captured four envelopes independently protoc-identical; five synthetic single-parent progression vectors",flush=True)
    compiler=str(args.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="peer-sync-image-") as tmp:
        root=Path(tmp)/"ws";root.mkdir();stage(root,paths)
        cmd=[compiler,"--db",str(Path(tmp)/"db")]
        steps=[["check","session"],["lint","session"],["test","session","--engine","vm","-k","pure"]]
        if args.native:steps.append(["test","session","--engine","native","--timeout","120"])
        for step in steps:subprocess.run(cmd+step,env=env,cwd=root,check=True,timeout=360)
if __name__=="__main__":main()
