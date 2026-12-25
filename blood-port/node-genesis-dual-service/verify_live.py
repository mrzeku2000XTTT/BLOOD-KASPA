#!/usr/bin/env python3
"""Run separately launched local native client, curl and actual pinned Rust requester.
Only invoked in fresh loopback-only network + PID namespaces by verify_dual.py.
"""
import hashlib,importlib.util,json,os,re,selectors,struct,subprocess,sys,time,uuid
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;ROOT=P.parent
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Lines:
    def __init__(self,p):self.p=p;self.data=b''
    def line(self,deadline=10):
        end=time.monotonic()+deadline
        with selectors.DefaultSelector() as sel:
            sel.register(self.p.stdout,selectors.EVENT_READ)
            while b'\n' not in self.data:
                t=end-time.monotonic()
                if t<=0 or not sel.select(t):raise RuntimeError(f'line timeout pid={self.p.pid}')
                b=os.read(self.p.stdout.fileno(),1024)
                if not b:raise RuntimeError(f'process ended pid={self.p.pid} rc={self.p.poll()} before expected line; stderr={self.p.stderr.read(2048)!r}')
                self.data+=b
                if len(self.data)>8192:raise RuntimeError('marker budget')
        row,self.data=self.data.split(b'\n',1);return row.decode('ascii')
    def exact(self,value,deadline=10):
        actual=self.line(deadline);assert actual==value,actual
    def end(self,probe):
        so,se,rc=probe.checked_output(self.p,10)
        assert not self.data and not so and not se and rc==0,(rc,self.data,so,se)
        return rc

def listening(ports):
    want={f'0100007F:{p:04X}' for p in ports};seen=set()
    for f in Path('/proc/net/tcp').read_text().splitlines()[1:]:
        c=f.split()
        if len(c)>3 and c[3]=='0A':seen.add(c[1])
    assert not seen-want,(seen,want)
    assert not any(x.split()[3]=='0A' for x in Path('/proc/net/tcp6').read_text().splitlines()[1:])
    return seen==want

def frame(b):return b'\x00'+struct.pack('>I',len(b))+b

def frames(b):
    x=[];at=0
    while at<len(b):
        assert len(b)-at>=5 and b[at]==0
        n=int.from_bytes(b[at+1:at+5],'big');assert n<=4096 and at+5+n<=len(b)
        x.append(b[at+5:at+5+n]);at+=5+n
    return x

