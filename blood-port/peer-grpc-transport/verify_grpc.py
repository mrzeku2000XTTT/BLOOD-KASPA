#!/usr/bin/env python3
"""Offline source provenance / native h2c local-only diagnostic verifier.

No fetches, no external host, no scripts from vendored sources are run.
"""
import argparse, hashlib, os, re, shutil, subprocess, tempfile
from pathlib import Path

D=Path(__file__).resolve().parent

def strip_tests(src):
    src=re.sub(r"\n    batches: \[.*?\n    \]","",src,flags=re.S)
    src=re.sub(r"\n    test_deps: \[.*?\n    \]","",src,flags=re.S)
    src=re.sub(r"\n    test_deps: \[[^\n]*\]","",src)
    src=re.sub(r"\n    test_caps: \[[^\n]*\]","",src)
    src=re.sub(r"\n    unloaded: \[[^\n]*\]","",src)
    return src

def file_manifest():
    records=(D/"GIT-BLOBS.txt").read_text().splitlines()
    expected=set()
    manifest_count=0
    for line in records:
        sha,size,path=line.split(" ",2)
        rel=Path("LICENSE") if path=="../LICENSE" else Path("pkg")/path
        file=D/rel
        if rel.name=="package.blood":
            manifest_count += 1
            original=file.with_name("UPSTREAM-package.blood.txt")
            assert file.read_text()==strip_tests(original.read_text()),rel
            expected.add(original); data=original.read_bytes()
        else:
            data=file.read_bytes()
        expected.add(file)
        assert len(data)==int(size),rel
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==sha,rel
    assert {f for f in (D/"pkg").rglob("*") if f.is_file()}=={f for f in expected if f!=D/"LICENSE"}, "unexpected vendor file"
    local_records=(D/"SNAPSHOTS.sha256").read_text().splitlines()
    for line in local_records:
        sha,cp,src=line.split("  ")
        data=(D/cp).read_bytes()
        assert data==(D/src).read_bytes() and hashlib.sha256(data).hexdigest()==sha,cp
    print(f"{len(records)} verified upstream Git blob objects, {manifest_count} deterministic test-only manifest adaptations, {len(local_records)} exact prior local codec snapshots",flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--blood",type=Path,required=True)
    p.add_argument("--native",action="store_true",help="Run actual ephemeral 127.0.0.1 h2c tests in addition to pure VM")
    a=p.parse_args()
    file_manifest()
    blood=str(a.blood.resolve(strict=True))
    with tempfile.TemporaryDirectory(prefix="peer-grpc-h2c-") as tmp:
        root=Path(tmp)/"ws";root.mkdir()
        for f in ["workspace.blood","LICENSE"]: shutil.copyfile(D/f,root/f)
        for folder in ["pkg","local","local-deps"]:
            shutil.copytree(D/folder,root/folder,ignore=shutil.ignore_patterns(".blood","__pycache__"))
        env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1")
        cmd=[blood,"--db",str(Path(tmp)/"db")]
        steps=[["check","local"],["lint","local"],["test","local","--engine","vm","-k","official grpc"]]
        if a.native: steps.append(["test","local","--engine","native","--timeout","15"])
        for step in steps: subprocess.run(cmd+step,cwd=root,env=env,check=True,timeout=240)

if __name__=="__main__": main()
