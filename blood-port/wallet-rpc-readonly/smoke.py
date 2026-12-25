#!/usr/bin/env python3
"""Real local native wallet observer and unified node/peer subprocesses.
Execute only after unshare; enforce sole loopback interface before opening
listeners, test independent durable lifecycle and no live balance."""
from pathlib import Path
import sys,json,subprocess,importlib.util,hashlib,os
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
iso=load('wallet_iso',P/'peer-rust-reference-loopback/isolation.py')
dual=load('wallet_dual',P/'node-genesis-dual-service/verify_live.py')
prior=load('wallet_integrated_live',P/'tn10-native-loopback-node/verify_live.py')
probe=load('wallet_probe',P/'peer-grpc-independent-loopback/verify_independent.py')
node=Path(sys.argv[1]).resolve();wallet=Path(sys.argv[2]).resolve()
outer=sys.argv[3];base=Path(sys.argv[4]).resolve()/'wallet-rpc-live';base.mkdir()
fixture=json.loads(Path(sys.argv[5]).read_text())
manifest=json.loads((P/'tn10-native-node/fixture-manifest.json').read_text())
isolation,check=iso.activate(outer);env=iso.isolated_env(base/'home')
home=base/'home';prefix=base/'state'/'node'
watch='kaspatest:qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqhqrxplya'
def client(*args,code=0):
    r=subprocess.run([str(wallet),*map(str,args)],env=env,cwd=home,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=12)
    assert r.returncode==code,(args,r.returncode,r.stdout,r.stderr)
    if code==2:
        assert not r.stdout and r.stderr;return None
    assert not r.stderr;return json.loads(r.stdout)
def status(v,peers,addr):
    assert v['mode']=='watch-only-local-rpc' and v['network']=='testnet-10'
    assert v['reportedServerVersion']=='Blood 0.10 genesis-only lab'
    assert v['reportedGenesisSink']==manifest['genesis']
    assert v['reportedRpcApiVersion']==v['reportedRpcApiRevision']==0
    assert v['reportedVirtualDaa']==v['reportedBlockEstimate']==v['reportedHeaderEstimate']==v['reportedMempoolSize']==0
    assert v['reportedPeerCount']==peers and v['address']==addr
    assert not v['synced'] and not v['utxoIndexed'] and not v['currentStateAuthority'] and not v['liveBalanceAvailable']
    assert v['balance']is None and v['availability']=='UnavailableUnsynced' and v['rpcTransportObserved'] and v['loopbackCleartextUnauthenticated']
    assert not v['addressSentToNode']
# Invalid commands rejected before a live transport opens.
client('send',30000,code=2);client('status','127.0.0.1',code=2)
client('balance',30000,'invalid',code=2);assert dual.listening([])
# Exact native durable genesis + actual recorded partial evidence.
prior.prepare(node,env,home,prefix,manifest,True)
before=prior.checkpoint_files(prefix);server=peer=None
try:
    check()
    server,sl,pp,rp,opened=prior.start(node,env,home,prefix,11,False,dual,manifest,True)
    peer=subprocess.Popen([str(node),'client',str(pp),'11','identity'],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
    pl=dual.Lines(peer);sl.exact(f'PEER ACTIVE protocol=11 pong=1 PID {server.pid}',15)
    pl.exact(f'CLIENT DATA PASS protocol=11 PID {peer.pid}',12)
    check();assert dual.listening([pp,rp]);opened_files=prior.checkpoint_files(prefix)
    active=client('status',rp);status(active,1,None)
    assert prior.checkpoint_files(prefix)==opened_files
    sl.exact(f'RPC FIRST CLOSED PID {server.pid}')
    pl.exact(f'CLIENT CLOSED PID {peer.pid}');pl.end(probe)
    sl.exact(f'PEER CLOSED protocol=11 pong=1 PID {server.pid}')
    post=client('balance',rp,watch,code=3);status(post,0,watch)
    sl.exact(f'NODE CLOSED unchanged_checkpoint=true PID {server.pid}')
    stopped=json.loads(sl.line(180));assert stopped['event']=='loopback-stopped';sl.end(probe)
    closed=prior.check_state(stopped,manifest,prefix,True,True);assert closed['epoch']==opened['epoch']
    assert dual.listening([]);check()
    after=prior.checkpoint_files(prefix);assert prior.same_non_lifecycle(before,after)
    st=prior.command(node,env,home,['--offline-node','status',prefix])[0]
    assert prior.check_state(st,manifest,prefix,True,True)==closed
    assert prior.checkpoint_files(prefix)==after
    client('status',rp,code=2);assert dual.listening([]);check()
    # No raw machine paths / PID references necessary in public receipt.
    print(json.dumps(dict(actual_native_loopback_rpc_checks=True,active_peer_report=active,post_disconnect_wallet_balance_refusal=post,
       exact_fixed_read_only_methods=8,node_original_partial_generation=manifest['generation6'],node_open_digest=opened['digest'],
       node_close_digest=closed['digest'],non_lifecycle_state_unchanged=True,actual_node_shutdown_clean=True,
       malformed_cli_refused=3,closed_port_refused=True,sole_loopback_interface=True,no_external_routes=True,
       peer_and_wallet_distinct_processes=True,current_utxo_authority=False,no_signing_broadcast=True,
       node_executable_sha256=hashlib.sha256(node.read_bytes()).hexdigest(),wallet_executable_sha256=hashlib.sha256(wallet.read_bytes()).hexdigest()),indent=2))
finally:
    if peer is not None:probe.terminate(peer)
    if server is not None:probe.terminate(server)
    check()