def query(env,home,port,name,requests,status):
    q=home/(name+'.request');h=home/(name+'.headers');out=home/(name+'.response')
    q.write_bytes(b''.join(frame(bytes.fromhex(v)) for v in requests))
    args=['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','6','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(q),'--dump-header',str(h),'--output',str(out),f'http://127.0.0.1:{port}/protowire.RPC/MessageStream']
    p=subprocess.Popen(args,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        b,e=p.communicate(timeout=8);assert p.returncode==0 and not b and not e,(p.returncode,b,e)
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=3)
    hs=h.read_bytes();assert hs.startswith(b'HTTP/2 200') and re.search(rb'(?im)^grpc-status:\s*'+str(status).encode()+rb'\r?$',hs),hs
    data=out.read_bytes()
    return p.pid,frames(data),hashlib.sha256(data).hexdigest()

def inspect_peer(protoc,b,kind,p):
    # Independent protoc checks actual response, dynamic values are not
    # compared to fabricated expected bytes; runtime timings must be bounded.
    txt=subprocess.check_output([protoc,f'-I{ROOT}/rpc/grpc/core/proto','--decode=protowire.KaspadResponse','messages.proto'],input=b).decode()
    assert txt.startswith('id: 99\ngetConnectedPeerInfoResponse {\n  infos {\n') and txt.count('infos {')==1,txt
    def f(n,default=None):
        m=re.search(r'^    '+n+r': (.+)$',txt,re.M)
        return m.group(1) if m else default
    peer_id=json.loads(f('id'));assert str(uuid.UUID(peer_id))==peer_id and uuid.UUID(peer_id).int!=0
    agent=json.loads(f('userAgent'));ver=int(f('advertisedProtocolVersion'));elapsed=int(f('timeConnected','0'));ping=int(f('lastPingDuration','0'));offset=int(f('timeOffset','0'))
    assert f('address') is None and f('isOutbound') is None and f('isIbdPeer') is None
    assert 0<=ping<=elapsed<=12000 and abs(offset)<15000,(ping,elapsed,offset,txt)
    if kind=='native':assert peer_id==str(uuid.UUID(bytes=bytes([p])*16)) and agent=='/BloodDualClient:0.0.22/' and ver==p,txt
    else:assert agent.startswith('/kaspad:2.3.0/') and ver==11,txt
    return dict(actual_wire_hex=b.hex(),sha256=hashlib.sha256(b).hexdigest(),identity=peer_id,user_agent=agent,advertised_protocol=ver,last_ping_ms=ping,connected_duration_ms=elapsed,time_offset_ms=offset,address_omitted=True,decoded_with_independent_protoc=True)

def case(binary,daemon,protoc,iso,ref,probe,base,p,kind,encoding,second,m,check):
    home=base/f'{kind}-v{p}-{encoding}-{second}';env=iso.isolated_env(home)
    server=None;peer=None;row=None;logfile=home/'reference.log';log=logfile.open('wb')
    try:
        check()
        # Native local v11 server negotiates client version; Rust v10 proof
        # deliberately configures server version10 to force negotiated10.
        server=subprocess.Popen([str(binary),str(11 if kind=='native' else p)],cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
        sl=Lines(server);ready=sl.line();m0=re.fullmatch(r'READY P2P (\d+) RPC (\d+) PID (\d+) synced=false',ready);assert m0,ready
        pp,rp,spid=map(int,m0.groups());assert spid==server.pid and pp!=rp and listening([pp,rp])
        if kind=='native':
            peer=subprocess.Popen([str(binary),'client',str(pp),str(p),encoding],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
            pl=Lines(peer)
        else:
            assert daemon is not None
            opts=['--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=0','--nodnsseed','--disable-upnp','--nogrpc',f'--connect=127.0.0.1:{pp}','--appdir',str(home/'data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
            peer=subprocess.Popen([str(daemon),*opts],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        assert peer.pid!=spid
        sl.exact(f'PEER ACTIVE protocol={p} pong=1 PID {spid}',12)
        if kind=='native':pl.exact(f'CLIENT DATA PASS protocol={p} PID {peer.pid}',8)
        check();assert listening([pp,rp])
        rpc_pid,res,digest=query(env,home,rp,'active',[x['request'] for x in m['rpc']]+[m['peer_query']],0)
        assert rpc_pid not in (server.pid,peer.pid)
        assert res[:-1]==[bytes.fromhex(x['response']) for x in m['rpc']]
        assert len(res)==len(m['rpc'])+1
        active=inspect_peer(protoc,res[-1],kind,p)
        sl.exact(f'RPC FIRST CLOSED PID {spid}')
        if kind=='native':pl.exact(f'CLIENT CLOSED PID {peer.pid}');rc=pl.end(probe);logs={}
        else:
            # Actual genuine Rust requested outbound link and accepted our Ping.
            time.sleep(.1);rc=ref.stop(peer)
            ls=logfile.read_text(errors='replace').splitlines()
            logs=dict(registered=any('Registering p2p flows for peer' in x and f'for protocol version {p}' in x for x in ls),ping_received=any('got ping request with nonce 150' in x for x in ls),stopped=any('Kaspad has stopped' in x for x in ls))
            assert rc==0 and all(logs.values()),logs
        sl.exact(f'PEER CLOSED protocol={p} pong=1 PID {spid}')
        status=0 if second=='empty' else 12
        post_pid,post,post_digest=query(env,home,rp,'after',[m['peer_query']] if second=='empty' else [m['rpc_denied']],status)
        assert post_pid not in (server.pid,peer.pid,rpc_pid)
        assert post==([bytes.fromhex(m['peer_empty'])] if second=='empty' else [])
        sl.exact(f'NODE CLOSED unchanged_checkpoint=true PID {spid}');server_rc=sl.end(probe)
        assert not listening([pp,rp]) and listening([]);check()
        row=dict(peer_kind=kind,protocol=p,encoding=encoding,second=second,node_pid=spid,peer_pid=peer.pid,active_rpc_pid=rpc_pid,post_rpc_pid=post_pid,p2p_port=pp,rpc_port=rp,
            native_peer_exact_nine_data_replies=kind=='native',known_genesis_RPC_exact_replies=len(m['rpc']),peer_actual_active=active,matching_pong_observed_by_server=True,
            active_grpc_body_sha256=digest,post_grpc_status=status,post_grpc_body_sha256=post_digest,physical_peer_closed=True,empty_peer_roster_verified=second=='empty',unchanged_checkpoint=True,
            reference_log_evidence=logs,node_rc=server_rc,peer_rc=rc)
    finally:
        if peer is not None:
            if kind=='native':probe.terminate(peer)
            else:ref.stop(peer)
        probe.terminate(server);log.close();check()
    print(f'{kind} v{p} {encoding}: actual Pong, active roster, 13 exact RPC reads, post-disconnect {second}',flush=True)
    return row

def main():
    assert len(sys.argv)==6 and os.getpid()==1
    binary,daemon,protoc,outer,receipt=sys.argv[1:];binary=Path(binary);daemon=Path(daemon) if daemon!='-' else None;receipt=Path(receipt)
    iso=load('isolation',P/'peer-rust-reference-loopback/isolation.py');ref=load('dual_ref',P/'peer-rust-reference-loopback/verify_mixed.py');probe=load('dual_probe',P/'peer-grpc-independent-loopback/verify_independent.py')
    isolation,check=iso.activate(outer);isolation['pid_namespace_init']=1
    m=json.loads((D/'FIXTURES.json').read_text());base=receipt.parent
    meta=None
    if daemon is not None:
        assert daemon.stat().st_size==ref.BIN_SIZE and ref.h(daemon)==ref.BIN_SHA
        meta=ref.ref_metadata(daemon,base/'reference-metadata')
        h=subprocess.run([str(daemon),'--help'],env=iso.isolated_env(base/'reference-help'),stdin=subprocess.DEVNULL,capture_output=True,timeout=15);assert not h.stderr and b'--connect' in h.stdout and b'--nodnsseed' in h.stdout
        try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
        except (OSError,AttributeError):pass
    rows=[]
    for p,kind,enc,second in [(11,'native','identity','empty'),(10,'native','gzip','empty'),(11,'native','identity','denied')]+([] if daemon is None else [(11,'rust','gzip','empty'),(10,'rust','gzip','empty')]):
        rows.append(case(binary,daemon,protoc,iso,ref,probe,base,p,kind,enc,second,m,check))
    check();isolation['isolation_reverified_after_children']=True
    receipt.write_text(json.dumps(dict(scope='same-process two-listener native authenticated genesis node, actual local peers and actual independent RPC clients',isolation=isolation,cases=rows,official_reference=meta,executable_sha256=sha(binary),executable_bytes=binary.stat().st_size,public_network=False),indent=2)+'\n')
if __name__=='__main__':main()
