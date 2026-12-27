#!/usr/bin/env python3
"""FUTURE offline compiler/test runner. Default refuses execution."""
import argparse,hashlib,json,os,pathlib,re,resource,shutil,signal,subprocess,sys,time
sys.dont_write_bytecode=True
from prepare_split import HERE,verify_plan,materialize,stage_verify
BLOOD_PIN='00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88'
CLANG_PIN='0a3c55936ac43954fbe4914e6e73b577ca9e35e75d89ef13d3e28c187f41ca1a'
VM_TESTS=[
 'rootless private fixture constructor exact domain and time',
 'duplicate issue poisons and cannot review or resume',
 'wrong session token and wire mismatch cannot record write',
 'incoming response while a send is pending poisons',
 'nonzero request route, wrong response route and wrong operation type refuse',
 'locator refuses short, duplicate, zero and out of scope hashes',
 'compressed RLE amplification preflight before actual header decoder',
 'hard raw and aggregate operation guards before decode',
 'canonical RLE nearest below 256KiB bound and one extra reference',
 'header chunk count exactly 1024 and one over preflight',
 'injected inconsistent private close and final states denied without completed proof',
 'strict proof wait exact boundary first and subsequent chunk']
COUNT=re.compile(r'ok listed=(\d+) picked=(\d+) executed=(\d+) passed=(\d+) failed=(\d+) skipped=(\d+) refused=(\d+)')
HARD_TMPFS_BYTES=256*1024**2
HOST_MEMORY_RESERVE=int(4.2*1024**3)
PARENT_TMP_RESERVE=int(2.6*1024**3)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def mount_metrics(root):
    v=os.statvfs(root)
    mem=int(next(x.split()[1]for x in open('/proc/meminfo')if x.startswith('MemAvailable:')))*1024
    parent=os.statvfs('/tmp')
    return {'hard_tmpfs_bytes':v.f_blocks*v.f_frsize,'tmpfs_used':(v.f_blocks-v.f_bfree)*v.f_frsize,
      'parent_tmp_free':parent.f_bavail*parent.f_frsize,'host_mem_available':mem}
