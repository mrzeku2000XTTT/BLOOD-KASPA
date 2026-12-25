#!/usr/bin/env python3
"""Stage unchanged Blood components, freshly compile pinned Rust key/range code,
derive independent expected recovered image & archived header bytes; run both engines offline."""
import argparse,gzip,hashlib,json,os,re,shutil,struct,subprocess,tempfile,zlib
from pathlib import Path
H=Path(__file__).resolve().parent; PORT=H.parent
def pin(file,want):
    data=file.read_bytes()
    if hashlib.sha256(data).hexdigest()!=want:raise ValueError('source changed: '+str(file))
    return data
def vec(b):return '['+','.join(map(str,b))+']'
def le(x,n=8):return x.to_bytes(n,'little')
def pre(h):
    out=le(h['version'],2)+le(len(h['parentsByLevel']))
    for lvl in h['parentsByLevel']:out+=le(len(lvl))+b''.join(bytes.fromhex(s) for s in lvl)
    for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'):out+=bytes.fromhex(h[k])
    work=bytes.fromhex(h['blueWork']).lstrip(b'\0')
    return out+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def image(ids,revision):
    rows={b'\x16':le(len(ids)-1)}
    for i,h in enumerate(ids):rows[b'\x14'+le(i)]=h;rows[b'\x15'+h]=le(i)
    data=b'KBP10DB!'+b'\x01'+le(revision)+le(len(rows),4)
    for k,v in sorted(rows.items()):data+=le(len(k),2)+le(len(v),4)+k+v
    return data+le(zlib.crc32(data),4)
