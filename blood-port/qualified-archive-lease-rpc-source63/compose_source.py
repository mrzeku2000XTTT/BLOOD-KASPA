#!/usr/bin/env python3
"""Read-only exact qualified archival source package composition.

No compiler, runtime, archive DB, network, subprocess or stage creation.
Hash-only ledger composition or explicit existing exact configured source map.
"""
import argparse,hashlib,json,re,runpy,stat
from pathlib import Path,PurePosixPath
H=Path(__file__).resolve().parent
MODES=('PURE','NATIVE')
ORDER=('notification','family-lease','indexed-query','getblock')
EXPECTED={
 'base':{'PURE':(475,'70d8808eb543749aad89097c6f6227e01f3c3dd9a1cd7cbaae94914c4b8626e4'),'NATIVE':(476,'712f562fc5cca1afdab5cb77df46bb9075e5c1699b44c5d9570699433daa8b79')},
 'notification':{'PURE':(483,'841275c53b0d1d7158be146c4df2dbcf8b2a18d70a11be9e35bde599e77d375c'),'NATIVE':(486,'c04d4056db8c5169873112ae3e284c8a29ec95bfee1cfef1838cdc70b9d756a6')},
 'family-lease':{'PURE':(485,'281c0f8028c9562f12d6ab94ca6488eab8bc4fae1afac56fb7183cc706622be0'),'NATIVE':(489,'b56d4b15fe36b8f9d8f71ec7f7481e986a2ded01a20780265ccd76963872adab')},
 'indexed-query':{'PURE':(486,'010ff5cc12c01b141a5c00e3912785b168e6577589825c340a9804df95a1b979'),'NATIVE':(492,'a430dc8bcabaf6beff158c5d0b058b7f71b24ff25bc1094246980058c6426184')},
 'getblock':{'PURE':(487,'0b9bc9379efdc766a6a68f49acaaf965b89a10e1bf396f2972d96c94ba64ebc8'),'NATIVE':(495,'21941827a016599003f0b352dce0a195d0897fb536b19dededb1245feb7291a2')}}
ORIGIN={
 'notification':'471d0f56ae155de27a4b1725c0bb48ddf3fdc6ef44559e703c0df3a30af270a9',
 'family-lease':'30a0467629f27ffb8a6ca2b9c405e56ad0e74d36033370a44e8987c84fe1efe6',
 'indexed-query':'2302a5a8903cbeb1cd5d5338fd736fa7d02d55cf0c515a270c67812f10f80839',
 'getblock':'53c33eb5761cf9009b1f47652b95053c41b073351ca2be2cb3e86cbd00e1ccc6'}
NOTIFY_REPLACE={'native-node/unified_entry.blood','qualified-index/active.blood','qualified-journalstate/adapter.blood'}
REPLACE={'notification':{'PURE':NOTIFY_REPLACE,'NATIVE':NOTIFY_REPLACE|{'archive-fixture-front/package.blood'}},
         'family-lease':{'PURE':set(),'NATIVE':set()},'indexed-query':{'PURE':set(),'NATIVE':set()},
         'getblock':{'PURE':{'qualified-index/rpc_join.blood'},'NATIVE':{'qualified-index/rpc_join.blood'}}}
GETBLOCK_PUBLIC_ARGS=['blood-port/archive-context-windows/source-receipt.json','blood-port/receipt-qualified-index-rpc/VERIFICATION.json']
def sha(b):return hashlib.sha256(b).hexdigest()
def git_blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def require(p,m):
    if not p:raise ValueError(m)
def read(root,name):
    q=PurePosixPath(name)
    require(q.parts and not q.is_absolute() and '..' not in q.parts and str(q)==name and '\\' not in name,'unsafe relative source path')
    r=Path(root);require(stat.S_ISDIR(r.lstat().st_mode),'invalid source root')
    for x in q.parts:
        r=r/x;s=r.lstat();require(not stat.S_ISLNK(s.st_mode),'symlink source')
    require(stat.S_ISREG(s.st_mode),'not regular source')
    return r.read_bytes()
