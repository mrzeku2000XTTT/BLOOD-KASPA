"""Strict, full package QA check and lint; no release builds or socket activity."""
import argparse, hashlib, json, os, subprocess
from pathlib import Path

W=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(root):
    files=[f for f in root.rglob('*') if f.is_file()]
    assert all(not f.is_symlink() for f in files)
    return {f.relative_to(root).as_posix():sha(f) for f in files}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--toolchain',type=Path,required=True)
    p.add_argument('--role',choices=['pr138','pr143'],required=True)
    p.add_argument('--revision',choices=['v1','v2'],default='v1')
    p.add_argument('--delta',type=Path,required=True,help='approved exact path-hash map for the role')
    p.add_argument('--baseline-source',type=Path,required=True,help='immutable baseline source-only stage')
    p.add_argument('--receipt-name',default='QA-CHECK-LINT.json')
    a=p.parse_args();tg=a.toolchain.resolve(strict=True);r=W/(a.role if a.revision=='v1' else a.role+'-v2')
    source=r/'source';base=a.baseline_source.resolve(strict=True);delta=json.loads(a.delta.read_text())
    old=json.loads((r/'BASE-QA-SHA256.json').read_text())
    assert manifest(base)==old
    accepted={'dynamic-receiver/negative_entry.blood'}|({'dynamic-receiver/fault_entry.blood'} if a.role=='pr143' else set())
    assert set(delta)==accepted
    for n,h in delta.items():
        before=(base/n).read_bytes();after=(source/n).read_bytes()
        assert sha(source/n)==h
        # This correction narrows explicit needs only. Check exact removal in
        # run's needs, not an unrelated edit to the network/call implementation.
        needle=b',std.sys.Process} fails {grpc.Status,std.sys.IoError}'
        assert before.count(needle)==1
        expected_bytes=before.replace(needle,b'} fails {grpc.Status,std.sys.IoError}',1)
        if a.revision=='v2':
            label=b'negative handshake fixture' if n.endswith('/negative_entry.blood') else b'archive fault fixture'
            for old_catch,reported in [(b'catch{_=>false}',b'catch{_=>{std.sys.Stdio.eprintln("'+label+b' exchange failed");false}}'),(b'catch{_=>1}',b'catch{_=>{std.sys.Stdio.eprintln("'+label+b' startup failed");1}}')]:
                assert expected_bytes.count(old_catch)==1
                expected_bytes=expected_bytes.replace(old_catch,reported,1)
        assert after==expected_bytes
    expected=dict(old,**delta);assert manifest(source)==expected
    (r/'QA-CANDIDATE-SHA256.json').write_text(json.dumps(expected,sort_keys=True,indent=2)+'\n')
    log=r/'logs';assert not log.exists();log.mkdir()
    db=r/'db';assert not db.exists()
    blood=tg/'blood-dist/blood';bundle=tg/'blood-0.0.22-linux-x86_64.tar.gz'
    assert sha(bundle)=='f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b'
    clang=tg/'debian/usr-root/usr/lib/llvm-19/bin/clang'
    env=dict(os.environ);env.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',NO_COLOR='1',PATH=str(clang.parent)+':'+os.environ.get('PATH',''),LD_LIBRARY_PATH=str(tg/'debian/usr-root/usr/lib/x86_64-linux-gnu')+':'+str(clang.parent.parent/'lib'))
    ops=[]
    for name,args in [('qa-check',['check','dynamic-receiver','--all-errors','--no-color']),('qa-lint',['lint','dynamic-receiver','--no-color'])]:
        f=log/(name+'.txt')
        with f.open('xb') as o:
            t=subprocess.run([str(blood),'--db',str(db),*args],cwd=source,env=env,stdout=o,stderr=subprocess.STDOUT,timeout=180)
        text=f.read_text()
        print(a.role,name,'rc=',t.returncode,flush=True);print(text,flush=True)
        ops.append({'name':name,'args':args,'rc':t.returncode,'raw_log_sha256':sha(f),'log_utf8_bytes':f.stat().st_size,'full_log_retained':True})
    assert manifest(source)==expected and manifest(base)==old
    receipt={'scope':'versioned QA driver capability-reduction, full package checker and lint; no release build, no sockets',
             'role':a.role,'revision':a.revision,'compiler':subprocess.check_output([str(blood),'--version'],env=env,text=True).strip(),
             'bundle_sha256':sha(bundle),'base_ledger_sha256':sha(r/'BASE-QA-SHA256.json'),
             'candidate_ledger_sha256':sha(r/'QA-CANDIDATE-SHA256.json'),'source_count':len(expected),'delta':delta,
             'same_package_manifest':sha(source/'dynamic-receiver/package.blood')==old['dynamic-receiver/package.blood'],
             'only_unused_process_need_removed':a.revision=='v1','fixed_safe_diagnostics_on_existing_error_paths_no_need_change':a.revision=='v2','all_other_source_hashes_unchanged':True,'no_capability_expansion':True,
             'operations':ops,'passed_all':all(o['rc']==0 for o in ops)}
    (r/a.receipt_name).write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    if not receipt['passed_all']:raise SystemExit(1)
if __name__=='__main__':main()
