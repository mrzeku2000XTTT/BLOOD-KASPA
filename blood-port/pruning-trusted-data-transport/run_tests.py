"""Offline harness: compose exact prior decoder snapshots in temp workspace."""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys,tempfile
def main():
    exe=str(Path(sys.argv[1]).resolve())
    engine=sys.argv[2] if len(sys.argv)>2 else "vm"
    if engine not in ("vm","native"):raise SystemExit("vm or native")
    here=Path(__file__).resolve().parent
    names=["peer-ibd-session/deps/block-transport/body","peer-ibd-session/deps/block-transport/deps/transaction-codec","peer-ibd-session/deps/block-transport/deps/merkle","peer-ibd-session/deps/block-transport/deps/peer-header/transport","peer-ibd-session/deps/block-transport/deps/peer-header/deps/header-parser","peer-message-stream/stream","peer-message-stream/deps/peer-handshake","peer-message-stream/deps/p2p-codec","peer-message-stream/deps/grpc-record"]
    with tempfile.TemporaryDirectory(prefix="blood-pruning-trusted-",dir=os.environ.get("TMPDIR") or here.parent.parent.parent) as folder:
        dst=Path(folder)
        child=dst/"tmp";child.mkdir()
        env=dict(os.environ,TMPDIR=str(child),BLOOD_PKG_CACHE=str(dst/"pkg-cache"),BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0")
        paths=[]
        for name in names:
            p=dst/name;p.mkdir(parents=True);paths.append(name)
            for file in sorted((here.parent/name).glob("*.blood")):
                if file.name.endswith("_tests.blood") or file.name=="protoc_fixtures.blood":continue
                shutil.copyfile(file,p/file.name)
                assert (p/file.name).read_bytes()==file.read_bytes()
                print(name+"/"+file.name+" sha256="+hashlib.sha256(file.read_bytes()).hexdigest(),flush=True)
        old=here.parent/"peer-ibd-session/deps/block-transport"
        original=here.parent/"peer-block-body-transport"
        for file in sorted(old.rglob("*.blood")):
            assert file.read_bytes()==(original/file.relative_to(old)).read_bytes()
        adapter=dst/"adapter";adapter.mkdir()
        for file in sorted(here.glob("*.blood")):shutil.copyfile(file,adapter/file.name)
        paths.append("adapter")
        (dst/"workspace.blood").write_text("Workspace { members: ["+",".join(f'"{p}"' for p in paths)+"] }\n")
        subprocess.run([exe,"check"],cwd=dst,env=env,check=True)
        test=[exe,"test","adapter","--engine",engine,"--timeout","120"]
        if engine=="vm":test+=["-k","pure"]
        else:test+=["--show-output"]
        subprocess.run(test,cwd=dst,env=env,check=True)
        subprocess.run([exe,"lint","adapter"],cwd=dst,env=env,check=True)
if __name__=="__main__":main()
