#!/usr/bin/env python3
"""Read-only static source-map/optional exact old-source validation. No build."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, re, stat
if not __debug__:
    raise SystemExit("Verification requires assertions enabled")
def sha(b):
    return hashlib.sha256(b).hexdigest()
def names(n):
    p=PurePosixPath(n)
    assert not p.is_absolute() and p.parts and str(p)==n
    assert all(re.fullmatch(r"[A-Za-z0-9._-]+",x) and x not in (".","..") for x in p.parts)
    return p.parts
def root(p):
    p=Path(os.path.abspath(p))
    assert p.resolve(strict=True)==p and stat.S_ISDIR(p.lstat().st_mode)
    return p
def read(r,n):
    parts=names(n); p=r
    for part in parts[:-1]:
        p=p/part
        assert stat.S_ISDIR(p.lstat().st_mode),n
    p=p/parts[-1]
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        s=os.fstat(fd)
        assert stat.S_ISREG(s.st_mode) and s.st_size<=16777216,n
        with os.fdopen(fd,"rb",closefd=False) as f:
            b=f.read(16777217)
        assert len(b)==s.st_size and len(b)<=16777216,n
        return b
    finally:
        os.close(fd)
def roster(r):
    fs=set()
    for p,ds,ns in os.walk(r,followlinks=False):
        for d in ds:
            assert stat.S_ISDIR((Path(p)/d).lstat().st_mode)
        for n in ns:
            q=Path(p)/n
            assert stat.S_ISREG(q.lstat().st_mode)
            v=q.relative_to(r).as_posix();names(v);fs.add(v)
    return fs
def ledger(b):
    assert b.endswith(b"\n")
    m={}
    for line in b.decode("ascii").splitlines():
        h,n=line.split("  ",1)
        assert re.fullmatch("[0-9a-f]{64}",h)
        names(n);assert n not in m
        m[n]=h
    assert b=="".join(f"{h}  {n}\n" for n,h in sorted(m.items())).encode("ascii")
    return m
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--exact-prior-source-stage",type=Path,help="existing ordinary private source-only stage, no DB/cache")
    a=ap.parse_args()
    h=root(Path(__file__).parent)
    pkg=ledger(read(h,"PACKAGE-SHA256.txt"))
    assert roster(h)==set(pkg)|{"PACKAGE-SHA256.txt"}
    for n,w in pkg.items():
        assert sha(read(h,n))==w,n
    base=ledger(read(h,"BASE-SHA256.txt"))
    proposed=ledger(read(h,"PROPOSED-SHA256.txt"))
    edits=json.loads(read(h,"EDITS.json"))
    edit_paths={"wallet-cli/entry.blood","wallet-cli/receipt_utxo_query.blood"}
    assert len(edits)==2 and {e["path"] for e in edits}==edit_paths
    for e in edits:
        n=e["path"]
        assert base[n]==e["before_sha256"] and proposed[n]==e["after_sha256"]
        assert e["replacements"]
    added={"wallet-cli/receipt_utxo_scan.blood","wallet-cli/receipt_utxo_scan_tests.blood"}
    assert len(base)==186 and len(proposed)==188 and set(proposed)-set(base)==added
    assert not (set(base)-set(proposed))
    assert {k for k in base if base[k]!=proposed[k]}==edit_paths
    for k in added:
        assert sha(read(h,"overlay/"+k))==proposed[k]
    if a.exact_prior_source_stage is not None:
        r=root(a.exact_prior_source_stage)
        assert roster(r)==set(base)
        for k,w in base.items():
            assert sha(read(r,k))==w,k
        for e in edits:
            n=e["path"];b=read(r,n)
            for pair in e["replacements"]:
                x,y=pair["before"].encode("ascii"),pair["after"].encode("ascii")
                assert b.count(x)==1
                b=b.replace(x,y,1)
            assert sha(b)==proposed[n]
    print(json.dumps({"status":"SOURCE_MAP_ONLY","old_paths":len(base),"proposed_paths":len(proposed),
                      "old_unchanged":184,"checked_exact_source_stage":a.exact_prior_source_stage is not None,
                      "materialized":False,"compiler":False,"target_tests":False}))
if __name__=="__main__":
    main()
