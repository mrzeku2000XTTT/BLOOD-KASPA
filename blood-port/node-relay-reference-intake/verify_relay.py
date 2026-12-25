#!/usr/bin/env python3
"""Actual isolated genesis relay witness, strict offline archive-intake contrast."""
import argparse,hashlib,importlib.util,json,os,re,shutil,socket,subprocess,sys,tempfile,time
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent;ROOT=PORT.parent
COMBINED=PORT/"node-p2p-rpc-checkpoint-loopback"
FRONTIER=PORT/"node-checkpoint-frontier-plan"
INTAKE=PORT/"tn10-frontier-relay-intake"
REFERENCE=PORT/"peer-rust-reference-loopback"
GRPC=PORT/"peer-grpc-transport"
MS=PORT/"peer-message-stream"
SCHEMA=ROOT/"protocol/p2p/proto"
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_sources(write=False):
    paths=[COMBINED/"PACKAGE-SHA256.txt",COMBINED/"app/peer.blood",COMBINED/"VERIFICATION.json",COMBINED/"FIXTURES.json",
           FRONTIER/"PACKAGE-SHA256.txt",FRONTIER/"verify_frontier.py",FRONTIER/"SOURCE-SHA256.txt",
           INTAKE/"intake.blood",INTAKE/"package.blood",INTAKE/"oracle_tests.blood",INTAKE/"source-receipt.json",INTAKE/"verification.log",
           REFERENCE/"verify_mixed.py",REFERENCE/"isolation.py",REFERENCE/"PROVENANCE.json",GRPC/"verify_grpc.py",GRPC/"GIT-BLOBS.txt",
           ROOT/"protocol/flows/src/v10/blockrelay/handle_requests.rs",ROOT/"protocol/flows/src/v10/mod.rs",
           SCHEMA/"messages.proto",SCHEMA/"p2p.proto",MS/"SNAPSHOTS.sha256"]
    for n in ("peer-handshake","p2p-codec"):
        paths.extend((MS/"deps"/n).glob("*.blood"))
    lines="".join(f"{sha(p)}  {os.path.relpath(p,D)}\n" for p in sorted(set(paths)))
    f=D/"SOURCE-SHA256.txt"
    if write:f.write_text(lines)
    else:assert f.read_text()==lines
    for source in (COMBINED,FRONTIER):
        for item in (source/"PACKAGE-SHA256.txt").read_text().splitlines():
            digest,rel=item.split("  ");assert sha(source/rel)==digest,rel
    assert sha(INTAKE/"intake.blood")=="be0b7dbee833babd465032c35aac4e182c6460f7dfab2792c68e0c9a00083d9f"
    assert sha(INTAKE/"source-receipt.json")=="c5562ee480c52dd167f683f14f567c92df014f313ce6a3bb158197d22f54f690"
    frontier=load("prior_checkpoint_frontier",FRONTIER/"verify_frontier.py");frontier.source_checks();frontier.build_vectors()
    load("verified_grpc_runtime",GRPC/"verify_grpc.py").file_manifest()
    for item in (MS/"SNAPSHOTS.sha256").read_text().splitlines():
        digest,copy,src=item.split("  ");assert (MS/copy).read_bytes()==(MS/src).read_bytes() and sha(MS/copy)==digest
    print(f"{len(set(paths))} new source fingerprints and actual archive/combined proof sources verified",flush=True)
    return frontier
