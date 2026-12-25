#!/usr/bin/env python3
"""Native derived genesis P2P serving proof and strictly isolated peer tests."""
import argparse,hashlib,importlib.util,json,os,shutil,socket,subprocess,sys,tempfile,time
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent;ROOT=PORT.parent
CHECKPOINT=PORT/"peer-sync-checkpoint"
GRPC=PORT/"peer-grpc-transport"
REFERENCE=PORT/"peer-rust-reference-loopback"
PROBE=PORT/"peer-grpc-independent-loopback"
RELAY=PORT/"node-relay-reference-intake"
SCHEMA=ROOT/"protocol/p2p/proto"
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source_verify(write=False):
    paths=[CHECKPOINT/"verify_checkpoint.py",CHECKPOINT/"SESSION-SOURCE-SHA256.txt",CHECKPOINT/"fixtures/genesis-capture.json",
      GRPC/"verify_grpc.py",GRPC/"GIT-BLOBS.txt",GRPC/"SNAPSHOTS.sha256",
      REFERENCE/"PROVENANCE.json",REFERENCE/"verify_mixed.py",REFERENCE/"isolation.py",PROBE/"verify_independent.py",
      RELAY/"VERIFICATION.json",RELAY/"PACKAGE-SHA256.txt",
      ROOT/"protocol/flows/src/v10/blockrelay/handle_requests.rs",ROOT/"protocol/flows/src/v10/request_block_locator.rs",
      ROOT/"protocol/flows/src/v10/request_headers.rs",ROOT/"protocol/flows/src/v10/request_ibd_chain_block_locator.rs",
      ROOT/"protocol/flows/src/v10/mod.rs",ROOT/"kaspad/src/args.rs",ROOT/"kaspad/src/daemon.rs",ROOT/"protocol/flows/src/service.rs",ROOT/"protocol/flows/src/v10/ping.rs",ROOT/"protocol/p2p/src/core/connection_handler.rs",GRPC/"pkg/grpc/compression.blood",GRPC/"pkg/grpc/envelope.blood",SCHEMA/"messages.proto",SCHEMA/"p2p.proto",
      PORT/"peer-sync-messages/package.blood",PORT/"peer-sync-messages/payload.blood",
      PORT/"genesis-bootstrap/bootstrap.blood",ROOT/"consensus/core/src/config/genesis.rs"]
    text="".join(f"{sha(p)}  {os.path.relpath(p,D)}\n" for p in sorted(set(paths)))
    f=D/"SOURCE-SHA256.txt"
    if write:f.write_text(text)
    else:assert f.read_text()==text
    for line in (RELAY/"PACKAGE-SHA256.txt").read_text().splitlines():
        digest,rel=line.split("  ");assert sha(RELAY/rel)==digest
    cp=load("prior_checkpoint",CHECKPOINT/"verify_checkpoint.py");base,oracle=cp.source_verify()
    load("official_grpc",GRPC/"verify_grpc.py").file_manifest()
    print(len(set(paths)),"new source fingerprints plus prior sealed genesis and official runtime",flush=True)
    return cp,base,oracle
