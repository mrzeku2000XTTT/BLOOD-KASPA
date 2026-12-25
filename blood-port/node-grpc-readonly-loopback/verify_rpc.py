#!/usr/bin/env python3
"""Offline pinned-schema verification and isolated local-only native RPC service test."""
import argparse,hashlib,importlib.util,json,os,re,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent
UPSTREAM=PORT.parent
SCHEMA=UPSTREAM/"rpc/grpc/core/proto"
DRIVER=PORT/"peer-block-delivery-driver"
PREV=PORT/"peer-sync-checkpoint"
GRPC=PORT/"peer-grpc-transport"
PROBE=PORT/"peer-grpc-independent-loopback"
REFERENCE=PORT/"peer-rust-reference-loopback"
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p)
    m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source_verify(write=False):
    paths=[SCHEMA/"messages.proto",SCHEMA/"rpc.proto",UPSTREAM/"rpc/grpc/core/src/convert/message.rs",
           UPSTREAM/"rpc/grpc/core/src/convert/header.rs",UPSTREAM/"rpc/grpc/core/src/convert/block.rs",
           UPSTREAM/"rpc/grpc/core/src/convert/tx.rs",UPSTREAM/"rpc/core/src/model/hex_cnv.rs",
           UPSTREAM/"rpc/core/src/api/ops.rs",UPSTREAM/"rpc/service/src/service.rs",
           UPSTREAM/"consensus/core/src/network.rs",DRIVER/"verify_delivery.py",DRIVER/"SOURCE-SHA256.txt",
           DRIVER/"PACKAGE-SHA256.txt",DRIVER/"driver/driver.blood",DRIVER/"driver/package.blood",
           DRIVER/"driver/vectors.blood",DRIVER/"FIXTURES.json",GRPC/"verify_grpc.py",GRPC/"GIT-BLOBS.txt",
           GRPC/"SNAPSHOTS.sha256",GRPC/"workspace.blood",PROBE/"verify_independent.py",REFERENCE/"isolation.py"]
    lines="".join(f"{sha(p)}  {os.path.relpath(p,D)}\n" for p in sorted(paths))
    f=D/"SOURCE-SHA256.txt"
    if write:f.write_text(lines)
    else:assert f.read_text()==lines
    for row in (DRIVER/"PACKAGE-SHA256.txt").read_text().splitlines():
        digest,rel=row.split("  ");assert sha(DRIVER/rel)==digest,rel
    dv=load("delivery_verify",DRIVER/"verify_delivery.py")
    p,prev,oracle=dv.verify_source()
    load("grpc_verify",GRPC/"verify_grpc.py").file_manifest()
    print(len(paths),"new exact source fingerprints + prior delivery and official runtime checks",flush=True)
    return dv,p,prev,oracle