def fixture(protoc):
    c=json.loads((COMBINED/"FIXTURES.json").read_text())
    a=json.loads((COMBINED/"VERIFICATION.json").read_text())
    assert a["cases"][0]["rpc_client"]["grpc_status"]==0 and a["cases"][0]["reference_shutdown_rc"]==0
    oracle=load("public_genesis_oracle",PORT/"peer-block-body-transport/verify_block.py")
    g,root,gh,commit,ts,bits,nonce=oracle.genesis_sources()
    assert gh.hex()==c["genesis"]
    htxt=oracle.header_text(root,commit,ts,bits,nonce);ttxt=oracle.transaction_text(g)
    def pack(txt):return subprocess.check_output([protoc,f"-I{SCHEMA}","--encode=protowire.KaspadMessage","messages.proto"],input=txt.encode("ascii"))
    frames=[dict(field=x["field"],route=x["route"],wire_hex=x["wire_hex"],sha256=x["sha256"]) for x in c["expected_frames"]]
    for x in frames:
        got=bytes.fromhex(x["wire_hex"]);assert hashlib.sha256(got).hexdigest()==x["sha256"]
    relay_requests=[]
    for route in (400,401):
        raw=pack(f"block {{header {{{htxt}}} transactions {{{ttxt}}}}} response_id:{route}")
        frames.append(dict(field=2,route=route,wire_hex=raw.hex(),sha256=hashlib.sha256(raw).hexdigest()))
        relay_requests.append(pack(f"requestRelayBlocks {{hashes {{bytes:{oracle.quote(gh)}}}}} request_id:{route}"))
    # Reuse exact independently generated prior source functions: one
    # archive child with real proof and separate exact archived parent relay.
    src=(INTAKE/"oracle_tests.blood").read_text()
    content=src.split("fn child8()",1)[0].replace("namespace kaspa.tn10_relay_intake","namespace kaspa.combined",1)
    for name in ("child8","good7"):
        line=next(x for x in src.splitlines() if x.startswith(f"fn {name}("))
        content+=line+"\n"
    content+="priv fn genesis_hash()->Vec<u8> { "+str(list(gh))+" }\n"
    lines=["namespace kaspa.combined",""]
    lookup={(f["field"],f["route"]):bytes.fromhex(f["wire_hex"]) for f in frames}
    lines.append("priv fn test_capture()->kaspa.checkpoint.Capture { kaspa.checkpoint.Capture {"+", ".join(f"{n}:{list(lookup[k])}" for n,k in [("locator",(54,0)),("done",(43,0)),("block",(13,23)),("body",(57,24))])+"} }")
    for route,req in zip((400,401),relay_requests):
        lines.append(f"priv fn relay_reply_{route}()->Vec<u8> {{ {list(lookup[2,route])} }}")
        lines.append(f"priv fn relay_req_{route}()->Vec<u8> {{ {list(req)} }}")
    manifest=dict(scope="actual only when verified from isolated Rust reference; offline independently reconstructed archive parent positive remains separate",genesis=gh.hex(),frames=frames,requests=[x.hex() for x in relay_requests],
        archive_intake_source_sha256=sha(INTAKE/"intake.blood"),archive_intake_receipt_sha256=sha(INTAKE/"source-receipt.json"),
        archive_expected_parent="d0f1fce18c5233745a7a0421c8508aa06b172e9df1efe3e75775e20a8666a3b4")
    return content,"\n".join(lines)+"\n",json.dumps(manifest,indent=2)+"\n"
