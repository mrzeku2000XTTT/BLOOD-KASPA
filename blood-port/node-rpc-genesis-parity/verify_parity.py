#!/usr/bin/env python3
"""Measured genesis-only RPC corrections, independent actual reference/protoc vectors."""
import argparse,hashlib,importlib.util,json,os,re,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent;ROOT=PORT.parent
REF=PORT/"node-rpc-rust-reference"
LAB=PORT/"node-grpc-readonly-loopback"
ISO=PORT/"peer-rust-reference-loopback/isolation.py"
PROBE=PORT/"peer-grpc-independent-loopback/verify_independent.py"
SCHEMA=ROOT/"rpc/grpc/core/proto"
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def provenance(write=False):
    paths=[REF/"verify_reference_rpc.py",REF/"PACKAGE-SHA256.txt",REF/"REQUESTS.json",REF/"VERIFICATION.json",
           LAB/"PACKAGE-SHA256.txt",LAB/"app/protocol.blood",LAB/"app/package.blood",LAB/"FIXTURES.json",
           ROOT/"consensus/core/src/config/constants.rs",ROOT/"consensus/src/consensus/mod.rs",
           ROOT/"rpc/service/src/service.rs",ROOT/"rpc/service/src/converter/consensus.rs",
           ROOT/"rpc/grpc/core/src/convert/message.rs",ROOT/"rpc/grpc/core/proto/messages.proto",ROOT/"rpc/grpc/core/proto/rpc.proto",
           PORT/"genesis-bootstrap/bootstrap.blood",PORT/"core-workspace/pow/target.blood"]
    lines="".join(f"{sha(p)}  {os.path.relpath(p,D)}\n" for p in sorted(paths))
    f=D/"SOURCE-SHA256.txt"
    if write:f.write_text(lines)
    else:assert f.read_text()==lines
    for loc in (REF,LAB):
        for line in (loc/"PACKAGE-SHA256.txt").read_text().splitlines():
            digest,rel=line.split("  ");assert sha(loc/rel)==digest,rel
    r=load("rpc_reference_source",REF/"verify_reference_rpc.py")
    l,dv,cp,base,oracle=r.source_verify()
    print("17 new exact parity fingerprints and inherited source receipts checked",flush=True)
    return r,l,dv,cp,base,oracle