def fixtures(cp,oracle,protoc):
    cp.fixtures(oracle,protoc)
    g,root,gh,commit,ts,bits,nonce=oracle.genesis_sources()
    assert oracle.b2(oracle.header_pre(root,commit,ts,bits,nonce),b"BlockHash")==gh
    q=oracle.quote(gh);h=oracle.header_text(root,commit,ts,bits,nonce);t=oracle.transaction_text(g)
    def pack(txt):return subprocess.check_output([protoc,f"-I{SCHEMA}","--encode=protowire.KaspadMessage","messages.proto"],input=txt.encode("ascii"))
    pairs=[]
    def pair(n,a,b):pairs.append(dict(name=n,request=pack(a).hex(),response=pack(b).hex()))
    pair("ibd_locator","requestIBDChainBlockLocator {}",f"ibdChainBlockLocator {{blockLocatorHashes {{bytes:{q}}}}}")
    pair("headers_done",f"requestHeaders {{lowHash {{bytes:{q}}} highHash {{bytes:{q}}}}}","DoneHeaders {}")
    pair("ibd_block",f"requestIBDBlocks {{hashes {{bytes:{q}}}}} request_id:23","ibdBlock {header {"+h+"} transactions {"+t+"}} response_id:23")
    pair("body",f"requestBlockBodies {{hashes {{bytes:{q}}}}} request_id:24","blockBody {transactions {"+t+"}} response_id:24")
    pair("relay",f"requestRelayBlocks {{hashes {{bytes:{q}}}}} request_id:400","block {header {"+h+"} transactions {"+t+"}} response_id:400")
    pair("block_locator",f"requestBlockLocator {{highHash {{bytes:{q}}} limit:2}} request_id:500",f"blockLocator {{hashes {{bytes:{q}}}}} response_id:500")
    pair("addresses","requestAddresses {}","addresses {}")
    pair("bounded_locator",f"requestIBDChainBlockLocator {{lowHash {{bytes:{q}}} highHash {{bytes:{q}}}}} request_id:52",f"ibdChainBlockLocator {{blockLocatorHashes {{bytes:{q}}}}} response_id:52")
    pair("ping","ping {nonce:18446744073709551615}","pong {nonce:18446744073709551615}")
    capture=json.loads((CHECKPOINT/"fixtures/genesis-capture.json").read_text())
    assert [p["response"] for p in pairs[:4]]==[x["wire_hex"] for x in capture["frames"]]
    r=json.loads((RELAY/"VERIFICATION.json").read_text())
    assert pairs[4]["response"]==r["cases"][0]["actual_frames"][4]["wire_hex"]
    unknown=pack(f"requestRelayBlocks {{hashes {{bytes:{oracle.quote(bytes(32))}}}}} request_id:400")
    no_route=pack(f"requestRelayBlocks {{hashes {{bytes:{q}}}}}")
    wrong_route=pack(f"requestRelayBlocks {{hashes {{bytes:{q}}}}} request_id:1 response_id:2")
    forbidden=pack("requestTransactions {} request_id:123")
    lines=["// Independent exact protobuf vectors; native server itself derives genesis.","namespace kaspa.peer_server",""]
    def add(n,b):lines.append(f"priv fn {n}()->Vec<u8> {{ {list(b)} }}")
    lines.append("struct Pair {request:Vec<u8>,response:Vec<u8>}")
    lines.append("priv fn pairs()->Vec<Pair> { ["+", ".join("Pair {request:"+str(list(bytes.fromhex(p["request"])))+",response:"+str(list(bytes.fromhex(p["response"])))+"}" for p in pairs)+"] }")
    for n,b in (("genesis_hash",gh),("unknown_request",unknown),("forbidden_request",forbidden),("no_route",no_route),("wrong_route",wrong_route),("server_agent",b"/BloodGenesisLab:0.0.22/")):add(n,b)
    manifest=dict(scope="exact genesis-only serving fixture responses, first five actual earlier official reference replies independently checked",genesis=gh.hex(),pairs=pairs,unknown=unknown.hex(),forbidden=forbidden.hex())
    return "\n".join(lines)+"\n",json.dumps(manifest,indent=2)+"\n"