def stage(root,frontier):
    frontier.stage(root,False)
    ws=root/"workspace.blood";members=json.loads(ws.read_text().split("members: ",1)[1].split(", toolchain:",1)[0])
    shutil.rmtree(root/"adapter");members.remove("adapter")
    intake=root/"relay-intake";intake.mkdir()
    for n in ("intake.blood","package.blood"):shutil.copyfile(INTAKE/n,intake/n)
    members.append("relay-intake")
    shutil.copytree(GRPC/"pkg",root/"pkg",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copyfile(GRPC/"LICENSE",root/"LICENSE")
    members+=["pkg/grpc","pkg/http","pkg/proto","pkg/schedule","pkg/tls","pkg/tls/io","pkg/verify"]
    for n in ("peer-handshake","p2p-codec"):
        sub=root/n;sub.mkdir()
        for f in (MS/"deps"/n).glob("*.blood"):
            if f.name.endswith("_tests.blood"):continue
            shutil.copyfile(f,sub/f.name)
        members.append(n)
    app=root/"relay";shutil.copytree(D/"app",app,ignore=shutil.ignore_patterns(".blood","__pycache__"))
    # Same actual verified P2P reader helper definitions as combined process;
    # no copied alternate entry/capture fallback.
    text=(COMBINED/"app/peer.blood").read_text();assert text.count("priv fn exchange(")==1
    (app/"prior_peer_helpers.blood").write_text(text.split("priv fn exchange(",1)[0])
    members.append("relay")
    ws.write_text("Workspace {members: "+json.dumps(members)+', toolchain: "0.0.22" }\n')
def modules():
    iso=load("isolation",REFERENCE/"isolation.py");ref=load("official_ref",REFERENCE/"verify_mixed.py");return iso,ref
def inside(daemon,binary,outer,receipt):
    assert os.getpid()==1
    iso,ref=modules()
    isolation,check=iso.activate(outer);isolation["pid_namespace_init"]=1
    assert daemon.stat().st_size==ref.BIN_SIZE and ref.h(daemon)==ref.BIN_SHA
    base=receipt.parent;metadata=ref.ref_metadata(daemon,base/"metadata")
    try:
        cpu=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,set(cpu[:2]))
    except (OSError,AttributeError):pass
    m=json.loads((D/"FIXTURES.json").read_text());rows=[]
    env=iso.isolated_env(base/"negative")
    bad=subprocess.run([str(binary),"127.0.0.1","11"],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
    assert bad.returncode==3 and not bad.stdout and not bad.stderr
    for protocol in (11,10):
        home=base/f"reference-v{protocol}";env=iso.isolated_env(home)
        with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        opts=["--testnet","--netsuffix=10","--outpeers=0","--maxinpeers=1","--nodnsseed","--disable-upnp","--nogrpc",
              f"--listen=127.0.0.1:{port}","--appdir",str(home/"data"),"--nologfiles","--async-threads=2","--ram-scale=0.1","--loglevel=debug"]
        node=None;client=None;out=b"";err=b"";logfile=home/"reference.log";rc=None
        with logfile.open("wb") as log:
            try:
                check()
                node=subprocess.Popen([str(daemon),*opts],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                deadline=time.monotonic()+20
                while time.monotonic()<deadline:
                    check()
                    if node.poll() is not None:raise RuntimeError("reference exited")
                    if logfile.stat().st_size>2*1024*1024:raise RuntimeError("reference log budget")
                    if ref.listening_port(port):break
                    time.sleep(.1)
                else:raise RuntimeError("local reference readiness deadline")
                client=subprocess.Popen([str(binary),str(port),str(protocol)],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
                out,err=client.communicate(timeout=20)
                assert client.pid!=node.pid and client.returncode==0 and not err and len(out)<=16384,(client.returncode,out,err)
                assert node.poll() is None
                check()
            finally:
                if client is not None and client.poll() is None:ref.stop(client)
                rc=ref.stop(node);check()
        ls=logfile.read_text(errors="replace").splitlines()
        evidence=dict(flow_registered=any("Registering p2p flows for peer" in l and f"for protocol version {protocol}" in l for l in ls),
             header_request=any("Received RequestHeaders:" in l for l in ls),full_ibd_request=any("got request for 1 IBD blocks" in l for l in ls),
             body_request=any("got request for 1 blocks bodies" in l for l in ls),
             two_actual_relay_replies=sum("relayed block with hash "+m["genesis"] in l for l in ls)==2,clean_stop=any("Kaspad has stopped" in l for l in ls))
        assert rc==0 and all(evidence.values()),evidence
        result=out.decode("ascii").splitlines();assert len(result)==7
        assert result[-1]==f"RELAY PASS protocol={protocol} actual_genesis_body=match actual_route400=WrongIdentity actual_route401=WrongRoute actual_ibd=WrongResponseType archive_fixture=StagedOnly live_admission=false"
        actual=[]
        for line,f in zip(result[:6],m["frames"]):
            match=re.fullmatch(r"CAPTURE (\d+) (\d+) ([0-9a-f]+)",line)
            assert match and int(match[1])==f["field"] and int(match[2])==f["route"] and match[3]==f["wire_hex"],line
            raw=bytes.fromhex(match[3]);assert hashlib.sha256(raw).hexdigest()==f["sha256"]
            actual.append(dict(**f,wire_bytes=len(raw),protoc_identical=True))
        rows.append(dict(protocol=protocol,reference_pid=node.pid,client_pid=client.pid,port=port,client_rc=client.returncode,reference_shutdown_rc=rc,
            reference_logs=evidence,actual_frames=actual,actual_genesis_relay_receipts=2,offline_archive_compare=result[-1]))
        print(f"Actual protocol {protocol}: two field2 genesis relay replies + strict actual archive route contrast passed",flush=True)
    check();isolation["isolation_reverified_after_children"]=True
    receipt.write_text(json.dumps(dict(scope="actual isolated known-genesis field2 relay and separate offline archive intake contrast in same native Blood process",
          isolation=isolation,reference_metadata=metadata,reference_sha256=ref.BIN_SHA,native_sha256=sha(binary),native_bytes=binary.stat().st_size,bad_cli_rc=3,cases=rows),indent=2)+"\n")
def main():
    a=argparse.ArgumentParser();a.add_argument("--blood",type=Path);a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--write-fixtures",action="store_true");a.add_argument("--check-only",action="store_true");a.add_argument("--native",action="store_true")
    a.add_argument("--reference-zip",type=Path);a.add_argument("--receipt",type=Path);a.add_argument("--inside",nargs=4)
    x=a.parse_args()
    if x.inside:
        r,b,o,rec=x.inside;inside(Path(r),Path(b),o,Path(rec));return
    if not x.blood:a.error("--blood required")
    if x.native and (not x.reference_zip or not x.receipt):a.error("--native requires --reference-zip and --receipt")
    frontier=verify_sources(x.write_fixtures)
    for name,text in zip(("app/offline_fixture.blood","app/test_vectors.blood","FIXTURES.json"),fixture(str(Path(x.protoc).resolve(strict=True)))):
        f=D/name
        if x.write_fixtures:f.write_text(text)
        else:assert f.read_text()==text,name
    print("4 actual prior genesis oracles + 2 independent relay route vectors, pinned independent archive fixture",flush=True)
    compiler=str(x.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="actual-genesis-relay-") as tmp:
        base=Path(tmp);root=base/"ws";root.mkdir();stage(root,frontier)
        cmd=[compiler,"--db",str(base/"db")]
        tasks=[["check","relay"],["lint","relay"]]
        if not x.check_only:tasks.append(["test","relay","--engine","vm"])
        if x.native:tasks.append(["test","relay","--engine","native"])
        for task in tasks:subprocess.run(cmd+task,cwd=root,env=env,check=True,timeout=480)
        if not x.native:return
        for n in ("test_vectors.blood","relay_tests.blood"):(root/"relay"/n).unlink()
        _,ref=modules();daemon=base/"kaspad";ref.extract(x.reference_zip,daemon)
        binary=base/"relay";subprocess.run(cmd+["build","kaspa.combined.main","-o",str(binary)],cwd=root,env=env,check=True,timeout=480)
        receipt=base/"receipt.json";outer=os.readlink("/proc/self/ns/net")
        subprocess.run(["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",
                        sys.executable,str(Path(__file__).resolve()),"--inside",str(daemon),str(binary),outer,str(receipt)],
                       env=env,check=True,timeout=120)
        rec=json.loads(receipt.read_text());rec["compiler"]=subprocess.check_output([compiler,"--version"],env=env,text=True).strip()
        rec["reference_archive_sha256"]=ref.ZIP_SHA;rec["runtime_actual_genesis_test_fixture_excluded"]=True
        x.receipt.write_text(json.dumps(rec,indent=2)+"\n")
if __name__=="__main__":main()