def vectors(r,l,dv,cp,oracle,protoc):
    # Verify earlier independent oracle and actual reference receipt, not just
    # compare against our own prior code. Recompute expected new values.
    rt,rm=r.fixtures(l,dv,cp,oracle,protoc)
    assert rt==(REF/"app/vectors.blood").read_text() and rm==(REF/"REQUESTS.json").read_text()
    lt,lm=l.fixtures(dv,cp,oracle,protoc)
    assert lt==(LAB/"app/vectors.blood").read_text() and lm==(LAB/"FIXTURES.json").read_text()
    cap=json.loads((REF/"VERIFICATION.json").read_text())
    assert cap["isolation"]["interfaces"]==["lo"] and cap["isolation"]["isolation_reverified_after_children"]
    assert cap["reference"]["client_rc"]==cap["reference"]["reference_shutdown_rc"]==0
    assert cap["comparison"]["reference_counts"]==dict(block_count=0,header_count=0,scope="DAA estimator")
    g,root,gh,commit,ts,bits,nonce=oracle.genesis_sources()
    target=(bits&0x7fffff)<<(8*((bits>>24)-3))
    max_target=float(re.search(r"MAX_DIFFICULTY_TARGET_AS_F64: f64 = ([0-9.e+]+)",(ROOT/"consensus/core/src/config/constants.rs").read_text())[1])
    diff=max_target/float(target)
    dag=f'networkName:"kaspa-testnet-10" tipHashes:"{gh.hex()}" difficulty:{diff!r} pastMedianTime:{ts} virtualParentHashes:"{gh.hex()}" pruningPointHash:"{gh.hex()}" sink:"{gh.hex()}"'
    def pack(kind,text):
        return subprocess.check_output([protoc,f"-I{SCHEMA}",f"--encode=protowire.{kind}","messages.proto"],input=text.encode("ascii"))
    def req(txt):return pack("KaspadRequest",txt)
    def res(txt):return pack("KaspadResponse",txt)
    expected_new={"count":res("id:5 getBlockCountResponse {}"),"dag_info":res("id:11 getBlockDagInfoResponse {"+dag+"}"),
                  "subnetwork_unimplemented":res('id:12 getSubnetworkResponse {error {message:"Not implemented"}}')}
    for name,b in expected_new.items():
        rec=cap["reference"]["replies"][name]
        assert bytes.fromhex(rec["wire_hex"])==b and hashlib.sha256(b).hexdigest()==rec["wire_sha256"]
    prior={v["name"]:bytes.fromhex(v["response"]) for v in json.loads(lm)["pairs"]}
    received={k:bytes.fromhex(v["wire_hex"]) for k,v in cap["blood_cases"][0]["result"].items()}
    assert prior==received
    out=[]
    for row in json.loads(rm)["vectors"]:
        name=row["name"];b=expected_new[name] if name in expected_new else prior[name]
        out.append(dict(name=name,id=row["id"],request=row["request"],response=b.hex(),reference_exact=name in expected_new))
    bad=[req('id:1 getSubnetworkRequest {subnetworkId:"abc"}'),
         req('id:1 getSubnetworkRequest {}'),req('id:1 getSubnetworkRequest {subnetworkId:"'+'FF'*20+'"}')]
    # Make nonempty Count/DAG payloads where actual empty schema must reject.
    for method in ("getBlockCountRequest {}","getBlockDagInfoRequest {}"):
        empty=req(method);assert empty[-1]==0;bad.append(empty[:-1]+b"\x01\x00")
    denied=[bytes.fromhex(x) for x in json.loads(lm)["denied"] if x not in [json.loads(lm)["denied"][6]]]
    lines=["// Independent actual Rust response/protoc parity fixtures.","namespace kaspa.rpc_parity",""]
    # Prior fixture functions exact only after generation checked above.
    for name in ("actual_capture","archive_header","archive_id","archive_response","archive_time"):
        line=next(x for x in lt.splitlines() if x.startswith("priv fn "+name+"("))
        lines.append(line)
    def add(name,b):lines.append(f"priv fn {name}()->Vec<u8> {{ {list(b)} }}")
    lines.append("struct Pair {request:Vec<u8>,response:Vec<u8>}")
    lines.append("priv fn pairs()->Vec<Pair> { ["+", ".join("Pair {request:"+str(list(bytes.fromhex(x["request"])))+",response:"+str(list(bytes.fromhex(x["response"])))+"}" for x in out)+"] }")
    add("max_count_request",req("id:18446744073709551615 getBlockCountRequest {}"))
    add("max_count_response",res("id:18446744073709551615 getBlockCountResponse {}"))
    lines.append("priv fn invalid_requests()->Vec<Vec<u8>> { "+str([list(b) for b in bad])+" }")
    lines.append("priv fn denied_requests()->Vec<Vec<u8>> { "+str([list(b) for b in denied])+" }")
    result=dict(scope="3 exact actual Rust genesis response matches; 11 prior verified Blood replies unchanged; no general API or sync",
                actual_reference_receipt_sha256=sha(REF/"VERIFICATION.json"),difficulty=diff,difficulty_le_hex=struct.pack("<d",diff).hex(),
                pairs=out,denied=[b.hex() for b in denied],invalid=[b.hex() for b in bad])
    return "\n".join(lines)+"\n",json.dumps(result,indent=2)+"\n"
