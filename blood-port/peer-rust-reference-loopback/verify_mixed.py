#!/usr/bin/env python3
"""No external peer: pinned official Rust reference + native Blood in fresh lo-only netns."""
import argparse, hashlib, importlib.util, json, os, re, shutil, signal, socket, stat, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
from isolation import activate, isolated_env

D=Path(__file__).resolve().parent
PREV=D.parent/"peer-grpc-transport"
ZIP_SHA="f5a1c54264bf7f663c71e3bb015b0224f4f02a19df6ef85f19fae68272c0752a"
ZIP_SIZE=49613403
BIN_SHA="1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899"
BIN_SIZE=42979552
MAX_LOG=2*1024*1024
def h(p):
    m=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): m.update(chunk)
    return m.hexdigest()

def extract(archive,dest):
    if archive.stat().st_size!=ZIP_SIZE or h(archive)!=ZIP_SHA:
        raise RuntimeError("official release archive checksum/size mismatch")
    with zipfile.ZipFile(archive) as z:
        m=z.getinfo("bin/kaspad")
        if m.file_size!=BIN_SIZE or m.is_dir() or stat.S_ISLNK((m.external_attr>>16)&0xffff):
            raise RuntimeError("unsafe or incorrect daemon archive member")
        with z.open(m) as source, dest.open("wb") as out:
            shutil.copyfileobj(source,out)
    if dest.stat().st_size!=BIN_SIZE or h(dest)!=BIN_SHA or dest.open("rb").read(4)!=b"\x7fELF":
        raise RuntimeError("extracted daemon validation")
    dest.chmod(0o700)

