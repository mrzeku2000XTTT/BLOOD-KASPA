#!/usr/bin/env python3
"""Capture only actual public genesis response envelopes in a fresh local PID/net ns."""
import argparse,hashlib,importlib.util,json,os,re,shutil,socket,subprocess,sys,tempfile,time
from pathlib import Path
D=Path(__file__).resolve().parent
PREV=D.parent/"peer-rust-reference-sync-loopback"
sys.dont_write_bytecode=True

def imports():
    for line in (D/"CAPTURE-SOURCE-SHA256.txt").read_text().splitlines():
        sha,rel=line.split("  ")
        assert hashlib.sha256((D/rel).read_bytes()).hexdigest()==sha,rel
    spec=importlib.util.spec_from_file_location("previous_sync",PREV/"verify_sync_reference.py")
    sync=importlib.util.module_from_spec(spec);spec.loader.exec_module(sync)
    iso,reference,oracle=sync.snapshot_verify()
    return sync,iso,reference,oracle

def expected(oracle,protoc):
    tx,root,gh,commitment,ts,bits,nonce=oracle.genesis_sources()
    q=oracle.quote(gh)
    txtext=oracle.transaction_text(tx)
    header=oracle.header_text(root,commitment,ts,bits,nonce)
    schema=D.parent.parent/"protocol/p2p/proto"
    def pack(text):
        return subprocess.check_output([protoc,f"-I{schema}","--encode=protowire.KaspadMessage","messages.proto"],input=text.encode("ascii"))
    return {(54,0):pack(f"ibdChainBlockLocator {{blockLocatorHashes {{bytes:{q}}}}}"),(43,0):pack("DoneHeaders {}"),
            (13,23):pack("ibdBlock {header {"+header+"} transactions {"+txtext+"}} response_id:23"),
            (57,24):pack("blockBody {transactions {"+txtext+"}} response_id:24")}

def instrument(root,sync):
    sync.stage(root)
    p=root/"app/sync.blood"
    original=p.read_text()
    assert original.count("return move w.payload")==1
    text=original.replace("return move w.payload","capture_emit(field,route,raw)?\n        return move w.payload")
    for name in ("wait_data","sync_requests","sync_exchange"):
        pattern=rf"(priv fn {name}\([^\n]*\)\s*->[^\n]*needs \{{std.sys.Net,std.sys.Poll,std.sys.Clock)\}}"
        text,n=re.subn(pattern,r"\1,std.sys.Stdio}",text)
        assert n==1,name
    p.write_text(text)
    shutil.copyfile(D/"capture/emit.blood",root/"app/capture_emit.blood")

