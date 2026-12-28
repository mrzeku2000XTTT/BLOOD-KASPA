"""Source-only successor to exact reviewed PR182; no target run or writes."""
from pathlib import Path,PurePosixPath
import hashlib,re,stat,runpy

H=Path(__file__).resolve().parent
BASE={'PURE':(487,'0b9bc9379efdc766a6a68f49acaaf965b89a10e1bf396f2972d96c94ba64ebc8'),
      'NATIVE':(495,'21941827a016599003f0b352dce0a195d0897fb536b19dededb1245feb7291a2')}
PARENT='8fa4d41ae534a4ea91dd0d8c0c917bb13ba2a3eae2b20be453783d5a93727b4f'
PARENT_REVIEW='07ab772cebb90566879b002f4f47f67abc82a09996a7d74cbd0144a49b33c56f'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(root,name):
    q=PurePosixPath(name)
    require(q.parts and not q.is_absolute() and '..' not in q.parts and str(q)==name and '\\'not in name,'invalid path')
    p=Path(root);require(stat.S_ISDIR(p.lstat().st_mode),'invalid root')
    for n in q.parts:
        p=p/n
        require(not stat.S_ISLNK(p.lstat().st_mode),'symlink source')
    require(stat.S_ISREG(p.lstat().st_mode),'not regular source')
    return p.read_bytes()
def ledger(m):return ''.join(f'{h}  {n}\n'for n,h in sorted(m.items())).encode()
def hashes(m):return {n:sha(b)for n,b in m.items()}
def verify_package(root,expected_manifest):
    raw=read(root,'PACKAGE-SHA256.txt')
    require(sha(raw)==expected_manifest,'package manifest mismatch')
    rows={}
    for line in raw.decode().splitlines():
        h,n=line.split('  ',1)
        require(re.fullmatch('[a-f0-9]{64}',h) and n not in rows,'invalid manifest row')
        require(sha(read(root,n))==h,'package file mismatch: '+n)
        rows[n]=h
    require(ledger(rows)==raw,'noncanonical manifest')
    actual=set()
    for p in Path(root).rglob('*'):
        s=p.lstat().st_mode
        require(stat.S_ISDIR(s) or stat.S_ISREG(s),'unexpected nonregular package entry')
        if stat.S_ISREG(s):actual.add(p.relative_to(root).as_posix())
    require(actual==set(rows)|{'PACKAGE-SHA256.txt'},'package roster mismatch')
    return rows

def compose(base,mode,context,prior):
    """Caller authenticates this packet and exact PR182 package before use.

    base is the actual prior source map, not an archive or a predicted hash.
    All operation stays in memory; fresh materialization/runtime is separate.
    """
    require(mode in BASE,'invalid mode')
    require((len(base),sha(ledger(hashes(base))))==BASE[mode],'exact predecessor source map mismatch')
    generated,models=runpy.run_path(str(H/'derive_public_expected.py'))['derive'](context,prior)
    require(generated==read(H,'native-only/qualified-index/lease_selected_path_expected.blood'),'expected fixture changed')
    add={'qualified-index/lease_selected_path.blood':read(H,'overlay/qualified-index/lease_selected_path.blood')}
    if mode=='NATIVE':
        add['qualified-index/lease_selected_path_expected.blood']=generated
        add['qualified-index/lease_selected_path_tests.blood']=read(H,'native-only/qualified-index/lease_selected_path_tests.blood')
    require(not (set(base)&set(add)),'unexpected old source replacement')
    new=base|add
    require(all(new[n]==b for n,b in base.items()),'old source changed')
    require(ledger(hashes(new))==read(H,f'PROPOSED-{mode}-STAGE-SHA256.txt'),'exact successor stage mismatch')
    return new,models