def stage(root,cp,base):
    cp.stage(root,base)
    ws=root/"workspace.blood";members=json.loads(ws.read_text().split("members: ",1)[1].split(", toolchain:",1)[0])
    shutil.rmtree(root/"session");members.remove("session")
    p=root/"peersync";p.mkdir();members.append("peersync")
    for n in ("package.blood","payload.blood"):shutil.copyfile(PORT/"peer-sync-messages"/n,p/n)
    shutil.copytree(GRPC/"pkg",root/"pkg",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copyfile(GRPC/"LICENSE",root/"LICENSE")
    members+=["pkg/grpc","pkg/http","pkg/proto","pkg/schedule","pkg/tls","pkg/tls/io","pkg/verify"]
    shutil.copytree(D/"app",root/"server",ignore=shutil.ignore_patterns(".blood","__pycache__"));members.append("server")
    ws.write_text("Workspace {members: "+json.dumps(members)+', toolchain: "0.0.22" }\n')
def modules():
    iso=load("isolation",REFERENCE/"isolation.py");ref=load("official_reference",REFERENCE/"verify_mixed.py")
    probe=load("previous_process_probe",PROBE/"verify_independent.py");return iso,ref,probe
def native_case(binary,probe,env,p,mode):
    server=None;client=None
    try:
        server=subprocess.Popen([str(binary),"server","11","serve"],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
        port,pid,rest=probe.ready(server)
        client=subprocess.Popen([str(binary),"client",str(port),str(p),mode],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        assert client.pid!=pid
        co,ce,crc=probe.checked_output(client,12)
        assert crc==0 and not ce and co==f"CLIENT PASS protocol={p} mode={mode} PID {client.pid}\n".encode(),(crc,co,ce)
        so,se,rc=probe.checked_output(server,12)
        assert rc==0 and not se and rest+so==f"SERVER CLOSED PID {pid}\n".encode(),(rc,so,se)
        print(f"native server/client protocol{p} {mode} passed",flush=True)
        return dict(protocol=p,mode=mode,server_pid=pid,client_pid=client.pid,port=port,server_rc=rc,client_rc=crc)
    finally:probe.terminate(client);probe.terminate(server)
def rust_case(binary,daemon,probe,iso,ref,base,p,check):
    # Genuine outbound Rust peer to ONE explicit local Blood server.
    # No advertised bogus sink, no forced IBD or transaction activity.
    server=None;node=None;registered=False;ping=False;row=None
    home=base/f"rust-peer-v{p}";env=iso.isolated_env(home)
    logfile=home/"reference.log"
    with logfile.open("wb") as log:
        try:
            check()
            server=subprocess.Popen([str(binary),"server",str(p),"probe"],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
            port,pid,rest=probe.ready(server)
            assert ref.listening_port(port)
            flags=["--testnet","--netsuffix=10","--outpeers=0","--maxinpeers=0","--nodnsseed","--disable-upnp","--nogrpc",
                   f"--connect=127.0.0.1:{port}","--appdir",str(home/"data"),"--nologfiles","--async-threads=2","--ram-scale=0.1","--loglevel=debug"]
            node=subprocess.Popen([str(daemon),*flags],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            assert node.pid!=pid
            deadline=time.monotonic()+14
            while time.monotonic()<deadline:
                check()
                # The only possible listener remains our local Blood listener.
                # False means it has closed; unexpected listen socket raises.
                ref.listening_port(port)
                if logfile.stat().st_size>2*1024*1024:raise RuntimeError("reference log budget")
                logs=logfile.read_text(errors="replace").splitlines()
                registered=any("Registering p2p flows for peer" in x and f"for protocol version {p}" in x for x in logs)
                ping=any("got ping request with nonce 150" in x for x in logs)
                if registered and ping:break
                if node.poll() is not None or server.poll() is not None:
                    # Allow final logger line flush, but no reconnect loop.
                    time.sleep(.15)
                    logs=logfile.read_text(errors="replace").splitlines()
                    registered=any("Registering p2p flows for peer" in x and f"for protocol version {p}" in x for x in logs)
                    ping=any("got ping request with nonce 150" in x for x in logs)
                    break
                time.sleep(.05)
            if not (registered and ping):raise RuntimeError("actual Rust handshake/ping proof not observed")
            # Let the bounded server see the actual response, then stop daemon.
            time.sleep(.2)
            rc=ref.stop(node)
            so,se,src=probe.checked_output(server,12)
            assert src==0 and not se and rest+so==f"SERVER CLOSED PID {pid}\n".encode(),(src,so,se)
            assert rc==0
            check()
            row=dict(protocol=p,blood_server_pid=pid,rust_requester_pid=node.pid,port=port,blood_server_rc=src,reference_shutdown_rc=rc,
                     genuine_reference_flow_registered=registered,genuine_reference_ping_received=ping,
                     genuine_reference_pong_inferred_from_pinned_flow_not_independently_captured=True,
                     actual_reference_genesis_data_request_observed=False,only_blood_local_listener_verified=True)
        except Exception as e:
            print("Rust peer attempt:",e,flush=True)
            # Preserve a precise blocker, not fake positive. Native independent
            # client result is unaffected.
            row=dict(protocol=p,genuine_reference_flow_registered=registered,genuine_reference_ping_received=ping,error=str(e),
                     reference_log_tail=logfile.read_text(errors="replace").splitlines()[-16:])
        finally:
            ref.stop(node);probe.terminate(server);check()
    row["passed"]=registered and ping and row.get("blood_server_rc")==0 and row.get("reference_shutdown_rc")==0
    print("Rust requester scenario",p,row["passed"],flush=True)
    return row
def inside(binary,daemon,outer,receipt):
    assert os.getpid()==1
    iso,ref,probe=modules()
    isolation,check=iso.activate(outer);isolation["pid_namespace_init"]=1
    base=receipt.parent;env=iso.isolated_env(base/"native")
    bad=subprocess.run([str(binary),"client","127.0.0.1","11","valid"],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
    assert bad.returncode==3 and not bad.stdout and not bad.stderr
    cases=[]
    for p,m in [(11,"valid"),(10,"valid"),(11,"wrong-network"),(11,"wrong-phase"),(11,"unknown-block"),(11,"forbidden"),(11,"budget"),(11,"gzip")]:
        check();cases.append(native_case(binary,probe,env,p,m))
    rust=[]
    metadata=None
    if daemon!="-":
        daemon=Path(daemon)
        assert daemon.stat().st_size==ref.BIN_SIZE and ref.h(daemon)==ref.BIN_SHA
        metadata=ref.ref_metadata(daemon,base/"metadata")
        henv=iso.isolated_env(base/"reference-help")
        h=subprocess.run([str(daemon),"--help"],env=henv,stdin=subprocess.DEVNULL,capture_output=True,timeout=15)
        assert b"--connect" in h.stdout and not h.stderr
        metadata["connect_flag_confirmed"]=True
        metadata["client_only_mode_source_verified"]=True
        try:
            cpu=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,set(cpu[:2]))
        except (OSError,AttributeError):pass
        for p in (11,10):rust.append(rust_case(binary,daemon,probe,iso,ref,base,p,check))
    check();isolation["isolation_reverified_after_children"]=True
    data=dict(scope="actual native Blood genesis read-only P2P server, separate native peer clients; genuine Rust requester handshake/keepalive only where observed",
        isolation=isolation,native_cases=cases,rust_requester_cases=rust,reference_metadata=metadata,
        native_executable_sha256=sha(binary),native_executable_bytes=binary.stat().st_size,bad_cli_rc=3,
        exact_read_response_pairs=9,declared_genesis_only=True)
    receipt.write_text(json.dumps(data,indent=2)+"\n")
def main():
    a=argparse.ArgumentParser();a.add_argument("--blood",type=Path);a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--write-fixtures",action="store_true");a.add_argument("--check-only",action="store_true");a.add_argument("--native",action="store_true")
    a.add_argument("--reference-zip",type=Path);a.add_argument("--receipt",type=Path);a.add_argument("--inside",nargs=4)
    x=a.parse_args()
    if x.inside:
        b,d,o,r=x.inside;inside(Path(b),d,o,Path(r));return
    if not x.blood:a.error("--blood required")
    if x.native and not x.receipt:a.error("--native requires --receipt")
    cp,base,oracle=source_verify(x.write_fixtures)
    text,m=fixtures(cp,oracle,str(Path(x.protoc).resolve(strict=True)))
    for n,v in (("app/vectors.blood",text),("FIXTURES.json",m)):
        f=D/n
        if x.write_fixtures:f.write_text(v)
        else:assert f.read_text()==v,n
    print("Nine exact independent read-response pairs; first five actual earlier official captures verified",flush=True)
    compiler=str(x.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="p2p-genesis-server-") as tmp:
        b=Path(tmp);root=b/"ws";root.mkdir();stage(root,cp,base)
        cmd=[compiler,"--db",str(b/"db")]
        steps=[["check","server"],["lint","server"]]
        if not x.check_only:steps.append(["test","server","--engine","vm"])
        if x.native:steps.append(["test","server","--engine","native"])
        for task in steps:subprocess.run(cmd+task,cwd=root,env=env,check=True,timeout=480)
        if not x.native:return
        exe=b/"blood-peer-server"
        subprocess.run(cmd+["build","kaspa.peer_server.main","-o",str(exe)],cwd=root,env=env,check=True,timeout=480)
        d="-"
        if x.reference_zip:
            _,ref,_=modules();d=str(b/"kaspad");ref.extract(x.reference_zip,Path(d))
        rec=b/"receipt.json";outer=os.readlink("/proc/self/ns/net")
        subprocess.run(["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",
                        sys.executable,str(Path(__file__).resolve()),"--inside",str(exe),d,outer,str(rec)],
                       env=env,check=True,timeout=120)
        data=json.loads(rec.read_text());data["compiler"]=subprocess.check_output([compiler,"--version"],env=env,text=True).strip()
        x.receipt.write_text(json.dumps(data,indent=2)+"\n")
if __name__=="__main__":main()