def stage(root):
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location("official_grpc",PREV/"verify_grpc.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.file_manifest()
    for folder in ["pkg","local-deps"]:
        shutil.copytree(PREV/folder,root/folder,ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copytree(D/"app",root/"app",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copyfile(PREV/"LICENSE",root/"LICENSE")
    cfg=(PREV/"workspace.blood").read_text();assert '"local"' in cfg
    (root/"workspace.blood").write_text(cfg.replace('"local"','"app"'))

def stop(proc):
    if proc is None: return None
    if proc.poll() is None:
        os.killpg(proc.pid,signal.SIGINT)
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=4)
    return proc.returncode

def listening_port(port):
    expect="0100007F:"+f"{port:04X}"
    # Probe listening state without opening even a local TCP connection.
    entries=[]
    for line in Path("/proc/net/tcp").read_text().splitlines()[1:]:
        fields=line.split()
        if len(fields)>3 and fields[3]=="0A": entries.append(fields[1])
    if any(a!=expect for a in entries): raise RuntimeError(f"unexpected IPv4 listen sockets {entries}")
    for line in Path("/proc/net/tcp6").read_text().splitlines()[1:]:
        if len(line.split())>3 and line.split()[3]=="0A":
            raise RuntimeError("unexpected IPv6 listener")
    return expect in entries

def ref_metadata(binary,home):
    env=isolated_env(home)
    receipt={}
    for arg,prefix in [("--version","kaspad 2.3.0"),("--help","Kaspa full node daemon (rusty-kaspa) v2.3.0")]:
        r=subprocess.run([str(binary),arg],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,timeout=15)
        value=r.stdout.decode("utf-8")
        if not value.startswith(prefix) or r.stderr or r.returncode not in (0,1):
            raise RuntimeError("version/help did not match verified source")
        receipt[arg[2:]+"_exit_code"]=r.returncode
        if arg=="--help":
            flags=["--testnet","--netsuffix","--nodnsseed","--disable-upnp","--nogrpc","--outpeers","--maxinpeers","--listen","--appdir","--ram-scale","--async-threads","--nologfiles"]
            if not all(f in value for f in flags): raise RuntimeError("required isolation arguments missing")
            receipt["verified_help_flags"]=flags
        else: receipt["version_text"]=value.strip()
    return receipt

def run_case(base,binary,client,protocol,check):
    home=base/f"tn10-v{protocol}"
    env=isolated_env(home)
    with socket.socket() as s:
        s.bind(("127.0.0.1",0)); port=s.getsockname()[1]
    flags=["--testnet","--netsuffix=10","--outpeers=0","--maxinpeers=1","--nodnsseed","--disable-upnp","--nogrpc",
           f"--listen=127.0.0.1:{port}","--appdir",str(home/"data"),"--nologfiles","--async-threads=2","--ram-scale=0.1","--loglevel=debug"]
    node=None; peer=None; stdout=b""; stderr=b""; client_rc=None; node_rc=None; active=False; error=None
    log_path=home/"reference.log"
    check()
    with log_path.open("wb") as log:
        try:
            node=subprocess.Popen([str(binary),*flags],env=env,cwd=home,stdin=subprocess.DEVNULL,
                                  stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            deadline=time.monotonic()+20
            while time.monotonic()<deadline:
                check()
                if node.poll() is not None: raise RuntimeError("isolated reference exited before ready")
                if log_path.stat().st_size>MAX_LOG: raise RuntimeError("reference log budget exceeded")
                if listening_port(port):
                    active=True; break
                time.sleep(.1)
            if not active: raise RuntimeError("isolated reference did not become ready")
            check()
            peer=subprocess.Popen([str(client),str(port),str(protocol)],env=env,cwd=home,
                                  stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
            stdout,stderr=peer.communicate(timeout=15);client_rc=peer.returncode
            if len(stdout)+len(stderr)>8192: raise RuntimeError("client output budget")
            if peer.pid==node.pid: raise AssertionError("process identity collision")
            check()
            if node.poll() is not None: raise RuntimeError("reference exited during client run")
            expected=(f"MIXED PASS local_protocol={protocol} remote_version=11 useragent=kaspad:2.3.0 network=kaspa-testnet-10 ready=true pong=150,18446744073709551615\n").encode()
            if client_rc!=0 or stdout!=expected or stderr: raise RuntimeError("Blood reference transcript failed")
            # Give independent Rust logs a bounded moment to flush.
            time.sleep(.2)
        except (RuntimeError,subprocess.TimeoutExpired) as e:
            error=str(e)
        finally:
            if peer is not None and peer.poll() is None: stop(peer)
            node_rc=stop(node);check()
    lines=log_path.read_text(errors="replace").splitlines()
    registration=any("Registering p2p flows for peer" in l and f"for protocol version {protocol}" in l for l in lines)
    ping150=any("got ping request with nonce 150" in l for l in lines)
    pingmax=any("got ping request with nonce 18446744073709551615" in l for l in lines)
    stopped=any("Kaspad has stopped" in l for l in lines)
    started_on_loopback=any(f"P2P Server starting on: 127.0.0.1:{port}" in l for l in lines)
    row=dict(protocol=protocol,node_pid=node.pid if node else None,client_pid=peer.pid if peer else None,
             port=port,node_listened=active,client_rc=client_rc,node_shutdown_rc=node_rc,
             clean_reference_stop=stopped,reference_loopback_start=started_on_loopback,
             reference_flow_registered=registration,reference_ping150=ping150,reference_pingmax=pingmax,
             client_stdout=stdout.decode(errors="replace").strip(),client_stderr=stderr.decode(errors="replace").strip(),error=error)
    row["passed"]=(error is None and node_rc==0 and stopped and started_on_loopback and registration and ping150 and pingmax)
    if not row["passed"]:
        # Local diagnostics only. No user logs, chain data or external addresses; these are fresh scratch.
        print("reference last messages:", "\n".join(lines[-25:]),file=sys.stderr)
    print(json.dumps(row),flush=True)
    return row

def inside(args):
    receipt,check=activate(args.outer_namespace)
    if args.reference_bin.stat().st_size!=BIN_SIZE or h(args.reference_bin)!=BIN_SHA:
        raise RuntimeError("official executable SHA256 mismatch")
    # Restrict CPU affinity locally before reference launch to reduce resource footprint.
    try:
        available=sorted(os.sched_getaffinity(0)); os.sched_setaffinity(0,set(available[:2]))
    except (OSError,AttributeError): pass
    receipt["reference"]=ref_metadata(args.reference_bin,args.run_root/"metadata-home")
    receipt["archive_sha256"]=ZIP_SHA;receipt["reference_sha256"]=BIN_SHA
    receipt["blood_native_sha256"]=h(args.client_bin)
    receipt["protocol_cases"]=[run_case(args.run_root,args.reference_bin,args.client_bin,p,check) for p in (11,10)]
    check()
    receipt["isolation_reverified_after_all_children"]=True
    # Even a failing case is recorded honestly, and causes nonzero status.
    args.receipt.write_text(json.dumps(receipt,indent=2)+"\n")
    return 0 if all(c["passed"] for c in receipt["protocol_cases"]) else 1

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--blood",type=Path)
    ap.add_argument("--reference-zip",type=Path)
    ap.add_argument("--run-isolated",action="store_true",help="explicitly run verified reference and Blood only inside fresh lo-only netns")
    ap.add_argument("--receipt",type=Path)
    ap.add_argument("--inside",action="store_true",help=argparse.SUPPRESS)
    ap.add_argument("--outer-namespace",help=argparse.SUPPRESS)
    ap.add_argument("--reference-bin",type=Path,help=argparse.SUPPRESS)
    ap.add_argument("--client-bin",type=Path,help=argparse.SUPPRESS)
    ap.add_argument("--run-root",type=Path,help=argparse.SUPPRESS)
    a=ap.parse_args()
    if a.inside:
        assert a.outer_namespace and a.reference_bin and a.client_bin and a.run_root and a.receipt
        raise SystemExit(inside(a))
    if not a.blood: ap.error("--blood required")
    if a.run_isolated and not(a.reference_zip and a.receipt): ap.error("--run-isolated needs --reference-zip and --receipt")
    compiler=str(a.blood.resolve(strict=True))
    env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="peer-rust-reference-") as scratch:
        base=Path(scratch);root=base/"ws";root.mkdir()
        stage(root)
        cmd=[compiler,"--db",str(base/"db")]
        for step in [["check","app"],["lint","app"],["test","app","--engine","vm","-k","bounded reference CLI"]]:
            subprocess.run(cmd+step,env=env,cwd=root,check=True,timeout=240)
        if not a.run_isolated:return
        reference=base/"kaspad";extract(a.reference_zip.resolve(strict=True),reference)
        client=base/"blood-reference"
        subprocess.run(cmd+["build","kaspa.reference.main","-o",str(client)],env=env,cwd=root,check=True,timeout=240)
        outer=os.readlink("/proc/self/ns/net")
        run_root=base/"isolated-run";run_root.mkdir()
        # Keep node and client in one new isolated namespace. The helper revalidates
        # absence of routes/other interfaces; it fails before launch if not isolated.
        child=["unshare","--user","--map-root-user","--net","--fork",sys.executable,str(D/"verify_mixed.py"),
               "--inside","--outer-namespace",outer,"--reference-bin",str(reference),"--client-bin",str(client),
               "--run-root",str(run_root),"--receipt",str(a.receipt.resolve())]
        subprocess.run(child,cwd=D,env=env,check=True,timeout=100)
if __name__=="__main__": main()
