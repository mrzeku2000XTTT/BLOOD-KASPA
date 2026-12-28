"""Fresh provider-deadline/QA-review native build; no socket execution."""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

W=Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def read(x):return json.loads(x.read_text())
def manifest(d):
    fs=[f for f in d.rglob('*') if f.is_file()];assert all(not f.is_symlink() for f in fs)
    return {f.relative_to(d).as_posix():sha(f) for f in fs}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--toolchain',type=Path,required=True)
    p.add_argument('--prior-build',type=Path,required=True)
    p.add_argument('--qa-stage',type=Path,required=True)
    a=p.parse_args();tool=a.toolchain.resolve(strict=True);prior=a.prior_build.resolve(strict=True);qa=a.qa_stage.resolve(strict=True)
    blood=tool/'blood-dist/blood';clang=tool/'debian/usr-root/usr/lib/llvm-19/bin/clang';bundle=tool/'blood-0.0.22-linux-x86_64.tar.gz'
    assert sha(bundle)=='f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b'
    updates=read(W/'APPROVED-DELTA.json');roles=('peer','receiver','qa','component');maps={}
    assert set(updates)=={'peer','qa'} and set(updates['peer'])=={'smt-live-client/peer_service.blood'} and set(updates['qa'])=={'dynamic-receiver/negative_entry.blood','dynamic-receiver/fault_entry.blood'}
    for role in roles:
        old=read(prior/f'{role}-candidate.json')
        assert old==read(W/f'{role}-baseline.json')==manifest(prior/'source'/role)
        expected=dict(old,**updates.get(role,{}));assert expected==read(W/f'{role}-candidate.json')==manifest(W/'source'/role)
        maps[role]=expected
    assert maps['qa']==read(qa/'QA-CANDIDATE-SHA256.json')==manifest(qa/'source')
    checked=read(qa/'QA-CHECK-LINT.json');assert checked['passed_all'] and checked['no_capability_expansion'] and checked['candidate_ledger_sha256']==sha(W/'qa-candidate.json')
    old_build=read(prior/'NATIVE-BUILD-VERIFICATION.json')
    log=W/'logs';db=W/'compiler-db';bin=W/'bin'
    assert not any(x.exists() for x in (log,db,bin))
    for x in (log,db,bin):x.mkdir()
    env=dict(os.environ);env.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PATH=str(clang.parent)+':'+os.environ.get('PATH',''),LD_LIBRARY_PATH=str(tool/'debian/usr-root/usr/lib/x86_64-linux-gnu')+':'+str(clang.parent.parent/'lib'))
    ops=[]
    def save(): (W/'BUILD-OPS.json').write_text(json.dumps(ops,sort_keys=True,indent=2)+'\n')
    # Preserve exact previously verified source-only check evidence without
    # recasting unchanged component/requester as new tests. No reused binaries.
    expected_names={'component':{'component-check','component-vm','component-native'},'receiver':{'requester-check','requester-lint','requester-vm','requester-native'}}
    for role,names in expected_names.items():
        records=[x for x in old_build['fresh_build_receipt'] if x['name'] in names and x['role']==role];assert {x['name'] for x in records}==names
        for x in records:
            f=prior/'logs'/f"{x['name']}.txt";assert x['rc']==0 and sha(f)==x['log_sha256']
            shutil.copyfile(f,log/f.name);ops.append(dict(x,evidence='identical previous BK004 source ledger; not rerun in deadline correction'))
    for x in checked['operations']:
        f=qa/'logs'/f"{x['name']}.txt";assert x['rc']==0 and sha(f)==x['raw_log_sha256']
        shutil.copyfile(f,log/f.name);ops.append({'role':'qa','name':x['name'],'args':x['args'],'rc':x['rc'],'log_sha256':x['raw_log_sha256'],'evidence':'fresh full QA check/lint on exact equal V2 source map, separate stage'})
    save()
    def run(role,name,args):
        cmd=[str(blood),'--db',str(db/role),*args];f=log/(name+'.txt');start=time.monotonic();print(name,flush=True)
        with f.open('xb') as o:t=subprocess.run(cmd,cwd=W/'source'/role,env=env,stdout=o,stderr=subprocess.STDOUT,timeout=360)
        ops.append({'role':role,'name':name,'args':args,'rc':t.returncode,'duration_seconds':round(time.monotonic()-start,3),'log_sha256':sha(f)});save()
        if t.returncode:
            print(f.read_text(),file=sys.stderr);raise SystemExit(t.returncode)
    run('peer','provider-check',['check','smt-live-client'])
    run('peer','provider-lint',['lint','smt-live-client'])
    run('peer','provider-vm',['test','smt-live-client','--engine','vm'])
    run('peer','provider-native',['test','smt-live-client','--engine','native','--release'])
    for role,name,entry in [('peer','producer','kaspa.archive_smt_full_server.main'),('peer','server','kaspa.archive_live_smt_client.main'),('receiver','requester','kaspa.archive_dynamic.main'),('qa','negative','kaspa.archive_dynamic_negative.main'),('qa','fault','kaspa.archive_bk004_fault.main')]:
        run(role,name+'-build',['build',entry,'--release','-o',str(bin/name)])
    assert all(manifest(W/'source'/role)==maps[role] for role in roles)
    receipt={'scope':'versioned fresh native builds and changed provider checks; prior unchanged component/requester check evidence and separately fresh V2 QA lint are explicitly identified; no socket claims',
     'compiler':subprocess.check_output([str(blood),'--version'],env=env,text=True).strip(),'clang':subprocess.check_output([str(clang),'--version'],env=env,text=True).splitlines()[0],
     'compiler_bundle_sha256':sha(bundle),'approved_delta_sha256':sha(W/'APPROVED-DELTA.json'),'prior_build_receipt_sha256':sha(prior/'NATIVE-BUILD-VERIFICATION.json'),'separate_v2_qa_receipt_sha256':sha(qa/'QA-CHECK-LINT.json'),
     'source_ledgers':{role:{'files':len(maps[role]),'sha256':sha(W/f'{role}-candidate.json')} for role in roles},
     'fresh_build_receipt':ops,'binaries':{f.name:{'sha256':sha(f),'bytes':f.stat().st_size}for f in sorted(bin.iterdir())},'source_unchanged_after_build':True}
    (W/'NATIVE-BUILD-VERIFICATION.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt['binaries'],indent=2,sort_keys=True),flush=True)
if __name__=='__main__':main()
