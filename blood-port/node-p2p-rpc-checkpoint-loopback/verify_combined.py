#!/usr/bin/env python3
"""Actual single-process Blood P2P genesis -> sealed RPC handoff, localhost only."""
import argparse,hashlib,importlib.util,json,os,re,selectors,shutil,socket,struct,subprocess,sys,tempfile,time
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent;ROOT=PORT.parent
PARITY=PORT/"node-rpc-genesis-parity"
CHECKPOINT=PORT/"peer-sync-checkpoint"
REFERENCE=PORT/"peer-rust-reference-loopback"
PROBE=PORT/"peer-grpc-independent-loopback/verify_independent.py"
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def provenance(write=False):
    paths=[PARITY/"verify_parity.py",PARITY/"PACKAGE-SHA256.txt",PARITY/"app/parity.blood",PARITY/"app/package.blood",PARITY/"FIXTURES.json",PARITY/"VERIFICATION.json",
           CHECKPOINT/"fixtures/genesis-capture.json",CHECKPOINT/"CAPTURE-FIXTURE-SHA256.txt",CHECKPOINT/"capture_checkpoint.py",
           REFERENCE/"verify_mixed.py",REFERENCE/"isolation.py",REFERENCE/"PROVENANCE.json",
           PORT/"peer-rust-reference-sync-loopback/app/sync.blood",PORT/"peer-rust-reference-loopback/app/client.blood",
           ROOT/"protocol/p2p/proto/messages.proto",ROOT/"protocol/p2p/proto/p2p.proto",
           ROOT/"rpc/grpc/core/proto/messages.proto",ROOT/"rpc/grpc/core/proto/rpc.proto"]
    lines="".join(f"{sha(p)}  {os.path.relpath(p,D)}\n" for p in sorted(paths))
    f=D/"SOURCE-SHA256.txt"
    if write:f.write_text(lines)
    else:assert f.read_text()==lines
    for line in (PARITY/"PACKAGE-SHA256.txt").read_text().splitlines():
        digest,rel=line.split("  ");assert sha(PARITY/rel)==digest
    q=load("parity_source",PARITY/"verify_parity.py")
    r,l,dv,cp,base,oracle=q.provenance()
    print("18 new source fingerprints, inherited parity/reference/official Blood sources checked",flush=True)
    return q,r,l,dv,cp,base,oracle
def fixtures(q,r,l,dv,cp,oracle,protoc):
    pt,pm=q.vectors(r,l,dv,cp,oracle,protoc)
    assert pt==(PARITY/"app/vectors.blood").read_text() and pm==(PARITY/"FIXTURES.json").read_text()
    previous=json.loads((CHECKPOINT/"fixtures/genesis-capture.json").read_text())
    c=load("actual_capture_oracle",CHECKPOINT/"capture_checkpoint.py")
    expect=c.expected(oracle,protoc)
    assert [(x["field"],x["route"]) for x in previous["frames"]]==list(expect)
    for x in previous["frames"]:
        assert expect[x["field"],x["route"]].hex()==x["wire_hex"] and hashlib.sha256(expect[x["field"],x["route"]]).hexdigest()==x["sha256"]
    g,root,gh,commit,ts,bits,nonce=oracle.genesis_sources()
    proto=ROOT/"protocol/p2p/proto"
    def pack(txt):return subprocess.check_output([protoc,f"-I{proto}","--encode=protowire.KaspadMessage","messages.proto"],input=txt.encode("ascii"))
    h=oracle.quote(gh)
    reqs=[pack("requestIBDChainBlockLocator {}"),
          pack(f"requestHeaders {{lowHash {{bytes:{h}}} highHash {{bytes:{h}}}}}"),
          pack(f"requestIBDBlocks {{hashes {{bytes:{h}}}}} request_id:23"),
          pack(f"requestBlockBodies {{hashes {{bytes:{h}}}}} request_id:24")]
    lines=["// Public expected genesis identity, exact archive-only evidence (not a runtime genesis capture).","namespace kaspa.combined",""]
    lines.append("priv fn genesis_hash()->Vec<u8> { "+str(list(gh))+" }")
    for name in ("archive_header","archive_id","archive_response","archive_time"):
        lines.append(next(x for x in pt.splitlines() if x.startswith("priv fn "+name+"(")))
    tests=["// Prior actual captures used only by unit tests; runtime does not call this function.","namespace kaspa.combined",""]
    tests.append("priv fn test_capture()->kaspa.checkpoint.Capture { kaspa.checkpoint.Capture {"+", ".join(f"{n}:{list(expect[k])}" for n,k in [("locator",(54,0)),("done",(43,0)),("block",(13,23)),("body",(57,24))])+"} }")
    tests.append("priv fn exact_requests()->Vec<Vec<u8>> { "+str([list(x) for x in reqs])+" }")
    manifest=json.loads(pm)
    return "\n".join(lines)+"\n","\n".join(tests)+"\n",json.dumps(dict(scope="actual isolated P2P genesis bytes directly sealed into corrected RPC state; 14 exact RPC replies; offline archive only",
        genesis=gh.hex(),root=root.hex(),utxo_commitment=commit.hex(),expected_frames=[dict(field=k[0],route=k[1],wire_hex=v.hex(),sha256=hashlib.sha256(v).hexdigest()) for k,v in expect.items()],
        exact_requests=[x.hex() for x in reqs],rpc=manifest["pairs"],denied=manifest["denied"][0],inherited_reference_capture_sha256=sha(CHECKPOINT/"fixtures/genesis-capture.json")),indent=2)+"\n"
