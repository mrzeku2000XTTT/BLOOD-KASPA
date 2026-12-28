"""One fresh build of exact locally staged BK004 Blood source. No network actions."""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path

WORK=Path(__file__).resolve().parent
SOURCE=WORK/'source'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def manifest(root):
    files=[f for f in root.rglob('*') if f.is_file()]
    assert all(not f.is_symlink() for f in files)
    return {f.relative_to(root).as_posix():sha(f) for f in files}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--toolchain',required=True,type=Path)
    p.add_argument('--approved-delta',required=True,type=Path,help='exact reviewed relative path -> SHA256 map per role')
    p.add_argument('--fault-entry',required=True,help='exact reviewed Blood fault-driver entry point')
    p.add_argument('--prior-component',type=Path,help='reuse exact same source-only component results after provider lint correction')
    p.add_argument('--prior-provider',type=Path,help='reuse exact same final provider results after QA-only requester correction')
    a=p.parse_args()
    tool=a.toolchain.resolve(strict=True)
    blood=tool/'blood-dist/blood'
    clang=tool/'debian/usr-root/usr/lib/llvm-19/bin/clang'
    bundle=tool/'blood-0.0.22-linux-x86_64.tar.gz'
    assert sha(bundle)=='f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b'
    assert a.fault_entry.startswith('kaspa.') and a.fault_entry.endswith('.main')
    proposed=json.loads(a.approved_delta.read_text())
    roles=('peer','receiver','qa','component')
    assert set(proposed)<=set(roles)
    maps={}
    for role in roles:
        old=json.loads((WORK/f'{role}-baseline.json').read_text())
        delta=proposed.get(role,{})
        assert all(p and not Path(p).is_absolute() and '..' not in Path(p).parts and p.endswith('.blood') for p in delta)
        assert all(isinstance(h,str) and len(h)==64 for h in delta.values())
        expected=dict(old,**delta)
        actual=manifest(SOURCE/role)
        assert actual==expected,f'candidate source pin mismatch: {role}'
        maps[role]=actual
        (WORK/f'{role}-candidate.json').write_text(json.dumps(actual,sort_keys=True,indent=2)+'\n')

    out=WORK/'bin'; logs=WORK/'logs'
    assert not out.exists() and not logs.exists(), 'fresh single-run output required'
    out.mkdir(); logs.mkdir()
    db=WORK/'compiler-db'; db.mkdir()
    env=dict(os.environ)
    env.update(BLOOD_OFFLINE='1', BLOOD_TOOLCHAIN_AUTO='0', BLOOD_NO_VERDICT_CACHE='1',
               PATH=str(clang.parent)+':'+os.environ.get('PATH',''),
               LD_LIBRARY_PATH=str(tool/'debian/usr-root/usr/lib/x86_64-linux-gnu')+':'+str(clang.parent.parent/'lib'))
    # Do not rely on any inherited compiler DB or old native executable.
    ops=[]
    def run(role,label,args):
        cmd=[str(blood),'--db',str(db/role),*args]
        start=time.monotonic()
        with (logs/f'{label}.txt').open('xb') as f:
            print(label,flush=True)
            ret=subprocess.run(cmd,cwd=SOURCE/role,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=300)
        record={'role':role,'name':label,'args':args,'rc':ret.returncode,
                'duration_seconds':round(time.monotonic()-start,3),'log_sha256':sha(logs/f'{label}.txt')}
        ops.append(record)
        (WORK/'BUILD-OPS.json').write_text(json.dumps(ops,sort_keys=True,indent=2)+'\n')
        if ret.returncode:
            print((logs/f'{label}.txt').read_text()[-4000:],file=sys.stderr)
            raise SystemExit(ret.returncode)
    # Compile/check all source in the actual execution stages. Unchanged request
    # and wire components are still retested, but no duplicate release build.
    if a.prior_component:
        import shutil
        prior=a.prior_component.resolve(strict=True)
        assert json.loads((prior/'component-candidate.json').read_text())==maps['component']
        records=[r for r in json.loads((prior/'BUILD-OPS.json').read_text()) if r['role']=='component']
        assert [r['name'] for r in records]==['component-check','component-vm','component-native']
        for r in records:
            f=prior/'logs'/f"{r['name']}.txt"
            assert r['rc']==0 and sha(f)==r['log_sha256']
            if r['name']!='component-check': assert 'executed=8 passed=8 failed=0 skipped=0 refused=0' in f.read_text()
            shutil.copyfile(f,logs/f.name)
            ops.append(dict(r,evidence='same 15 source hashes; first lint-gate attempt; not rerun'))
        (WORK/'BUILD-OPS.json').write_text(json.dumps(ops,sort_keys=True,indent=2)+'\n')
    else:
        run('component','component-check',['check','--all-errors','--no-color'])
        for engine in ('vm','native'):
            run('component',f'component-{engine}',['test','--engine',engine,'--all-errors','--no-color'])
    if a.prior_provider:
        import shutil
        prior=a.prior_provider.resolve(strict=True)
        assert json.loads((prior/'peer-candidate.json').read_text())==maps['peer']
        records=[r for r in json.loads((prior/'BUILD-OPS.json').read_text()) if r['role']=='peer']
        assert [r['name'] for r in records]==['provider-check','provider-lint','provider-vm','provider-native']
        for r in records:
            f=prior/'logs'/f"{r['name']}.txt"
            assert r['rc']==0 and sha(f)==r['log_sha256']
            if r['name']=='provider-lint': assert f.read_text().strip()=='ok: 0 lint findings'
            elif r['name'].endswith(('-vm','-native')): assert 'executed=6 passed=6 failed=0 skipped=0 refused=0' in f.read_text()
            shutil.copyfile(f,logs/f.name)
            ops.append(dict(r,evidence='same final provider source hashes; QA-only retry; not rerun'))
        (WORK/'BUILD-OPS.json').write_text(json.dumps(ops,sort_keys=True,indent=2)+'\n')
    else:
        run('peer','provider-check',['check','smt-live-client'])
        run('peer','provider-lint',['lint','smt-live-client'])
        run('peer','provider-vm',['test','smt-live-client','--engine','vm'])
        run('peer','provider-native',['test','smt-live-client','--engine','native','--release'])
    run('receiver','requester-check',['check','dynamic-receiver'])
    run('receiver','requester-lint',['lint','dynamic-receiver'])
    run('receiver','requester-vm',['test','dynamic-receiver','--engine','vm'])
    run('receiver','requester-native',['test','dynamic-receiver','--engine','native','--release'])
    run('qa','qa-check',['check','dynamic-receiver'])
    for role,label,entry in [('peer','producer','kaspa.archive_smt_full_server.main'),
                             ('peer','server','kaspa.archive_live_smt_client.main'),
                             ('receiver','requester','kaspa.archive_dynamic.main'),
                             ('qa','negative','kaspa.archive_dynamic_negative.main'),
                             ('qa','fault',a.fault_entry)]:
        run(role,label+'-build',['build',entry,'--release','-o',str(out/label)])
    final={role:manifest(SOURCE/role) for role in roles}
    assert final==maps,'build modified staged source'
    rec={'scope':'fresh local native build only; no socket/process execution claimed',
         'compiler':subprocess.check_output([str(blood),'--version'],env=env,text=True).strip(),
         'clang':subprocess.check_output([str(clang),'--version'],env=env,text=True).splitlines()[0],
         'compiler_bundle_sha256':sha(bundle),'approved_delta_sha256':sha(a.approved_delta),
         'source_ledgers':{role:{'files':len(maps[role]),'sha256':sha(WORK/f'{role}-candidate.json')} for role in roles},
         'fresh_build_receipt':ops,'binaries':{f.name:{'sha256':sha(f),'bytes':f.stat().st_size} for f in sorted(out.iterdir())},
         'source_unchanged_after_build':True}
    (WORK/'NATIVE-BUILD-VERIFICATION.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
    print(json.dumps(rec['binaries'],sort_keys=True,indent=2))

if __name__=='__main__':main()
