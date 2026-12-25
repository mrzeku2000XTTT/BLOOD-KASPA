#!/usr/bin/env python3
"""Independent pinned protoc/genesis hash oracle and strictly isolated native Rust data-read test."""
import argparse, hashlib, importlib.util, json, os, re, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path

D=Path(__file__).resolve().parent
PORT=D.parent
SCHEMA=PORT.parent/"protocol/p2p/proto"
REF=PORT/"peer-rust-reference-loopback"
GRPC=PORT/"peer-grpc-transport"
STREAM=PORT/"peer-message-stream"
IBD=PORT/"peer-ibd-session"
OUT=D/"app/genesis_vectors.blood"
sys.dont_write_bytecode=True

def import_local(name,file):
    spec=importlib.util.spec_from_file_location(name,file)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m

def snapshot_verify():
    for line in (D/"INTEGRATION-SHA256.txt").read_text().splitlines():
        sha,rel=line.split("  ")
        assert hashlib.sha256((D/rel).read_bytes()).hexdigest()==sha,rel
    grpc=import_local("verified_grpc",GRPC/"verify_grpc.py");grpc.file_manifest()
    for folder in (STREAM, IBD):
        rows=(folder/"SNAPSHOTS.sha256").read_text().splitlines()
        for line in rows:
            sha,cp,src=line.split("  ")
            data=(folder/cp).read_bytes()
            assert data==(folder/src).read_bytes() and hashlib.sha256(data).hexdigest()==sha,cp
        print(f"{folder.name} exact snapshots: {len(rows)}",flush=True)
    iso=import_local("isolation",REF/"isolation.py")
    reference=import_local("verified_reference",REF/"verify_mixed.py")
    oracle=import_local("genesis_oracle",PORT/"peer-block-body-transport/verify_block.py")
    return iso,reference,oracle

def fixture_source(oracle,protoc):
    tx,root,genesis,commitment,ts,bits,nonce=oracle.genesis_sources()
    hpre=oracle.header_pre(root,commitment,ts,bits,nonce)
    assert oracle.b2(hpre,b"BlockHash")==genesis
    pre=oracle.pre(tx,0,0)
    tid=oracle.b2(oracle.pre(tx,1,0),b"TransactionID")
    assert oracle.b2(pre,b"TransactionHash")==root
    def pack(kind,txt):
        return subprocess.check_output([protoc,f"-I{SCHEMA}",f"--encode=protowire.{kind}","messages.proto" if kind=="KaspadMessage" else "p2p.proto"],input=txt.encode("ascii"))
    q=oracle.quote(genesis)
    values={
        "genesis_hash":genesis,"genesis_root":root,"genesis_txid":tid,
        "genesis_canonical_header":hpre,"genesis_canonical_coinbase":pre,
        "request_locator_wire":pack("KaspadMessage","requestIBDChainBlockLocator {}"),
        "request_headers_wire":pack("KaspadMessage",f"requestHeaders {{lowHash {{bytes:{q}}} highHash {{bytes:{q}}}}}"),
        "request_full_wire":pack("KaspadMessage",f"requestIBDBlocks {{hashes {{bytes:{q}}}}} request_id:23"),
        "request_body_wire":pack("KaspadMessage",f"requestBlockBodies {{hashes {{bytes:{q}}}}} request_id:24"),
        "independent_genesis_block_wire":pack("BlockMessage","header {"+oracle.header_text(root,commitment,ts,bits,nonce)+"} transactions {"+oracle.transaction_text(tx)+"}"),
    }
    txt="\n".join(["namespace kaspa.reference",""]+[f"priv fn {name}()->Vec<u8> {{ {list(value)} }}" for name,value in values.items()])+"\n"
    return txt,dict(genesis_hash=genesis.hex(),coinbase_full_hash=root.hex(),coinbase_txid=tid.hex(),merkle_root=root.hex(),
                    canonical_header_bytes=len(hpre),canonical_coinbase_bytes=len(pre),protoc_genesis_block_bytes=len(values["independent_genesis_block_wire"]))