def ledger(d):return ''.join(f'{v}  {k}\n'for k,v in sorted(d.items())).encode()
def parse(b):
    d={}
    for line in b.decode('utf-8').splitlines():
        h,n=line.split('  ',1);x=PurePosixPath(n)
        require(re.fullmatch(r'[a-f0-9]{64}',h) and x.parts and not x.is_absolute() and '..' not in x.parts and str(x)==n and '\\' not in n and n not in d,'bad/duplicate ledger row')
        d[n]=h
    require(ledger(d)==b,'noncanonical ledger')
    return d
def verify_manifest(root,manifest):
    b=read(root,'PACKAGE-SHA256.txt')
    require(sha(b)==manifest,'external exact package manifest mismatch')
    d=parse(b)
    actual=set()
    for p in Path(root).rglob('*'):
        require(not p.is_symlink(),'symlink in packet')
        if p.is_file():actual.add(str(p.relative_to(root).as_posix()))
    require(actual==set(d)|{'PACKAGE-SHA256.txt'},'packet file roster differs')
    for n,h in d.items():require(sha(read(root,n))==h,'packet raw file pin mismatch: '+n)
    return d
def stage_ledger(root,step,mode):
    b=read(Path(root)/step,f'PROPOSED-{mode}-STAGE-SHA256.txt')
    rows=parse(b)
    require((len(rows),sha(b))==EXPECTED[step][mode],step+' exact stage ledger mismatch')
    return rows,b
def public_files(root):
    names=set()
    selector=json.loads(read(Path(root)/'base','BASE-SELECTOR.json'))
    for mode in MODES:names.add(selector['modes'][mode]['public_ledger'])
    for step in ['indexed-query','getblock']:
        doc=json.loads(read(Path(root)/step,'PUBLIC-PINS.json'))
        names.update(doc['sources'])
    return sorted(names)
def public_from_checkout(root,node_root):
    return {n:read(node_root,n)for n in public_files(root)}
def verify_public(root,public):
    required=set(public_files(root))
    require(set(public)==required,'public source roster mismatch')
    selector=json.loads(read(Path(root)/'base','BASE-SELECTOR.json'))
    for mode in MODES:
        p=selector['modes'][mode];raw=public[p['public_ledger']]
        rows,b=stage_ledger(root,'base',mode)
        require(raw==b and sha(raw)==p['sha256'] and git_blob(raw)==p['git_blob'],'public configured parent ledger mismatch')
    for step in ['indexed-query','getblock']:
        p=json.loads(read(Path(root)/step,'PUBLIC-PINS.json'))
        require(p['repository']=='mrzeku2000XTTT/BLOOD-KASPA' and p['reference']=='f206969953c17259cda9d4d3a3b03eda8b38ff08','public reference mismatch')
        for n,h in p['sources'].items():
            raw=public[n]
            require(sha(raw)==h['sha256'] and git_blob(raw)==h['git_blob'],'canonical public source mismatch '+n)
            if 'bytes'in h:require(len(raw)==h['bytes'],'canonical public source size mismatch')
def generate(root,step,public,layer):
    if not layer['generated']:return {}
    p=Path(root)/step
    names=json.loads(read(p,'PUBLIC-PINS.json'))
    args=GETBLOCK_PUBLIC_ARGS if step=='getblock' else names['generator_arguments']
    require(set(args)<=set(names['sources']),'unknown generator source')
    # This code belongs only to the already authenticated local source packet,
    # not any public checkout dependency or contributor runtime script.
    m=runpy.run_path(str(p/'derive_public_expected.py'))
    out=m['derive'](*[public[n]for n in args])
    require(set(out)==set(layer['generated']),'generated exact file roster mismatch')
    for n,b in out.items():require(sha(b)==layer['generated'][n],'exact regenerated bytes differ '+n)
    return out