def stage(root,q,l,dv,cp,base):
    q.stage(root,l,dv,cp,base)
    p=root/"parity"
    for f in p.glob("*.blood"):
        if f.name not in ("package.blood","parity.blood"):f.unlink()
    (p/"package.blood").write_text('''Package {
 name:"kaspa_node_rpc_genesis_parity"
 src:"."
 caps:[]
 deps:[Dep {name:"kaspa_node_grpc_readonly_loopback"},Dep {name:"kaspa_peer_sync_checkpoint"},
       Dep {name:"kaspa_peer_message_stream"},Dep {name:"kaspa_peer_block_body_transport"},
       Dep {name:"kaspa_genesis_bootstrap"},Dep {name:"kaspa_pow"},Dep {name:"kaspa_coinbase_reward"}]
}
''')
    assert (p/"parity.blood").read_bytes()==(PARITY/"app/parity.blood").read_bytes()
    shutil.copytree(D/"app",root/"combined",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    ws=root/"workspace.blood";members=json.loads(ws.read_text().split("members: ",1)[1].split(", toolchain:",1)[0])
    ws.write_text("Workspace { members: "+json.dumps(sorted(set(members+["combined"])))+', toolchain: "0.0.22" }\n')
def activate_modules():
    iso=load("isolation",REFERENCE/"isolation.py");ref=load("official_ref",REFERENCE/"verify_mixed.py");pr=load("prior_process_probe",PROBE)
    return iso,ref,pr
def frame(data):return b"\x00"+struct.pack(">I",len(data))+data
def listening(expected):
    want={"0100007F:"+f"{p:04X}" for p in expected};seen=set()
    for l in Path("/proc/net/tcp").read_text().splitlines()[1:]:
        f=l.split()
        if len(f)>3 and f[3]=="0A":seen.add(f[1])
    if seen-want:raise RuntimeError(f"unexpected listener: {seen-want}")
    for l in Path("/proc/net/tcp6").read_text().splitlines()[1:]:
        f=l.split()
        if len(f)>3 and f[3]=="0A":raise RuntimeError("unexpected IPv6 listener")
    return seen==want
def ready(proc,p,expected):
    deadline=time.monotonic()+16;got=b""
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout,selectors.EVENT_READ)
        while got.count(b"\n")<6:
            left=deadline-time.monotonic()
            if left<=0 or not sel.select(left):raise RuntimeError("P2P->RPC readiness deadline")
            data=os.read(proc.stdout.fileno(),1024)
            if not data:
                raise RuntimeError(f"combined closed rc={proc.poll()}, stdout={got!r}, stderr={proc.stderr.read(1024)!r}")
            got+=data
            if len(got)>8192:raise RuntimeError("combined markers budget")
    rows=got.split(b"\n",6);rest=rows[6];caps=[]
    for row,x in zip(rows[:4],expected):
        m=re.fullmatch(rb"CAPTURE (\d+) (\d+) ([0-9a-f]+)",row)
        assert m and int(m[1])==x["field"] and int(m[2])==x["route"] and m[3].decode()==x["wire_hex"],row
        caps.append(dict(field=x["field"],route=x["route"],wire_hex=x["wire_hex"],sha256=x["sha256"],protoc_identical=True))
    marker=f"CHECKPOINT SEALED protocol={p} stored_genesis=1 estimate=0/0 synced=false PID {proc.pid}".encode()
    assert rows[4]==marker,rows[4]
    m=re.fullmatch(rb"READY 127\.0\.0\.1 ([0-9]+) PID ([0-9]+)",rows[5]);assert m,rows[5]
    port,pid=map(int,m.groups());assert pid==proc.pid and 1024<=port<=65535
    return port,caps,rest
