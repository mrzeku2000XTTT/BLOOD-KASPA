#!/usr/bin/env python3
"""Actual mixed native Blood/Rust RPC read-only comparison, isolated loopback."""
import argparse,hashlib,importlib.util,json,math,os,re,shutil,socket,struct,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent;ROOT=PORT.parent
LAB=PORT/"node-grpc-readonly-loopback"
REFERENCE=PORT/"peer-rust-reference-loopback"
PROBE=PORT/"peer-grpc-independent-loopback"
SCHEMA=ROOT/"rpc/grpc/core/proto"
sys.dont_write_bytecode=True
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source_verify(write=False):
    paths=[LAB/"verify_rpc.py",LAB/"SOURCE-SHA256.txt",LAB/"PACKAGE-SHA256.txt",LAB/"FIXTURES.json",LAB/"VERIFICATION.json",
           REFERENCE/"verify_mixed.py",REFERENCE/"isolation.py",REFERENCE/"PROVENANCE.json",
           ROOT/"kaspad/src/args.rs",ROOT/"kaspad/src/daemon.rs",
           ROOT/"rpc/grpc/examples/simple_client/Cargo.toml",ROOT/"rpc/grpc/examples/simple_client/src/main.rs",
           ROOT/"rpc/grpc/client/Cargo.toml",ROOT/"cli/Cargo.toml",ROOT/"cli/src/cli.rs",
           ROOT/"consensus/src/consensus/mod.rs",ROOT/"consensus/core/src/config/constants.rs",
           ROOT/"consensus/core/src/config/params.rs",ROOT/"rpc/service/src/converter/consensus.rs",
           ROOT/"rpc/grpc/core/src/convert/message.rs",ROOT/"rpc/service/src/service.rs",
           ROOT/"rpc/grpc/core/proto/messages.proto",ROOT/"rpc/grpc/core/proto/rpc.proto"]
    text="".join(f"{sha(f)}  {os.path.relpath(f,D)}\n" for f in sorted(paths))
    dst=D/"SOURCE-SHA256.txt"
    if write:dst.write_text(text)
    else:assert dst.read_text()==text
    for line in (LAB/"PACKAGE-SHA256.txt").read_text().splitlines():
        digest,rel=line.split("  ");assert sha(LAB/rel)==digest,rel
    l=load("rpc_lab_previous",LAB/"verify_rpc.py");dv,cp,paths,oracle=l.source_verify()
    print(23,"new reference source fingerprints, all prior RPC sources pinned",flush=True)
    return l,dv,cp,paths,oracle
def fixtures(l,dv,cp,oracle,protoc):
    text,manifest=l.fixtures(dv,cp,oracle,protoc)
    assert text==(LAB/"app/vectors.blood").read_text() and manifest==(LAB/"FIXTURES.json").read_text()
    m=json.loads(manifest)
    rows=[]
    fields=[1089,1002,1064,1093,1095,1034,1013,1055,1026,1026,1026,1026]
    for r,f in zip(m["pairs"],fields):rows.append(dict(name=r["name"],id=r["id"],request=r["request"],response_field=f))
    def encode(txt):
        return subprocess.check_output([protoc,f"-I{SCHEMA}","--encode=protowire.KaspadRequest","messages.proto"],input=txt.encode("ascii"))
    rows.extend([dict(name="dag_info",id=11,request=encode("id:11 getBlockDagInfoRequest {}").hex(),response_field=1036),
                 dict(name="subnetwork_unimplemented",id=12,request=encode('id:12 getSubnetworkRequest {subnetworkId:"'+'00'*20+'"}').hex(),response_field=1028)])
    lines=["// Exact pinned read-only RPC vectors; no write or wallet routes.","namespace kaspa.rpc_ref",""]
    lines.append("priv fn vectors()->Vec<Vector> { ["+", ".join(f'Vector {{name:"{r["name"]}",id:{r["id"]},response_field:{r["response_field"]},wire:{list(bytes.fromhex(r["request"]))}}}' for r in rows)+"] }")
    lines.append("priv fn sample_response()->Vec<u8> { "+str(list(bytes.fromhex(m["pairs"][0]["response"])))+" }")
    return "\n".join(lines)+"\n",json.dumps(dict(service_path=m["service_path"],scope="14 read-only pinned request vectors",vectors=rows),indent=2)+"\n"
