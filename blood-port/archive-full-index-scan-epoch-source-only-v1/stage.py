#!/usr/bin/env python3
"""Copy an EXACT source-only canonical base into a NEW source-only output.
Default verifies in memory. Separate runtime qualification remains required.
Never invokes compiler, shell, mounts, network, archive/application/DB data.
"""
if not __debug__: raise SystemExit("Assertions/verification must be enabled")
from pathlib import Path
import argparse, json, os, stat, sys
sys.dont_write_bytecode=True
import verify_source as v
def read_stage(root,expected):
    # Inventory source-only stage without following symlinks or reading any
    # unknown files. A cache, DB, binary, hidden file or other extra = stop.
    dirs=set()
    for n in expected:
        parts=v.relpath(n)
        for k in range(1,len(parts)):dirs.add('/'.join(parts[:k]))
    got={};total=0
    def walk(folder,prefix=''):
        nonlocal total
        st=folder.lstat();v.require(stat.S_ISDIR(st.st_mode),'non-directory/symlink in base source stage')
        for x in sorted(folder.iterdir()):
            n=prefix+x.name;s=x.lstat()
            if stat.S_ISDIR(s.st_mode):
                v.require(n in dirs,'unexpected directory in exact source-only stage')
                walk(x,n+'/')
            else:
                v.require(n in expected and stat.S_ISREG(s.st_mode),'unexpected/nonregular file in exact source-only stage')
                b=v.read_regular(root,n,expected[n]);total+=len(b)
                v.require(total<=v.MAX_TOTAL,'bounded source stage exceeds limit')
                got[n]=b
    walk(root)
    v.require(set(got)==set(expected),'missing/extra stage source paths')
    v.require({n:v.sha(b)for n,b in got.items()}==expected,'actual exact base stage digest mismatch')
    return got
def private_output_path(raw,roots):
    p=Path(os.path.abspath(raw))
    parent=v.local_root(p.parent)
    v.require(p.parent==parent and not os.path.lexists(p),'fresh new output required; no overwrite')
    for root in roots:
        v.require(not (p==root or p in root.parents or root in p.parents),'output must be distinct from all source roots')
    return p
def write_once(dest,data,expected):
    # Exclusive fresh directory. No reuse, overwrite, deletion, retry or
    # claim of hostile concurrently mutable filesystem lock.
    dest.mkdir(mode=0o700,parents=False,exist_ok=False)
    for n,b in sorted(data.items()):
        cur=dest;parts=v.relpath(n)
        for name in parts[:-1]:
            cur=cur/name
            try:cur.mkdir(mode=0o700,exist_ok=False)
            except FileExistsError:pass
            v.require(stat.S_ISDIR(cur.lstat().st_mode),'unexpected output parent')
        leaf=cur/parts[-1]
        with leaf.open('xb')as f:f.write(b)
    got=read_stage(dest,expected)
    v.require(got==data,'final source inventory mismatch')
    return len(got)
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--node-source',required=True);a.add_argument('--rust-source',required=True)
    a.add_argument('--base-stage',required=True);a.add_argument('--mode',choices=['VM','NATIVE'],required=True)
    a.add_argument('--layer',choices=['epoch','rpc-v2'],default='epoch')
    a.add_argument('--output',help='new dedicated source-only output; omit to verify source composition without writes')
    args=a.parse_args()
    node=v.local_root(args.node_source);rust=v.local_root(args.rust_source);base_root=v.local_root(args.base_stage)
    # The canonical base is supplied by operator; this does not invoke any
    # original bootstrap/staging scripts or fetch missing dependencies.
    v.package_integrity();data=v.pinned_inputs(node,rust)
    before,expected,delta=v.epoch_plan(data,args.mode)
    source=read_stage(base_root,before)
    candidate=source|delta
    v.require({n:v.sha(b)for n,b in candidate.items()}==expected,'full byte composition mismatch')
    if args.layer=='rpc-v2':
        candidate,expected=v.rpc_apply(node,rust,args.mode,candidate,expected)
    v.require(sum(map(len,candidate.values()))<=v.MAX_TOTAL,'bounded final source exceeds limit')
    created=False
    if args.output is not None:
        out=private_output_path(args.output,[node,rust,base_root,v.H])
        write_once(out,candidate,expected);created=True
        # Input stage remained exact; never overwrite it.
        v.require(read_stage(base_root,before)==source,'input source stage changed')
    print(json.dumps({'status':'SOURCE_ONLY_EXACT_COMPOSED_NO_RUNTIME','mode':args.mode,'layer':args.layer,
        'base_source_files':len(before),'stage_source_files':len(candidate),'source_ledger_sha256':v.sha(v.wire(expected)),
        'actual_source_output_created':created,'actual_compiler':False,'actual_runtime':False,'current_authority':False},indent=2,sort_keys=True))
if __name__=='__main__':main()