def stage(root,l,dv,cp,base):
    l.stage(root,dv,cp,base)
    # Use prior protocol source byte-identically, pure capability reduction only.
    previous=root/"app"
    for f in previous.glob("*.blood"):
        if f.name not in ("package.blood","protocol.blood"):f.unlink()
    (previous/"package.blood").write_text('''Package {
 name:"kaspa_node_grpc_readonly_loopback"
 src:"."
 caps:[]
 deps:[Dep {name:"kaspa_peer_block_delivery_driver"},Dep {name:"kaspa_peer_sync_checkpoint"},
       Dep {name:"kaspa_peer_message_stream"},Dep {name:"kaspa_peer_block_body_transport"},
       Dep {name:"kaspa_block_admission_queue"},Dep {name:"kaspa_genesis_bootstrap"},
       Dep {name:"kaspa_header_parser"},Dep {name:"blood_kaspa_tx_hash_lab"},
       Dep {name:"kaspa_coinbase_reward"}]
}
''')
    assert (previous/"protocol.blood").read_bytes()==(LAB/"app/protocol.blood").read_bytes()
    shutil.copytree(D/"app",root/"parity",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    ws=root/"workspace.blood";members=json.loads(ws.read_text().split("members: ",1)[1].split(", toolchain:",1)[0])
    ws.write_text("Workspace { members: "+json.dumps(sorted(set(members+["parity"])))+', toolchain: "0.0.22" }\n')
def inside(binary,outer,receipt):
    assert os.getpid()==1
    iso=load("parity_isolation",ISO);isolation,check=iso.activate(outer)
    isolation["pid_namespace_init"]=1
    probe=load("parity_probe",PROBE);l=load("parity_lab_harness",LAB/"verify_rpc.py")
    env=iso.isolated_env(receipt.parent/"home")
    m=json.loads((D/"FIXTURES.json").read_text())
    request=b"".join(l.grpc_frame(bytes.fromhex(v["request"])) for v in m["pairs"])
    answer=b"".join(l.grpc_frame(bytes.fromhex(v["response"])) for v in m["pairs"])
    check()
    rows=[l.curl_case(binary,probe,env,receipt.parent,"parity-read",request,answer,0),
          l.curl_case(binary,probe,env,receipt.parent,"parity-denied",l.grpc_frame(bytes.fromhex(m["denied"][0])),b"",12)]
    check();isolation["isolation_reverified_after_children"]=True
    receipt.write_text(json.dumps(dict(scope=m["scope"],isolation=isolation,
        native_executable_sha256=sha(binary),native_executable_bytes=binary.stat().st_size,curl_cases=rows,
        actual_reference_exact_replies=3,unchanged_prior_exact_replies=11),indent=2)+"\n")
    print("Actual native parity service independently returned 14 expected exact replies; forbidden method refused",flush=True)
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--blood",type=Path);a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--write-fixtures",action="store_true");a.add_argument("--native",action="store_true")
    a.add_argument("--check-only",action="store_true");a.add_argument("--receipt",type=Path);a.add_argument("--inside",nargs=3)
    x=a.parse_args()
    if x.inside:
        b,o,r=x.inside;inside(Path(b),o,Path(r));return
    if not x.blood:a.error("--blood required")
    if x.native and not x.receipt:a.error("--native requires --receipt")
    r,l,dv,cp,base,oracle=provenance(x.write_fixtures)
    text,m=vectors(r,l,dv,cp,oracle,str(Path(x.protoc).resolve(strict=True)))
    for name,s in (("app/vectors.blood",text),("FIXTURES.json",m)):
        f=D/name
        if x.write_fixtures:f.write_text(s)
        else:assert f.read_text()==s,name
    print("3 exact actual reference response vectors plus 11 earlier live-confirmed Blood replies",flush=True)
    compiler=str(x.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="rpc-genesis-parity-") as tmp:
        scratch=Path(tmp);ws=scratch/"ws";ws.mkdir();stage(ws,l,dv,cp,base)
        cmd=[compiler,"--db",str(scratch/"db")]
        tasks=[["check","parity"],["lint","parity"]]
        if not x.check_only:tasks.append(["test","parity","--engine","vm"])
        if x.native:tasks.append(["test","parity","--engine","native"])
        for task in tasks:subprocess.run(cmd+task,cwd=ws,env=env,check=True,timeout=480)
        if not x.native:return
        exe=scratch/"rpc-parity"
        subprocess.run(cmd+["build","kaspa.rpc_parity.main","-o",str(exe)],cwd=ws,env=env,check=True,timeout=480)
        receipt=scratch/"receipt.json";outer=os.readlink("/proc/self/ns/net")
        subprocess.run(["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",
                        sys.executable,str(Path(__file__).resolve()),"--inside",str(exe),outer,str(receipt)],
                        env=env,check=True,timeout=45)
        rec=json.loads(receipt.read_text());rec["compiler"]=subprocess.check_output([compiler,"--version"],env=env,text=True).strip()
        x.receipt.write_text(json.dumps(rec,indent=2)+"\n")
if __name__=="__main__":main()
