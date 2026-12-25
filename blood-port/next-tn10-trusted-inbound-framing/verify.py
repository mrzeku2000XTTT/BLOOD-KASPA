"""Read-only source staging, exact byte verification, actual VM/native tests."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile
D=Path(__file__).resolve().parent
a=argparse.ArgumentParser()
a.add_argument("--blood",type=Path,required=True);a.add_argument("--upstream",type=Path,required=True)
a.add_argument("--stage",type=Path);a.add_argument("--receipt",type=Path)
a.add_argument("--verify-vectors",action="store_true")
args=a.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
if args.verify_vectors:subprocess.run([sys.executable,str(D/"vectors.py"),str(args.upstream),"--verify"],check=True)
names=["peer-ibd-session/deps/block-transport/body","peer-ibd-session/deps/block-transport/deps/transaction-codec","peer-ibd-session/deps/block-transport/deps/merkle","peer-ibd-session/deps/block-transport/deps/peer-header/transport","peer-ibd-session/deps/block-transport/deps/peer-header/deps/header-parser","peer-message-stream/stream","peer-message-stream/deps/peer-handshake","peer-message-stream/deps/p2p-codec","peer-message-stream/deps/grpc-record","pruning-trusted-data-transport"]
def run(stage):
    paths=[];pins={}
    for name in names:
        dst=stage/name;dst.mkdir(parents=True);paths.append(name)
        for file in sorted((D.parent/name).glob("*.blood")):
            if "test" in file.name or "fixture" in file.name or "vector" in file.name:continue
            shutil.copyfile(file,dst/file.name)
            assert (dst/file.name).read_bytes()==file.read_bytes()
            pins[name+"/"+file.name]=sha(file.read_bytes())
    old=D.parent/"peer-ibd-session/deps/block-transport"
    original=D.parent/"peer-block-body-transport"
    for file in sorted(old.rglob("*.blood")):
        assert file.read_bytes()==(original/file.relative_to(old)).read_bytes()
    dest=stage/"adapter";dest.mkdir()
    for f in D.glob("*.blood"):shutil.copyfile(f,dest/f.name);pins["adapter/"+f.name]=sha(f.read_bytes())
    paths.append("adapter")
    (stage/"workspace.blood").write_text("Workspace { members: "+json.dumps(paths)+" }\n")
    tmp=stage/"tmp";tmp.mkdir()
    env=dict(os.environ,TMPDIR=str(tmp),BLOOD_PKG_CACHE=str(stage/"pkg-cache"),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0")
    cmd=[str(args.blood.resolve(strict=True)),"--db",str(stage/"db")]
    results=[]
    for op in ([ "check","adapter"],["lint","adapter"],["test","adapter","--engine","vm","-k","pure","--timeout","180"],["test","adapter","--engine","native","--release","--timeout","180"]):
        z=subprocess.run(cmd+op,cwd=stage,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
        print(z.stdout,flush=True)
        results.append({"command":op,"returncode":z.returncode,"output":z.stdout})
        if args.receipt:args.receipt.write_text(json.dumps({"scope":"Local offline structural wire tests only, no authenticated proof/authority or new network operations.","compiler_sha256":sha(args.blood.read_bytes()),"vectors_sha256":sha((D/"VECTORS.json").read_bytes()),"staged_sources":pins,"results":results},indent=2)+"\n")
        assert z.returncode==0,op
if args.stage:
    args.stage.mkdir();run(args.stage)
else:
    with tempfile.TemporaryDirectory(prefix="trusted-inbound-",dir="/tmp") as td:run(Path(td))
