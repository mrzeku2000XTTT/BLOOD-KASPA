#!/usr/bin/env python3
"""Actual integrated Blood lifecycle + two loopback roles, private fixtures.
Called only inside fresh loopback-only network and PID namespace.
"""
import hashlib,importlib.util,json,os,re,subprocess,sys,time,uuid
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;N=P/'tn10-native-node';DUAL=P/'node-genesis-dual-service';R=P/'peer-rust-reference-loopback'
sys.dont_write_bytecode=True
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def sha(b):return hashlib.sha256(b).hexdigest()
def tree(d):return {str(p.relative_to(d)):sha(p.read_bytes()) for p in sorted(d.rglob('*')) if p.is_file()}
def checkpoint_files(prefix):return tree(prefix.parent)

def read_marker(prefix):
    b=Path(str(prefix)+'-lifecycle').read_bytes();assert len(b)==388 and b[:8]==b'KBNODE01' and b[8]==1 and b[9] in (0,1)
    assert bytes.fromhex(sha(b[:356]))==b[356:]
    return dict(epoch=int.from_bytes(b[10:18],'little'),clean=bool(b[9]),digest=sha(b),genesis=b[18:50].hex(),root=b[50:82].hex(),capture_pin=b[82:114].hex(),image=b[114:146].hex(),proof=b[146:178].hex(),raw_sha256=sha(b))

def check_state(s,m,prefix,clean,progress):
    assert not s['synced'] and not s['publicNetworkStarted'] and not s['currentAdmissionAllowed'] and not s['currentActiveUtxo'] and s['lifecycle']['cleanShutdown']==clean
    g=s['genesis'];assert g['id']==m['genesis'] and g['utxoRoot']==m['empty_utxo_root'] and g['referenceCapturePin']==m['capture_pin'] and g['genesisProofPin']==m['genesis_proof_pin'] and g['genesisImageDigest']==m['genesis_image_sha256']
    assert g['localKnownStatusRows']==1 and g['localGenesisUtxoCount']==0 and g['pureP2pReplyVerified'] and not g['currentHistoryAuthenticated']
    mr=read_marker(prefix);assert mr['clean']==clean and mr['epoch']==s['lifecycle']['epoch'] and mr['digest']==s['lifecycle']['digest']
    assert mr['genesis']==m['genesis'] and mr['root']==m['empty_utxo_root'] and mr['image']==m['genesis_image_sha256'] and mr['capture_pin']==m['capture_pin'] and mr['proof']==m['genesis_proof_pin']
    assert sha(Path(str(prefix)+'-genesis').read_bytes())==m['genesis_image_sha256']
    if progress:
        a=s['currentProgress'];assert a['generationRevision']==6 and a['generationDigest']==m['generation6'] and a['catalogDigest']==m['catalog6'] and a['checkpointPin']==m['checkpoint6'] and a['target']==m['target']
        assert not a['currentHistoryAuthenticated'] and not a['currentAdmissionAllowed'] and not a['canImportCurrentCache']
        assert [(r['route'],r['id'],r['state']) for r in a['routes']]==[(r['route'],r['id'],'Awaiting') for r in m['routes6']]
        assert all(not r['transmitAllowed'] and r['historicalOnly'] for r in a['routes'])
    else:assert s['currentProgress'] is None
    return mr

def command(exe,env,home,args,fail=False):
    p=subprocess.run([str(exe),*map(str,args)],env=env,cwd=home,input=b'',capture_output=True,timeout=180)
    if fail:
        assert p.returncode==2 and not p.stdout and p.stderr,(args,p.returncode,p.stdout,p.stderr)
        return dict(rc=p.returncode,diagnostic=p.stderr.decode(errors='replace').strip()[:512])
    assert p.returncode==0 and not p.stderr,(args,p.returncode,p.stdout,p.stderr)
    return [json.loads(x) for x in p.stdout.splitlines() if x.strip()]