def readonly(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
def parse_counts(msg,n):
    m=list(COUNT.finditer(msg))
    if len(m)!=1:return False
    _,picked,executed,passed,failed,skipped,refused=map(int,m[0].groups())
    return (picked,executed,passed,failed,skipped,refused)==(n,n,n,0,0,0)
def run(a):
    assert a.execute_offline_tests, 'future explicit offline compile flag required; no peer action'
    port=a.port.resolve(strict=True);prior=a.prior.resolve(strict=True)
    files,plan=verify_plan(port,prior)
    assert len(set(VM_TESTS))==len(VM_TESTS) and all(n in plan['fresh_guard_test_names']for n in VM_TESTS)
    blood=a.blood.resolve(strict=True);clang=a.clang.resolve(strict=True)
    assert sha(blood)==BLOOD_PIN and sha(clang)==CLANG_PIN
    runroot=a.run_dir
    assert not runroot.exists() and runroot.parent.is_dir(),'fresh explicitly selected workspace required'
    fstype=subprocess.check_output(['stat','-f','-c','%T',str(runroot.parent)],text=True).strip()
    if fstype!='tmpfs' or os.statvfs(runroot.parent).f_blocks*os.statvfs(runroot.parent).f_frsize!=HARD_TMPFS_BYTES:
        raise RuntimeError('dedicated hard 256MiB tmpfs required; no fallback')
    assert os.path.ismount(runroot.parent) and not list(runroot.parent.iterdir()) and not readonly(runroot.parent)
    assert os.readlink('/proc/self/ns/net')!=a.outer_netns,'fresh outer network namespace required'
    interfaces=[x.split(':',1)[0].strip() for x in pathlib.Path('/proc/net/dev').read_text().splitlines() if ':' in x]
    assert interfaces==['lo'],('isolated lo-only network namespace',interfaces)
    shared=a.shared_root.resolve(strict=True)
    assert readonly(shared) and readonly('/tmp') and readonly('/workspace/shared'),'source and old cache mounts must be read-only'
    floor=int(1.15*1024**3)
    assert shutil.disk_usage(shared).free>=floor,'shared disk threshold'
    assert a.limit_mib>=32 and a.limit_mib<=220 and a.max_seconds>=1 and a.max_seconds<=900
    # Stage source only + one cache, no prior cache copied. All outputs stay
    # in the fresh controlled workspace; preserve on errors, no cleanup.
    runroot.mkdir(mode=0o700);stage=runroot/'stage';materialize(files,plan,stage)
    logs=runroot/'logs';logs.mkdir(mode=0o700);home=runroot/'home';home.mkdir(mode=0o700);tmp=runroot/'tmp';tmp.mkdir(mode=0o700)
    for n in ('config','data','xdg-cache'):(runroot/n).mkdir(mode=0o700)
    env={k:v for k,v in os.environ.items() if k in ['PATH','LANG','LC_ALL','TZ']}
    env.update({'HOME':str(home.resolve()),'TMPDIR':str(tmp.resolve()),'TMP':str(tmp.resolve()),'TEMP':str(tmp.resolve()),
        'XDG_CACHE_HOME':str((runroot/'xdg-cache').resolve()),'XDG_CONFIG_HOME':str((runroot/'config').resolve()),
        'XDG_DATA_HOME':str((runroot/'data').resolve()),'XDG_RUNTIME_DIR':str(tmp.resolve()),'NO_COLOR':'1','BLOOD_OFFLINE':'1',
        'BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1','PYTHONDONTWRITEBYTECODE':'1','BLOOD_CC':str(clang)})
    if a.clang_lib_dir:env['LD_LIBRARY_PATH']=str(a.clang_lib_dir.resolve(strict=True))
    if a.clang_sysbin:env['PATH']=str(clang.parent)+os.pathsep+str(a.clang_sysbin.resolve(strict=True))+os.pathsep+'/usr/local/bin:/usr/bin:/bin'
    cmd=[str(blood),'--db',str((runroot/'cache').resolve())]
    # Blood binds each DB to one checkout root. Keep independent disabled
    # root's tiny fresh cache in the same kernel-capped tmpfs; never copy old caches.
    disabled_cmd=[str(blood),'--db',str((runroot/'cache-disabled').resolve())]
    outset=time.monotonic();deadline=outset+a.max_seconds;limit=a.limit_mib*1024**2
    results=[];receipt={'scope':'actual future isolated offline compiler/tests only, no current synchronization',
        'stage_ledger_sha256':plan['stage_ledger_sha256'],'stage_source_files':plan['source_files'],
        'stage_source_bytes':plan['source_bytes'],'blood_sha256':BLOOD_PIN,'clang_sha256':CLANG_PIN,
        'filesystem':fstype,'hard_tmpfs_limit_bytes':HARD_TMPFS_BYTES,'monitor_limit_bytes':limit,'readonly_original_mounts':True,
        'outer_lo_only_verified':True,'initial_resources':mount_metrics(runroot.parent),
        'results':results,'complete':False,'authority':False,'network_connected':False,
        'library_vm_groups_passed':0,'library_native_groups_passed':0,'disabled_vm_tests_passed':0,
        'disabled_native_tests_passed':0,'disabled_standalone_exit3_verified':False,
        'private_probe_lanes_matched':0,'privacy_all_probes_verified':False}
    def save():
        tmp_receipt=runroot/'receipt.new';tmp_receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');tmp_receipt.replace(runroot/'RUN-RECEIPT.json')
    def limits():
        # Dedicated tmpfs imposes actual aggregate storage cap. Per-file
        # and process CPU limits supplement parent wall/memory observation.
        resource.setrlimit(resource.RLIMIT_FSIZE,(limit,limit))
        resource.setrlimit(resource.RLIMIT_CPU,(a.max_seconds,a.max_seconds))
    def monitor():
        if time.monotonic()>=deadline:return 'absolute offline test wall limit'
        if shutil.disk_usage(shared).free<floor:return 'shared disk low'
        v=mount_metrics(runroot.parent)
        if v['tmpfs_used']>=limit:return 'private capped tmpfs stop reserve'
        if v['parent_tmp_free']<=PARENT_TMP_RESERVE:return 'parent tmpfs reserve'
        if v['host_mem_available']<=HOST_MEMORY_RESERVE:return 'host memory reserve'
        return None
    def step(label,commands,judge,cwd=None):
        why=monitor()
        if why:raise RuntimeError(why)
        path=logs/(label+'.log')
        with path.open('xb') as out:
            p=subprocess.Popen(commands,cwd=cwd if cwd is not None else stage/'pure',stdout=out,stderr=subprocess.STDOUT,env=env,start_new_session=True,preexec_fn=limits)
            why=None;peak=mount_metrics(runroot.parent)['tmpfs_used']
            try:
                while p.poll() is None:
                    why=monitor();peak=max(peak,mount_metrics(runroot.parent)['tmpfs_used'])
                    if why:break
                    time.sleep(0.1)
            finally:
                if p.poll() is None:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                rc=p.wait()
        msg=path.read_text(errors='replace')
        why=why or monitor()
        ok=not why and judge(rc,msg)
        item={'step':label,'exit':rc,'passed_expected':bool(ok),'log_sha256':sha(path),'log_bytes':path.stat().st_size,'monitor_stop':why,
              'step_peak_tmpfs_used':max(peak,mount_metrics(runroot.parent)['tmpfs_used']),
              'log_text_tail':msg[-12000:].replace(str(runroot),'<capped-tmpfs>').replace(str(shared),'<workspace>'),
              'log_text_tail_is_full':len(msg)<=12000}
        results.append(item);save();print('LANE '+json.dumps(item,sort_keys=True),flush=True)
        if not ok:raise RuntimeError(f'{label} did not meet exact acceptance: see {path.name}')
    def check_ok(rc,msg):return rc==0 and re.search(r'\bok:\s*check\b',msg) is not None
    def lint_ok(rc,msg):return rc==0 and 'ok: 0 lint findings' in msg
    try:
        step('00-blood-version',[str(blood),'--version'],lambda r,m:r==0 and 'blood 0.0.22 (#22a8a91f, store vintage #97d9c993)'in m)
        step('01-clang-version',[str(clang),'--version'],lambda r,m:r==0 and '19.1.7' in m)
        step('02-guard-check',cmd+['check','capture-guard'],check_ok)
        step('03-guard-lint',cmd+['lint','capture-guard'],lint_ok)
        step('03b-disabled-check',disabled_cmd+['check','app'],check_ok,stage/'disabled')
        step('03c-disabled-lint',disabled_cmd+['lint','app'],lint_ok,stage/'disabled')
        # Record independent actual runtime lanes before external privacy
        # harness. Any unsuccessful gate still immediately stops all later work.
        if a.phase in ('vm','all','native'):
            step('05-disabled-vm',disabled_cmd+['test','app','--engine','vm'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')
            receipt['disabled_vm_tests_passed']=1;save()
        if a.phase in ('native','all'):
            step('06-disabled-native-one',disabled_cmd+['test','app','--engine','native'],lambda r,m:r==0 and parse_counts(m,1),stage/'disabled')
            receipt['disabled_native_tests_passed']=1;save()
            binary=runroot/'disabled-entry'
            step('07-disabled-standalone-build',disabled_cmd+['build','kaspa.capturedisabled.main','--release','-o',str(binary.resolve())],lambda r,m:r==0 and 'ok: built' in m,stage/'disabled')
            assert binary.is_file() and os.access(binary,os.X_OK)
            receipt['disabled_binary_sha256']=sha(binary);save()
            step('08-disabled-standalone-exit',[str(binary.resolve())],lambda r,m:r==3 and not m,stage/'disabled')
            receipt['disabled_standalone_exit3_verified']=True;save()
        if a.phase in ('vm','all','native'):
            for i,name in enumerate(VM_TESTS):
                step(f'05-vm-{i:02d}',cmd+['test','capture-guard','--engine','vm','-k',name],lambda r,m:r==0 and parse_counts(m,1))
                receipt['library_vm_groups_passed']=i+1;save()
        if a.phase in ('native','all'):
            step('06-native-all-26',cmd+['test','capture-guard','--engine','native'],lambda r,m:r==0 and parse_counts(m,26))
            receipt['library_native_groups_passed']=26;save()
        # Privacy probe mutation of only two fresh test files. Restore exact
        # baseline even after expected failure or timeout. Never other source.
        probes=json.loads((HERE/'PROBE-MATRIX.json').read_text())
        for i,q in enumerate(probes):
            target=stage/q['target'];baseline=files[q['target']]
            assert target.read_bytes()==baseline
            target.write_text(q['source'])
            try:
                def judge(rc,msg,q=q):
                    if q['expect_success']:return check_ok(rc,msg)
                    # Not a generic non-zero exit: require relevant diagnostic
                    # and the symbol. Unknown diagnostic stops for manual review.
                    if rc!=0 and re.search(q['required_diagnostic_regex'],msg) is not None and q['required_symbol'] in msg:return True
                    # Blood hides these package-private names at load time
                    # with unbound_name. Admit only exact expected symbol
                    # and probe-file diagnostic for the five explicit cases;
                    # the move probe and every other failure remain unchanged.
                    private_names={
                        'outside-private-guard-type':('kaspa.captureguard.Guard',),
                        'outside-private-token-type':('kaspa.captureguard.NextWire',),
                        'outside-private-start':('kaspa.captureguard.start_for_fixture',),
                        'outside-private-wire-getter':('kaspa.captureguard.next_wire_bytes',),
                        'same-spelling-namespace-other-package-not-owner':('start_for_fixture','kaspa.captureguard.start_for_fixture')}
                    if rc!=1:return False
                    lines=[line for line in msg.splitlines() if line.strip()]
                    headers=[line for line in lines if re.match(r'^\[[^]]+\] rejected',line)]
                    if len(headers)!=1:return False
                    if any(re.match(r'(?i)^(error:|warning:|\[)',line) and line!=headers[0]
                        and re.fullmatch(r'error: 1 definition\(s\) refused',line) is None for line in lines):return False
                    return any(re.fullmatch(r'\[load\] rejected unbound_name: '+re.escape(name)+
                        r' \(guardprivacy/probe\.blood\) at guardprivacy/probe\.blood:[0-9]+:[0-9]+',headers[0]) is not None
                        for name in private_names.get(q['case'],()))
                package='guardprivacy' if q['target'].startswith('pure/guardprivacy/') else 'capture-guard'
                step(f'04-privacy-{i:02d}-{q["case"]}',cmd+['check',package],judge)
                receipt['private_probe_lanes_matched']=i+1;save()
            finally:target.write_bytes(baseline)
        stage_verify(stage,plan)
        receipt['privacy_all_probes_verified']=True;save()
        stage_verify(stage,plan)
        receipt['complete']=True;receipt['selected_phase']=a.phase
        receipt['library_vm_expected_groups']=len(VM_TESTS) if a.phase in ('vm','all','native') else 0
        receipt['disabled_vm_expected_groups']=1 if a.phase in ('vm','all','native') else 0
        receipt['library_native_expected_groups']=26 if a.phase in ('native','all') else 0
        receipt['disabled_native_expected_groups']=1 if a.phase in ('native','all') else 0
    except BaseException as e:
        receipt['blocker']=str(e)
        raise
    finally:
        # Check source unchanged, keep logs/cache/stage regardless of outcome.
        try:stage_verify(stage,plan);receipt['final_stage_verified']=True
        except BaseException as e:receipt['final_stage_verified']=False;receipt['complete']=False;receipt['stage_blocker']=str(e)
        receipt['elapsed_seconds']=round(time.monotonic()-outset,3);receipt['final_resources']=mount_metrics(runroot.parent);save()
        print('FINAL_RECEIPT '+json.dumps(receipt,sort_keys=True),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('port',type=pathlib.Path);p.add_argument('prior',type=pathlib.Path)
    p.add_argument('--blood',type=pathlib.Path,required=True);p.add_argument('--clang',type=pathlib.Path,required=True)
    p.add_argument('--clang-lib-dir',type=pathlib.Path);p.add_argument('--clang-sysbin',type=pathlib.Path);p.add_argument('--run-dir',type=pathlib.Path,required=True)
    p.add_argument('--shared-root',type=pathlib.Path,required=True)
    p.add_argument('--outer-netns',required=True);p.add_argument('--execute-offline-tests',action='store_true')
    p.add_argument('--phase',choices=['check','vm','all','native'],default='check')
    p.add_argument('--limit-mib',type=int,default=220);p.add_argument('--max-seconds',type=int,default=600)
    run(p.parse_args())
