#!/usr/bin/env python3
"""Actual single-stream archive cold recovery / cross-store ordering.

Two explicit supervised native process pause points: after completed proof
journal before ANY state write, and after exact row206 low state before
publishing row320. This verifies ordering/recovery, not cross-store atomicity.
"""
from pathlib import Path
import argparse,hashlib,json,selectors,signal,subprocess,sys,time
sys.dont_write_bytecode=True
from oracle import build,sha
H=Path(__file__).resolve().parent
TIMEOUT=600
STATE_KEYS=('archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed')
def tree(p):
    out={}
    for f in p.parent.glob(p.name+'-*'):
        assert f.is_file() and not f.is_symlink(),f
        out[f.name[len(p.name)+1:]]=f.read_bytes()
    return out
def main():
    p=argparse.ArgumentParser()
    for n in ('exe','capture','source','plan','local','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();exe,capture,source,plan,local,out=(getattr(a,n).resolve()for n in ('exe','capture','source','plan','local','out'))
    assert not out.exists();out.mkdir(parents=True)
    d,whole,proof,states,wrong_point,wrong_body=build(capture)
    assert json.loads((H/'oracle.json').read_text())==d
    main_inputs={str(x):sha(x.read_bytes())for x in (exe,capture,source,plan,local)}
    assert main_inputs[str(source)]==d['source_pin'] and main_inputs[str(plan)]==d['trust_plan_pin'] and main_inputs[str(local)]==d['local_pin']
    wire=out/'actual-combined.bin';wire.write_bytes(whole)
    bad1=out/'wrong-point.bin';bad1.write_bytes(wrong_point)
    bad2=out/'wrong-body.bin';bad2.write_bytes(wrong_body)
    trunc=out/'truncated.bin';trunc.write_bytes(whole[:-1])
    badlocal=out/'wrong-local.bin';lb=bytearray(local.read_bytes());lb[-1]^=1;badlocal.write_bytes(lb)
    # The complete prior native source proof raw is not stored in compiled
    # consumer. Actual received significant envelopes only; verify separately.
    raw=json.loads(capture.read_text())['events'];b=exe.read_bytes()
    significant=[bytes.fromhex(x['wire_hex'])for x in raw if x['direction']=='recv' and x['field'] in (25,51,57,66)]
    assert len(significant)==169 and all(x not in b and x.hex().encode() not in b for x in significant)
    dpath=out/'main';dpath.mkdir();pp=dpath/'proof';sp=dpath/'state'
    z=d['unified_receipt'];sg=d['state_generations']
    def expected(rev,barrier='none'):
        state=None if rev is None else {'scope':'archival skip-PoW journal only',**{k:sg[rev][k]for k in STATE_KEYS}}
        return dict(z,barrier=barrier,state=state)
    def verify(p,want):
        seen=tree(p)
        assert set(seen)==set(want),(p,set(seen)-set(want),set(want)-set(seen))
        assert seen==want,[(n,sha(seen[n]),sha(v))for n,v in want.items()if seen[n]!=v]
        return seen
    checks=[];started=time.monotonic()
    def args(mode,pfx=pp,sfx=sp,inp=wire,wire_pin=None,flag='--archive-skip-pow-only',local_input=local):
        return [str(exe),mode,str(pfx),str(sfx),str(source),str(plan),str(local_input),str(inp),wire_pin or sha(inp.read_bytes()),flag]
    def run(mode,pfx=pp,sfx=sp,rev=None,positive=False,error=None,code=2,inp=wire,wire_pin=None,flag='--archive-skip-pow-only',unchanged=True,label=None,local_input=local):
        t=time.monotonic();before=(tree(pfx),tree(sfx))
        x=subprocess.run(args(mode,pfx,sfx,inp,wire_pin,flag,local_input),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=TIMEOUT)
        if positive:
            exp=expected(rev);assert x.returncode==0 and not x.stderr,(mode,x.returncode,x.stdout,x.stderr)
            r=json.loads(x.stdout);assert r==exp,[(k,r.get(k),v)for k,v in exp.items()if r.get(k)!=v]
            info=dict(code=0,revision=rev,row=r['state']['row'],root=r['state']['verifiedDiskRoot'],identity=r['identity'])
        else:
            assert x.returncode==code and not x.stdout.strip() and (error is None or x.stderr.strip()==error),(mode,x.returncode,x.stdout,x.stderr)
            info=dict(code=code,refusal=x.stderr.strip() or 'argument refusal')
        if unchanged:
            assert (tree(pfx),tree(sfx))==before,(mode,'unexpected proof or state mutation')
            info['exact_proof_files_unchanged']=len(before[0]);info['exact_state_files_unchanged']=len(before[1])
        info.update(case=label or mode,elapsed_seconds=round(time.monotonic()-t,3));checks.append(info);print(info,flush=True)
    def barrier(mode,rev,barrier_name):
        # Deliberate CLI lab barrier emits fully proved receipt and blocks.
        # At that actual process boundary parent verifies both exact stores.
        t=time.monotonic();c=subprocess.Popen(args(mode),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            with selectors.DefaultSelector()as s:
                s.register(c.stdout,selectors.EVENT_READ);assert s.select(TIMEOUT),'barrier not reached'
            ln=c.stdout.readline();assert ln and c.poll() is None
            report=json.loads(ln);want=expected(rev,barrier_name)
            assert report==want,[(k,report.get(k),v)for k,v in want.items()if report.get(k)!=v]
            verify(pp,proof);verify(sp,{} if rev is None else states[rev])
            c.kill();other,err=c.communicate(timeout=30)
            assert c.returncode==-signal.SIGKILL and not other and not err,(c.returncode,other,err)
        finally:
            if c.poll() is None:c.kill();c.communicate()
        verify(pp,proof);verify(sp,{} if rev is None else states[rev])
        info=dict(case='actual SIGKILL at '+barrier_name,code=c.returncode,proof_files=len(proof),state_files=0 if rev is None else len(states[rev]),state_revision=rev,
            identity=report['identity'],elapsed_seconds=round(time.monotonic()-t,3))
        checks.append(info);print(info,flush=True)
    def clone(name,pfiles,sfiles):
        p=out/name;p.mkdir();x=p/'proof';y=p/'state'
        for prefix,files in [(x,pfiles),(y,sfiles)]:
            for n,w in files.items():(p/(prefix.name+'-'+n)).write_bytes(w)
        return x,y
    # All caller-provided bytes must form one exact independently pinned
    # original transfer; wrong SHA/recomputed alternate raw/truncation refuse.
    run('run',wire_pin='00'*32,error='Whole',label='wrong supplied entire-stream SHA',unchanged=True)
    run('run',inp=trunc,error='Whole',label='truncated combined stream with recomputed SHA',unchanged=True)
    run('run',inp=bad1,error='Whole',label='wrong original point in otherwise complete combined stream',unchanged=True)
    run('run',inp=bad2,error='Whole',label='mutated original ordinary body byte with recomputed SHA',unchanged=True)
    run('run',local_input=badlocal,error='History',label='wrong independent local complement before any proof or state write')
    assert not tree(pp) and not tree(sp)
    # Positive ordered cross-store recovery from same actual combined stream.
    barrier('stop-after-proof',None,'proof-complete-before-state')
    run('status-high',error='Storage',label='fresh cold proof-only, high state absent')
    run('status-low',error='Storage',label='fresh cold proof-only, low state absent')
    run('run',inp=bad2,error='Whole',label='complete proof cannot authorize different ordinary state input')
    assert tree(pp)==proof and not tree(sp)
    barrier('stop-after-low',0,'low-state-before-advance')
    run('status-low',rev=0,positive=True,label='fresh cold row206 recovery exact original commitment')
    run('status-high',error='Storage',label='low state cannot impersonate unpublished high state')
    run('run',rev=1,positive=True,unchanged=False,label='resume from interrupted low state to exact row320')
    verify(pp,proof);verify(sp,states[1])
    run('status-high',rev=1,positive=True,label='fresh high state recovery rebinds entire stream')
    run('run',rev=1,positive=True,label='idempotent cold run whole same-stream input')
    # Independent copies: proof active pointer rolled back to earlier retained
    # phase while high state remains. This does not grant current/archival
    # active high-state access through an incomplete proof gate.
    q,t=clone('proof-phase2-high-state',proof,states[1]);pin=bytes.fromhex(d['expected_phase2_proof_digest']);a=b'KBPABP01'+pin
    (q.parent/(q.name+'-active')).write_bytes(a+hashlib.sha256(a).digest())
    run('status-high',q,t,error='Binding',label='incomplete retained proof cannot authorize existing high state')
    run('run',q,t,inp=bad2,error='Whole',label='wrong combined stream with incomplete proof and existing high state refuses')
    run('run',q,t,rev=1,positive=True,unchanged=False,label='exact whole stream repairs copied earlier proof pointer while retaining high state bytes')
    verify(q,proof);verify(t,states[1])
    q,t=clone('proof-object-corrupt',proof,states[1])
    f=q.parent/(q.name+'-stage-'+d['stage_digests'][1]);a=bytearray(f.read_bytes());a[-1]^=1;f.write_bytes(a)
    run('status-high',q,t,error='Bundle',label='corrupt durable trusted stage blocks high-state status')
    q,t=clone('state-object-corrupt',proof,states[1])
    name=sg[1]['objects'][0];f=t.parent/(t.name+'-'+name);a=bytearray(f.read_bytes());a[-1]^=1;f.write_bytes(a)
    run('run',q,t,error='Storage',label='corrupt existing high state cannot be silently reseeded')
    run('run',flag='--current',code=3,label='current mode refused before any proof or state write')
    run('stop-after-proof',error='Storage',label='proof-only barrier refuses existing high state')
    run('stop-after-low',error='Storage',label='low-only barrier refuses existing high state')
    verify(pp,proof);verify(sp,states[1])
    run('inverse',rev=2,positive=True,unchanged=False,label='explicit original row320→206 inverse')
    verify(pp,proof);verify(sp,states[2])
    run('status-inverse',rev=2,positive=True,label='fresh inverse state recovery whole proof rechecked')
    run('run',error='Storage',label='stale forward cannot overwrite revision2 inverse')
    assert all(states[2][n]==b for n,b in states[1].items()if n!='active.manifest')
    assert {str(x):sha(x.read_bytes())for x in (exe,capture,source,plan,local)}==main_inputs
    assert wire.read_bytes()==whole
    final=dict(scope=d['scope'],actual_capture_sha256=d['actual_capture_sha256'],actual_same_stream_transport_pin=d['actual_same_stream_transport_pin'],combined_sha256=d['combined_sha256'],combined_bytes=d['combined_bytes'],
       actual_single_stream_events=456,proof_events=317,ordinary_events=139,combined_identity=z['identity'],prior_identity=z['priorJoinedIdentity'],
       binary_sha256=main_inputs[str(exe)],oracle_sha256=sha((H/'oracle.json').read_bytes()),oracle_source_sha256=sha((H/'oracle.py').read_bytes()),verifier_sha256=sha(Path(__file__).read_bytes()),
       report=z,exact_proof_files=len(proof),exact_low_state_files=len(states[0]),exact_high_state_files=len(states[1]),exact_inverse_state_files=len(states[2]),
       proof_files={n:sha(b)for n,b in sorted(proof.items())},final_state_files={n:sha(b)for n,b in sorted(states[2].items())},actual_sigkill_count=2,
       checks=checks,case_count=len(checks),actual_sigkill_boundaries=['proof-complete-before-state','low-state-before-advance'],cross_store_atomicity_claimed=False,
       input_files_unchanged=True,embedded_significant_received_envelopes=0,checked_absent_received_envelopes=len(significant),prior_immutable_bytes_retained=True,
       current_admission_allowed=False,active_current_state_write_allowed=False,elapsed_seconds=round(time.monotonic()-started,3))
    (out/'verification.json').write_text(json.dumps(final,indent=2,sort_keys=True)+'\n')
    print('PASS actual same-stream native ordered cross-store recovery',len(checks),'checks two SIGKILLs',flush=True)
if __name__=='__main__':main()
