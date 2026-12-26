"""Actual native SMT lab transport in inherited isolated loopback namespace."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,subprocess,sys,time,runpy
H=Path(__file__).resolve().parent;P=H.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
helper=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='smt_isolated_native_helpers')
iso=helper['iso'];envelope=helper['envelope'];listening=helper['listening'];stop=helper['stop']
sha=lambda x:hashlib.sha256(x).hexdigest()
def case(o,j,mode,check):
    base=o.run_root/mode;base.mkdir();producer=base/'producer';consumer=base/'consumer';envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
    for role in (producer,consumer):
        for n in ('archive.bin','prior-proof-state.bin'):shutil.copyfile(o.inputs/n,role/n)
    shutil.copyfile(o.inputs/'producer-smt.bin',producer/'producer-smt.bin')
    assert not (consumer/'producer-smt.bin').exists()
    s=c=None;prefix=out=sout=cerr=serr=b''
    try:
        check();s=subprocess.Popen([str(o.server),'11',mode,*[str(producer/n)for n in ('archive.bin','prior-proof-state.bin','producer-smt.bin')]],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+240
        while time.monotonic()<end and b'\n' not in prefix:
            check()
            if s.poll() is not None:raise RuntimeError('producer failed readiness '+s.stderr.read().decode(errors='replace'))
            if sel.select(timeout=.2):prefix+=os.read(s.stdout.fileno(),4096);assert len(prefix)<8192
        sel.close()
        m=re.fullmatch(r'READY ARCHIVE SMT 127\.0\.0\.1 (\d+) PID (\d+) point=([0-9a-f]{64})',prefix.split(b'\n',1)[0].decode())
        assert m,prefix;port=int(m[1]);assert int(m[2])==s.pid and m[3]==j['pins']['point'] and listening(port)
        check();c=subprocess.Popen([str(o.client),str(port),'11',mode,*[str(consumer/n)for n in ('archive.bin','prior-proof-state.bin')]],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        out,cerr=c.communicate(timeout=240);rest,serr=s.communicate(timeout=40);sout=prefix+rest;check()
        assert c.returncode==s.returncode==0 and not cerr and not serr,(c.returncode,s.returncode,cerr,serr,sout[-1000:],out[-1000:])
        assert len(out)+len(sout)<65536 and s.pid!=c.pid
        cl=out.decode().splitlines();sl=sout.decode().splitlines()
        assert 'ARCHIVE SMT HANDSHAKE protocol=11 matched_pong=true' in cl
        assert f'ARCHIVE SMT CLIENT CLOSED protocol=11 mode={mode} PID {c.pid}' in cl
        actual=[];sent=[];req=[];pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
        for line in cl:
            if not line.startswith('EVENT '):continue
            _,direction,x=line.split(' ',2);assert direction in ('send','recv')
            raw=bytes.fromhex(x);f,ri,rs,body=envelope(raw)
            text=subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
            assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=text)==raw
            actual.append(dict(direction=direction,field=f,request_id=ri,response_id=rs,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex()))
            if direction=='send':sent.append(raw)
        for line in sl:
            if line.startswith('ACTUAL REQUEST '):
                _,_,i,x=line.split(' ',3);assert int(i)==len(req);req.append(bytes.fromhex(x))
        assert sent==req and actual==j['events'][mode],(actual,j['events'][mode])
        if mode=='full':
            p=j['pins']
            expected=f'ARCHIVE SMT REVIEW transcript={p["transcript_pin"]} point={p["point"]} parent={p["parent"]} shortcut={p["shortcut"]} sequence={p["sequence"]} root={p["smt_root"]} snapshot={p["exact_prior_archive_snapshot_pin"]} lanes=1 samples=1 chunks=1 acks=0 current=false'
            assert expected in cl
            assert f'ARCHIVE SMT SERVER CLOSED protocol=11 mode=full matched_pong=true frames=2 rejected=false PID {s.pid}' in sl
        elif mode=='tamper':
            assert 'ARCHIVE SMT TAMPER REFUSED crypto=ProofMismatch review=false' in cl
            assert f'ARCHIVE SMT SERVER CLOSED protocol=11 mode=tamper matched_pong=true frames=2 rejected=false PID {s.pid}' in sl
        else:
            assert 'ARCHIVE SMT WRONG POINT REFUSED review=false' in cl
            assert f'ARCHIVE SMT SERVER CLOSED protocol=11 mode=wrongpoint matched_pong=true frames=0 rejected=true PID {s.pid}' in sl
        assert sorted(x.name for x in consumer.glob('*.bin'))==['archive.bin','prior-proof-state.bin']
        return dict(mode=mode,protocol=11,producer_pid=s.pid,consumer_pid=c.pid,port=port,producer_rc=s.returncode,consumer_rc=c.returncode,
            one_native_bidi_stream=True,matched_pong=True,app_events=len(actual),actual_requests_match=True,independent_protoc_exact=True,
            cryptographic_review=(mode=='full'),rejected_corrupt_proof=(mode=='tamper'),wrong_point_refused=(mode=='wrongpoint'),
            original_reconstructed_payload=True,historical_peer_capture=False,current_admission=False,events=actual)
    except BaseException:
        (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr)
        print('actual SMT failure',mode,'client',out[-1800:].decode(errors='replace'),'server',sout[-1800:].decode(errors='replace'),'stderr',cerr,serr,file=sys.stderr,flush=True);raise
    finally:stop(c);stop(s);check()
def main():
    a=argparse.ArgumentParser()
    for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
    isolation,check=iso.activate(o.outer_namespace)
    try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
    except (OSError,AttributeError):pass
    j=json.load(open(H/'FIXTURES.json'))
    for n,k in [('archive.bin','source_pin'),('prior-proof-state.bin','prior_source_pin'),('producer-smt.bin','producer_pin')]:
        assert sha((o.inputs/n).read_bytes())==j['pins'][k]
    result=dict(scope='Actual isolated native original archived p206 reconstructed KIP21 SMT witness; no historical peer capture or current authority',
        isolation=isolation,fixtures_sha256=sha((H/'FIXTURES.json').read_bytes()),producer_binary_sha256=sha(o.server.read_bytes()),consumer_binary_sha256=sha(o.client.read_bytes()),
        public_network=False,current_admission=False,historical_peer_capture=False,cases=[])
    for m in ('full','tamper','wrongpoint'):
        x=case(o,j,m,check);result['cases'].append(x);print('actual native archived SMT',m,x['app_events'],'events',flush=True)
        if m=='full':
            cap=dict(scope=result['scope'],pins=j['pins'],point_row=206,protocol=11,one_native_bidi_stream=True,
                actual_received_smt=True,original_reconstructed_payload=True,historical_peer_capture=False,current_admission=False,
                actual_source_and_requests_verified=True,events=x['events'])
            b=(json.dumps(cap,indent=2)+'\n').encode()
            if o.capture.exists():assert o.capture.read_bytes()==b
            else:o.capture.write_bytes(b)
            print('ACTUAL ARCHIVED SMT CAPTURE READY',sha(b),flush=True)
    check();result['isolation']['pid_namespace_init']=1;result['isolation']['reverified_after_children']=True
    result['actual_capture_sha256']=sha(o.capture.read_bytes());o.receipt.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
