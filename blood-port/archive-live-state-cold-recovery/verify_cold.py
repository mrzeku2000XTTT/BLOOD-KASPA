#!/usr/bin/env python3
"""Cold offline status of *actual live-created* archive evidence and state.

No network or receive replay. Repack the new actual native consumer capture
only after its own same-process state commit. Independently compare all
physical files to the prior source-derived disk oracle, copy private result,
then use fresh verified Blood native CLI to rebind and read the stored high.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,subprocess,sys,time
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;R=P/'archive-one-stream-checkpoint-recovery'
FIX=P/'archive-complete-ibd-loopback/FIXTURES.json';PRIOR=P/'archive-complete-ibd-loopback/ACTUAL-COMPLETE-IBD.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n,l=8:n.to_bytes(l,'little')
STATE_KEYS=('archiveScope','revision','row','id','root','sequence','count','previous','digest','proofReceipt','checkpointPin','verifiedDiskRoot','canonicalRows','imageDigests','archivalOnly','currentAdmissionAllowed','activeCurrentStateWriteAllowed')
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def tree(prefix):
    data={}
    for f in prefix.parent.glob(prefix.name+'-*'):
        assert f.is_file() and not f.is_symlink(),f
        data[f.name[len(prefix.name)+1:]]=f.read_bytes()
    return data
def hashes(data):return {n:sha(v)for n,v in sorted(data.items())}
def verify_input(capture,receipt):
    o=load('one_stream_expected_disk',R/'oracle.py')
    independent,whole_expected,proof,states,*_=o.build(PRIOR)
    assert json.loads((R/'oracle.json').read_text())==independent
    # The live transport receipt must actually establish one native consumer
    # process that observed wire and committed state, plus a distinct cold
    # actual receive-again client and both no-write premature controls.
    cap=json.loads(capture.read_text());tr=json.loads(receipt.read_text())
    assert tr['actual_capture_sha256']==sha(capture.read_bytes())
    assert tr['public_network'] is False and tr['current_admission_allowed'] is False and tr['active_current_state_write_allowed'] is False
    assert tr['isolation']['pid_namespace_init']==1 and tr['isolation']['reverified_after_children'] is True
    assert tr['prior_independent_disk_oracle_sha256']==sha((R/'oracle.json').read_bytes())
    assert cap['protocol']==11 and cap['one_native_bidi_stream'] is True and cap['wire_and_state_same_running_native_process'] is True
    assert cap['exact_independent_disk_bytes_verified'] is True and cap['current_admission'] is False and cap['active_current_state_write_allowed'] is False
    cases={x['mode']:x for x in tr['cases']};assert set(cases)=={'full','cold-receive-again','earlybody','early'}
    first,again=cases['full'],cases['cold-receive-again']
    assert first['consumer_pid']!=again['consumer_pid']
    exp=dict(independent['unified_receipt'],barrier='none',state={'scope':'archival skip-PoW journal only',**{k:independent['state_generations'][1][k]for k in STATE_KEYS}})
    assert cap['state']==exp and cap['proof_file_hashes']==hashes(proof) and cap['state_file_hashes']==hashes(states[1])
    for x in (first,again):
        assert x['producer_pid']!=x['consumer_pid'] and x['wire_and_state_same_pid'] is True and x['one_native_bidi_stream'] is True
        assert x['actual_events']==456 and x['matched_pong'] is True and x['actual_producer_requests_match'] is True and x['exact_prior_raw_and_protocol_requests_match'] is True
        assert x['whole_bytes_sha256']==independent['combined_sha256'] and x['archival_state']==exp and x['events']==cap['events']
        assert x['proof_files']==8 and x['state_files']==35 and x['proof_hashes']==hashes(proof) and x['state_hashes']==hashes(states[1])
        assert x['current_admission_allowed'] is False and x['active_current_state_write_allowed'] is False
    for x in (cases['earlybody'],cases['early']):
        assert x['proof_files']==0 and x['state_files']==0 and x['archival_state'] is None and not x['wire_and_state_same_pid'] and x['current_admission_allowed'] is False
    assert tr['wrong_local_refused_before_connect_and_any_write'] is True
    # Positive packed file is constructed solely from new observed live
    # consumer raw events. Prior expected capture is equality oracle only.
    f=json.loads(FIX.read_text());old=json.loads(PRIOR.read_text());assert cap['pins']==f['pins']==old['pins']
    bd=load('prior_bundle_envelope_codec',P/'archive-pruning-bundle-durable/oracle.py')
    raw=o.collect(cap['events'],f['app_events'],bd.envelope)
    assert len(raw)==456 and cap['events']==old['events']
    packed=b'KBAWHO01'+le(len(raw),4)+o.frame(raw);assert packed==whole_expected and sha(packed)==independent['combined_sha256']
    pn=f['pins']
    prefix=b'KBCIBD01'+b''.join(bytes.fromhex(pn[k])for k in ('source_pin','trust_plan_pin','ordinary_source_pin','ordinary_metadata_pin','bundle_pin','ordinary_plan_pin','point_pin','high_pin'))+le(456)
    transcript=sha(prefix+b''.join(bytes([d])+le(len(w))+bytes.fromhex(sha(w))for d,w in raw))
    assert transcript==pn['whole_pin']==independent['actual_same_stream_transport_pin']
    return independent,packed,proof,states[1],exp,dict(first_consumer_pid=first['consumer_pid'],cold_receive_again_pid=again['consumer_pid'],first_producer_pid=first['producer_pid'],transport_pin=transcript)
def main():
    p=argparse.ArgumentParser()
    for n in ('exe','capture','receipt','proof-prefix','state-prefix','source','plan','local','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--outer-network-namespace',required=True);a=p.parse_args()
    current_ns=os.readlink('/proc/self/ns/net');assert current_ns!=a.outer_network_namespace
    interfaces=[line.split(':')[0].strip()for line in Path('/proc/net/dev').read_text().splitlines()[2:]];assert interfaces==['lo'],interfaces
    exe,capture,receipt,original_p,original_s,source,plan,local,out=[getattr(a,n).resolve()for n in ('exe','capture','receipt','proof_prefix','state_prefix','source','plan','local','out')]
    assert not out.exists();out.mkdir(parents=True)
    independent,packed,expected_proof,expected_state,report,provenance=verify_input(capture,receipt)
    assert tree(original_p)==expected_proof and tree(original_s)==expected_state
    fixed={str(f):sha(f.read_bytes())for f in (exe,capture,receipt,source,plan,local)}
    assert fixed[str(source)]==independent['source_pin'] and fixed[str(plan)]==independent['trust_plan_pin'] and fixed[str(local)]==independent['local_pin']
    actual=out/'actual-live-combined.bin';actual.write_bytes(packed)
    malformed=out/'wrong-live-body.bin';mut=bytearray(packed);mut[-1]^=1;malformed.write_bytes(mut)
    def clone(name,pf,sf):
        d=out/name;d.mkdir();xp=d/'proof';xs=d/'state'
        for prefix,z in ((xp,pf),(xs,sf)):
            for n,w in z.items():(d/(prefix.name+'-'+n)).write_bytes(w)
        return xp,xs
    pp,sp=clone('live-store-cold-copy',tree(original_p),tree(original_s))
    checks=[];started=time.monotonic()
    def run(mode,pfx=pp,sfx=sp,positive=False,error=None,code=2,inp=actual,pin=None,flag='--archive-skip-pow-only',label=None):
        old=(tree(pfx),tree(sfx));t=time.monotonic()
        args=[str(exe),mode,str(pfx),str(sfx),str(source),str(plan),str(local),str(inp),pin or sha(inp.read_bytes()),flag]
        r=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=600)
        if positive:
            assert r.returncode==0 and not r.stderr,(mode,r.returncode,r.stdout,r.stderr)
            actual_report=json.loads(r.stdout);assert actual_report==report,[(k,actual_report.get(k),v)for k,v in report.items()if actual_report.get(k)!=v]
            q=dict(code=0,identity=actual_report['identity'],row=actual_report['state']['row'],revision=actual_report['state']['revision'],root=actual_report['state']['verifiedDiskRoot'])
        else:
            assert r.returncode==code and not r.stdout.strip() and (error is None or r.stderr.strip()==error),(mode,r.returncode,r.stdout,r.stderr)
            q=dict(code=code,refusal=r.stderr.strip() or 'argument refusal')
        assert (tree(pfx),tree(sfx))==old,(mode,'unexpected disk mutation')
        q.update(case=label or mode,proof_files_unchanged=len(old[0]),state_files_unchanged=len(old[1]),elapsed_seconds=round(time.monotonic()-t,3));checks.append(q);print(q,flush=True)
    # This process has Fs/Env/Stdio only and consumes the post-recorded actual
    # file plus live-created state; it never connects to any peer.
    run('status-high',positive=True,label='fresh offline high query from actual live-created proof and state')
    run('run',positive=True,label='offline cold replay idempotent on live-created physical store')
    run('status-low',error='Storage',label='wrong prior low revision cannot replace live high')
    run('status-high',pin='00'*32,error='Whole',label='bad entire-stream digest refuses')
    run('status-high',inp=malformed,error='Whole',label='changed ordinary-body byte refuses with recomputed file digest')
    run('status-high',flag='--current',code=3,label='current query mode refused')
    q,t=clone('copied-proof-phase2',tree(pp),tree(sp));a=b'KBPABP01'+bytes.fromhex(independent['expected_phase2_proof_digest'])
    (q.parent/(q.name+'-active')).write_bytes(a+hashlib.sha256(a).digest())
    run('status-high',q,t,error='Binding',label='incomplete proof-copy gate cannot authorize live-created high state')
    q,t=clone('copied-missing-proof',tree(pp),tree(sp));f=q.parent/(q.name+'-stage-'+independent['stage_digests'][1]);f.unlink()
    run('status-high',q,t,error='Bundle',label='missing durable trusted content refuses high status')
    q,t=clone('copied-corrupt-state',tree(pp),tree(sp));name=independent['state_generations'][1]['objects'][0];f=t.parent/(t.name+'-'+name)
    b=bytearray(f.read_bytes());b[-1]^=1;f.write_bytes(b)
    run('status-high',q,t,error='Storage',label='corrupt copied high shard refuses')
    assert tree(pp)==expected_proof and tree(sp)==expected_state
    assert tree(original_p)==expected_proof and tree(original_s)==expected_state
    assert {str(f):sha(f.read_bytes())for f in (exe,capture,receipt,source,plan,local)}==fixed
    assert actual.read_bytes()==packed and os.readlink('/proc/self/ns/net')==current_ns
    outj=dict(scope='cold offline read of actual isolated same-running-native archival IBD-created state; no current authority',
        actual_live_capture_sha256=fixed[str(capture)],actual_live_transport_receipt_sha256=fixed[str(receipt)],offline_native_binary_sha256=fixed[str(exe)],
        actual_packed_live_sha256=sha(packed),source_oracle_sha256=sha((R/'oracle.json').read_bytes()),verifier_sha256=sha(Path(__file__).read_bytes()),
        provenance=provenance,actual_wire_events=456,live_created_proof_files=len(expected_proof),live_created_state_files=len(expected_state),
        state_report=report,exact_proof_hashes=hashes(expected_proof),exact_state_hashes=hashes(expected_state),checks=checks,case_count=len(checks),
        original_live_store_unchanged=True,private_copy_unchanged=True,input_files_unchanged=True,no_peer_reconnection=True,offline_network_namespace_distinct=True,offline_interfaces=interfaces,cross_store_atomicity_claimed=False,
        current_admission_allowed=False,active_current_state_write_allowed=False,elapsed_seconds=round(time.monotonic()-started,3))
    (out/'verification.json').write_text(json.dumps(outj,indent=2,sort_keys=True)+'\n')
    print('PASS actual live-created cold offline state:',len(checks),'native process checks; all 43 original+copy files unchanged',flush=True)
if __name__=='__main__':main()