def prepare(exe,env,home,prefix,m,progress):
    prefix.parent.mkdir();assert not list(prefix.parent.iterdir())
    s=command(exe,env,home,['--offline-node','init',prefix]);assert len(s)==2
    mr=check_state(s[-1],m,prefix,True,False);assert mr['epoch']==1
    if progress:
        v=command(exe,env,home,['--offline-node','ingest-recorded-evidence',prefix]);assert len(v)==2
        mr=check_state(v[-1],m,prefix,True,True);assert mr['epoch']==2
    return mr

def same_non_lifecycle(a,b):
    return {k:v for k,v in a.items() if not k.endswith('-lifecycle')}=={k:v for k,v in b.items() if not k.endswith('-lifecycle')}

def start(exe,env,home,prefix,p,recover,dual,m,progress):
    args=['--loopback-node','recover' if recover else 'serve',prefix,str(p)]
    if recover:args+=['--prior-process-stopped']
    server=subprocess.Popen([str(exe),*map(str,args)],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
    try:
        sl=dual.Lines(server);opened=json.loads(sl.line(180));assert opened['event']=='loopback-lifecycle-open',opened
        marker=check_state(opened,m,prefix,False,progress)
        assert opened['lifecycle']['origin']==('UncleanRestart' if recover else 'CleanRestart')
        if recover:assert not opened['lifecycle']['intentReconciled']
        ready=sl.line(180);m0=re.fullmatch(r'READY P2P (\d+) RPC (\d+) PID (\d+) synced=false',ready);assert m0,ready
        pp,rp,pid=map(int,m0.groups());assert pid==server.pid and pp!=rp and dual.listening([pp,rp])
        return server,sl,pp,rp,marker
    except Exception:
        server.kill();server.wait(timeout=15);raise

def verify_roles(exe,daemon,dual,iso,ref,probe,protoc,base,prefix,p,kind,encoding,recover,m,wire,progress,check):
    home=base/f'{kind}-v{p}-{encoding}-{"recover" if recover else "clean"}'
    env=iso.isolated_env(home);initial_tree=checkpoint_files(prefix);initial=read_marker(prefix)
    server=None;peer=None;outcome=None;logfile=home/'reference.log';log=logfile.open('wb')
    try:
        check();server,sl,pp,rp,opened=start(exe,env,home,prefix,p,recover,dual,m,progress)
        assert opened['epoch']==initial['epoch']+1
        spid=server.pid
        if kind=='native':
            peer=subprocess.Popen([str(exe),'client',str(pp),str(p),encoding],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0);pl=dual.Lines(peer)
        else:
            opts=['--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=0','--nodnsseed','--disable-upnp','--nogrpc',f'--connect=127.0.0.1:{pp}','--appdir',str(home/'reference-data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
            peer=subprocess.Popen([str(daemon),*opts],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        assert peer.pid!=spid
        sl.exact(f'PEER ACTIVE protocol={p} pong=1 PID {spid}',15)
        if kind=='native':pl.exact(f'CLIENT DATA PASS protocol={p} PID {peer.pid}',12)
        check();assert dual.listening([pp,rp])
        rpcpid,ans,hash_active=dual.query(env,home,rp,'active',[x['request'] for x in wire['rpc']]+[wire['peer_query']],0)
        assert rpcpid not in (spid,peer.pid) and ans[:-1]==[bytes.fromhex(x['response']) for x in wire['rpc']] and len(ans)==len(wire['rpc'])+1
        roster=dual.inspect_peer(protoc,ans[-1],kind,p)
        sl.exact(f'RPC FIRST CLOSED PID {spid}')
        if kind=='native':pl.exact(f'CLIENT CLOSED PID {peer.pid}');peer_rc=pl.end(probe);logs={}
        else:
            time.sleep(.1);peer_rc=ref.stop(peer)
            ls=logfile.read_text(errors='replace').splitlines()
            logs=dict(registered=any('Registering p2p flows for peer' in x and f'for protocol version {p}' in x for x in ls),ping=any('got ping request with nonce 150' in x for x in ls),stopped=any('Kaspad has stopped' in x for x in ls))
            ids=[]
            for line in ls:
                if 'sending version message: VersionMessage' in line:
                    z=re.search(r'id: \[([0-9, ]+)\]',line)
                    if z:
                        raw=bytes(int(x.strip()) for x in z.group(1).split(','));assert len(raw)==16;ids.append(str(uuid.UUID(bytes=raw)))
            logs['actual_version_peer_id_matches_rpc']=roster['identity'] in ids
            assert peer_rc==0 and all(logs.values()),logs
        sl.exact(f'PEER CLOSED protocol={p} pong=1 PID {spid}')
        postpid,post,postsha=dual.query(env,home,rp,'post',[wire['peer_query']],0);assert post==[bytes.fromhex(wire['peer_empty'])] and postpid not in (spid,peer.pid,rpcpid)
        sl.exact(f'NODE CLOSED unchanged_checkpoint=true PID {spid}')
        stopped=json.loads(sl.line(180));assert stopped['event']=='loopback-stopped';server_rc=sl.end(probe)
        closed=check_state(stopped,m,prefix,True,progress);assert closed['epoch']==opened['epoch']
        assert dual.listening([]) and same_non_lifecycle(initial_tree,checkpoint_files(prefix));check()
        status=command(exe,env,home,['--offline-node','status',prefix]);assert len(status)==1 and check_state(status[0],m,prefix,True,progress)==closed
        if progress:
            row=command(exe,env,home,['--offline-node','query',prefix,'row','2'])[0]
            routes=command(exe,env,home,['--offline-node','query',prefix,'routes'])[0]
            assert row['id']==m['target'] and not row['admittedCurrent'] and not row['writeAllowed'] and row['localStatus']=='MissingAuthenticatedStatus'
            assert 'DurableCurrentTn10Authority' in row['requiredBarriers'] and routes==status[0]['currentProgress']['routes']
        assert same_non_lifecycle(initial_tree,checkpoint_files(prefix)) and read_marker(prefix)==closed
        outcome=dict(kind=kind,protocol=p,compression=encoding,recover=recover,progress_revision=6 if progress else None,node_pid=spid,peer_pid=peer.pid,active_rpc_pid=rpcpid,post_rpc_pid=postpid,
            process_rc=server_rc,peer_rc=peer_rc,local_listener_ports=[pp,rp],initial_lifecycle=initial,opened_lifecycle=opened,closed_lifecycle=closed,
            actual_P2P_nine_exact_reads=kind=='native',actual_matching_pong=True,active_roster=roster,RPC_exact_genesis_replies=len(wire['rpc']),active_rpc_sha256=hash_active,
            post_peer_roster_empty=True,post_rpc_sha256=postsha,checkpoint_and_non_lifecycle_storage_unchanged=True,archive_candidate_unadmitted=progress,reference_log_evidence=logs)
    finally:
        if peer is not None:
            if kind=='native':probe.terminate(peer)
            else:ref.stop(peer)
        probe.terminate(server);log.close();check()
    print(f'integrated native lifecycle with actual {kind} v{p}, progress={progress}, recovery={recover}: passed',flush=True)
    return outcome

def main():
    assert len(sys.argv)==6 and os.getpid()==1
    exe,daemon,protoc,outer,receipt=map(str,sys.argv[1:]);exe=Path(exe);daemon=Path(daemon);receipt=Path(receipt);base=receipt.parent
    iso=load('isolation',R/'isolation.py');ref=load('official_reference',R/'verify_mixed.py');probe=load('independent_probe',P/'peer-grpc-independent-loopback/verify_independent.py');dual=load('dual_verifier',DUAL/'verify_live.py')
    isolation,check=iso.activate(outer);isolation['pid_namespace_init']=1
    assert daemon.stat().st_size==ref.BIN_SIZE and ref.h(daemon)==ref.BIN_SHA
    meta=ref.ref_metadata(daemon,base/'reference-metadata');h=subprocess.run([str(daemon),'--help'],env=iso.isolated_env(base/'reference-help'),stdin=subprocess.DEVNULL,capture_output=True,timeout=15);assert not h.stderr and b'--connect' in h.stdout and b'--nodnsseed' in h.stdout
    try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
    except (OSError,AttributeError):pass
    m=json.loads((N/'fixture-manifest.json').read_text());wire=json.loads((DUAL/'FIXTURES.json').read_text())
    home=base/'operator';env=iso.isolated_env(home);data=home/'private-state';data.mkdir()
    clean=data/'genesis-only'/'node';partial=data/'partial-evidence'/'node'
    denial=command(exe,env,home,['--loopback-node','serve',data/'uninitialized','11'],fail=True);assert dual.listening([]) and not list(data.iterdir())
    init0=prepare(exe,env,home,clean,m,False);init1=prepare(exe,env,home,partial,m,True)
    cases=[verify_roles(exe,daemon,dual,iso,ref,probe,protoc,base,clean,11,'native','identity',False,m,wire,False,check)]
    cases.append(verify_roles(exe,daemon,dual,iso,ref,probe,protoc,base,partial,11,'rust','gzip',False,m,wire,True,check))
    # Kill the actual integrated process after open lifecycle and dual socket
    # readiness (before any peer). No helper marks it closed; kernel closes fd.
    before=checkpoint_files(partial);old=read_marker(partial);server=None
    try:
        server,sl,pp,rp,dirty=start(exe,env,home,partial,10,False,dual,m,True)
        assert dirty['epoch']==old['epoch']+1 and not dirty['clean'] and dual.listening([pp,rp])
        server.kill();crash_rc=server.wait(timeout=20);assert crash_rc<0 and dual.listening([])
    finally:probe.terminate(server);check()
    crashed=checkpoint_files(partial);assert same_non_lifecycle(before,crashed) and read_marker(partial)==dirty
    status=command(exe,env,home,['--offline-node','status',partial]);assert check_state(status[0],m,partial,False,True)==dirty and checkpoint_files(partial)==crashed
    blocked=command(exe,env,home,['--loopback-node','serve',partial,'10'],fail=True);assert checkpoint_files(partial)==crashed and dual.listening([])
    missing_approval=command(exe,env,home,['--loopback-node','recover',partial,'10'],fail=True);assert checkpoint_files(partial)==crashed and dual.listening([])
    cases.append(verify_roles(exe,daemon,dual,iso,ref,probe,protoc,base,partial,10,'rust','gzip',True,m,wire,True,check))
    # Big safety negative: corrupt the local private genesis image and ensure
    # not even a new lifecycle/port is opened. Restore only our fixture bytes.
    final=checkpoint_files(partial);g=Path(str(partial)+'-genesis');raw=g.read_bytes();mut=bytearray(raw);mut[9]^=1;g.write_bytes(mut);bad=checkpoint_files(partial)
    corrupt=command(exe,env,home,['--loopback-node','serve',partial,'11'],fail=True);assert checkpoint_files(partial)==bad and dual.listening([])
    g.write_bytes(raw);assert checkpoint_files(partial)==final;check();isolation['isolation_reverified_after_children']=True
    receipt.write_text(json.dumps(dict(scope='one native executable: exact durable configured local genesis lifecycle, actual dual local peers and independently read-only RPC, archive evidence only',isolation=isolation,
         official_reference=meta,executable_sha256=sha(exe.read_bytes()),executable_bytes=exe.stat().st_size,initialized_clean=init0,initialized_partial=init1,cases=cases,
         real_process_kill=dict(rc=crash_rc,dirty_marker=dirty,non_lifecycle_files_unchanged=True,no_listeners_after_kill=True,normal_clean_serve_denied=blocked,explicit_recovery_without_approval_denied=missing_approval),uninitialized_refusal=denial,
         corrupt_genesis_refusal=corrupt,corrupt_fixture_unchanged_until_explicit_test_restore=True,current_accepted_state=False,public_network=False,historical_route_transmission=False),indent=2)+'\n')
    print('actual integrated mixed loopback lifecycle + real kill/recovery + strict private genesis refusal passed',flush=True)
if __name__=='__main__':main()
