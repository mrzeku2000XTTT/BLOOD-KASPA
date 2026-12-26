"""Native isolated p602 same-stream actual compact proof, UTXO, SMT.
Positive raw capture compactly stored; negative stream exact prefix compared
to independent fixture and terminal corrupt response retained separately."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,subprocess,sys,time,runpy
H=Path(__file__).resolve().parent;P=H.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
helper=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='p602_isolation_helpers')
iso=helper['iso'];envelope=helper['envelope'];listening=helper['listening'];stop=helper['stop']
sha=lambda x:hashlib.sha256(x).hexdigest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little')
def verify(o,p,mode,check):
    base=o.run_root/mode;base.mkdir();a=base/'producer';b=base/'consumer';es=iso.isolated_env(a);ec=iso.isolated_env(b)
    for r in (a,b):
        for n in ('archive.bin','smt-context.bin'):shutil.copyfile(o.inputs/n,r/n)
    prod=o.inputs/('tamper.bin'if mode=='tamper'else 'producer.bin');shutil.copyfile(prod,a/'producer.bin')
    assert sha((a/'archive.bin').read_bytes())==p['source'] and sha((a/'smt-context.bin').read_bytes())==p['smt_context'] and not (b/'producer.bin').exists()
    gold=json.load(open(o.inputs/('tamper-events.json'if mode=='tamper'else 'full-events.json')))
    inputs=[o.client.read_bytes(),(b/'archive.bin').read_bytes(),(b/'smt-context.bin').read_bytes()]
    # Canonical point/parent/shortcut header source necessarily contains
    # some individual header bytes. Complete proof chunk envelope/payload,
    # UTXO chunk and SMT metadata/lane responses must only come from peer.
    for d,raw in gold:
        if d==0:continue
        raw=hx(raw);f,_,_,body=envelope(raw)
        if not body:continue
        assert all(raw not in v and body not in v for v in inputs),(f,'complete response present in consumer input')
    s=c=None;prefix=out=sout=cerr=serr=b''
    try:
        check();s=subprocess.Popen([str(o.server),'11',mode,*[str(a/n)for n in ('archive.bin','smt-context.bin','producer.bin')]],cwd=a,env=es,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+240
        while time.monotonic()<end and b'\n'not in prefix:
            check()
            if s.poll()is not None:raise RuntimeError('producer readiness '+s.stderr.read().decode(errors='replace'))
            if sel.select(.2):prefix+=os.read(s.stdout.fileno(),4096);assert len(prefix)<8192
        sel.close();m=re.fullmatch(r'READY P602 BUNDLE 127\.0\.0\.1 (\d+) PID (\d+) point=([0-9a-f]{64})',prefix.split(b'\n',1)[0].decode());assert m,prefix
        port=int(m[1]);assert int(m[2])==s.pid and m[3]==p['point'] and listening(port)
        check();c=subprocess.Popen([str(o.client),str(port),'11',mode,*[str(b/n)for n in ('archive.bin','smt-context.bin')]],cwd=b,env=ec,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        out,cerr=c.communicate(timeout=300);rest,serr=s.communicate(timeout=45);sout=prefix+rest;check()
        assert c.returncode==s.returncode==0 and not cerr and not serr,(c.returncode,s.returncode,cerr,serr,sout[-1200:],out[-1200:])
        assert s.pid!=c.pid;cl=out.decode().splitlines();sl=sout.decode().splitlines();assert 'ARCHIVE HANDSHAKE protocol=11 matched_pong=true'in cl
        actual=[];sent=[];req=[];drains=[];pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
        for line in cl:
            if not line.startswith('EVENT '):continue
            _,direction,x=line.split(' ',2);raw=hx(x);f,ri,rs,body=envelope(raw)
            t=subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
            assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=t)==raw
            actual.append([int(direction=='recv'),raw.hex()])
            if direction=='send':sent.append(raw)
        for line in sl:
            if line.startswith('ACTUAL REQUEST '):
                _,_,i,x=line.split(' ',3);assert int(i)==len(req);req.append(hx(x))
            elif line.startswith('ACTUAL DRAIN '):drains.append(int(line.split()[-1]))
        assert sent==req
        if mode=='early':
            assert actual==[[0,p['utxo_request']]] and not drains and 'P602 EARLY UTXO REFUSED review=false'in cl
        else:
            assert actual==gold and len(actual)==263 and drains==[32]*7
            assert [x.hex()for x in req]==[p['proof_request'],p['utxo_request'],p['smt_request']]
            pin=sha(b'KBP602B1'+hx(p['point'])+hx(p['source'])+le(len(actual))+b''.join(bytes([d])+le(len(hx(x)))+hx(sha(hx(x)))for d,x in actual))
            assert pin==p['whole_transcript'if mode=='full'else 'tamper_transcript']
            if mode=='full':
                msg=f'P602 BUNDLE REVIEW transcript={p["whole_transcript"]} point={p["point"]} root={p["root"]} state={p["utxo_state"]} smt={p["smt_root"]} shortcut={p["shortcut"]} snapshot={p["new_snapshot"]} proofs=256 utxo=987 lanes=2 current=false'
                assert msg in cl
            else:assert 'P602 TAMPER REFUSED crypto=RootMismatch review=false'in cl
        assert f'P602 CLIENT CLOSED protocol=11 mode={mode} PID {c.pid}'in cl
        assert sorted(n.name for n in b.glob('*.bin'))==['archive.bin','smt-context.bin']
        d=dict(mode=mode,events=len(actual),requests=[x.hex()for x in req],native_producer_consumer=True,exact_protoc=True,observed_request_match=True,review=mode=='full',no_review=mode!='full',actual_direction_and_frame_digest=sha(json.dumps(actual,separators=(',',':')).encode()),drains=drains)
        if mode=='full':d['actual']=actual
        elif mode=='tamper':d['negative_last_frame']=actual[-1]
        else:d['actual']=actual
        return d
    except BaseException:
        (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr)
        print('p602 actual failure',mode,'client',out[-1500:].decode(errors='replace'),'server',sout[-1500:].decode(errors='replace'),'stderr',cerr,serr,file=sys.stderr,flush=True);raise
    finally:stop(c);stop(s);check()
def main():
    a=argparse.ArgumentParser()
    for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
    isolation,check=iso.activate(o.outer_namespace)
    try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
    except (OSError,AttributeError):pass
    d=json.load(open(H/'FIXTURES.json'));p=d['pins'];r=[]
    for m in ('full','tamper','early'):
        z=verify(o,p,m,check);r.append(z);print('actual native p602 bundle',m,z['events'],'events',flush=True)
    check();isolation['pid_namespace_init']=1;isolation['reverified_after_children']=True
    cap=dict(scope='Actual native isolated p602 reconstructed original compact proof+UTXO+SMT; not historical peer capture or current admission',point=p['point'],whole_transcript=p['whole_transcript'],snapshot=p['new_snapshot'],cases=r,historical_peer_capture=False,current_admission=False)
    raw=(json.dumps(cap,separators=(',',':'))+'\n').encode()
    if o.capture.exists():assert o.capture.read_bytes()==raw
    else:o.capture.write_bytes(raw)
    v=dict(isolation=isolation,actual_capture_sha256=sha(raw),actual_capture_bytes=len(raw),case_count=3,actual_positive_events=263,actual_tamper_events=263,early_wrong_phase_events=1,proof_frames=256,utxo_rows=987,smt_lanes=2,
        same_bidi_stream=True,consumer_binary_and_inputs_exclude_complete_response_payloads=True,public_network=False,current_admission=False,historical_peer_capture=False)
    o.receipt.write_text(json.dumps(v,indent=2)+'\n')
if __name__=='__main__':main()
