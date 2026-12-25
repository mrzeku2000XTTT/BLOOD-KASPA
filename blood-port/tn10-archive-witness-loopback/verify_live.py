#!/usr/bin/env python3
"""Actual native archive witness transport: separately linked server and client.
Only in a fresh isolated network/PID namespace. No external peers.
"""
import hashlib,importlib.util,json,os,re,selectors,subprocess,sys,time
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;R=P/'peer-rust-reference-loopback'
sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def listen(port):
    want=set() if port is None else {f'0100007F:{port:04X}'};seen=set()
    for l in Path('/proc/net/tcp').read_text().splitlines()[1:]:
        f=l.split()
        if len(f)>3 and f[3]=='0A':seen.add(f[1])
    assert seen==want,(seen,want)
    assert not any(l.split()[3]=='0A' for l in Path('/proc/net/tcp6').read_text().splitlines()[1:])
def ready(proc):
    end=time.monotonic()+70;data=b''
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout,selectors.EVENT_READ)
        while b'\n' not in data:
            r=end-time.monotonic()
            if r<=0 or not sel.select(r):raise RuntimeError('archive listen readiness timed out')
            b=os.read(proc.stdout.fileno(),1024)
            if not b:raise RuntimeError(f'archive server exited {proc.poll()}: {proc.stderr.read(2048)!r}')
            data+=b;assert len(data)<=4096
    line,rest=data.split(b'\n',1);m=re.fullmatch(rb'READY ARCHIVE 127\.0\.0\.1 (\d+) PID (\d+) evidence_only=true',line);assert m,line
    port,pid=map(int,m.groups());assert pid==proc.pid and 1024<=port<=65535
    return port,rest

def disk_verify(prefix,gens):
    root=prefix.parent;files=sorted(p for p in root.iterdir() if p.is_file())
    names={p.name:sha(p.read_bytes()) for p in files}
    for y in gens:
        g=root/(prefix.name+'-sync-generation-'+y['generation']);c=root/(prefix.name+'-catalog-manifest-'+y['catalog'])
        assert sha(g.read_bytes())==y['generation'] and sha(c.read_bytes())==y['catalog']
        raw=g.read_bytes();assert raw[:8]==b'KBSYNC01' and int.from_bytes(raw[8:16],'little')==y['revision']
        assert bytes.fromhex(sha(raw[:-32]))==raw[-32:]
    active=(root/(prefix.name+'-sync-active')).read_bytes();assert len(active)==72 and active[:8]==b'KBSYACT1' and active[8:40].hex()==gens[-1]['generation'] and bytes.fromhex(sha(active[:40]))==active[40:]
    cat=(root/(prefix.name+'-catalog-active.manifest')).read_bytes();assert sha(cat)==gens[-1]['catalog']
    actual_generations=[p for p in files if p.name.startswith(prefix.name+'-sync-generation-')];candidate_files=[p for p in files if p.name.startswith(prefix.name+'-catalog-candidate-')]
    assert len(actual_generations)==16 and len(candidate_files)==gens[-1]['count']==37
    assert all(p.name.endswith(sha(p.read_bytes())) for p in candidate_files)
    return dict(immutable_generation_files=16,immutable_candidate_files=len(candidate_files),active_generation=gens[-1]['generation'],active_catalog=gens[-1]['catalog'],all_independent_generation_catalog_hashes_match=True,files=names)

