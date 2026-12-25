#!/usr/bin/env python3
"""Deterministic public source checkpoint verification/materialization.

No executable/binary is unpacked or run. Only the two exact generated source/receipt paths are allowed. Never overwrite a file, follow a symlink, or
accept mismatched source. Use --pack only with independently checked originals.
"""
from pathlib import Path
import base64,gzip,hashlib,io,json,os,re,stat,sys,tempfile,textwrap
HERE=Path(__file__).resolve().parent
CP=HERE/'checkpoints'
TARGETS=('native_fixture_tests.blood', 'source-receipt.json')
PREFIX={'native_fixture_tests.blood':'native','source-receipt.json':'receipt'}
EXACT={'native_fixture_tests.blood': (582223, '130d64c42cca7433cc4761bd97c48b94f2c9b1333c7d2c4caf40f999e469c0c9'), 'source-receipt.json': (565713, '25a4c110aaa1b2b69de4ff7e4a6d596e5dbf37256f78f7852462734fac30e6c7')}
MAX_ASCII=512*1024
MAX_PLAIN=2*1024*1024
SLICE=500000 # divisible by four, wrapped text still below MAX_ASCII
def sha(data):return hashlib.sha256(data).hexdigest()
def existing(path):
    try:info=path.lstat()
    except FileNotFoundError:return None
    if not stat.S_ISREG(info.st_mode):raise ValueError(f'refusing nonregular path: {path.name}')
    # Avoid both symlink and race-following.
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb')as f:
        data=f.read(MAX_PLAIN+1)
    if len(data)>MAX_PLAIN:raise ValueError(f'file exceeds bound: {path.name}')
    return data
def put(path,data):
    old=existing(path)
    if old is not None:
        if old!=data:raise ValueError(f'refusing to overwrite different bytes: {path.name}')
        return 'matching'
    # Atomic absent-only publication. A concurrent matching writer is fine;
    # a mismatching file/symlink is refused, not replaced.
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.checkpoint-')
    try:
        with os.fdopen(fd,'wb')as f:f.write(data);f.flush();os.fsync(f.fileno())
        try:os.link(tmp,path,follow_symlinks=False)
        except FileExistsError:
            if existing(path)!=data:raise ValueError(f'concurrent mismatch: {path.name}')
            return 'matching'
        return 'materialized'
    finally:
        os.unlink(tmp)
def make_checkpoint():
    CP.mkdir(exist_ok=True)
    if CP.is_symlink() or not CP.is_dir():raise ValueError('invalid checkpoint directory')
    entries={}
    for target in TARGETS:
        raw=existing(HERE/target)
        if raw is None:raise ValueError(f'missing checked original: {target}')
        if (len(raw),sha(raw))!=EXACT[target]:raise ValueError(f'not exact checked original: {target}')
        stream=io.BytesIO()
        with gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0,compresslevel=9)as out:out.write(raw)
        compressed=stream.getvalue()
        encoded=base64.b64encode(compressed).decode('ascii')
        rows=[]
        for n,i in enumerate(range(0,len(encoded),SLICE)):
            name=f'{PREFIX[target]}.{n:03}.b64'
            ascii_chunk=('\n'.join(textwrap.wrap(encoded[i:i+SLICE],76))+'\n').encode('ascii')
            if len(ascii_chunk)>MAX_ASCII:raise ValueError('checkpoint too large')
            rows.append(dict(file=name,bytes=len(ascii_chunk),sha256=sha(ascii_chunk)))
            put(CP/name,ascii_chunk)
        entries[target]=dict(bytes=len(raw),sha256=sha(raw),compressed_bytes=len(compressed),
            compressed_sha256=sha(compressed),chunks=rows)
    put(CP/'manifest.json',(json.dumps(dict(format='gzip-mtime0-base64-ascii-v1',files=entries),indent=2)+'\n').encode())
def restore(verify_only=False):
    if CP.is_symlink() or not CP.is_dir():raise ValueError('invalid checkpoint directory')
    manifest=json.loads(existing(CP/'manifest.json'))
    if manifest.get('format')!='gzip-mtime0-base64-ascii-v1' or tuple(manifest['files'])!=TARGETS:raise ValueError('unsupported checkpoint manifest')
    recovered={}
    for target in TARGETS:
        record=manifest['files'][target];length=record['bytes']
        if not isinstance(length,int) or not 0<=length<=MAX_PLAIN:raise ValueError('invalid plain length')
        if (length,record['sha256'])!=EXACT[target]:raise ValueError('manifest disagrees with exact checked original')
        if not 1<=len(record['chunks'])<=32:raise ValueError('invalid chunk count')
        chunks=[]
        for n,row in enumerate(record['chunks']):
            name=f'{PREFIX[target]}.{n:03}.b64'
            if row['file']!=name:raise ValueError('unexpected checkpoint filename/order')
            data=existing(CP/name)
            if data is None or not 0<len(data)<=MAX_ASCII or len(data)!=row['bytes'] or sha(data)!=row['sha256']:raise ValueError(f'chunk verification failed: {name}')
            if not re.fullmatch(rb'[A-Za-z0-9+/=\n]+',data):raise ValueError('non-base64 data')
            chunks.append(base64.b64decode(data.replace(b'\n',b''),validate=True))
        packed=b''.join(chunks)
        if len(packed)!=record['compressed_bytes'] or sha(packed)!=record['compressed_sha256']:raise ValueError(f'gzip checkpoint mismatch: {target}')
        with gzip.GzipFile(fileobj=io.BytesIO(packed),mode='rb')as stream:raw=stream.read(length+1)
        if len(raw)!=length or sha(raw)!=record['sha256']:raise ValueError(f'original source mismatch: {target}')
        if target.endswith('.json'):json.loads(raw)
        else:raw.decode('utf-8')
        old=existing(HERE/target)
        if old is not None and old!=raw:raise ValueError(f'refusing to overwrite different bytes: {target}')
        recovered[target]=raw
    # Validate the exact target and every chunk before absent-only publication.
    for target,data in recovered.items():
        status='verified only' if verify_only else put(HERE/target,data)
        print(target,status,len(data),sha(data))
if __name__=='__main__':
    if len(sys.argv)>2 or (len(sys.argv)==2 and sys.argv[1]not in ('--pack','--verify-only')):raise SystemExit('usage: materialize.py [--pack|--verify-only]')
    if '--pack'in sys.argv:make_checkpoint()
    restore('--verify-only'in sys.argv)