def stage(root):
    shutil.copytree(GRPC/"pkg",root/"pkg",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copyfile(GRPC/"LICENSE",root/"LICENSE")
    shutil.copytree(D/"app",root/"app",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    # Reuse exact previous helper definitions, omitting only the previous entrypoint
    # and its test. Their source is hash-verified above; no prior file is changed.
    original=(REF/"app/client.blood").read_text()
    marker="pub fn main()->u8 needs {std.sys.Env} {"
    assert original.count(marker)==1
    (root/"app/reference_baseline.blood").write_text(original.split(marker,1)[0])
    members=["app","pkg/grpc","pkg/http","pkg/proto","pkg/schedule","pkg/tls","pkg/tls/io","pkg/verify"]
    def copy(source,rel,dest):
        p=dest/rel;p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/rel,p)
    msg=root/"msg"
    for rel in ["stream/package.blood","stream/envelope.blood","stream/stream.blood"]:
        copy(STREAM,rel,msg)
    for line in (STREAM/"SNAPSHOTS.sha256").read_text().splitlines():
        _,rel,_=line.split("  ");copy(STREAM,rel,msg)
    members+=["msg/stream","msg/deps/grpc-record","msg/deps/peer-handshake","msg/deps/p2p-codec"]
    ibd=root/"ibd"
    for rel in ["session/package.blood","session/session.blood"]:
        copy(IBD,rel,ibd)
    for line in (IBD/"SNAPSHOTS.sha256").read_text().splitlines():
        _,rel,_=line.split("  ");copy(IBD,rel,ibd)
    members+=["ibd/session","ibd/deps/block-transport/body","ibd/deps/block-transport/deps/transaction-codec","ibd/deps/block-transport/deps/merkle",
              "ibd/deps/block-transport/deps/peer-header/transport","ibd/deps/block-transport/deps/peer-header/deps/header-parser"]
    (root/"workspace.blood").write_text("Workspace { members: "+json.dumps(members)+', toolchain: "0.0.22" }\n')

def run_case(ref,iso,base,binary,client,protocol,check):
    home=base/f"tn10-genesis-read-v{protocol}";env=iso.isolated_env(home)
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    flags=["--testnet","--netsuffix=10","--outpeers=0","--maxinpeers=1","--nodnsseed","--disable-upnp","--nogrpc",
           f"--listen=127.0.0.1:{port}","--appdir",str(home/"data"),"--nologfiles","--async-threads=2","--ram-scale=0.1","--loglevel=debug"]
    node=None;peer=None;stdout=b"";stderr=b"";client_rc=None;node_rc=None;active=False;error=None
    path=home/"reference.log"
    check()
    with path.open("wb") as log:
        try:
            node=subprocess.Popen([str(binary),*flags],env=env,cwd=home,stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            deadline=time.monotonic()+20
            while time.monotonic()<deadline:
                check()
                if node.poll() is not None: raise RuntimeError("isolated reference exited before ready")
                if path.stat().st_size>ref.MAX_LOG: raise RuntimeError("reference log budget exceeded")
                if ref.listening_port(port):active=True;break
                time.sleep(.1)
            if not active:raise RuntimeError("reference listen deadline")
            check()
            peer=subprocess.Popen([str(client),str(port),str(protocol)],env=env,cwd=home,stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
            stdout,stderr=peer.communicate(timeout=15);client_rc=peer.returncode
            if len(stdout)+len(stderr)>8192:raise RuntimeError("client output budget")
            assert peer.pid!=node.pid
            check()
            if node.poll() is not None:raise RuntimeError("reference exited during proof")
            expected=(f"GENESIS PASS protocol={protocol} locator=1 headers_done=1 ibdblock_route=23 body_route=24 header_hash=match canonical_header=match coinbase_id=match coinbase_full_hash=match merkle_root=match\n").encode()
            if client_rc!=0 or stdout!=expected or stderr:raise RuntimeError("Blood read-only genesis transcript failed")
            time.sleep(.2)
        except (RuntimeError,subprocess.TimeoutExpired) as e:error=str(e)
        finally:
            if peer is not None and peer.poll() is None:ref.stop(peer)
            node_rc=ref.stop(node);check()
    lines=path.read_text(errors="replace").splitlines()
    observed=dict(reference_flow_registered=any("Registering p2p flows for peer" in l and f"for protocol version {protocol}" in l for l in lines),
        reference_header_request=any("Received RequestHeaders:" in l for l in lines),
        reference_full_ibd_block_request=any("got request for 1 IBD blocks" in l for l in lines),
        reference_body_request=any("got request for 1 blocks bodies" in l for l in lines),
        clean_reference_stop=any("Kaspad has stopped" in l for l in lines),
        reference_loopback_start=any(f"P2P Server starting on: 127.0.0.1:{port}" in l for l in lines))
    row=dict(protocol=protocol,node_pid=node.pid if node else None,client_pid=peer.pid if peer else None,
             port=port,node_listened=active,client_rc=client_rc,node_shutdown_rc=node_rc,**observed,
             client_stdout=stdout.decode(errors="replace").strip(),client_stderr=stderr.decode(errors="replace").strip(),error=error)
    row["passed"]=(error is None and node_rc==0 and all(observed.values()))
    if not row["passed"]:print("reference last messages:", "\n".join(lines[-30:]),file=sys.stderr)
    print(json.dumps(row),flush=True)
    return row

def inside(a,iso,reference,oracle):
    if os.getpid()!=1:raise RuntimeError("not fresh PID namespace init")
    receipt,check=iso.activate(a.outer_namespace)
    assert a.reference_bin.stat().st_size==reference.BIN_SIZE and reference.h(a.reference_bin)==reference.BIN_SHA
    try:
        available=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,set(available[:2]))
    except (OSError,AttributeError):pass
    receipt.update(pid_namespace_init=os.getpid(),reference=reference.ref_metadata(a.reference_bin,a.run_root/"metadata-home"),
                   reference_sha256=reference.BIN_SHA,archive_sha256=reference.ZIP_SHA,blood_native_sha256=reference.h(a.client_bin),
                   genesis_oracle=json.loads(a.oracle_json.read_text()))
    receipt["protocol_cases"]=[run_case(reference,iso,a.run_root,a.reference_bin,a.client_bin,v,check) for v in (11,10)]
    check()
    receipt["isolation_reverified_after_all_children"]=True
    a.receipt.write_text(json.dumps(receipt,indent=2)+"\n")
    return 0 if all(c["passed"] for c in receipt["protocol_cases"]) else 1

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--blood",type=Path)
    ap.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    ap.add_argument("--write-fixtures",action="store_true")
    ap.add_argument("--reference-zip",type=Path)
    ap.add_argument("--run-isolated",action="store_true")
    ap.add_argument("--receipt",type=Path)
    ap.add_argument("--inside",action="store_true",help=argparse.SUPPRESS)
    for key in ("outer-namespace","reference-bin","client-bin","run-root","oracle-json"):
        ap.add_argument("--"+key,type=None if key=="outer-namespace" else Path,help=argparse.SUPPRESS)
    a=ap.parse_args()
    iso,reference,oracle=snapshot_verify()
    if a.inside:
        raise SystemExit(inside(a,iso,reference,oracle))
    if not a.protoc:ap.error("--protoc required")
    src,expected=fixture_source(oracle,str(Path(a.protoc).resolve(strict=True)))
    if a.write_fixtures:OUT.write_text(src)
    else:assert OUT.read_text()==src
    print("independent protoc:",subprocess.check_output([a.protoc,"--version"],text=True).strip(),json.dumps(expected),flush=True)
    if not a.blood:ap.error("--blood required")
    if a.run_isolated and not(a.reference_zip and a.receipt):ap.error("--run-isolated needs verified zip and receipt")
    compiler=str(a.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="peer-rust-genesis-read-") as scratch:
        base=Path(scratch);root=base/"ws";root.mkdir();stage(root)
        cmd=[compiler,"--db",str(base/"db")]
        for step in [["check","app"],["lint","app"],["test","app","--engine","vm","-k","read-only exact wire"]]:
            subprocess.run(cmd+step,env=env,cwd=root,check=True,timeout=240)
        if not a.run_isolated:return
        daemon=base/"kaspad";reference.extract(a.reference_zip.resolve(strict=True),daemon)
        binary=base/"blood-genesis-read"
        subprocess.run(cmd+["build","kaspa.reference.main","-o",str(binary)],env=env,cwd=root,check=True,timeout=240)
        root_run=base/"isolated-run";root_run.mkdir()
        oracle_json=base/"expected.json";oracle_json.write_text(json.dumps(expected))
        outer=os.readlink("/proc/self/ns/net")
        # Fresh PID + net namespace, kill-child guard: all processes die if PID 1 exits.
        child=["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",sys.executable,str(D/"verify_sync_reference.py"),
               "--inside","--outer-namespace",outer,"--reference-bin",str(daemon),"--client-bin",str(binary),"--run-root",str(root_run),
               "--oracle-json",str(oracle_json),"--receipt",str(a.receipt.resolve())]
        subprocess.run(child,env=env,cwd=D,check=True,timeout=100)
if __name__=="__main__":main()