def fixtures(dv,p,oracle,protoc):
    # Check the earlier source entirely, then select its archived 1-tx specimen.
    vt,vm=dv.fixtures(p,oracle,protoc)
    assert vt==(DRIVER/"driver/vectors.blood").read_text()
    assert vm==(DRIVER/"FIXTURES.json").read_text()
    arch=json.loads(vm)["public"][2]
    def import_array(name):
        match=re.search(rf"priv fn {name}\(\)->(?:Vec<u8>|\[u8;32\]) \{{ (\[.*?\]) \}}",vt)
        assert match,name
        return bytes(json.loads(match.group(1)))
    g,root,gh,commit,ts,bits,nonce=oracle.genesis_sources()
    assert oracle.b2(oracle.header_pre(root,commit,ts,bits,nonce),b"BlockHash")==gh
    assert oracle.b2(oracle.pre(g),b"TransactionHash")==root
    c=json.loads((PREV/"fixtures/genesis-capture.json").read_text())
    frames={(x["field"],x["route"]):bytes.fromhex(x["wire_hex"]) for x in c["frames"]}
    def pack(kind,txt):
        return subprocess.check_output([protoc,f"-I{SCHEMA}",f"--encode=protowire.{kind}","messages.proto"],input=txt.encode("ascii"))
    def req(txt,id=0):return pack("KaspadRequest",f"id:{id} {txt}")
    def res(txt,id=0):return pack("KaspadResponse",f"id:{id} {txt}")
    v="Blood 0.10 genesis-only lab"
    genesis=gh.hex();z=bytes(32).hex()
    header=f'hashMerkleRoot:"{root.hex()}" acceptedIdMerkleRoot:"{z}" utxoCommitment:"{commit.hex()}" timestamp:{ts} bits:{bits} nonce:{nonce} blueWork:"0" pruningPoint:"{z}" hash:"{genesis}"'
    coinbase=f'subnetworkId:"{g["subnetworkId"]}" payload:"{g["payload"]}"'
    pairs=[]
    def pair(name,request,response,id=0):
        pairs.append(dict(name=name,request=req(request,id).hex(),response=res(response,id).hex(),id=id))
    pair("ping","pingRequest {}","pingResponse {}")
    pair("network","getCurrentNetworkRequest {}",'getCurrentNetworkResponse {currentNetwork:"testnet"}',1)
    pair("info","getInfoRequest {}",f'getInfoResponse {{serverVersion:"{v}" hasMessageId:true}}',2)
    pair("server_info","getServerInfoRequest {}",f'getServerInfoResponse {{serverVersion:"{v}" networkId:"testnet-10"}}',3)
    pair("sync_status","getSyncStatusRequest {}","getSyncStatusResponse {isSynced:false}",4)
    pair("count","getBlockCountRequest {}","getBlockCountResponse {blockCount:1 headerCount:1}",5)
    pair("sink","GetSinkRequest {}",f'GetSinkResponse {{sink:"{genesis}"}}',6)
    pair("sink_score","getSinkBlueScoreRequest {}","getSinkBlueScoreResponse {}",7)
    pair("genesis_header",f'getBlockRequest {{hash:"{genesis}"}}', "getBlockResponse {block {header {"+header+"}}}",8)
    pair("genesis_coinbase",f'getBlockRequest {{hash:"{genesis}" includeTransactions:true}}', "getBlockResponse {block {header {"+header+"} transactions {"+coinbase+"}}}",9)
    pair("unknown_block",f'getBlockRequest {{hash:"{z}"}}','getBlockResponse {error {message:"No authenticated local block"}}',10)
    pair("unadmitted_archived_block",f'getBlockRequest {{hash:"{arch["id"]}" includeTransactions:true}}','getBlockResponse {error {message:"Block is unadmitted archive evidence; authenticated context missing"}}',2**64-1)
    deny_names=["submitTransactionRequest {}","submitBlockRequest {}","getBlockTemplateRequest {}",
                "shutdownRequest {}","getUtxosByAddressesRequest {}","getBalanceByAddressRequest {}",
                "getBlockDagInfoRequest {}","notifyBlockAddedRequest {}","getFeeEstimateRequest {}"]
    denied=[req(n,1) for n in deny_names]
    ping=bytes.fromhex(pairs[0]["request"])
    malformed=[b"",b"\xff",ping+ping,b"\xa8\x06\x01\xa8\x06\x02"+ping,
               req('getBlockRequest {hash:"abc"}',1),req("getBlockRequest {}",1),
               req(f'getBlockRequest {{hash:"{genesis.upper()}"}}',1),
               b"\xa8\x06\x80\x00"+ping,bytes([0x82,0x44,1,0]), # truncated/invalid unsupported? exact malformed replaced below
               bytes.fromhex(pairs[1]["request"])+b"\x00"]
    # Nonempty Ping nested message is malformed; derive canonical field key.
    # Ping request is two-byte field key then zero length.
    assert ping[-1]==0
    malformed[8]=ping[:-1]+b"\x01\x00"
    lines=["// Independent protoc RPC envelope fixtures and checked archive evidence.","namespace kaspa.rpc_lab",""]
    def add(n,b,k="Vec<u8>"):lines.append(f"priv fn {n}()->{k} {{ {list(b)} }}")
    lines.append("priv fn actual_capture()->kaspa.checkpoint.Capture { kaspa.checkpoint.Capture {"+", ".join(f"{n}:{list(frames[k])}" for n,k in [("locator",(54,0)),("done",(43,0)),("block",(13,23)),("body",(57,24))])+"} }")
    add("archive_header",import_array("header_2"));add("archive_id",import_array("id_2"),"[u8;32]")
    add("archive_response",import_array("small_alone_response"))
    lines.append(f"priv fn archive_time()->u64 {{ {arch['observation_ms']} }}")
    lines.append("struct Vector {request:Vec<u8>,response:Vec<u8>}")
    lines.append("priv fn rpc_pairs()->Vec<Vector> { ["+", ".join("Vector {request:"+str(list(bytes.fromhex(r["request"])))+",response:"+str(list(bytes.fromhex(r["response"])))+"}" for r in pairs)+"] }")
    add("ping_request",ping);add("ping_response",bytes.fromhex(pairs[0]["response"]))
    add("unsupported_request",denied[0]);add("malformed_request",malformed[3])
    lines.append("priv fn denied_requests()->Vec<Vec<u8>> { "+str([list(b) for b in denied])+" }")
    lines.append("priv fn malformed_requests()->Vec<Vec<u8>> { "+str([list(b) for b in malformed])+" }")
    manifest=dict(scope="pinned official RPC protobuf shape, local verified genesis; no official node API implementation claim",network="testnet-10",
                  genesis_hash=genesis,genesis_merkle=root.hex(),genesis_utxo_commitment=commit.hex(),
                  blocked_archive_id=arch["id"],pairs=pairs,denied_request_fields=deny_names,denied=[b.hex() for b in denied],
                  malformed=[b.hex() for b in malformed],source_version="Rusty Kaspa v2.3.0",service_path="/protowire.RPC/MessageStream")
    return "\n".join(lines)+"\n",json.dumps(manifest,indent=2)+"\n"