def layer_source(root,step,mode,public,pre):
    path=Path(root)/step
    layer=json.loads(read(path,'LAYER.json'))
    require(layer['name']==step and layer['origin_manifest']==ORIGIN[step],'layer identity mismatch')
    require((layer['base'][mode]['files'],layer['base'][mode]['sha256'])==EXPECTED[pre][mode] and
            (layer['result'][mode]['files'],layer['result'][mode]['sha256'])==EXPECTED[step][mode],'layer stage metadata differs')
    require(layer['status']=='SOURCE_ONLY_RUNTIME_UNRUN' and re.fullmatch(r'[a-f0-9]{64}',layer['independent_static_review'] or ''),'source layer static review not accepted')
    generated=generate(root,step,public,layer)
    chosen={}
    seen=set()
    for folder,key,native_only in [('overlay','overlay',False),('native-only','native_only',True)]:
        for n,h in layer[key].items():
            q=folder+'/'+n;seen.add(q)
            b=generated[q] if q in generated else read(path,q)
            require(sha(b)==h,step+' source mismatch '+n)
            if not native_only or mode=='NATIVE':
                require(n not in chosen,'duplicate layer source path')
                chosen[n]=b
    actual={str(p.relative_to(path).as_posix())for p in path.rglob('*.blood')if p.is_file()}
    require(actual=={n for n in seen if n not in generated},'unexpected bundled/generated Blood source roster')
    return chosen,{n:sha(b)for n,b in sorted(generated.items())}
def compose_authenticated(root,mode,public,base=None):
    """Caller must already authenticate full packet manifest. No output writes."""
    require(mode in MODES,'invalid mode');verify_public(root,public)
    hashes,raw=stage_ledger(root,'base',mode)
    actual=None
    if base is not None:
        require(ledger({k:sha(b)for k,b in base.items()})==raw,'actual configured source map mismatch')
        actual=dict(base)
    receipt=[];pre='base'
    for step in ORDER:
        chosen,gen=layer_source(root,step,mode,public,pre)
        require(set(chosen)&set(hashes)==REPLACE[step][mode],'unexpected old source replacement')
        expected,r=stage_ledger(root,step,mode)
        new=hashes|{n:sha(b)for n,b in chosen.items()}
        require(ledger(new)==r,'exact stage composition differs '+step)
        if actual is not None:
            next_=dict(actual);next_.update(chosen)
            require(ledger({n:sha(b)for n,b in next_.items()})==r,'actual composed source bytes mismatch '+step)
            require(all(next_[k]==b for k,b in actual.items()if k not in chosen),'retained source changed')
            actual=next_
        receipt.append({'layer':step,'before':len(hashes),'after':len(new),'added':len(set(new)-set(hashes)),
                        'changed':sorted(REPLACE[step][mode]),'generated':gen,'stage_ledger':sha(r)})
        hashes=new;pre=step
    return {'mode':mode,'layers':receipt,'final_files':len(hashes),'final_ledger':sha(ledger(hashes)),
            'actual_complete_source_bytes_composed':actual is not None,'runtime':False,'current_authority':False},actual
def verify_and_compose(root,node_root,mode,manifest,prior_stage=None):
    verify_manifest(root,manifest)
    public=public_from_checkout(root,node_root)
    base=None
    if prior_stage is not None:
        m=runpy.run_path(str(Path(root)/'base/verify_base.py'))
        base=m['reconstruct_base'](node_root,mode,prior_stage)
    return compose_authenticated(root,mode,public,base)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--node-source',type=Path,required=True)
    p.add_argument('--mode',choices=MODES,required=True)
    p.add_argument('--expected-package-manifest',required=True)
    p.add_argument('--prior-stage',type=Path)
    a=p.parse_args()
    result,_=verify_and_compose(H,a.node_source,a.mode,a.expected_package_manifest,a.prior_stage)
    print(json.dumps(result,indent=2))
