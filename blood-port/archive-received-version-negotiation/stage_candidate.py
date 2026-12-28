#!/usr/bin/env python3
"""Apply the reviewed BK003 patches to exact PR119 source stages only.
No native execution, network, real-node database or fixture generation.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE="bda343b8aff0240ca8945ed540eaceb6bd1d2868"
BASE_COUNTS={"peer":385,"receiver":390}
BASE_LEDGER={"peer":"b67b44055976a2d5080ae3ffb142a49ae159015c357b92a8c26b53a76fed4cb4",
             "receiver":"518efecee52a8535e5a6d2b1ef3791e542989e4a178f478c6a68be50b2f02ca1"}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def read_json(p):return json.loads(p.read_bytes())

def paths_sha(root):
    files=[p for p in root.rglob("*") if p.is_file()]
    assert all(not p.is_symlink() for p in files)
    return {str(p.relative_to(root)):sha(p) for p in files}

def check_orig(root,role):
    manifest=root/"hydrated/blood-port/archive-ordinary-native-peer"/(role.upper()+"-STAGED-SHA256.txt")
    assert sha(manifest)==BASE_LEDGER[role]
    want={n:h for h,n in (row.split("  ",1)for row in manifest.read_text().splitlines())}
    stage=root/(role+"-sources")
    assert len(want)==BASE_COUNTS[role] and paths_sha(stage)==want

def check_candidate(root,role):
    p=HERE/(role.upper()+"-CANDIDATE-SHA256.json")
    want=read_json(p)
    receipt=read_json(HERE/"NATIVE-BUILD-VERIFICATION.json")["staged_source_evidence"][role]
    assert sha(p)==receipt["manifest_sha256"] and len(want)==receipt["source_count"]
    assert paths_sha(root/role)==want
    return receipt["source_count"]

def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(a,b)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recovered",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(); src=a.recovered.resolve();out=a.out.resolve()
    assert out!=src and src not in out.parents and out not in src.parents
    assert read_json(HERE/"SOURCE-CLOSURE.json")["main"]["commit"]==BASE
    delta=read_json(HERE/"SOURCE-DELTA.json")
    for n,h in delta["artifacts"].items():assert sha(HERE/n)==h,n
    for role in ("peer","receiver"):check_orig(src,role)
    out.mkdir(parents=True)
    for role in ("peer","receiver"):
        shutil.copytree(src/(role+"-sources"),out/role)
        patch=HERE/("provider.patch" if role=="peer" else "requester.patch")
        subprocess.run(["patch","-p1","--batch","--fuzz=0","--forward","-i",str(patch)],cwd=out/role,check=True)
        check_candidate(out,role)
    # Negative entry is a separate QA executable, never a new service path.
    shutil.copytree(out/"receiver",out/"qa")
    copy(HERE/"negative_entry.blood",out/"qa/dynamic-receiver/negative_entry.blood")
    counts={role:check_candidate(out,role) for role in ("peer","receiver","qa")}

    # Recreate the exact earlier pure component (deliberately exclude
    # unrelated locator_wire.blood and compiled caches).
    comp=out/"component";comp.mkdir()
    pure=read_json(HERE/"PURE-COMPONENT-SHA256.json")
    (comp/"workspace.blood").write_text('Workspace{members:["handshake","keepalive","grpc-record","envelope","on-demand-wire"],toolchain:"0.0.22"}\n')
    for n in pure:
        if n=="workspace.blood":continue
        if n=="on-demand-wire/received_tests.blood":source=HERE/"received_tests.blood"
        else:source=out/"peer"/n
        copy(source,comp/n)
    assert len(pure)==15 and paths_sha(comp)==pure

    # Exact previously reviewed source-audit views, reconstructed rather
    # than publishing a duplicate copy of the Blood sources.
    from audit_source import BASE as AUDIT_BASE
    view=out/"audit";old=view/"base-exact";new=view/"runtime-candidate"
    for path,h in AUDIT_BASE.items():
        src_role="receiver" if path.startswith("dynamic-receiver/") else "peer"
        v=src/(src_role+"-sources")/path
        assert sha(v)==h
        copy(v,old/path)
    for path,pins in delta.items():
        if path=="artifacts":continue
        src_role="receiver" if path.startswith("dynamic-receiver/") else "peer"
        v=out/src_role/path
        assert sha(v)==pins["candidate"]
        copy(v,new/path)
    for path in ["SOURCE-DELTA.json",*delta["artifacts"]]:copy(HERE/path,new/path)
    result=subprocess.run([sys.executable,"-B",str(HERE/"audit_runtime.py"),str(view)],capture_output=True,check=True)
    assert json.loads(result.stdout)==read_json(HERE/"RUNTIME-SOURCE-AUDIT.json") and not result.stderr
    for role in ("peer","receiver"):check_orig(src,role)
    print(json.dumps({"source_counts":counts,"pure_component_files":len(pure),"original_sources_unchanged":True,"independent_source_audit":"PASS","scope":"source-only, no new executable or socket result"},indent=2))
if __name__=="__main__":main()