def stage(root,dv,p,paths):
    dv.stage(root,p,paths)
    # Keep previous production driver only, not its generated test functions.
    for f in (root/"driver").glob("*.blood"):
        if f.name not in ("package.blood","driver.blood"):f.unlink()
    ws=root/"workspace.blood"
    members=json.loads(ws.read_text().split("members: ",1)[1].split(", toolchain:",1)[0])
    shutil.copytree(GRPC/"pkg",root/"pkg",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    shutil.copyfile(GRPC/"LICENSE",root/"LICENSE")
    shutil.copytree(D/"app",root/"app",ignore=shutil.ignore_patterns(".blood","__pycache__"))
    members+=["app","pkg/grpc","pkg/http","pkg/proto","pkg/schedule","pkg/tls","pkg/tls/io","pkg/verify"]
    ws.write_text("Workspace { members: "+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
def grpc_frame(data):return b"\x00"+struct.pack(">I",len(data))+data
def curl_case(binary,probe,env,base,name,request,expected,status):
    server=None
    try:
        server=subprocess.Popen([str(binary),"server"],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,env=env)
        port,pid,rest=probe.ready(server)
        src=base/(name+".request");out=base/(name+".response");header=base/(name+".headers")
        src.write_bytes(request)
        curl="/usr/bin/curl"
        args=[curl,"--silent","--show-error","--http2-prior-knowledge","--noproxy","*","--max-time","6",
              "--request","POST","--header","content-type: application/grpc","--header","te: trailers",
              "--data-binary","@"+str(src),"--dump-header",str(header),"--output",str(out),
              f"http://127.0.0.1:{port}/protowire.RPC/MessageStream"]
        client=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        co,ce,rc=probe.checked_output(client,10)
        assert client.pid!=pid and rc==0 and not co and not ce,(rc,co,ce)
        h=header.read_bytes();body=out.read_bytes()
        assert h.startswith(b"HTTP/2 200") and re.search(rb"(?im)^grpc-status:\s*"+str(status).encode()+rb"\r?$",h),h
        assert body==expected,(len(body),len(expected),h)
        so,se,src_rc=probe.checked_output(server,10)
        assert src_rc==0 and not se and rest+so==f"SERVER CLOSED PID {pid}\n".encode(),(src_rc,so,se)
        return dict(mode=name,server_pid=pid,client_pid=client.pid,port=port,server_rc=src_rc,client_rc=rc,http2=True,grpc_status=status,
                    reply_bytes=len(body),reply_sha256=hashlib.sha256(body).hexdigest(),independent_protoc_byte_match=True)
    finally:probe.terminate(server)
def isolated(binary,outer,receipt):
    assert os.getpid()==1,"fresh PID namespace required"
    iso=load("network_isolation",REFERENCE/"isolation.py")
    isolation,check=iso.activate(outer);isolation["pid_namespace_init"]=os.getpid()
    probe=load("independent_probe",PROBE/"verify_independent.py")
    base=receipt.parent
    env=iso.isolated_env(base/"fresh-home")
    malformed=subprocess.run([str(binary),"client","127.0.0.1","valid"],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
    assert malformed.returncode==3 and not malformed.stdout and not malformed.stderr
    rows=[]
    for mode in ["valid","unsupported","malformed","wrong-path","oversize","budget","idle"]:
        check();rows.append(probe.run_case(binary,mode,env))
    manifest=json.loads((D/"FIXTURES.json").read_text())
    req=b"".join(grpc_frame(bytes.fromhex(v["request"])) for v in manifest["pairs"])
    ans=b"".join(grpc_frame(bytes.fromhex(v["response"])) for v in manifest["pairs"])
    check()
    curl_version=subprocess.check_output(["/usr/bin/curl","--version"],text=True,env=env).splitlines()
    assert "HTTP2" in curl_version[-1]
    independent=[curl_case(binary,probe,env,base,"curl-valid",req,ans,0),
                 curl_case(binary,probe,env,base,"curl-unsupported",grpc_frame(bytes.fromhex(manifest["denied"][0])),b"",12)]
    check();isolation["isolation_reverified_after_children"]=True
    result=dict(scope="isolated local-only independent native Blood RPC processes plus independent curl HTTP/2/gRPC framing client",
                isolation=isolation,native_cases=rows,independent_curl_cases=independent,independent_curl_version=curl_version[0],
                native_cli_bad_destination_rc=malformed.returncode,exe_sha256=sha(binary),exe_bytes=binary.stat().st_size,
                supported_schema_reply_vectors=len(manifest["pairs"]),read_only_methods=9)
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print("7/7 separate native scenarios; independent curl 2/2; no external interface",flush=True)
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--blood",type=Path);a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--native",action="store_true");a.add_argument("--write-fixtures",action="store_true")
    a.add_argument("--check-only",action="store_true");a.add_argument("--receipt",type=Path);a.add_argument("--inner",nargs=3)
    args=a.parse_args()
    if args.inner:
        binary,outer,receipt=args.inner;isolated(Path(binary),outer,Path(receipt));return
    if not args.blood:a.error("--blood required")
    if args.receipt and not args.native:a.error("--receipt requires --native")
    dv,p,paths,oracle=source_verify(args.write_fixtures)
    text,m=fixtures(dv,p,oracle,str(Path(args.protoc).resolve(strict=True)))
    for n,s in (("app/vectors.blood",text),("FIXTURES.json",m)):
        f=D/n
        if args.write_fixtures:f.write_text(s)
        else:assert f.read_text()==s,n
    print("12 exact independent protoc replies, 9 denied methods, 10 malformed controls",flush=True)
    compiler=str(args.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="kaspa-local-rpc-") as tmp:
        scratch=Path(tmp);root=scratch/"ws";root.mkdir();stage(root,dv,p,paths)
        cmd=[compiler,"--db",str(scratch/"db")]
        for task in [["check","app"],["lint","app"]]:subprocess.run(cmd+task,cwd=root,env=env,check=True,timeout=480)
        if args.check_only:return
        subprocess.run(cmd+["test","app","--engine","vm","-k","pure"],cwd=root,env=env,check=True,timeout=480)
        if not args.native:return
        subprocess.run(cmd+["test","app","--engine","native"],cwd=root,env=env,check=True,timeout=480)
        exe=scratch/"blood-rpc-lab"
        subprocess.run(cmd+["build","kaspa.rpc_lab.main","-o",str(exe)],cwd=root,env=env,check=True,timeout=480)
        r=scratch/"isolated-receipt.json"
        outer=os.readlink("/proc/self/ns/net")
        subprocess.run(["unshare","--user","--map-root-user","--net","--pid","--fork","--kill-child=KILL",
                        sys.executable,str(Path(__file__).resolve()),"--inner",str(exe),outer,str(r)],
                        env=env,check=True,timeout=120)
        data=json.loads(r.read_text());data["compiler"]=subprocess.check_output([compiler,"--version"],env=env,text=True).strip()
        if args.receipt:args.receipt.write_text(json.dumps(data,indent=2)+"\n")
if __name__=="__main__":main()
