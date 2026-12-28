"""Restore PR119 source-only staging from its two known-clean public Git revisions.
Do not point at a live node's data directory. The public trees are read only.
No network, compile, fixture generation, wallet, current-state or remote writes.
"""
import argparse, hashlib, json, shutil, subprocess, sys
from pathlib import Path

BLOOD_HEAD = "bda343b8aff0240ca8945ed540eaceb6bd1d2868"
RUST_HEAD = "2607c4629fe3eddad4e957247c6955358fc96e04"
BLOOD_TREE = "11b76408e4270ee4932ac0f50c3d2cb58a2f377b"
RUST_TREE = "ab3f0731a24c9712ed8379467c69186957a59707"

def git(root, *args):
    return subprocess.run(["git","-C",str(root),*args],check=True,capture_output=True).stdout

def verify(root, head, tree):
    assert git(root,"rev-parse","HEAD","HEAD^{tree}").decode().splitlines()==[head,tree]
    assert not git(root,"status","--short","--untracked-files=no")
    return set(git(root,"ls-files","-z").decode().strip("\0").split("\0"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def compare(stage, manifest, count, expected):
    assert sha(manifest)==expected
    rows = {n:h for h,n in (row.split("  ",1) for row in manifest.read_text().splitlines())}
    got = {str(f.relative_to(stage)):sha(f) for f in stage.rglob("*") if f.is_file()}
    assert len(rows)==len(got)==count and got==rows
    return {"files":count,"manifest_sha256":expected,"exact": True}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--blood",type=Path,required=True)
    ap.add_argument("--rust",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    b,r,o=map(Path.resolve,(a.blood,a.rust,a.out))
    assert all(o!=p and p not in o.parents for p in (b,r))
    u,v=verify(b,BLOOD_HEAD,BLOOD_TREE),verify(r,RUST_HEAD,RUST_TREE)
    assert len(u)==6428 and len(v)==1323 and len(u&v)==25
    assert {p for p in u&v if (b/p).read_bytes()!=(r/p).read_bytes()}=={".gitignore","README.md"}
    assert len(u|v)==7726
    assert sha(r/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz")=="b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
    o.mkdir(parents=True)
    h=o/"hydrated"
    h.mkdir()
    for p in sorted(u|v):
        src=(b if p in u else r)/p
        assert src.is_file() and not src.is_symlink(),p
        dst=h/p
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dst)
    lab=h/"blood-port/archive-ordinary-native-peer"
    result={"blood":BLOOD_HEAD,"rust":RUST_HEAD,"files_hydrated":len(u|v)}
    for k,count,expected,args in [
        ("peer",385,"b67b44055976a2d5080ae3ffb142a49ae159015c357b92a8c26b53a76fed4cb4",["--peer"]),
        ("receiver",390,"518efecee52a8535e5a6d2b1ef3791e542989e4a178f478c6a68be50b2f02ca1",[])
    ]:
        subprocess.run([sys.executable,"-B",str(lab/"stage.py"),"--repo",str(h),"--stage",str(o/(k+"-sources")),"--net",str(o/(k+"-net")),"--smt",str(o/(k+"-smt")),*args],check=True)
        result[k]=compare(o/(k+"-sources"),lab/(k.upper()+"-STAGED-SHA256.txt"),count,expected)
    verify(b,BLOOD_HEAD,BLOOD_TREE)
    verify(r,RUST_HEAD,RUST_TREE)
    result["scope"]="source-only, no native or network test"
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
