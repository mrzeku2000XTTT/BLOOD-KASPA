"""Actually run isolated native actors. Raw payloads flow producer->consumer;
consumer inputs exclude metadata/chunk payload. No external network."""
from pathlib import Path
import argparse,hashlib,json,os,re,selectors,shutil,subprocess,sys,time,runpy
H=Path(__file__).resolve().parent;P=H.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
helper=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='smt_multi_loopback_helpers')
iso=helper['iso'];envelope=helper['envelope'];listening=helper['listening'];stop=helper['stop']
sha=lambda x:hashlib.sha256(x).hexdigest()
def split(data):
    assert data[:8]==b'KBMSMP01';n=int.from_bytes(data[8:16],'little');p=16;out=[]
    for _ in range(n):
        z=int.from_bytes(data[p:p+8],'little');p+=8
        out.append(data[p:p+z]);p+=z
    assert p==len(data);return out
def run_case(o,x,mode,check):
    row=x['row'];base=o.run_root/f'{row}-{mode}';base.mkdir();a=base/'producer';b=base/'consumer';es=iso.isolated_env(a);ec=iso.isolated_env(b)
    src=o.inputs/f'{row}-context.bin';kind='producer'if mode in ('full','wrongpoint')else mode;prod=o.inputs/f'{row}-{kind}.bin'
    for r in (a,b):shutil.copyfile(src,r/'context.bin')
    shutil.copyfile(prod,a/'producer.bin');assert sha((a/'context.bin').read_bytes())==x['context_pin'];assert not (b/'producer.bin').exists()
    response=split(prod.read_bytes());assert all(w not in (b/'context.bin').read_bytes() and envelope(w)[3] not in (b/'context.bin').read_bytes() and w not in o.client.read_bytes() and envelope(w)[3] not in o.client.read_bytes() for w in response)
    s=c=None;prefix=out=sout=cerr=serr=b''
    try:
        check();s=subprocess.Popen([str(o.server),'11',mode,str(a/'context.bin'),str(a/'producer.bin')],cwd=a,env=es,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        sel=selectors.DefaultSelector();sel.register(s.stdout,selectors.EVENT_READ);end=time.monotonic()+180
        while time.monotonic()<end and b'\n' not in prefix:
            check()
            if s.poll() is not None:raise RuntimeError('producer readiness '+s.stderr.read().decode(errors='replace'))
            if sel.select(.2):prefix+=os.read(s.stdout.fileno(),4096);assert len(prefix)<8192
        sel.close();m=re.fullmatch(r'READY ARCHIVE SMT 127\.0\.0\.1 (\d+) PID (\d+) point=([0-9a-f]{64})',prefix.split(b'\n',1)[0].decode());assert m,prefix
        port=int(m[1]);assert int(m[2])==s.pid and m[3]==x['point'] and listening(port)
        check();c=subprocess.Popen([str(o.client),str(port),'11',mode,str(b/'context.bin')],cwd=b,env=ec,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        out,cerr=c.communicate(timeout=180);rest,serr=s.communicate(timeout=30);sout=prefix+rest;check()
        assert c.returncode==s.returncode==0 and not cerr and not serr,(c.returncode,s.returncode,cerr,serr,sout[-1000:],out[-1000:])
        assert s.pid!=c.pid;cl=out.decode().splitlines();sl=sout.decode().splitlines();assert 'ARCHIVE SMT HANDSHAKE protocol=11 matched_pong=true'in cl
        actual=[];sent=[];received=[];req=[];pro=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pro
        for line in cl:
            if not line.startswith('EVENT '):continue
            _,direction,v=line.split(' ',2);raw=bytes.fromhex(v)
            f,ri,rs,payload=envelope(raw);assert ri==rs==0
            t=subprocess.check_output([pro,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
            assert subprocess.check_output([pro,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=t)==raw
            actual.append(dict(direction=direction,field=f,wire_hex=v,wire_sha256=sha(raw),wire_bytes=len(raw)))
            (sent if direction=='send'else received).append(raw)
        for line in sl:
            if line.startswith('ACTUAL REQUEST '):
                _,_,j,v=line.split(' ',3);assert int(j)==len(req);req.append(bytes.fromhex(v))
        assert sent==req and req and envelope(req[0])[0]==59
        if mode=='full':
            p=json.loads((o.inputs/f'{row}-events.json').read_text());assert [{k:v for k,v in e.items()if k!='field'}for e in actual]==p
            assert received==response and len(req)==x['acks']+1 and all(envelope(w)[0]==63 for w in req[1:])
            assert any(line.startswith(f'MULTI REVIEW row={row} transcript={x["transcript"]} point={x["point"]} root={x["root"]} sequence={x["sequence"]} lanes={x["lanes"]} samples=1 chunks={x["chunks"]} acks={x["acks"]} stack=') and line.endswith(f'synthetic={str(x["synthetic"]).lower()} current=false')for line in cl),cl[-2:]
        elif mode=='wrongpoint':
            assert len(actual)==1 and not received and 'MULTI WRONG POINT REFUSED review=false'in cl
        else:
            want='RootMismatch'if mode=='tamper'and x['lanes']>1 else 'ProofMismatch'if mode=='tamper'else 'Wire'
            assert len(actual)==3 and received==response and f'MULTI NEGATIVE REFUSED mode={mode} crypto={want} review=false'in cl
        assert f'MULTI CLIENT CLOSED protocol=11 mode={mode} PID {c.pid}'in cl
        assert sorted(z.name for z in b.glob('*.bin'))==['context.bin']
        return dict(row=row,point=x['point'],root=x['root'],mode=mode,synthetic=x['synthetic'],app_events=len(actual),actual_requests_match=True,independent_protoc_exact=True,positive_review=mode=='full',historical_peer_capture=False,current_admission=False,events=actual)
    except BaseException:
        (base/'client-debug.txt').write_bytes(out+b'\n'+cerr);(base/'server-debug.txt').write_bytes(sout+b'\n'+serr)
        print('native multi SMT failure',row,mode,'client',out[-1500:].decode(errors='replace'),'server',sout[-1500:].decode(errors='replace'),'stderr',cerr,serr,file=sys.stderr,flush=True);raise
    finally:stop(c);stop(s);check()
def main():
    a=argparse.ArgumentParser()
    for k in ('server','client','inputs','run-root','receipt','capture'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
    isolation,check=iso.activate(o.outer_namespace);assert o.run_root.is_dir()
    try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
    except (OSError,AttributeError):pass
    d=json.loads((H/'FIXTURES.json').read_text());cases={x['row']:x for x in d['cases']}
    results=[]
    for row,mode in [(206,'full'),(402,'full'),(602,'full'),(4403,'full'),(100011,'full'),(602,'tamper'),(602,'duplicate'),(602,'reorder'),(602,'wrongpoint')]:
        x=run_case(o,cases[row],mode,check);results.append(x);print('actual native multipoint SMT',row,mode,x['app_events'],'events',flush=True)
    check();isolation['pid_namespace_init']=1;isolation['reverified_after_children']=True
    cap=dict(scope='Native isolated loopback reconstructed original Custom450 archived point streams and separately synthetic continuation, not original historical peer capture',actual_received=True,historical_peer_capture=False,current_admission=False,cases=results)
    raw=(json.dumps(cap,indent=2)+'\n').encode()
    if o.capture.exists():assert o.capture.read_bytes()==raw
    else:o.capture.write_bytes(raw)
    out=dict(isolation=isolation,fixture_manifest_sha256=sha((H/'FIXTURES.json').read_bytes()),case_count=len(results),positive_cases=sum(x['positive_review']for x in results),actual_original_positive_cases=4,synthetic_positive_cases=1,negative_cases=4,actual_capture_sha256=sha(raw),separate_native_actors=True,consumer_input_and_binary_exclude_complete_smt_wire_payload=True,public_network=False,current_admission=False,historical_peer_capture=False)
    o.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