def fixture(stage,up,rust):
    archive=up/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
    pin(archive,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
    pin(up/'consensus/smt-store/src/processor.rs','25ebb900e4456c8007422ade85a319f8b14615b1d133b64172ab844d83d7cca4')
    with gzip.open(archive,'rt') as f:
        assert json.loads(next(f))['skip_proof_of_work']
        blocks=[json.loads(next(f))['header'] for _ in range(6)]
    ids=[bytes.fromhex(h['hash']) for h in blocks]
    for h,idx in zip(blocks,ids):assert hashlib.blake2b(pre(h),key=b'BlockHash',digest_size=32).digest()==idx
    # Reuse PR1's hash-pinned extractor for the real score-index constructors
    # and actual delete_range body, with a recording writer instead of RocksDB.
    subprocess.run(['python3','-B',str(PORT/'storage-state-lab/reference.py'),'--repo',str(up),'--stage',str(stage),'--rustc',rust],check=True)
    base=(stage/'reference.rs').read_text().split('fn main(){')[0]
    harness=['fn main(){let store=DbScoreIndex{prefix:74};']
    for i in (1,5):
        h=blocks[i]; s=h['blueScore']
        harness+=['{let key=ScoreIndexKey::new(74,'+str(s)+',ScoreIndexKind::LeafUpdate,Hash::from_bytes('+vec(ids[i])+'));',
                  f'for cut in [{s-1}u64,{s},{s+1}]'+'{let slot=RefCell::new(None);assert!(store.delete_range(Capture(&slot),cut).is_ok());let(l,r)=slot.into_inner().unwrap();let k=key.as_ref();'+
                  f'println!("{i} {{}} {{}} {{}} {{}} {{}}",cut,hex(k),hex(&l),hex(&r),l.as_slice()<=k && k<r.as_slice());'+'}}']
    (stage/'cases.rs').write_text(base+'\n'.join(harness)+'\n}\n')
    subprocess.run([rust,'--edition=2024',str(stage/'cases.rs'),'-o',str(stage/'cases')],check=True)
    rows=[x.split() for x in subprocess.check_output([stage/'cases'],text=True).splitlines()]
    assert len(rows)==6
    fixtures=pin(PORT/'active-sequence-state/fixtures_tests.blood','eb44abf8522a75a11441745fa2e0b775d5eadc410f4fbec430cfef70761d3de2').decode()
    src='namespace kaspa.score_evidence\n'
    for line in fixtures.splitlines():
        if line.startswith(('struct Case{','fn actual1()','fn actual2()','fn actual5()')):
            src+=re.sub(r'\b(Block|Source|Accepted)\b',r'kaspa.active_sequence.\1',line)+'\n'
    for i in (0,1,2,5):
        h=blocks[i];src+=f'fn h{i}()->Vec<u8>{{{vec(pre(h))}}}\n'
    def fnvec(name,data):return 'fn '+name+'()->Vec<u8>{'+vec(data)+'}\n'
    src+=fnvec('old_image',image([ids[0],ids[1]],0))
    src+=fnvec('new_digest',hashlib.sha256(image([ids[0],ids[1],ids[5]],1)).digest())
    src+=fnvec('bad_old_image',image([ids[0],ids[2]],0))
    src+=fnvec('new_image',image([ids[0],ids[1],ids[5]],1))
    for i,c,k,l,r,y in rows:
        src+=fnvec('lo'+i+'c'+c,bytes.fromhex(l))
        if int(c)==blocks[int(i)]['blueScore']:src+=fnvec('key'+i,bytes.fromhex(k))
        assert r=='4b'
    src+=('test "fresh pinned Rust six decisions against recovered archival projection" {\n'
          'let .Some(f)=sample() else {assert false;return};let .Ok(v)=open(f.cp,f.wal,1,new_digest()) else {assert false;return}\n')
    for i,c,k,l,r,y in rows:
        ix={1:1,5:2}[int(i)]
        src+=(f'{{let .Ok(p)=review(v,{ix},f.t{i},h{i}(),key{i}(),{c}) else{{assert false;return}};'
              f'assert included(p)=={y};assert blue_score(p)=={blocks[int(i)]["blueScore"]};'
              f'assert physical_key(p)==key{i}();assert updates(p)==1;'
              f'let b=range(p);assert b.from_inclusive==lo{i}c{c}();assert b.to_exclusive==[75]}}\n')
    return src+'}\n'
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--rust-src',type=Path,required=True);p.add_argument('--rustc',default='rustc')
    p.add_argument('--blood',default='blood');p.add_argument('--engine',choices=['vm','native','both'],default='both')
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='blood-score-bridge-') as tmp:
        t=Path(tmp);dest=t/'ws';dest.mkdir(); stage=t/'oracle';stage.mkdir()
        files={'utxo-persistence':['package','codec','fs'],'storage-journal':['package','journal','disk'],
               'active-sequence-state':['package','state'],'sequence-commit':['package','primitive','short_hash','tags'],
               'storage-state-lab':['package','score_index'],'header-parser':['package','header','parse','hash']}
        for name,names in files.items():
            pkg=dest/name;pkg.mkdir()
            for n in names:
                fn=n+'.blood';src=(PORT/name/fn).read_text()
                if (name,n)==('sequence-commit','package'):src='\n'.join(s for s in src.splitlines() if 'toolchain:' not in s)+'\n'
                (pkg/fn).write_text(src)
        member=dest/'adapter';member.mkdir()
        for f in H.glob('*.blood'):shutil.copyfile(f,member/f.name)
        if (member/'fixtures.blood').read_text()!=fixture(stage,a.rust_src,a.rustc):
            raise ValueError("Checked-in integration fixtures disagree with fresh Rust/archive oracle")
        (dest/'workspace.blood').write_text('Workspace { members:['+','.join('"'+p+'"' for p in [*files,'adapter'])+'],toolchain:"0.0.22" }\n')
        env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(t/'cache'),TMPDIR=str(t))
        def run(*args):subprocess.run([a.blood,*args],cwd=dest,env=env,check=True)
        run('check');run('lint','adapter')
        for engine in (['vm','native'] if a.engine=='both' else [a.engine]):run('test','adapter','--engine',engine,'--timeout','150')
if __name__=='__main__':main()