def inside(a,sync,iso,ref,oracle):
    if os.getpid()!=1:raise RuntimeError("not fresh PID namespace")
    isolation,check=iso.activate(a.outer)
    if a.node.stat().st_size!=ref.BIN_SIZE or ref.h(a.node)!=ref.BIN_SHA:raise RuntimeError("wrong official daemon")
    root=a.run_root; home=root/"genesis-home";env=iso.isolated_env(home)
    metadata=ref.ref_metadata(a.node,root/"metadata-home")
    try:
        avail=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,set(avail[:2]))
    except (OSError,AttributeError):pass
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    flags=["--testnet","--netsuffix=10","--outpeers=0","--maxinpeers=1","--nodnsseed","--disable-upnp","--nogrpc",f"--listen=127.0.0.1:{port}","--appdir",str(home/"data"),"--nologfiles","--async-threads=2","--ram-scale=0.1","--loglevel=debug"]
    node=None;client=None;stdout=b"";stderr=b"";node_rc=None;client_rc=None
    logfile=home/"reference.log"
    with logfile.open("wb") as log:
        try:
            check()
            node=subprocess.Popen([str(a.node),*flags],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            deadline=time.monotonic()+20
            while time.monotonic()<deadline:
                check()
                if node.poll() is not None:raise RuntimeError("reference exited")
                if logfile.stat().st_size>ref.MAX_LOG:raise RuntimeError("log budget")
                if ref.listening_port(port):break
                time.sleep(.1)
            else:raise RuntimeError("readiness deadline")
            check()
            client=subprocess.Popen([str(a.client),str(port),"11"],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
            stdout,stderr=client.communicate(timeout=15);client_rc=client.returncode
            if client_rc!=0 or stderr or len(stdout)>8192:raise RuntimeError(f"capture client failure {client_rc} {stderr.decode(errors='replace')[:500]}")
            if client.pid==node.pid or node.poll() is not None:raise RuntimeError("process distinctness/live reference failed")
            check();time.sleep(.2)
        finally:
            if client is not None and client.poll() is None:ref.stop(client)
            node_rc=ref.stop(node);check()
    lines=logfile.read_text(errors="replace").splitlines()
    log_evidence=dict(flow_registered=any("Registering p2p flows for peer" in l and "for protocol version 11" in l for l in lines),
                      header_request=any("Received RequestHeaders:" in l for l in lines),
                      full_ibd_request=any("got request for 1 IBD blocks" in l for l in lines),
                      body_request=any("got request for 1 blocks bodies" in l for l in lines),
                      stopped=any("Kaspad has stopped" in l for l in lines))
    assert node_rc==0 and all(log_evidence.values())
    pred=json.loads(a.expected.read_text()); actual=[]
    rows=stdout.decode().splitlines()
    assert rows[-1]=="GENESIS PASS protocol=11 locator=1 headers_done=1 ibdblock_route=23 body_route=24 header_hash=match canonical_header=match coinbase_id=match coinbase_full_hash=match merkle_root=match"
    assert len(rows)==5
    for row,key in zip(rows[:4],[(54,0),(43,0),(13,23),(57,24)]):
        m=re.fullmatch(r"CAPTURE (\d+) (\d+) ([0-9a-f]+)",row)
        assert m and (int(m[1]),int(m[2]))==key,row
        raw=bytes.fromhex(m[3])
        # Refuse a differing wire encoding rather than silently calling it oracle-identical.
        assert raw.hex()==pred[f"{key[0]}:{key[1]}"],(key,raw.hex())
        actual.append(dict(field=key[0],route=key[1],wire_hex=raw.hex(),wire_bytes=len(raw),
                           sha256=hashlib.sha256(raw).hexdigest(),protoc_identical=True))
    isolation.update(pid_namespace_init=os.getpid(),isolation_reverified_after_children=True)
    receipt=dict(source="Actual isolated local official Rusty Kaspa v2.3.0 native reference, read-only TN10 genesis responses",reference=metadata,
        archive_sha256=ref.ZIP_SHA,reference_sha256=ref.BIN_SHA,blood_native_sha256=ref.h(a.client),
        node_pid=node.pid,client_pid=client.pid,local_port=port,client_rc=client_rc,reference_shutdown_rc=node_rc,
        protocol=11,isolation=isolation,reference_log_evidence=log_evidence,frames=actual)
    a.receipt.write_text(json.dumps(receipt,indent=2)+"\n")
    print("ACTUAL GENESIS CAPTURE 4/4 wire frames, exact independent protoc bytes, reference log and cleanup verified",flush=True)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--blood",type=Path)
    ap.add_argument("--reference-zip",type=Path)
    ap.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    ap.add_argument("--receipt",type=Path,required=True)
    ap.add_argument("--inside",action="store_true",help=argparse.SUPPRESS)
    ap.add_argument("--outer",help=argparse.SUPPRESS)
    for n in ("node","client","run-root","expected"):ap.add_argument("--"+n,type=Path,help=argparse.SUPPRESS)
    a=ap.parse_args()
    sync,iso,ref,oracle=imports()
    if a.inside:inside(a,sync,iso,ref,oracle);return
    if not a.blood or not a.reference_zip or not a.protoc:ap.error("provide --blood, --reference-zip, --protoc")
    compiler=str(a.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    expect=expected(oracle,str(Path(a.protoc).resolve(strict=True)))
    with tempfile.TemporaryDirectory(prefix="actual-genesis-capture-") as tmp:
        base=Path(tmp);root=base/"ws";root.mkdir();instrument(root,sync)
        cmd=[compiler,"--db",str(base/"db")]
        for step in [["check","app"],["lint","app"]]:subprocess.run(cmd+step,env=env,cwd=root,check=True,timeout=240)
        binary=base/"blood-capture"
        subprocess.run(cmd+["build","kaspa.reference.main","-o",str(binary)],env=env,cwd=root,check=True,timeout=240)
        daemon=base/"kaspad";ref.extract(a.reference_zip.resolve(strict=True),daemon)
        run_root=base/"isolated-run";run_root.mkdir()
        oracle_json=base/"expected.json";oracle_json.write_text(json.dumps({f"{k[0]}:{k[1]}":v.hex() for k,v in expect.items()}))
        outer=os.readlink("/proc/self/ns/net")
        cmd=["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",sys.executable,str(D/"capture_checkpoint.py"),"--inside","--outer",outer,
             "--node",str(daemon),"--client",str(binary),"--run-root",str(run_root),"--expected",str(oracle_json),"--receipt",str(a.receipt.resolve())]
        subprocess.run(cmd,cwd=D,env=env,check=True,timeout=65)
if __name__=="__main__":main()
