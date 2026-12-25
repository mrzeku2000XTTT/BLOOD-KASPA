#!/usr/bin/env python3
"""Verify two independently launched native Blood h2c processes, localhost only."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess
import sys
import tempfile
import time

D=Path(__file__).resolve().parent
PREV=D.parent/"peer-grpc-transport"
MAX_OUTPUT=8192

def validate_source():
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location("verified_official_grpc",PREV/"verify_grpc.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.file_manifest()
    digest, rel=(D/"TRANSCRIPT-SHA256.txt").read_text().strip().split("  ")
    src=D/rel
    assert src==D/"../peer-grpc-transport/local/transport_tests.blood"
    assert hashlib.sha256(src.read_bytes()).hexdigest()==digest, "previous transcript source changed"
    return src

def stage(root):
    src=validate_source()
    for folder in ["pkg","local-deps"]:
        shutil.copytree(PREV/folder,root/folder,ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copytree(D/"app",root/"app",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copyfile(src,root/"app/transcript_from_prior.blood")
    shutil.copyfile(PREV/"LICENSE",root/"LICENSE")
    workspace=(PREV/"workspace.blood").read_text()
    assert '"local"' in workspace
    (root/"workspace.blood").write_text(workspace.replace('"local"','"app"'))

def terminate(proc):
    if proc is None: return
    if proc.poll() is None:
        proc.terminate()
        try: proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)

def ready(proc):
    deadline=time.monotonic()+5
    result=b""
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout,selectors.EVENT_READ)
        while b"\n" not in result:
            delta=deadline-time.monotonic()
            if delta<=0 or not sel.select(delta):
                raise RuntimeError("server readiness deadline")
            chunk=os.read(proc.stdout.fileno(),1024)
            if not chunk:
                raise RuntimeError(f"server closed before readiness, rc={proc.poll()}")
            result+=chunk
            if len(result)>MAX_OUTPUT:
                raise RuntimeError("excessive server readiness output")
    line,rest=result.split(b"\n",1)
    m=re.fullmatch(rb"READY 127\.0\.0\.1 ([0-9]{1,5}) PID ([0-9]+)",line)
    if m is None: raise AssertionError(f"bad readiness marker {line!r}")
    port,pid=map(int,m.groups())
    assert 1024<=port<=65535 and pid==proc.pid
    return port,pid,rest

def checked_output(proc,timeout):
    stdout,stderr=proc.communicate(timeout=timeout)
    if len(stdout)+len(stderr)>MAX_OUTPUT:
        raise RuntimeError("excessive diagnostic process output")
    return stdout,stderr,proc.returncode

def run_case(binary, mode, env):
    server=None
    client=None
    try:
        server=subprocess.Popen([str(binary),"server"],stdin=subprocess.DEVNULL,
             stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,env=env)
        port,server_pid,remainder=ready(server)
        if mode=="idle":
            so,se,rc=checked_output(server,8)
            assert rc==2 and not se and remainder+so==f"SERVER ACCEPT_TIMEOUT PID {server_pid}\n".encode(), (rc,so,se)
            record=dict(mode=mode,server_pid=server_pid,port=port,server_rc=rc,client_pid=None,
                        evidence="readiness and bounded accept timeout without a client")
            print(record,flush=True)
            return record
        client=subprocess.Popen([str(binary),"client",str(port),mode],stdin=subprocess.DEVNULL,
             stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,env=env)
        assert client.pid!=server_pid and client.pid>0
        co,ce,crc=checked_output(client,12)
        assert crc==0 and not ce and co==f"CLIENT PASS {mode} PID {client.pid}\n".encode(), (crc,co,ce)
        so,se,src=checked_output(server,12)
        assert src==0 and not se and remainder+so==f"SERVER CLOSED PID {server_pid}\n".encode(), (src,so,se)
        record=dict(mode=mode,server_pid=server_pid,client_pid=client.pid,port=port,server_rc=src,client_rc=crc,
                    evidence="independent native PID markers, client verified expected gRPC transcript/status, server closed")
        print(record,flush=True)
        return record
    finally:
        terminate(client)
        terminate(server)

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--blood",type=Path,required=True)
    a.add_argument("--native",action="store_true",help="launch separate native processes on strictly local ephemeral ports")
    a.add_argument("--receipt",type=Path,help="write compact local process proof receipt")
    args=a.parse_args()
    if args.receipt and not args.native: a.error("--receipt requires --native")
    compiler=str(args.blood.resolve(strict=True))
    env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1")
    with tempfile.TemporaryDirectory(prefix="peer-grpc-independent-") as scratch:
        root=Path(scratch)/"ws";root.mkdir()
        stage(root)
        cmd=[compiler,"--db",str(Path(scratch)/"db")]
        for sub in [["check","app"],["lint","app"],["test","app","--engine","vm","-k","separate-process CLI"]]:
            subprocess.run(cmd+sub,cwd=root,env=env,check=True,timeout=240)
        if not args.native: return
        binary=Path(scratch)/"peer-lab"
        subprocess.run(cmd+["build","kaspa.grpcprobe.main","-o",str(binary)],cwd=root,env=env,check=True,timeout=240)
        assert binary.is_file() and os.access(binary,os.X_OK)
        # The binary refuses nonnumeric host input and unsupported modes before network use.
        bad=subprocess.run([str(binary),"client","127.0.0.1","valid"],env=env,
                           stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
        assert bad.returncode==3 and not bad.stdout and not bad.stderr
        rows=[run_case(binary,mode,env) for mode in ["valid","wrong-network","oversized","wrong-path","idle"]]
        assert all(r["client_pid"]!=r["server_pid"] for r in rows[:-1])
        receipt=dict(scope="separate native Blood h2c http2 gRPC loopback only; no independent Rust peer",
                     executable_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                     executable_bytes=binary.stat().st_size,
                     compiler=subprocess.check_output([compiler,"--version"],env=env,text=True).strip(),
                     malformed_destination_refused=bad.returncode,
                     cases=rows)
        if args.receipt: args.receipt.write_text(json.dumps(receipt,indent=2)+"\n")
        print("Independent native process cases: 5/5, malformed destination refused",flush=True)

if __name__=="__main__": main()
