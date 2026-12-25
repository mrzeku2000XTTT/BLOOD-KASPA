#!/usr/bin/env python3
"""Fresh independent archive206/genesis fixture and expected image projection.
Stage exact existing Blood importer/journal, pure VM and native tests."""
import argparse,hashlib,os,json,runpy,shutil,subprocess,tempfile,sys,zlib
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).digest()
def le(n,w=8):return n.to_bytes(w,'little')
def crc(b):return le(zlib.crc32(b),4)
def pin(p,h):
    b=p.read_bytes()
    if sha(b).hex()!=h:raise ValueError('Unpinned source '+str(p))
    return b
def image(rows,rev):
    b=b'KBP10DB!'+bytes([1])+le(rev)+le(len(rows),4)
    for k,v in sorted(rows):b+=le(len(k),2)+le(len(v),4)+k+v
    return b+crc(b)
def wal_header(cp):
    b=b'KBPWAL01'+le(0)+crc(cp[:-4]);return b+crc(b)
def manifest(source,header,point,root,raws,counts):
    return sha(b'KBPSMNF1'+source+sha(header)+point+root+le(sum(counts))+le(len(raws))+
           b''.join(sha(r)+le(n) for r,n in zip(raws,counts)))
def fixture(src):
    b=src/'blood-port';prior=b/'archive-pruning-checkpoint-lifecycle/generate.py'
    for file,h in [
        ('protocol/flows/src/v10/request_pruning_point_utxo_set.rs','b43282050f4672d614f1d5f6d766b462dfdf1b5555d2c657819c4f86e9c88f07'),
        ('protocol/flows/src/ibd/streams.rs','3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8'),
        ('protocol/flows/src/ibd/flow.rs','c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7'),
        ('consensus/src/pipeline/virtual_processor/processor.rs','dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb'),
        ('crypto/muhash/src/lib.rs','0a7997c771bc56afadbef8d65d344f471f936852f3ed4cee0bf0626ac90f9aef')]:
        pin(src/file,h)
    pin(prior,'f4e10a96a58711e468594f1aeefc8b9c2603f8a0f0619ea409cbab0776af688a')
    pin(prior.parent/'source-receipt.json','f6a5603c789596a047d47315c019e618f57025691696611f4e2c7ba1a5f8f848')
    argv=sys.argv;sys.argv=[str(prior),'--check']
    try:
        # Previous independent generator has check-only mode, replays exact
        # original public source headers/accepted rows and uses protoc schema.
        import contextlib
        with contextlib.redirect_stdout(sys.stderr):a=runpy.run_path(str(prior))
    finally:sys.argv=argv
    assert len(a['phy'])==198 and len(a['mirror'])==198
    r=a['receipt'];assert r['root']==a['h']['utxoCommitment']
    rows=a['mirror'];header=a['head'];source=bytes.fromhex(r['startup_pin']);root=bytes.fromhex(r['root']);point=bytes.fromhex(a['h']['hash'])
    chunks=[a['pack']('PruningPointUtxoSetChunkMessage','\n'.join(a['pair'](raw)for _,_,raw in a['phy'][start:end]))for start,end in [(0,99),(99,198)]]
    assert b''.join(chunks)==a['chunk'] and sha(a['artifact']).hex()==r['import_artifact_sha256']
    mu=b/'utxo-commitment/generate_fixtures.py'
    fn=pin(mu,'ac8ea26364ddb0679ee5fe58088dfe58ec9f4e539d21d844db8fd56310a61afa').decode().split('rust=RUST.read_text()')[0]
    env={'__file__':str(mu)};exec(compile(fn,str(mu),'exec'),env)
    assert env['finalize']([raw for _,_,raw in a['phy']])==root
    p=b/'pruning-utxo-import/fixtures.json';praw=pin(p,'296154dfde096210adac75beff83044483f8bdddd1f2635c5681c1a97c7b52dd');data=json.loads(praw)
    assert data['genesis_hash']=='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
    gen=bytes.fromhex(data['genesis_hash']);empty=bytes.fromhex(data['empty_root_fixture'])
    assert env['finalize']()==empty
    s=['// Independent original point206 data; reconstructed wire, no authority.','namespace kaspa.tn10_pruning_stage',
    '''fn unhex(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..v.len()/2{let a=v[i*2];let b=v[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}''']
    def fun(n,d):s.append('fn '+n+'()->Vec<u8>{unhex(b"'+d.hex()+'")}')
    def spec(name,source,header,point,root,raws,counts):
        m=manifest(source,header,point,root,raws,counts)
        fun(name+'_manifest',m)
        for i,data in enumerate(raws):fun(name+'_chunk'+str(i),data)
        lit=lambda d:'unhex(b"'+d.hex()+'")'
        s.append(f'fn {name}_spec()->Manifest{{Manifest{{source_generation:{lit(source)},header_wire:{lit(header)},point:{lit(point)},root:{lit(root)},chunk_pins:[{",".join(lit(sha(x)) for x in raws)}],chunk_counts:[{",".join(map(str,counts))}],rows:{sum(counts)}}}}}')
        cp=image([(b'\x1c\x01',b'KBPSSTG1'+m+le(0)+le(0))],0)
        wal=wal_header(cp)
        fun(name+'_base_sha',sha(cp))
        fun(name+'_initial_gen',sha(b'KBPSGEN1'+m+le(0)+sha(cp)+sha(wal)))
        return m
    m=spec('archive',source,header,point,root,chunks,[99,99])
    ar=sha(a['artifact']);fun('archive_artifact_sha',ar)
    final=image(rows+[(b'\x1c\x01',b'KBPSFIN1'+m+root+ar+le(198))],3)
    fun('archive_final_sha',sha(final))
    gh=bytes.fromhex(data['genesis_wire'])
    m=spec('genesis',gen,gh,gen,empty,[bytes()],[0])
    # Canonical nested importer artifact matching independent actual schema.
    im=image([],0);art=b'KBPPRN01'+bytes([1])+le(len(gh),4)+le(0,4)+le(len(im),4)+gh+im;art+=crc(art)
    ar=sha(art);fun('genesis_artifact_sha',ar)
    final=image([(b'\x1c\x01',b'KBPSFIN1'+m+empty+ar+le(0))],2)
    fun('genesis_final_sha',sha(final))
    synhead=bytes.fromhex(data['header_wire']);synpoint=bytes.fromhex(data['header_id']);synroot=bytes.fromhex(data['expected_root'])
    c1=bytes.fromhex(data['chunk_a']);c2=bytes.fromhex(data['chunk_bc'])
    spec('partial',sha(praw),synhead,synpoint,synroot,[c1],[1])
    spec('duplicate',sha(praw),synhead,synpoint,synroot,[c1,c1],[1,1])
    spec('reordered',sha(praw),synhead,synpoint,synroot,[bytes.fromhex(data['chunk_cba'])],[3])
    return '\n'.join(s)+'\n'
