#!/usr/bin/env python3
"""Ask the production Blood wallet and node about one private offline state.

The verifier never generates node data, CLI responses or wallet balances.
It only compares subprocess replies, external fixture pins and disk digests.
"""
import contextlib, hashlib, json, os, pathlib, selectors, signal, subprocess, sys
from collections import Counter

P=pathlib.Path
if not __debug__: raise SystemExit('Run without -O; invariant assertions must not be disabled')
node,wallet,port,store=map(lambda x:P(x).resolve(),sys.argv[1:])
store.mkdir(mode=0o700,exist_ok=False)
prefix=str(store/'node')
read_json=lambda p:json.loads(p.read_bytes())
m=read_json(port/'tn10-native-node/fixture-manifest.json')
w=read_json(port/'wallet-readonly-cli/fixture-manifest.json')
watch=w['tn10_watch']
assert watch.startswith('kaspatest:') and hashlib.sha256((port/'tn10-native-node/fixture-manifest.json').read_bytes()).hexdigest()==w['native_node_manifest_sha256']
events=[];calls=Counter()
def tree():
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(store.iterdir()) if p.is_file()}
def cli(exe,*args,code=0):
    p=subprocess.run([exe,*args],cwd=store,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=160)
    assert p.returncode==code,(args,p.returncode,p.stdout[:200],p.stderr[:200])
    calls[(exe.name,args[0] if exe==wallet else args[1],code)]+=1
    if code==2:
        assert p.stderr.strip() and not p.stdout.strip(),args
        return p.stderr
    assert not p.stderr.strip(),(args,p.stderr)
    return [json.loads(s) for s in p.stdout.splitlines()]
def ncli(command,*args,code=0):return cli(node,'--offline-node',command,prefix,*args,code=code)
def wcli(command,*args,code=0):return cli(wallet,command,prefix,*args,code=code)
def only(rows):
    assert isinstance(rows,list) and len(rows)==1
    return rows[0]
def falses(data,names):
    for key in names.split(): assert data[key] is False,(key,data[key])
def snapshot(label,marker):
    previous=tree()
    state=only(ncli('status'))
    status=only(wcli('node-status'))
    balance=only(wcli('node-balance',watch,code=3))
    assert tree()==previous,label+' read-only check wrote persistent data'
    ref=m['markers'][marker]; life=state['lifecycle'];g=state['genesis']
    assert state['network']==status['network']==balance['network']=='testnet-10'
    assert state['mode']=='offline-native-node' and status['mode']==balance['mode']=='watch-only-local-node'
    assert (life['epoch'],life['cleanShutdown'],life['digest'])==(ref['epoch'],ref['clean'],ref['digest'])
    assert life['cleanShutdown'] is status['cleanShutdown'] and life['epoch']==status['lifecycleEpoch']
    assert life['digest']==status['lifecycleDigest']==balance['lifecycleDigest']
    assert life['phase']==status['phase']==balance['phase']
    assert status['genesisCheckpointVerified'] is g['configuredGenesisVerified'] is True
    assert g['localEmptyStateVerified'] is True and g['id']==status['genesisId']==m['genesis']
    assert g['utxoRoot']==status['genesisUtxoRoot']==m['empty_utxo_root']
    assert g['localGenesisUtxoCount']==status['localGenesisUtxoCount']==0
    falses(state,'synced publicNetworkStarted currentAdmissionAllowed currentActiveUtxo')
    falses(g,'currentHistoryAuthenticated currentPruningAdoptionAllowed')
    falses(status,'synced currentHistoryAuthenticated currentActiveUtxo currentAdmissionAllowed liveBalanceAvailable')
    falses(balance,'synced currentActiveUtxo liveBalanceAvailable')
    assert balance['address']==watch
    assert status['balance'] is None and balance['balance'] is None
    assert status['availability']==balance['availability']=='UnavailableUnsynced'
    p=state['currentProgress'];a=status['progress']
    if ref['revision'] is None:
        assert a is None and p is None and life['phase']=='GenesisOnly'
    else:
        assert p['generationRevision']==ref['revision']==6 and p['generationDigest']==a['generationDigest']==m['generation6']
        assert a['target']==p['target']==m['target'] and a['checkpointPin']==p['checkpointPin']==m['checkpoint6']
        assert a['sourcePin']==p['sourcePin'] and a['outstandingRoutes']==len(p['routes'])
        assert a['routeHighWater']==p['routeHighWater'] and life['phase']!='GenesisOnly'
        falses(p,'currentHistoryAuthenticated currentAdmissionAllowed canImportCurrentCache')
    events.append(dict(check=label,epoch=ref['epoch'],clean=ref['clean'],lifecycleDigest=life['digest'],
        generation=ref['revision'],balance=None,balanceExit=3))
@contextlib.contextmanager
def running(command,*extra):
    process=subprocess.Popen([node,'--offline-node',command,prefix,*extra],cwd=store,
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(process.stdout,selectors.EVENT_READ)
            assert sel.select(90),'native process produced no durable-start event'
            line=process.stdout.readline()
        yield process,json.loads(line)
    finally:
        if process.poll() is None:
            process.kill(); process.wait(timeout=30)
        for stream in (process.stdin,process.stdout,process.stderr):
            if not stream.closed: stream.close()
before=tree()
for command,extra in [('node-status',[]),('node-balance',[watch])]:
    wcli(command,*extra,code=2)
assert tree()==before
ncli('init');snapshot('clean genesis','init_stopped')
ncli('ingest-recorded-evidence');snapshot('clean g6','ingest_stopped')
with running('run') as (process,opened):
    assert opened['lifecycle']['digest']==m['markers']['run_started']['digest']
    snapshot('running g6 before SIGKILL','run_started')
    dirty=tree()
    process.kill()
    assert process.wait(timeout=30)==-signal.SIGKILL
    assert tree()==dirty
snapshot('dead process, dirty g6','run_started')
assert 'not clean' in ncli('run',code=2).lower()
assert tree()==dirty
snapshot('normal restart refused','run_started')
with running('recover','--prior-process-stopped') as (process,opened):
    assert opened['lifecycle']['origin']=='UncleanRestart'
    assert opened['lifecycle']['digest']==m['markers']['recover_started']['digest']
    snapshot('explicit recovery open','recover_started')
    process.stdin.close()
    assert process.wait(timeout=90)==0
    assert not process.stderr.read().strip()
    end=json.loads(process.stdout.read())
    assert end['lifecycle']['digest']==m['markers']['recover_stopped']['digest']
snapshot('explicit recovery closed','recover_stopped')
# Missing-file handling must never be reinterpreted as a balance of zero.
# Remove only a verified private *test* checkpoint, preserving exact bytes.
gen=P(prefix+'-genesis')
assert gen.is_file()
saved=gen.read_bytes()
gen.unlink()
incomplete=tree()
ncli('status',code=2)
wcli('node-status',code=2);wcli('node-balance',watch,code=2)
assert tree()==incomplete
gen.write_bytes(saved)
snapshot('original checkpoint restored','recover_stopped')
print(json.dumps(dict(
    runtime='native production Blood CLIs',evidence='recorded public fixtures on private local files',
    lifecycle_stages=events,nodeProcessOpens=2,observedSIGKILL=True,
    subprocessCalls=sum(calls.values())+2,
    invocations=[dict(program=k[0],command=k[1],exit=k[2],count=count) for k,count in sorted(calls.items())],
    publicPeerContact=False,currentHistoryAuthenticated=False,liveBalanceAvailable=False,
    binaries={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (node,wallet)}
),indent=2))
