#!/usr/bin/env python3
"""Fresh native process archive IBD shard-journal durability proof.

Consumes original independently pinned actual *received* transcript and local
complement. Controlled SIGKILL occurs after exactly two stable redo objects
and verified unchanged old active manifest. No public peer or current state.
"""
import argparse, hashlib, json, os, pathlib, selectors, shutil, signal, subprocess, sys, time
sys.dont_write_bytecode=True
from oracle import build, sha

H=pathlib.Path(__file__).resolve().parent
MARKER='active.manifest'
SCOPE='archival skip-PoW journal only'
FIELDS=('archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed')
TIMEOUT=480
def tree(prefix):
    out={}
    for f in prefix.parent.glob(prefix.name+'-*'):
        assert f.is_file() and not f.is_symlink(),f
        out[f.name[len(prefix.name)+1:]]=f.read_bytes()
    return out
def hashes(data):return {k:sha(v) for k,v in sorted(data.items())}
def compare_report(data,want):
    assert data['scope']==SCOPE
    for field in FIELDS: assert data[field]==want[field],(field,data[field],want[field])
    assert set(data)==set(FIELDS)|{'scope'}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--exe',type=pathlib.Path,required=True)
    parser.add_argument('--local',type=pathlib.Path,required=True)
    parser.add_argument('--wire',type=pathlib.Path,required=True)
    parser.add_argument('--out',type=pathlib.Path,required=True)
    p=parser.parse_args()
    exe,local,wire,out=(x.resolve() for x in (p.exe,p.local,p.wire,p.out))
    assert exe.is_file() and local.is_file() and wire.is_file()
    assert not out.exists()
    out.mkdir(parents=True)
    prefix=out/'archive'
    d,objects=build()
    assert json.loads((H/'oracle.json').read_text())==d
    lp,wp=d['local_pin'],d['transcript_pin']
    assert sha(local.read_bytes())==lp and sha(wire.read_bytes())==wp
    main_inputs={str(x):sha(x.read_bytes()) for x in (exe,local,wire)}
    g=d['generations']
    checks=[];t0=time.monotonic()
    def expected(rev):
        files={}
        for j in range(rev+1):
            names=g[j]['objects']+['manifest-'+g[j]['digest']]
            files.update({n:objects[n]for n in names})
        files[MARKER]=objects['manifest-'+g[rev]['digest']]
        return files
    def verify(prefix, exp):
        data=tree(prefix);assert data.keys()==exp.keys(),(set(data)-set(exp),set(exp)-set(data))
        for f,v in exp.items():assert data[f]==v,('exact byte mismatch',f,sha(data[f]),sha(v))
        return data
    def args(mode,path,local_pin=lp,wire_pin=wp,flag='--archive-skip-pow-only'):
        return [str(exe),mode,str(path),str(local),local_pin,str(wire),wire_pin,flag]
    def run(mode,path,want=None,expected_error=None,expected_code=2,local_pin=lp,wire_pin=wp,flag='--archive-skip-pow-only',before=None,label=None):
        start=time.monotonic()
        r=subprocess.run(args(mode,path,local_pin,wire_pin,flag),capture_output=True,text=True,timeout=TIMEOUT)
        if want is not None:
            assert r.returncode==0,(mode,r.returncode,r.stdout,r.stderr)
            assert not r.stderr,(mode,r.stderr)
            report=json.loads(r.stdout);compare_report(report,want)
            item=dict(case=label or mode,code=r.returncode,revision=report['revision'],row=report['row'],digest=report['digest'],verified_disk_root=report['verifiedDiskRoot'],canonical_rows=report['canonicalRows'])
        else:
            assert r.returncode==expected_code,(mode,r.returncode,r.stdout,r.stderr)
            assert r.stdout.strip()=='' and (expected_error is None or r.stderr.strip()==expected_error),(mode,r.stdout,r.stderr,expected_error)
            item=dict(case=label or mode,code=r.returncode,refusal=r.stderr.strip() or 'argument refusal')
        if before is not None:
            assert tree(path)==before,(mode,'refused/readonly call changed filesystem')
            item['exact_files_unchanged']=len(before)
        item['elapsed_seconds']=round(time.monotonic()-start,3);checks.append(item);print(item,flush=True)
        return item
    # Absent marker cannot be opened, and real pinned proof is required before
    # any usable seed. One positive seed, exact immutable objects observed.
    run('status-low',prefix,expected_error='Missing',before={},label='empty path read refusal')
    run('seed',prefix,expected_error='ArchiveProofRejected',local_pin='00'*32,before={},label='wrong independent local proof pin cannot seed')
    run('seed',prefix,want=g[0])
    g0=verify(prefix,expected(0));assert len(g0)==18
    run('seed',prefix,want=g[0],before=g0,label='seed idempotence')
    run('inverse',prefix,expected_error='Stale',before=g0,label='cannot jump from genesis generation0 to inverse2')
    # Actual separate process. The explicit lab stage command performs stable
    # writes for only two redo objects, reopens the old state, emits status,
    # then reads stdin. Parent checks exact bytes+old pointer and kills it.
    stage_start=time.monotonic()
    child=subprocess.Popen(args('stage',prefix),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=False)
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(child.stdout,selectors.EVENT_READ)
            assert sel.select(TIMEOUT),'stage process did not report stable shard boundary'
        line=child.stdout.readline()
        assert line and child.poll() is None,(line,child.returncode)
        report=json.loads(line);compare_report(report,g[0])
        staged=dict(g0)
        for n in g[1]['objects'][:2]:
            assert n not in staged;staged[n]=objects[n]
        assert len(staged)==len(g0)+2
        stage_disk=verify(prefix,staged)
        assert stage_disk[MARKER]==g0[MARKER] and 'manifest-'+g[1]['digest'] not in stage_disk
        child.kill();remaining,stderr=child.communicate(timeout=30)
        assert child.returncode==-signal.SIGKILL and not remaining and not stderr,(child.returncode,remaining,stderr)
    finally:
        if child.poll() is None:
            child.kill();child.communicate()
    assert tree(prefix)==staged
    item=dict(case='actual SIGKILL after 2 stable immutable redo objects, old pointer reverified',code=child.returncode,old_active=g[0]['digest'],new_objects=g[1]['objects'][:2],active_generation_still=0,exact_files=len(staged),elapsed_seconds=round(time.monotonic()-stage_start,3))
    checks.append(item);print(item,flush=True)
    run('status-low',prefix,want=g[0],before=staged,label='fresh process recovery old row206 after SIGKILL')
    run('status-high',prefix,expected_error='Identity',before=staged,label='partial staged successor is not active')
    run('advance',prefix,want=g[1])
    g1=verify(prefix,expected(1));assert all(g1[n]==v for n,v in staged.items()if n!=MARKER)
    run('status-high',prefix,want=g[1],before=g1,label='fresh process row320 replay all canonical disk UTXOs')
    run('advance',prefix,want=g[1],before=g1,label='advance idempotence')
    run('status-low',prefix,expected_error='Identity',before=g1,label='wrong older witness refused')
    run('inverse',prefix,expected_error='ArchiveProofRejected',wire_pin='11'*32,before=g1,label='wrong actual transcript pin cannot roll back')
    run('inverse',prefix,expected_code=3,flag='--current',before=g1,label='current-mode attempt refused before state mutation')
    # Corrupt independent copies only, never original physical evidence or
    # main archive. Verify refusal leaves even the corrupt input unmodified.
    def clone(name,data):
        d=out/name;d.mkdir();x=d/'archive'
        for n,v in data.items():(d/(x.name+'-'+n)).write_bytes(v)
        return x
    bad=clone('corrupt-shard',g1);n=g[1]['objects'][0]
    f=bad.parent/(bad.name+'-'+n)
    a=bytearray(f.read_bytes());a[-1]^=1;f.write_bytes(a)
    bad_tree=tree(bad)
    run('status-high',bad,expected_error='Corrupt',before=bad_tree,label='corrupted active redo checksum/digest refusal')
    lost=clone('missing-shard',g1);n=g[1]['objects'][1];(lost.parent/(lost.name+'-'+n)).unlink()
    run('status-high',lost,expected_error='Missing',before=tree(lost),label='missing referenced redo object refusal')
    badp=clone('corrupt-pointer',g1);f=badp.parent/(badp.name+'-'+MARKER)
    a=bytearray(f.read_bytes());a[-1]^=1;f.write_bytes(a)
    run('status-high',badp,expected_error='Corrupt',before=tree(badp),label='corrupted active manifest refusal')
    assert tree(prefix)==g1
    run('inverse',prefix,want=g[2])
    g2=verify(prefix,expected(2));assert all(g2[n]==v for n,v in g1.items()if n!=MARKER)
    run('status-inverse',prefix,want=g[2],before=g2,label='fresh process actual row206 inverse recovery')
    run('inverse',prefix,want=g[2],before=g2,label='inverse idempotence')
    run('advance',prefix,expected_error='Stale',before=g2,label='stale forward plan cannot overwrite rollback revision2')
    run('seed',prefix,expected_error='Existing',before=g2,label='older seed cannot overwrite rollback revision2')
    run('status-low',prefix,expected_error='Identity',before=g2,label='same root/rows at different revision not same generation')
    assert {str(x):sha(x.read_bytes())for x in (exe,local,wire)}==main_inputs
    # Exact immutable predecessor content retained at each revision, and the
    # source independently verified a full rollback to the same actual root.
    assert g[0]['root']==g[2]['root'] and g[0]['canonicalSortedDigest']==g[2]['canonicalSortedDigest']
    assert g[0]['digest']!=g[2]['digest'] and g[1]['root']!=g[2]['root']
    result=dict(scope=d['scope'],archive_sha256=d['archive_sha256'],binary_sha256=main_inputs[str(exe)],
        independent_oracle_sha256=sha((H/'oracle.json').read_bytes()),oracle_source_sha256=sha((H/'oracle.py').read_bytes()),
        verifier_sha256=sha(pathlib.Path(__file__).read_bytes()),proof_receipt=d['actual_proof_receipt'],original_source_pin=d['source_pin'],
        local_sha256=lp,actual_received_transcript_sha256=wp,actual_application_events=d['events'],actual_received_rows=d['received_rows'],
        generation_reports=g,checks=checks,case_count=len(checks),actual_sigkill=True,input_files_unchanged=True,
        exact_original_objects_retained=True,final_file_count=len(g2),final_files=hashes(g2),
        current_admission_allowed=False,active_current_state_write_allowed=False,
        crash_scope='controlled actual SIGKILL after stable two-object staging before pointer publish; not simulated power loss or kill inside pointer write',
        elapsed_seconds=round(time.monotonic()-t0,3))
    (out/'verification.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('PASS actual independent archive IBD 206→320→206 durability:',len(checks),'fresh-process checks;',len(g2),'exact final files',flush=True)
if __name__=='__main__':main()