def stage(root,l,dv,cp,paths):
    l.stage(root,dv,cp,paths)
    shutil.copytree(D/"app",root/"refclient",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    ws=root/"workspace.blood";members=json.loads(ws.read_text().split("members: ",1)[1].split(", toolchain:",1)[0])
    ws.write_text("Workspace { members: "+json.dumps(sorted(set(members+["refclient"])))+', toolchain: "0.0.22" }\n')
def ref_modules():
    iso=load("isolation",REFERENCE/"isolation.py")
    ref=load("official_reference",REFERENCE/"verify_mixed.py")
    probe=load("prior_probe",PROBE/"verify_independent.py")
    return iso,ref,probe
def verify_release(archive):
    expected=json.loads((REFERENCE/"PROVENANCE.json").read_text())
    assert archive.stat().st_size==expected["zip_bytes"] and sha(archive)==expected["zip_sha256_verified"]
    with zipfile.ZipFile(archive) as z:
        members=[dict(name=i.filename,size=i.file_size) for i in z.infolist()]
    assert [r["name"] for r in members]==["bin/kaspa-wallet","bin/kaspad","bin/rothschild","bin/stratum-bridge"]
    # Only official daemon will be extracted. No wallet/load/mining tools.
    return dict(archive_sha256=expected["zip_sha256_verified"],archive_bytes=expected["zip_bytes"],asset_url=expected["asset_url"],
                members=members,standalone_grpc_client_shipped=False,rustc_in_path=shutil.which("rustc") is not None,cargo_in_path=shutil.which("cargo") is not None,
                cli_uses_wrpc="kaspa-wrpc-client.workspace = true" in (ROOT/"cli/Cargo.toml").read_text(),
                source_example="rpc/grpc/examples/simple_client/src/main.rs",
                scope="official gRPC example source only; no official standalone Rust client binary in verified asset; wallet/rothschild/stratum bridge not executed")
def read_var(data,p=0):
    n=0
    for i in range(10):
        assert p<len(data)
        b=data[p];p+=1
        if i==9:assert b<=1
        n|=(b&127)<<(7*i)
        if b<128:
            assert not (i and b==0);return n,p
    raise AssertionError("bad protobuf varint")
def fields(raw):
    p=0;out={}
    while p<len(raw):
        k,p=read_var(raw,p);f=k>>3;t=k&7;assert f>0
        if t==0:v,p=read_var(raw,p)
        elif t==2:
            n,p=read_var(raw,p);assert n<=len(raw)-p;v=raw[p:p+n];p+=n
        elif t in (1,5):
            n=8 if t==1 else 4;assert n<=len(raw)-p;v=raw[p:p+n];p+=n
        else:raise AssertionError("unsupported wire type")
        out.setdefault(f,[]).append(v)
    return out
def one(m,f,default=None):
    v=m.get(f,[]);assert len(v)<=1,(f,v)
    return v[0] if v else default
def num(m,f):return one(m,f,0)
def st(m,f):return one(m,f,b"").decode("ascii")
def payload(data,id,field):
    o=fields(data);assert set(o)<={101,field} and num(o,101)==id and field in o
    return fields(one(o,field))
def get_nested(m,f):return fields(one(m,f))
def error(m):return st(get_nested(m,1000),1) if 1000 in m else None
def capture_run(client,port,mode,env,vectors,protoc):
    p=subprocess.Popen([str(client),str(port),mode],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        out,err=p.communicate(timeout=16)
        assert p.returncode==0 and not err and len(out)<=32768,(p.returncode,out,err)
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=3)
    lines=out.decode("ascii").splitlines()
    assert lines[-1]==f"RPC COMPLETE {mode}",lines[-1:]
    if mode in ("blood-dag","blood-subnetwork"):
        name=vectors[-2 if mode=="blood-dag" else -1]["name"]
        assert lines==[f"RPC UNIMPLEMENTED {name}",f"RPC COMPLETE {mode}"]
        return p.pid,dict(transport_status=12,name=name)
    expected=vectors if mode=="reference" else vectors[:-2]
    assert len(lines)==len(expected)+1
    replies={}
    for line,r in zip(lines,expected):
        m=re.fullmatch(r"RPC ([a-z_]+) ([0-9a-f]+)",line)
        assert m and m.group(1)==r["name"],line
        raw=bytes.fromhex(m.group(2))
        payload(raw,r["id"],r["response_field"])
        # Actual independently decoded by original pinned schema/protoc.
        txt=subprocess.check_output([protoc,f"-I{SCHEMA}","--decode=protowire.KaspadResponse","messages.proto"],input=raw).decode("utf-8")
        replies[r["name"]]=dict(id=r["id"],response_field=r["response_field"],wire_hex=raw.hex(),wire_sha256=hashlib.sha256(raw).hexdigest(),wire_bytes=len(raw),protoc_text=txt)
    return p.pid,replies
def compare_results(rr,br):
    lab=json.loads((LAB/"FIXTURES.json").read_text())
    genesis=lab["genesis_hash"];root=lab["genesis_merkle"];comm=lab["genesis_utxo_commitment"]
    raw_ref={k:bytes.fromhex(v["wire_hex"]) for k,v in rr.items()}
    raw_blood={k:bytes.fromhex(v["wire_hex"]) for k,v in br.items()}
    expected={v["name"]:bytes.fromhex(v["response"]) for v in lab["pairs"]}
    assert raw_blood==expected, "live Blood lab changed from exact previous independently verified bytes"
    R={k:payload(raw_ref[k],rr[k]["id"],rr[k]["response_field"]) for k in rr}
    B={k:payload(raw_blood[k],br[k]["id"],br[k]["response_field"]) for k in br}
    assert R["ping"]==B["ping"]=={} and st(R["network"],1)==st(B["network"],1)=="testnet"
    assert R["sync_status"]==B["sync_status"]=={} and st(R["sink"],1)==st(B["sink"],1)==genesis
    assert R["sink_score"]==B["sink_score"]=={}
    ri,bi=R["info"],B["info"]
    assert st(ri,3)=="2.3.0" and st(bi,3)=="Blood 0.10 genesis-only lab" and st(ri,1) and not st(bi,1)
    assert num(ri,2)==num(bi,2)==0 and num(ri,4)==num(bi,4)==0 and num(ri,5)==num(bi,5)==0
    assert num(ri,11)==1 and num(bi,11)==0 and num(ri,12)==num(bi,12)==1
    rs,bs=R["server_info"],B["server_info"]
    assert num(rs,1)==num(rs,2)==1 and num(bs,1)==num(bs,2)==0
    assert st(rs,3)=="2.3.0" and st(bs,3)=="Blood 0.10 genesis-only lab" and st(rs,4)==st(bs,4)=="testnet-10"
    for f in (5,6,7):assert num(rs,f)==num(bs,f)==0
    # Rust estimates DAA difference, rather than number of stored payloads.
    counts_ref=[num(R["count"],1),num(R["count"],2)]
    counts_lab=[num(B["count"],1),num(B["count"],2)]
    assert counts_ref==[0,0] and counts_lab==[1,1]
    for key in ("genesis_header","genesis_coinbase"):
        rb=get_nested(R[key],3);bb=get_nested(B[key],3)
        rh=get_nested(rb,1);bh=get_nested(bb,1)
        assert rh==bh and st(rh,15)==genesis and st(rh,3)==root and st(rh,5)==comm
        assert 3 in rb and 3 not in bb  # actual reference verbose block vs deliberate omission
        if key=="genesis_header":assert 2 not in rb and 2 not in bb
        else:
            rt=get_nested(rb,2);bt=get_nested(bb,2)
            verbose=get_nested(rt,9)
            assert st(verbose,1)=="420e71223b832f15d4d4ad36d0530e4a62ef6c4c18682cad27a9f28743f01057"
            assert st(verbose,2)==root and st(verbose,12)==genesis and num(verbose,14)==num(rh,6)
            assert {k:v for k,v in rt.items() if k!=9}==bt
    for key in ("unknown_block","unadmitted_archived_block"):
        assert error(R[key]) and error(B[key]) and 3 not in R[key] and 3 not in B[key]
    dag=R["dag_info"]
    assert st(dag,1)=="kaspa-testnet-10" and num(dag,2)==num(dag,3)==0
    assert dag[4]==dag[7]==[genesis.encode("ascii")] and st(dag,8)==st(dag,10)==genesis and num(dag,9)==0
    assert num(dag,6)==num(get_nested(get_nested(R["genesis_header"],3),1),6)
    difficulty=struct.unpack("<d",one(dag,5))[0]
    bits=num(get_nested(get_nested(R["genesis_header"],3),1),7)
    target=(bits&0x7fffff) << (8*((bits>>24)-3))
    max_target=float(re.search(r"MAX_DIFFICULTY_TARGET_AS_F64: f64 = ([0-9.e+]+)",(ROOT/"consensus/core/src/config/constants.rs").read_text())[1])
    assert math.isclose(difficulty,max_target/float(target),rel_tol=1e-15)
    assert error(R["subnetwork_unimplemented"])
    return dict(exact_core_genesis_header_fields_match=True,exact_core_genesis_coinbase_fields_match=True,
                actual_genesis_coinbase_verbose_hash_and_id_checked=True,network_sink_sync_and_score_match=True,
                reference_counts=dict(block_count=counts_ref[0],header_count=counts_ref[1],scope="DAA estimator"),
                previous_blood_counts=dict(block_count=counts_lab[0],header_count=counts_lab[1],scope="local stored authenticated genesis"),
                rpc_api_version_revision=dict(reference=[num(rs,1),num(rs,2)],blood=[num(bs,1),num(bs,2)]),
                reference_dag=dict(network=st(dag,1),block_count=num(dag,2),header_count=num(dag,3),
                                   tip_hashes=[x.decode() for x in dag[4]],virtual_parents=[x.decode() for x in dag[7]],
                                   pruning_point=st(dag,8),sink=st(dag,10),virtual_daa=num(dag,9),
                                   past_median_time=num(dag,6),difficulty=difficulty,difficulty_le_hex=one(dag,5).hex()),
                prior_blood_dag_transport_status=12,reference_subnetwork_error=error(R["subnetwork_unimplemented"]),
                prior_blood_subnetwork_transport_status=12,
                unknown_block_error=dict(reference=error(R["unknown_block"]),blood=error(B["unknown_block"])),
                archived_block_error=dict(reference=error(R["unadmitted_archived_block"]),blood=error(B["unadmitted_archived_block"])),
                prior_native_reply_count=len(br),actual_reference_reply_count=len(rr),actual_full_api_parity=False)
def listeners(expected):
    want={"0100007F:"+f"{p:04X}" for p in expected}
    seen=set()
    for l in Path("/proc/net/tcp").read_text().splitlines()[1:]:
        f=l.split()
        if len(f)>3 and f[3]=="0A":seen.add(f[1])
    if seen-want:raise RuntimeError(f"unexpected local listener: {seen-want}")
    for l in Path("/proc/net/tcp6").read_text().splitlines()[1:]:
        f=l.split()
        if len(f)>3 and f[3]=="0A":raise RuntimeError("unexpected IPv6 listener")
    return seen==want
def rust_case(ref,iso,root,exe,client,check,vectors,protoc):
    home=root/"reference-home";env=iso.isolated_env(home)
    with socket.socket() as a,socket.socket() as b:
        a.bind(("127.0.0.1",0));b.bind(("127.0.0.1",0));peer=a.getsockname()[1];rpc=b.getsockname()[1]
    assert peer!=rpc
    opts=["--testnet","--netsuffix=10","--outpeers=0","--maxinpeers=1","--nodnsseed","--disable-upnp",
          f"--listen=127.0.0.1:{peer}",f"--rpclisten=127.0.0.1:{rpc}","--rpcmaxclients=1",
          "--appdir",str(home/"data"),"--nologfiles","--async-threads=2","--ram-scale=0.1","--loglevel=debug"]
    node=None;row=None;logs=home/"reference.log"
    check()
    with logs.open("wb") as fd:
        try:
            node=subprocess.Popen([str(exe),*opts],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=fd,stderr=subprocess.STDOUT,start_new_session=True)
            deadline=time.monotonic()+20
            while time.monotonic()<deadline:
                check()
                if node.poll() is not None:raise RuntimeError("reference exited before readiness")
                if logs.stat().st_size>2*1024*1024:raise RuntimeError("reference log limit")
                if listeners([peer,rpc]):break
                time.sleep(.1)
            else:raise RuntimeError("reference did not listen on both bound loopback addresses")
            pid,responses=capture_run(client,rpc,"reference",env,vectors,protoc)
            assert pid!=node.pid and node.poll() is None
            check();assert listeners([peer,rpc])
            row=dict(reference_pid=node.pid,client_pid=pid,peer_port=peer,rpc_port=rpc,all_listeners_loopback=True,
                     client_rc=0,replies=responses)
        finally:
            rc=ref.stop(node)
            check()
    ls=logs.read_text(errors="replace").splitlines()
    if row is None:raise RuntimeError("reference RPC failed: "+ "\n".join(ls[-15:]))
    assert rc==0 and any("Kaspad has stopped" in x for x in ls)
    row["reference_shutdown_rc"]=rc;row["clean_stop"]=True
    row["reference_rpc_log_lines"]=[x for x in ls if "gRPC" in x and ("starting" in x.lower() or "server" in x.lower())][:8]
    print("Actual Rust read-only RPC responses:",len(row["replies"]),flush=True)
    return row
def blood_case(probe,iso,root,server_bin,client,check,mode,vectors,protoc):
    server=None
    env=iso.isolated_env(root/("blood-"+mode))
    check()
    try:
        server=subprocess.Popen([str(server_bin),"server"],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
        port,pid,rest=probe.ready(server)
        assert listeners([port])
        client_pid,res=capture_run(client,port,mode,env,vectors,protoc)
        assert client_pid!=pid
        so,se,rc=probe.checked_output(server,10)
        assert rc==0 and not se and rest+so==f"SERVER CLOSED PID {pid}\n".encode()
        check()
        return dict(mode=mode,server_pid=pid,client_pid=client_pid,port=port,server_rc=rc,client_rc=0,result=res)
    finally:probe.terminate(server)
def inside(binary,client,lab,outer,receipt,protoc):
    assert os.getpid()==1
    iso,ref,probe=ref_modules()
    isolation,check=iso.activate(outer);isolation["pid_namespace_init"]=1
    assert binary.stat().st_size==ref.BIN_SIZE and ref.h(binary)==ref.BIN_SHA
    try:
        avail=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,set(avail[:2]))
    except (OSError,AttributeError):pass
    base=receipt.parent
    metadata=ref.ref_metadata(binary,base/"metadata")
    env=iso.isolated_env(base/"metadata-rpc")
    help_result=subprocess.run([str(binary),"--help"],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=15)
    assert b"--rpclisten" in help_result.stdout and b"--rpcmaxclients" in help_result.stdout and not help_result.stderr
    vectors=json.loads((D/"REQUESTS.json").read_text())["vectors"]
    ref_case=rust_case(ref,iso,base,binary,client,check,vectors,protoc)
    bp=[blood_case(probe,iso,base,lab,client,check,m,vectors,protoc) for m in ["blood","blood-dag","blood-subnetwork"]]
    check();isolation["isolation_reverified_after_children"]=True
    try:
        comp=compare_results(ref_case["replies"],bp[0]["result"])
    except Exception:
        (D/"UNCOMPARED-PUBLIC-REPLIES.json").write_text(json.dumps(dict(isolation=isolation,reference=ref_case,blood_cases=bp),indent=2)+"\n")
        raise
    # Receipt stores actual independent responses and failure differences.
    result=dict(scope="actual isolated official Rusty Kaspa RPC server ↔ native fixed-read Blood client; same Blood client ↔ prior native Blood RPC lab; no official Rust client binary or live chain",
                isolation=isolation,reference_metadata=metadata,reference_sha256=ref.BIN_SHA,reference=ref_case,blood_cases=bp,comparison=comp,
                blood_client_sha256=sha(client),blood_server_sha256=sha(lab))
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print("Reference and Blood live core genesis comparison passed; count/DAG/verbose/API differences explicitly recorded",flush=True)
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--blood",type=Path);a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--reference-zip",type=Path);a.add_argument("--native",action="store_true")
    a.add_argument("--write-fixtures",action="store_true");a.add_argument("--check-only",action="store_true")
    a.add_argument("--receipt",type=Path);a.add_argument("--inside",nargs=6)
    args=a.parse_args()
    if args.inside:
        b,c,l,o,r,p=args.inside;inside(Path(b),Path(c),Path(l),o,Path(r),p);return
    if not args.blood:a.error("--blood required")
    if args.native and (not args.reference_zip or not args.receipt):a.error("--native requires --reference-zip and --receipt")
    l,dv,cp,paths,oracle=source_verify(args.write_fixtures)
    proto=str(Path(args.protoc).resolve(strict=True))
    text,m=fixtures(l,dv,cp,oracle,proto)
    for n,s in (("app/vectors.blood",text),("REQUESTS.json",m)):
        f=D/n
        if args.write_fixtures:f.write_text(s)
        else:assert f.read_text()==s,n
    print("14 exact pinned read-only request vectors; no external peers or unsafe RPC",flush=True)
    compiler=str(args.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="rust-reference-rpc-") as tmp:
        base=Path(tmp);root=base/"ws";root.mkdir();stage(root,l,dv,cp,paths)
        cmd=[compiler,"--db",str(base/"db")]
        tasks=[["check","refclient"],["lint","refclient"]]
        if not args.check_only:tasks.append(["test","refclient","--engine","vm"])
        if args.native:tasks.append(["test","refclient","--engine","native"])
        for task in tasks:subprocess.run(cmd+task,cwd=root,env=env,check=True,timeout=480)
        if not args.native:return
        release=verify_release(args.reference_zip)
        _,ref,_=ref_modules()
        exe=base/"kaspad";ref.extract(args.reference_zip,exe)
        client=base/"blood-reference-client";lab=base/"blood-rpc-lab"
        subprocess.run(cmd+["build","kaspa.rpc_ref.main","-o",str(client)],cwd=root,env=env,check=True,timeout=480)
        subprocess.run(cmd+["build","kaspa.rpc_lab.main","-o",str(lab)],cwd=root,env=env,check=True,timeout=480)
        rc=base/"comparison.json";outer=os.readlink("/proc/self/ns/net")
        subprocess.run(["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",
                        sys.executable,str(Path(__file__).resolve()),"--inside",str(exe),str(client),str(lab),outer,str(rc),proto],
                        env=env,check=True,timeout=120)
        rec=json.loads(rc.read_text());rec["release_availability"]=release;rec["compiler"]=subprocess.check_output([compiler,"--version"],env=env,text=True).strip()
        args.receipt.write_text(json.dumps(rec,indent=2)+"\n")
if __name__=="__main__":main()