def scenario(se,cl,iso,probe,base,p,mode,m,check):
    home=base/f'native-v{p}-{mode}';env=iso.isolated_env(home);d=home/'private-evidence';d.mkdir();prefix=d/'node'
    sr=None;cr=None;row=None
    try:
        check();sr=subprocess.Popen([str(se),str(p),mode],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);port,rest=ready(sr);listen(port)
        cr=subprocess.Popen([str(cl),str(port),str(p),str(prefix),mode],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert cr.pid!=sr.pid
        output,err=cr.communicate(timeout=360);assert cr.returncode==0 and not err,(cr.returncode,output[-1000:],err)
        server_out,se_err,rc=probe.checked_output(sr,15);assert rc==0 and not se_err,(rc,se_err,server_out)
        sout=(rest+server_out).decode('ascii').splitlines();cout=output.decode('ascii').splitlines()
        expected=m['request_response_pairs'];gen=m['expected_generations']
        sr_expected=f'ARCHIVE SERVER CLOSED protocol={p} matched_pong=true accepted_requests={8 if mode=="full" else 0} rejected={str(mode=="reject").lower()} PID {sr.pid}'
        cr_expected=f'ARCHIVE CLIENT CLOSED protocol={p} rejected_mode={str(mode=="reject").lower()} PID {cr.pid}'
        assert sout[-1]==sr_expected and cout[-1]==cr_expected,(sout[-1],cout[-1])
        receipts=[];checks=[];disk=None
        if mode=='full':
            assert len(sout)==9
            for j,line in enumerate(sout[:-1]):
                mat=re.fullmatch(r'ACTUAL REQUEST (\d+) ([0-9a-f]+)',line);assert mat and int(mat[1])==j and mat[2]==expected[j]['request']
            for l in cout[:-1]:
                if l.startswith('ACTUAL REPLY '):
                    mat=re.fullmatch(r'ACTUAL REPLY (\d+) (\d+) ([0-9a-f]+)',l);assert mat;idx,route=map(int,mat.groups()[:2]);b=bytes.fromhex(mat[3]);a=expected[idx]
                    assert idx==len(receipts) and route==a['route'] and sha(b)==a['response_sha256'] and len(b)==a['response_bytes']
                    receipts.append(dict(index=idx,original_row=a['row'],route=route,id=a['id'],actual_request_hex=a['request'],request_sha256=a['request_sha256'],actual_response_hex=mat[3],response_sha256=sha(b),bytes=len(b),transactions=a['transactions'],matches_independent_original_archive_wire=True,body_consumed_by_acquisition_stage=True))
                elif l.startswith('GENERATION '):
                    mat=re.fullmatch(r'GENERATION (\d+) ([0-9a-f]{64}) ([0-9a-f]{64})',l);assert mat;idx=int(mat[1]);x=gen[idx];assert idx==len(checks) and mat[2]==x['generation'] and mat[3]==x['catalog'];checks.append(dict(revision=idx,generation=mat[2],catalog=mat[3],source_count=x['source_count'],staged=x['staged'],isolated_bodies=x['isolated_bodies'],high_water=x['high_water']))
                else:assert l=='ARCHIVE ACQUISITION COMPLETE visible=9 generations=16 unresolved=4 live_admission=false active_utxo=false',l
            assert len(receipts)==8 and len(checks)==16 and cout[-2]=='ARCHIVE ACQUISITION COMPLETE visible=9 generations=16 unresolved=4 live_admission=false active_utxo=false'
            disk=disk_verify(prefix,gen)
        else:
            assert len(sout)==1 and len(cout)==1 and not list(d.iterdir())
        listen(None);check()
        row=dict(protocol=p,mode=mode,server_pid=sr.pid,client_pid=cr.pid,port=port,server_rc=rc,client_rc=cr.returncode,matching_pong=True,
            actual_request_responses=receipts,actual_durable_generation_receipts=checks,storage=disk,wrong_route_refused=mode=='reject',no_storage_written=mode=='reject',historical_evidence_only=True,current_admission=False)
    finally:
        probe.terminate(cr);probe.terminate(sr);check()
    print(f'actual separate native archive peer v{p} {mode}: {len(receipts)} original field2 replies, {len(checks)} exact durable generations',flush=True)
    return row

def main():
    assert len(sys.argv)==5 and os.getpid()==1
    se,cl,outer,receipt=sys.argv[1:];se=Path(se);cl=Path(cl);receipt=Path(receipt);base=receipt.parent
    iso=load('isolation',R/'isolation.py');probe=load('archive_probe',P/'peer-grpc-independent-loopback/verify_independent.py');isolation,check=iso.activate(outer);isolation['pid_namespace_init']=1
    try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
    except (OSError,AttributeError):pass
    m=json.loads((D/'FIXTURES.json').read_text());cases=[]
    # Full actual v11 transfer, independent malformed v10 route refusal.
    for p,mode in [(11,'full'),(10,'reject')]:cases.append(scenario(se,cl,iso,probe,base,p,mode,m,check))
    check();isolation['isolation_reverified_after_children']=True
    receipt.write_text(json.dumps(dict(scope='separate actual native archive witness P2P server and client; private isolated original archive transfer into real multiroute durable evidence; no accepted current state or public connected history',isolation=isolation,cases=cases,
         server_native_sha256=sha(se.read_bytes()),server_native_bytes=se.stat().st_size,client_native_sha256=sha(cl.read_bytes()),client_native_bytes=cl.stat().st_size,
         reference_pool_pin=m['reference_header_pool_pin'],actual_public_network=False,current_admission=False,active_utxo=False,historical_route_live_transmission_authority=False),indent=2)+'\n')
if __name__=='__main__':main()
