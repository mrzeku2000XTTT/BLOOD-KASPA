#!/usr/bin/env python3
"""Actual native physical-only joint pointer crash/restart lab on exact
independently regenerated original archive bytes; never mints typed Proof.
"""
from pathlib import Path
import argparse,hashlib,json,os,selectors,signal,subprocess,time
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def tree(p):
    out={}
    for x in p.parent.glob(p.name+'-*'):
        assert x.is_file() and not x.is_symlink();out[x.name[len(p.name)+1:]]=x.read_bytes()
    return out
def main():
    a=argparse.ArgumentParser()
    for x in ('exe','input-prefix','out'):a.add_argument('--'+x,type=Path,required=True)
    a.add_argument('--outer-network-namespace',required=True);q=a.parse_args()
    ns=os.readlink('/proc/self/ns/net');interfaces=[x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]
    assert ns!=q.outer_network_namespace and interfaces==['lo']
    exe,inp,out=[getattr(q,x).resolve()for x in ('exe','input_prefix','out')]
    assert not out.exists();out.mkdir(parents=True);prefix=out/'archive'
    fixture=json.loads((H/'oracle.json').read_text());obj=tree(inp);assert {n:sha(v)for n,v in sorted(obj.items())}==fixture['objects']
    gens=fixture['generations'];assert len(gens)==6 and len(obj)==251
    checked=[];t0=time.monotonic()
    def expected(step):
        a={n:obj[n]for n in gens[step]['all_objects_so_far']}
        a['active.manifest']=obj['chain-manifest-'+gens[step]['joint']]
        return a
    def verify(p,want):
        got=tree(p);assert got==want,(set(got)-set(want),set(want)-set(got),[(n,sha(got[n]),sha(v))for n,v in want.items()if n in got and got[n]!=v][:8]);return got
    def message(step):
        g=gens[step];return f"RAW PHYSICAL ONLY STEP {step} ROW {g['row']} COUNT {g['count']} ROOT {g['root']} JOINT {g['joint']}\n"
    def args(mode,step,p=prefix,source=inp,flag='--raw-archive-physical-lab-only'):return [str(exe),mode,str(p),str(source),str(step),flag]
    def run(mode,step,p=prefix,source=inp,ok=False,error=None,code=2,flag='--raw-archive-physical-lab-only',unchanged=True,label=None):
        old=tree(p);t=time.monotonic();r=subprocess.run(args(mode,step,p,source,flag),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=480)
        if ok:
            assert r.returncode==0 and r.stdout==message(step) and not r.stderr,(mode,step,r.returncode,r.stdout,r.stderr)
            x=dict(code=0,step=step,row=gens[step]['row'],root=gens[step]['root'],joint=gens[step]['joint'])
        else:
            assert r.returncode==code and not r.stdout.strip()and(error is None or r.stderr.strip()==error),(mode,r.returncode,r.stdout,r.stderr)
            x=dict(code=code,refusal=r.stderr.strip()or'argument refusal')
        if unchanged:assert tree(p)==old;x['files_unchanged']=len(old)
        x.update(case=label or mode,elapsed_seconds=round(time.monotonic()-t,3));checked.append(x);print(x,flush=True)
    def crash(step,partial):
        mode='stage-partial'if partial else'stage-all';old=expected(step-1);pending=dict(old)
        for n in gens[step]['stage_order']:
            pending[n]=obj[n]
            if partial and n.startswith('chain-page-'):break
        t=time.monotonic();child=subprocess.Popen(args(mode,step),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            with selectors.DefaultSelector()as s:s.register(child.stdout,selectors.EVENT_READ);assert s.select(480)
            line=child.stdout.readline();assert line==f"RAW STAGED STEP {step} OLD {gens[step-1]['joint']}\n".encode() and child.poll() is None,line
            verify(prefix,pending);assert pending['active.manifest']==old['active.manifest']
            child.kill();r,e=child.communicate(timeout=30);assert child.returncode==-signal.SIGKILL and not r and not e
        finally:
            if child.poll()is None:child.kill();child.communicate()
        verify(prefix,pending)
        x=dict(case='actual SIGKILL after '+('first changed map page (map-only generation)'if partial else'complete mixed map/UTXO immutable staging before joint pointer'),
               code=-signal.SIGKILL,staged_step=step,old_joint=gens[step-1]['joint'],pending_files=len(pending),elapsed_seconds=round(time.monotonic()-t,3))
        checked.append(x);print(x,flush=True)
        return pending
    def clone(name,data,prefixname='archive'):
        d=out/name;d.mkdir();p=d/prefixname
        for n,b in data.items():(d/(prefixname+'-'+n)).write_bytes(b)
        return p
    run('status',0,error='Missing',label='no initial raw pointer')
    run('publish',0,ok=True,unchanged=False);g0=verify(prefix,expected(0))
    run('status',0,ok=True,label='fresh physical generation0 exact')
    pending=crash(1,True)
    run('status',0,ok=True,label='fresh old joint after partial map-only staging crash')
    run('status',1,error='Missing',label='partial staged joint not active')
    run('publish',1,ok=True,unchanged=False);g1=verify(prefix,expected(1));assert all(g1[n]==v for n,v in pending.items()if n!='active.manifest')
    run('status',1,ok=True,label='fresh map-only sibling joint with equal original UTXO root')
    pending=crash(2,False)
    run('status',1,ok=True,label='fresh old joint after all mixed objects staged and killed')
    run('status',2,error='Stale',label='complete orphan still not active')
    run('publish',2,ok=True,unchanged=False);g2=verify(prefix,expected(2));assert all(g2[n]==v for n,v in pending.items()if n!='active.manifest')
    run('status',2,ok=True,label='fresh actual mixed map and UTXO publication')
    for i in range(3,6):
        before=tree(prefix);run('publish',i,ok=True,unchanged=False)
        now=verify(prefix,expected(i));assert all(now[n]==b for n,b in before.items()if n!='active.manifest')
        run('status',i,ok=True,label='fresh physical recovery')
        run('publish',i,ok=True,label='exact repeated publication idempotent')
    final=verify(prefix,expected(5));assert len(final)==252
    run('publish',0,error='Stale',label='stale raw initial cannot overwrite active joint')
    run('publish',4,error='Stale',label='older valid joint cannot overwrite active')
    run('status',4,error='Stale',label='older expected valid joint not active')
    run('publish',5,code=3,flag='--current',label='current-mode refusal')
    # Independent raw valid legacy KBBIDX64 collision: exact old 3136-byte
    # manifest cannot be parsed as new 5008-byte raw joint pointer.
    old=expected(0);old['active.manifest']=obj['manifest-'+gens[0]['state']]
    p=clone('legacy-pointer',old)
    run('publish',0,p=p,error='Corrupt',label='valid legacy pointer format cannot be overwritten by raw joint writer')
    # Corrupt independent copies only. Main exact final bytes unchanged.
    p=clone('corrupt-map-object',final)
    name=next(n for n in gens[5]['stage_order']if n.startswith('chain-page-'))
    f=p.parent/(p.name+'-'+name);a=bytearray(f.read_bytes());a[-1]^=1;f.write_bytes(a)
    run('status',5,p=p,error='Corrupt',label='corrupt actual active map redo refuses')
    p=clone('missing-utxo-object',final)
    name=next(n for n in gens[5]['stage_order']if n.startswith('shard-'));(p.parent/(p.name+'-'+name)).unlink()
    run('status',5,p=p,error='Missing',label='missing active UTXO redo refuses')
    # Source fixture with corrupt input before initial raw stage; no writes.
    source=clone('corrupt-source-input',obj,'oracle');name=gens[0]['stage_order'][0];f=source.parent/(source.name+'-'+name)
    a=bytearray(f.read_bytes());a[-1]^=1;f.write_bytes(a)
    p=out/'bad-dest'
    run('publish',0,p=p,source=source,error='Corrupt',label='wrong original fixture object refuses before staging')
    verify(prefix,final);assert tree(inp)==obj and os.readlink('/proc/self/ns/net')==ns
    r=dict(scope=fixture['scope'],binary_sha256=sha(exe.read_bytes()),independent_oracle_sha256=sha((H/'oracle.json').read_bytes()),
        verifier_sha256=sha(Path(__file__).read_bytes()),targeted_source_rows=803,raw_objects=len(obj),actual_final_files=len(final),
        generation_reports=gens,cases=checked,case_count=len(checked),actual_sigkill_count=2,old_pointer_before_new_publication_verified=True,
        exact_all_files={n:sha(v)for n,v in sorted(final.items())},inputs_unchanged=True,offline_interfaces=interfaces,offline_network_namespace_distinct=True,
        typed_proof_minted=False,typed_chainplan_minted=False,current_admission_allowed=False,active_current_state_write_allowed=False,
        physical_stage_only=True,elapsed_seconds=round(time.monotonic()-t0,3))
    (out/'verification.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print('PASS actual raw joint pointer physical crash lab',len(checked),'checks two SIGKILLs six original generations',flush=True)
if __name__=='__main__':main()
