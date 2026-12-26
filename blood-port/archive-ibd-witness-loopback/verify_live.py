#!/usr/bin/env python3
"""True separate native archived IBD local-only wire; no outside peers."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, re, selectors, shutil, signal, subprocess, sys, time
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto'
sys.dont_write_bytecode=True;sys.path.insert(0,str(P/'peer-rust-reference-loopback'));import isolation as iso
sha=lambda a:hashlib.sha256(a).hexdigest()

def listening(port):
    expect='0100007F:'+f'{port:04X}';ips=[]
    for l in Path('/proc/net/tcp').read_text().splitlines()[1:]:
        f=l.split()
        if len(f)>3 and f[3]=='0A':ips.append(f[1])
    assert all(i==expect for i in ips) and not any(len(x.split())>3 and x.split()[3]=='0A' for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),ips
    return expect in ips

def stop(p):
    if p is not None and p.poll() is None:
        try:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
        except (ProcessLookupError,subprocess.TimeoutExpired):
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait(timeout=5)

def envelope(b):
    n=len(b);p=0;field=None;body=None;req=0;resp=0;seen=set()
    def var():
        nonlocal p
        x=0
        for i in range(10):
            assert p<n;c=b[p];p+=1;x|=(c&127)<<(7*i)
            if c<128:return x
        raise AssertionError('malformed varint')
    while p<n:
        k=var();f=k>>3;assert f not in seen;seen.add(f)
        if k&7==2:
            assert field is None;field=f;l=var();assert p+l<=n;body=b[p:p+l];p+=l
        elif k&7==0 and f in (101,102):
            x=var()
            if f==101:resp=x
            else:req=x
        else:raise AssertionError('unknown envelope field')
    assert field is not None and body is not None
    return field,req,resp,body

def run_case(a,fixtures,protocol,mode,check):
    root=a.run_root/f'v{protocol}-{mode}';root.mkdir();producer=root/'producer';consumer=root/'consumer';envs=iso.isolated_env(producer);envc=iso.isolated_env(consumer)
    for loc in (producer,consumer):
        for name in ('headers.bin','metadata.bin'):shutil.copyfile(a.inputs/name,loc/name)
    shutil.copyfile(a.inputs/'producer-bodies.bin',producer/'producer-bodies.bin')
    assert not (consumer/'producer-bodies.bin').exists()
    s=None;c=None;prefix=b'';out=b'';serr=b'';cerr=b'';sout=b'';port=None;rcs=None;rcc=None
    try:
        check();s=subprocess.Popen([str(a.server),str(protocol),mode,str(producer/'headers.bin'),str(producer/'metadata.bin'),str(producer/'producer-bodies.bin')],cwd=producer,env=envs,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+240
        while time.monotonic()<end and b'\n' not in prefix:
            check()
            if s.poll() is not None:raise RuntimeError('producer exited before Ready: '+s.stderr.read().decode(errors='replace'))
            if sel.select(timeout=.2):
                b=os.read(s.stdout.fileno(),4096);prefix+=b;assert len(prefix)<8192
        sel.close();line=prefix.split(b'\n',1)[0].decode();m=re.fullmatch(r'READY ARCHIVE IBD 127\.0\.0\.1 (\d+) PID (\d+) plan=([0-9a-f]{64})',line)
        assert m,(line,prefix);port=int(m[1]);assert int(m[2])==s.pid and m[3]==fixtures['plan_pin'] and listening(port)
        check();c=subprocess.Popen([str(a.client),str(port),str(protocol),mode,str(consumer/'headers.bin'),str(consumer/'metadata.bin')],cwd=consumer,env=envc,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        out,cerr=c.communicate(timeout=280);rcc=c.returncode;other,serr=s.communicate(timeout=30);sout=prefix+other;rcs=s.returncode;check()
        if rcc!=0 or rcs!=0 or serr or cerr:raise RuntimeError(f'exit client={rcc} server={rcs}: {cerr.decode(errors="replace")} / {serr.decode(errors="replace")}')
        assert len(out)+len(sout)<2*1024*1024 and s.pid!=c.pid
        client_lines=out.decode().splitlines();server_lines=sout.decode().splitlines()
        assert f'ARCHIVE HANDSHAKE protocol={protocol} matched_pong=true' in client_lines
        assert f'ARCHIVE CLIENT CLOSED protocol={protocol} mode={mode} PID {c.pid}' in client_lines
        actual=[];sent=[];bodies=[]
        for line in client_lines:
            if not line.startswith('EVENT '):continue
            _,direction,x=line.split(' ',2);assert direction in ('send','recv');raw=bytes.fromhex(x);f,req,res,payload=envelope(raw)
            # Independent actual original-schema protobuf decode and exact
            # source-derived expected hex digest comparison below.
            subprocess.check_output([a.protoc,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
            actual.append(dict(direction=direction,field=f,request_id=req,response_id=res,wire_hex=raw.hex(),wire_sha256=sha(raw),wire_bytes=len(raw)))
            if direction=='send':sent.append(raw)
            if direction=='recv' and f==57:bodies.append(payload)
        reqs=[]
        for line in server_lines:
            if line.startswith('ACTUAL REQUEST '):_,_,i,x=line.split(' ',3);assert int(i)==len(reqs);reqs.append(bytes.fromhex(x))
        assert reqs==sent,'producer did not observe exact client sends'
        drains=[int(l.split()[2]) for l in server_lines if l.startswith('ACTUAL DRAIN ')]
        assert drains==([32,32,3] if mode=='full' else []),drains
        expected=fixtures['app_frames']
        if mode=='early':expected=expected[:12]+[next(x for x in expected if x['direction']=='send' and x['field']==58)]
        assert len(actual)==len(expected),(len(actual),len(expected))
        for x,e in zip(actual,expected):assert all(x[k]==v for k,v in e.items()),(x['field'],e['field'])
        if mode=='full':
            assert len(bodies)==115 and all(sha(raw)==x['body_sha'] and len(raw)==x['body_bytes'] for raw,x in zip(bodies,fixtures['rows']))
            assert f'ARCHIVE READ REVIEW plan={fixtures["plan_pin"]} headers=115 chunks=5 bodies=115 batches=2 current=false full_consensus=false' in client_lines
            assert f'ARCHIVE SERVER CLOSED protocol={protocol} matched_pong=true headers_chunks=5 bodies=115 rejected=false PID {s.pid}' in server_lines
            capture={'scope':'actual native separately launched Blood archive-lab h2c original Custom450 skip-PoW read-only IBD witness, no actual historical peer traffic or current admission','source_archive_sha256':fixtures['archive_sha256'],'authority_pin':fixtures['authority_pin'],'plan_pin':fixtures['plan_pin'],'point_row':206,'high_row':320,'protocol':protocol,'header_body_order':fixtures['header_body_order'],'header_chunks':fixtures['header_chunks'],'body_batches':fixtures['body_batches'],'body_route':77,'events':actual,'all_actual_server_requests_byte_identical':True,'independent_protoc_decode_and_exact_source_wire_match':True,'current_admission':False,'full_consensus_validation':False}
            b=(json.dumps(capture,indent=2)+'\n').encode()
            if a.capture.exists():assert a.capture.read_bytes()==b,'different actual capture'
            else:a.capture.write_bytes(b)
            print('ACTUAL CAPTURE READY',a.capture.name,sha(b),flush=True)
        else:
            assert len(bodies)==0 and 'ARCHIVE EARLY BODY REFUSED no_body=true review=false' in client_lines and f'ARCHIVE SERVER CLOSED protocol={protocol} matched_pong=true headers_chunks=1 bodies=0 rejected=true PID {s.pid}' in server_lines
        # Consumer cwd initially has no producer source; neither role created
        # any storage files apart from explicit original public source copies.
        assert sorted(x.name for x in consumer.glob('*.bin'))==['headers.bin','metadata.bin']
        return dict(protocol=protocol,mode=mode,producer_pid=s.pid,consumer_pid=c.pid,port=port,producer_rc=rcs,consumer_rc=rcc,matching_pong=True,app_frames=len(actual),actual_bodies=len(bodies),bounded_pending_response_drains=drains,all_actual_requests_match=True,all_independent_wire_bytes_match=True,early_body_refused=mode=='early',current_admission=False,full_consensus_validation=False,actual_events=actual)
    except BaseException:
        print('ACTUAL FAILURE',protocol,mode,'client tail',out.decode(errors='replace')[-1800:],'server tail',sout.decode(errors='replace')[-1800:],'stderr',cerr.decode(errors='replace'),serr.decode(errors='replace'),file=sys.stderr,flush=True);raise
    finally:stop(c);stop(s);check()

def main():
    p=argparse.ArgumentParser()
    for k in ['server','client','inputs','run-root','receipt','capture']:p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--protoc',required=True);p.add_argument('--outer-namespace',required=True);a=p.parse_args();assert os.getpid()==1
    isolation,check=iso.activate(a.outer_namespace)
    try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
    except (OSError,AttributeError):pass
    fixture=json.loads((D/'FIXTURES.json').read_text());assert sha((a.inputs/'headers.bin').read_bytes())==fixture['source_sha256'] and sha((a.inputs/'metadata.bin').read_bytes())==fixture['metadata_sha256'] and sha((a.inputs/'producer-bodies.bin').read_bytes())==fixture['producer_body_sha256']
    data={'scope':'actual native archive-only independent local producer/consumer, original public historical reconstructed data, no external/current consensus or new state','isolation':isolation,'fixtures_sha256':sha((D/'FIXTURES.json').read_bytes()),'producer_binary_sha256':sha(a.server.read_bytes()),'consumer_binary_sha256':sha(a.client.read_bytes()),'producer_binary_bytes':a.server.stat().st_size,'consumer_binary_bytes':a.client.stat().st_size,'cases':[]}
    for protocol,mode in [(11,'full'),(10,'early')]:
        case=run_case(a,fixture,protocol,mode,check);data['cases'].append(case);print('actual native archive IBD',protocol,mode,case['app_frames'],'exact app frames',case['actual_bodies'],'bodies',flush=True)
    check();data['isolation']['pid_namespace_init']=1;data['isolation']['reverified_after_children']=True;data['current_admission']=False;data['actual_public_network']=False;data['actual_capture_sha256']=sha(a.capture.read_bytes());a.receipt.write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
