"""Read-only exact source successor ledger/overlay verifier.

Uses caller-provided existing source-stage bytes and exact prior profile ledger.
No stage output materialization, target compiler/runtime, network, or DB.
"""
import argparse,hashlib,json,os,pathlib,re,stat
P=pathlib.Path
H=P(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
MAX_FILE=16*1024*1024;MAX_TOTAL=64*1024*1024
def require(ok,label):
    if not ok:raise ValueError(label)
def safe_root(path):
    p=P(os.path.abspath(path));require(p.resolve(strict=True)==p and stat.S_ISDIR(p.lstat().st_mode),'source root');return p
def parts(name):
    p=pathlib.PurePosixPath(name)
    require(p.parts and not p.is_absolute() and str(p)==name and all(re.fullmatch('[A-Za-z0-9._-]+',s) and s not in ('.','..')for s in p.parts),'unsafe relative source path')
    return p.parts
def read(root,name,digest=None):
    path=root
    for s in parts(name)[:-1]:
        path=path/s;require(stat.S_ISDIR(path.lstat().st_mode),'unsafe parent')
    path=path/parts(name)[-1];st=path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_size<=MAX_FILE,'bad source file')
    stamp=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        require(stamp(os.fstat(f.fileno()))==stamp(st),'identity changed before read')
        b=f.read(MAX_FILE+1)
        require(stamp(os.fstat(f.fileno()))==stamp(st),'identity changed while reading')
    require(len(b)==st.st_size and stamp(path.lstat())==stamp(st),'identity changed after read')
    if digest is not None:require(sha(b)==digest,'pin mismatch '+name)
    return b
def ledger(rows):return ''.join(f'{h}  {n}\n' for n,h in sorted(rows.items())).encode()
def parse(b):
    rows={}
    for line in b.decode().splitlines():
        h,n=line.split('  ',1);parts(n);require(re.fullmatch('[a-f0-9]{64}',h) and n not in rows,'bad ledger row')
        rows[n]=h
    return rows
def tree(root,pins):
    possible={'/'.join(parts(n)[:i]) for n in pins for i in range(1,len(parts(n)))}
    rows={};total=0
    def visit(folder,prefix):
        nonlocal total
        for x in sorted(folder.iterdir()):
            n=prefix+x.name;s=x.lstat()
            if stat.S_ISDIR(s.st_mode):
                require(n in possible,'unexpected directory');visit(x,n+'/')
            else:
                require(n in pins and stat.S_ISREG(s.st_mode),'unexpected file')
                b=read(root,n,pins[n]);total+=len(b);require(total<=MAX_TOTAL,'source total cap');rows[n]=b
    visit(root,'');require(set(rows)==set(pins),'source roster incomplete');return rows
def verify_packet(expected):
    require(re.fullmatch('[a-f0-9]{64}',expected),'exact packet SHA required')
    raw=read(H,'PACKAGE-SHA256.txt',expected);pins=parse(raw)
    require(ledger(pins)==raw and 'PACKAGE-SHA256.txt' not in pins,'manifest canonical')
    tree(H,pins|{'PACKAGE-SHA256.txt':expected});return pins
def compose(mode,base,base_ledger,expected_manifest):
    pins=verify_packet(expected_manifest)
    profile=json.loads(read(H,'PROFILES.json',pins['PROFILES.json']))
    require(mode in profile['profiles'],'unknown profile')
    p=profile['profiles'][mode]
    raw=read(safe_root(base_ledger.parent),base_ledger.name,p['base_manifest_sha256'])
    old=parse(raw);require(ledger(old)==raw and len(old)==p['base_files'],'old ledger')
    actual=tree(safe_root(base),old)
    keys=['bundle-durable/append_inspection.blood']
    if mode.startswith('standalone-'):
        require(old.get('bundle-durable-cli/cli.blood')==profile['standalone_prior_cli_sha256'],'prior CLI pin')
        keys.append('bundle-durable-cli/cli.blood')
    additions={n:read(H,'overlay/'+n,pins['overlay/'+n])for n in keys}
    require(set(actual)&set(additions)==set(p['changed_paths']),'unexpected source replacement')
    require(set(additions)-set(actual)==set(p['new_paths']),'unexpected source addition')
    new=actual|additions
    digest=sha(ledger({n:sha(b)for n,b in new.items()}))
    require(len(new)==p['new_files'] and digest==p['new_manifest_sha256'],'exact overlay mismatch')
    require(all(new[n]==b for n,b in actual.items() if n not in additions),'unrelated input changed')
    return {'profile':mode,'before':len(actual),'after':len(new),'source_ledger_sha256':digest,
            'stage_materialized':False,'actual_compiler':False,'runtime':False,'current_authority':False}
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--mode',required=True)
    a.add_argument('--base-stage',type=P,required=True)
    a.add_argument('--base-ledger',type=P,required=True)
    a.add_argument('--expected-manifest',required=True)
    x=a.parse_args();print(json.dumps(compose(x.mode,x.base_stage,x.base_ledger,x.expected_manifest),sort_keys=True))