def curl(env,base,port,name,body,want,status):
    request=base/(name+".request");response=base/(name+".response");headers=base/(name+".headers")
    request.write_bytes(body)
    p=subprocess.Popen(["/usr/bin/curl","--silent","--show-error","--http2-prior-knowledge","--noproxy","*","--max-time","6",
        "--request","POST","--header","content-type: application/grpc","--header","te: trailers",
        "--data-binary","@"+str(request),"--dump-header",str(headers),"--output",str(response),
        f"http://127.0.0.1:{port}/protowire.RPC/MessageStream"],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        out,err=p.communicate(timeout=10)
        assert p.returncode==0 and not out and not err,(p.returncode,out,err)
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=3)
    h=headers.read_bytes();body=response.read_bytes()
    assert h.startswith(b"HTTP/2 200") and re.search(rb"(?im)^grpc-status:\s*"+str(status).encode()+rb"\r?$",h),h
    assert body==want,(len(body),len(want),h)
    return dict(client_pid=p.pid,client_rc=0,grpc_status=status,bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),exact_expected_match=True)
def test_case(iso,ref,probe,base,daemon,combined,p,mode,m,check):
    home=base/f"protocol-{p}-{mode}";env=iso.isolated_env(home)
    with socket.socket() as s:s.bind(("127.0.0.1",0));peer_port=s.getsockname()[1]
    opts=["--testnet","--netsuffix=10","--outpeers=0","--maxinpeers=1","--nodnsseed","--disable-upnp","--nogrpc",
          f"--listen=127.0.0.1:{peer_port}","--appdir",str(home/"data"),"--nologfiles","--async-threads=2","--ram-scale=0.1","--loglevel=debug"]
    node=None;combo=None;row=None;logfile=home/"reference.log"
    with logfile.open("wb") as log:
        try:
            check()
            node=subprocess.Popen([str(daemon),*opts],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            deadline=time.monotonic()+20
            while time.monotonic()<deadline:
                check()
                if node.poll() is not None:raise RuntimeError("reference exited")
                if logfile.stat().st_size>2*1024*1024:raise RuntimeError("reference log budget")
                if ref.listening_port(peer_port):break
                time.sleep(.1)
            else:raise RuntimeError("reference readiness deadline")
            combo=subprocess.Popen([str(combined),str(peer_port),str(p)],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
            rpc_port,caps,rest=ready(combo,p,m["expected_frames"])
            assert node.pid!=combo.pid and rpc_port!=peer_port and listening([peer_port,rpc_port])
            check()
            if mode=="valid":
                req=b"".join(frame(bytes.fromhex(v["request"])) for v in m["rpc"])
                ans=b"".join(frame(bytes.fromhex(v["response"])) for v in m["rpc"])
                result=curl(env,home,rpc_port,"valid",req,ans,0)
            else:result=curl(env,home,rpc_port,"denied",frame(bytes.fromhex(m["denied"])),b"",12)
            assert result["client_pid"] not in (node.pid,combo.pid)
            so,se,rc=probe.checked_output(combo,12)
            assert rc==0 and not se and rest+so==f"SERVER CLOSED PID {combo.pid}\n".encode(),(rc,so,se)
            assert node.poll() is None and listening([peer_port])
            row=dict(protocol=p,mode=mode,reference_pid=node.pid,combined_p2p_and_rpc_pid=combo.pid,reference_peer_port=peer_port,combined_rpc_port=rpc_port,
                     actual_capture=caps,shared_checkpoint_in_memory=True,combined_rc=rc,rpc_client=result)
        finally:
            probe.terminate(combo);node_rc=ref.stop(node);check()
    ls=logfile.read_text(errors="replace").splitlines()
    evidence=dict(flow_registered=any("Registering p2p flows for peer" in l and f"for protocol version {p}" in l for l in ls),
        header_request=any("Received RequestHeaders:" in l for l in ls),
        full_ibd_request=any("got request for 1 IBD blocks" in l for l in ls),
        body_request=any("got request for 1 blocks bodies" in l for l in ls),
        stopped=any("Kaspad has stopped" in l for l in ls))
    assert row is not None and node_rc==0 and all(evidence.values()),evidence
    row["reference_shutdown_rc"]=node_rc;row["reference_log_evidence"]=evidence
    print(f"combined P2P-v{p} {mode}: actual captured 4/4 plus RPC status {row['rpc_client']['grpc_status']}",flush=True)
    return row
def inside(daemon,combined,outer,receipt):
    assert os.getpid()==1
    iso,ref,probe=activate_modules()
    isolation,check=iso.activate(outer);isolation["pid_namespace_init"]=1
    assert daemon.stat().st_size==ref.BIN_SIZE and ref.h(daemon)==ref.BIN_SHA
    try:
        a=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,set(a[:2]))
    except (OSError,AttributeError):pass
    base=receipt.parent
    metadata=ref.ref_metadata(daemon,base/"metadata")
    m=json.loads((D/"FIXTURES.json").read_text())
    env=iso.isolated_env(base/"negative")
    nohost=subprocess.run([str(combined),"127.0.0.1","11"],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
    assert nohost.returncode==3 and not nohost.stdout and not nohost.stderr and listening([])
    with socket.socket() as s:s.bind(("127.0.0.1",0));absent=s.getsockname()[1]
    nop=subprocess.run([str(combined),str(absent),"11"],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=8)
    assert nop.returncode==1 and not nop.stdout and listening([]), (nop.returncode,nop.stdout,nop.stderr)
    cases=[test_case(iso,ref,probe,base,daemon,combined,p,mode,m,check) for p,mode in [(11,"valid"),(10,"valid"),(11,"denied")]]
    check();isolation["isolation_reverified_after_children"]=True
    receipt.write_text(json.dumps(dict(scope="actual P2P reference read -> same in-memory authenticated corrected native Blood RPC executable; no sync or external peers",
      isolation=isolation,reference_metadata=metadata,reference_sha256=ref.BIN_SHA,combined_executable_sha256=sha(combined),
      combined_executable_bytes=combined.stat().st_size,negative_cli_rc=3,no_peer_rc=1,no_peer_no_rpc_listener=True,
      cases=cases),indent=2)+"\n")
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--blood",type=Path);a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--write-fixtures",action="store_true");a.add_argument("--check-only",action="store_true");a.add_argument("--native",action="store_true")
    a.add_argument("--reference-zip",type=Path);a.add_argument("--receipt",type=Path);a.add_argument("--inside",nargs=4)
    x=a.parse_args()
    if x.inside:
        b,c,o,r=x.inside;inside(Path(b),Path(c),o,Path(r));return
    if not x.blood:a.error("--blood required")
    if x.native and (not x.reference_zip or not x.receipt):a.error("--native needs --reference-zip and --receipt")
    q,r,l,dv,cp,base,oracle=provenance(x.write_fixtures)
    built=fixtures(q,r,l,dv,cp,oracle,str(Path(x.protoc).resolve(strict=True)))
    for name,s in zip(("app/vectors.blood","app/test_vectors.blood","FIXTURES.json"),built):
        f=D/name
        if x.write_fixtures:f.write_text(s)
        else:assert f.read_text()==s,name
    print("Four actual prior reference frames independently protoc-identical; 14 corrected RPC reply oracle vectors",flush=True)
    compiler=str(x.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="p2p-rpc-combined-") as tmp:
        scratch=Path(tmp);root=scratch/"ws";root.mkdir();stage(root,q,l,dv,cp,base)
        cmd=[compiler,"--db",str(scratch/"db")]
        tasks=[["check","combined"],["lint","combined"]]
        if not x.check_only:tasks.append(["test","combined","--engine","vm"])
        if x.native:tasks.append(["test","combined","--engine","native"])
        for task in tasks:subprocess.run(cmd+task,cwd=root,env=env,check=True,timeout=480)
        if not x.native:return
        # Remove test fixture sources from executable build; no saved capture
        # can be linked or called from the runtime. Actual build entry uses
        # only genesis identity and archive candidate from vectors.blood.
        (root/"combined/test_vectors.blood").unlink()
        (root/"combined/combined_tests.blood").unlink()
        _,ref,_=activate_modules();daemon=scratch/"kaspad";ref.extract(x.reference_zip,daemon)
        exe=scratch/"combined"
        subprocess.run(cmd+["build","kaspa.combined.main","-o",str(exe)],cwd=root,env=env,check=True,timeout=480)
        rec=scratch/"receipt.json";outer=os.readlink("/proc/self/ns/net")
        subprocess.run(["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",
                        sys.executable,str(Path(__file__).resolve()),"--inside",str(daemon),str(exe),outer,str(rec)],
                        env=env,check=True,timeout=120)
        receipt=json.loads(rec.read_text());receipt["compiler"]=subprocess.check_output([compiler,"--version"],env=env,text=True).strip()
        receipt["reference_archive_sha256"]=ref.ZIP_SHA;receipt["runtime_test_capture_sources_excluded"]=True
        x.receipt.write_text(json.dumps(receipt,indent=2)+"\n")
if __name__=="__main__":main()