def run(a):
    for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
        h,name=line.split('  ');pin(H.parent/name,h)
    f=fixture(a.source)
    if a.print_fixtures:print(f,end='');return
    if f!=(H/'fixtures.blood').read_text():raise ValueError('exact independent fixture changed')
    with tempfile.TemporaryDirectory(prefix='tn10-pruning-staging-') as tmp:
        d=Path(tmp);paths=[]
        names=['storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment',
               'peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser','pruning-utxo-import','storage-journal']
        for name in names:
            s=H.parent/name;p=d/name;p.mkdir(parents=True);paths.append(name)
            for f in s.glob('*.blood'):
                if f.name.endswith('_tests.blood') or f.name in ('fixtures.blood','tests.blood','host_tests.blood'):continue
                shutil.copyfile(f,p/f.name)
        p=d/'staging';p.mkdir();paths.append('staging')
        for f in H.glob('*.blood'):shutil.copyfile(f,p/f.name)
        (d/'workspace.blood').write_text('Workspace {members:'+json.dumps(paths)+'}\n')
        env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
        def execute(*cmd):subprocess.run([a.blood,*cmd],cwd=d,env=env,check=True)
        execute('check');execute('lint','staging')
        if a.engine in ('vm','both'):execute('test','staging','--engine','vm','-k','pure','--timeout','180')
        if a.engine in ('native','both'):execute('test','staging','--engine','native','--timeout','200')
        rogue=d/'rogue';rogue.mkdir();paths.append('rogue')
        (d/'workspace.blood').write_text('Workspace {members:'+json.dumps(paths)+'}\n')
        (rogue/'package.blood').write_text('Package{name:"rogue_pruning_stage",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_pruning_snapshot_staging",caps:[.Fs]}]}\n')
        (rogue/'probe.blood').write_text('namespace rogue.consumer\npub fn forge(p:kaspa.tn10_pruning_stage.LocalPlan)->kaspa.tn10_pruning_stage.LocalPlan{kaspa.tn10_pruning_stage.LocalPlan{report:p.report,checkpoint:[],wal:[],image:[],artifact:[]}}\n')
        z=subprocess.run([a.blood,'check'],cwd=d,env=env,capture_output=True,text=True)
        if z.returncode==0 or 'privacy_violation:' not in z.stdout+z.stderr:raise RuntimeError('Unexpected sealed plan probe '+z.stdout+z.stderr)
        print('external unverified LocalPlan construction refused by compiler')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--blood',default='blood')
    p.add_argument('--engine',choices=['vm','native','both'],default='both');p.add_argument('--print-fixtures',action='store_true')
    run(p.parse_args())
