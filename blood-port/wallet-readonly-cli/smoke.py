#!/usr/bin/env python3
"""Actual native subprocess smoke: separate native node and archive fixture
writer, read-only wallet executable verifies existing sealed files."""
from pathlib import Path
import json,hashlib,sys,subprocess
wallet,node,seed=map(lambda x:Path(x).resolve(),sys.argv[1:4])
root=Path(sys.argv[4]).resolve()/'wallet-smoke';root.mkdir()
m=json.loads(Path(sys.argv[5]).read_text());passed=[]
def tree(d):
    return {p.relative_to(d).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(d.rglob('*'))if p.is_file()}
def cmd(exe,*args,code=0):
    a=[str(exe),*map(str,args)]
    r=subprocess.run(a,input='',text=True,capture_output=True,cwd=root,timeout=300)
    assert r.returncode==code,(a,r.returncode,r.stdout,r.stderr)
    passed.append((exe.name, str(args[0]),code));return r
def cli(*args,code=0):
    r=cmd(wallet,*args,code=code)
    if code==2:assert not r.stdout.strip() and r.stderr.strip();return None
    assert not r.stderr.strip(),r.stderr
    return json.loads(r.stdout)
def readonly(label,check,dir):
    t=tree(dir);v=check();assert tree(dir)==t,label;return v
def nodecheck(v,phase):
    marker=m['native_node_markers'][phase]
    assert v['mode']=='watch-only-local-node' and v['network']=='testnet-10'
    assert v['lifecycleEpoch']==marker['epoch'] and v['cleanShutdown']==marker['clean'] and v['lifecycleDigest']==marker['digest']
    assert v['genesisCheckpointVerified'] and v['genesisId']==m['native_node_genesis'] and v['genesisUtxoRoot']==m['native_node_empty_root']
    assert v['balance'] is None and v['availability']=='UnavailableUnsynced' and not v['synced'] and not v['currentAdmissionAllowed'] and not v['currentActiveUtxo'] and not v['liveBalanceAvailable']
    assert v['localGenesisUtxoCount']==0
def balancecheck(v,x):
    keys={'mature':'matureSompi','pending':'pendingSompi','outgoing':'outgoingSompi','stasis_amount_diagnostic':'stasisSompiDiagnostic',
          'mature_utxo_count':'matureUtxoCount','pending_utxo_count':'pendingUtxoCount','stasis_utxo_count':'stasisUtxoCount'}
    for a,b in keys.items():
        assert v[b]==(str(x[a])if b.endswith('Sompi')or b=='stasisSompiDiagnostic'else x[a]),(a,v[b],x[a])
    def fmt(n):
        whole,frac=divmod(n,100000000);return f'{whole:,}'+(f'.{frac:08d}'.rstrip('0')if frac else '')+' DKAS'
    want=fmt(x['mature'])+(f" ({fmt(x['pending'])} pending)"if x['pending']else '')
    assert v['display']==want
def archivecheck(v,a):
    assert v['scope']=='AuthenticatedHistoricalFixture' and v['network']=='devnet-reference' and not v['liveBalanceAvailable'] and not v['ownershipVerified']
    for k,x in [('row','row'),('daa','daa'),('blockId','id'),('utxoRoot','root'),('sequenceRoot','sequence'),('completeRootedUtxoRows','count'),('activeGenerationDigest','active_digest'),('revision','revision')]:
        assert v[k]==a[x],(k,v[k],a[x])
    balancecheck(v['balance'],a['balance'])
    assert len(v['watch'])==2 and v['watch'][0]['address']==a['address'] and v['watch'][0]['balance']==v['balance']
    assert v['watch'][1]['address']==a['absent_address']
    balancecheck(v['watch'][1]['balance'],{k:0 for k in a['balance']})
d=root/'tn10';d.mkdir();prefix=d/'native'
t=m['tn10_watch']
assert cli('address','testnet-10',t)['script']=='20'+'00'*32+'ac'
cli('address','mainnet',t,code=2);cli('address','testnet-11',t,code=2)
cli('sign',t,code=2);cli('broadcast',t,code=2)
readonly('missing node',lambda:cli('node-status',prefix,code=2),d)
cmd(node,'--offline-node','init',prefix)
v=readonly('initial node status',lambda:cli('node-status',prefix),d);nodecheck(v,'init_stopped');assert v['progress']is None
b=readonly('initial unavailable balance',lambda:cli('node-balance',prefix,t,code=3),d)
assert b['balance']is None and b['lifecycleDigest']==v['lifecycleDigest'] and b['availability']=='UnavailableUnsynced' and not b['liveBalanceAvailable']
cmd(node,'--offline-node','ingest-recorded-evidence',prefix)
v=readonly('partial node status',lambda:cli('node-status',prefix),d);nodecheck(v,'ingest_stopped')
assert v['progress']['generationDigest']==m['later_generation'] and v['progress']['target']==m['later_target'] and v['phase']!='GenesisOnly'
b=readonly('partial unavailable balance',lambda:cli('node-balance',prefix,t,code=3),d)
assert b['balance']is None and b['phase']==v['phase'] and b['lifecycleDigest']==v['lifecycleDigest'] and b['availability']=='UnavailableUnsynced'
g=Path(str(prefix)+'-genesis');raw=g.read_bytes();bad=bytearray(raw);bad[9]^=1;g.write_bytes(bad)
readonly('corrupt local node refuses',lambda:cli('node-status',prefix,code=2),d);g.write_bytes(raw)
d=root/'archive';d.mkdir();prefix=d/'historical'
a0,a1=m['archive'];watch=a0['address'];absent=a0['absent_address']
assert watch==a1['address'] and absent==a1['absent_address']
readonly('archive missing no mutation',lambda:cli('archive-balance',prefix,4996,watch,code=2),d)
cmd(seed,prefix,4996)
v=readonly('actual 6816-row archive state',lambda:cli('archive-balance',prefix,4996,watch,absent),d);archivecheck(v,a0)
readonly('wrong active row denied',lambda:cli('archive-balance',prefix,5000,watch,code=2),d)
cmd(seed,prefix,5000)
v=readonly('actual 6820-row archive state',lambda:cli('archive-balance',prefix,5000,watch,absent),d);archivecheck(v,a1)
readonly('prior row refuses newer active image',lambda:cli('archive-balance',prefix,4996,watch,code=2),d)
readonly('duplicate watches denied',lambda:cli('archive-balance',prefix,5000,watch,watch,code=2),d)
readonly('cross-network watch denied',lambda:cli('archive-balance',prefix,5000,t,code=2),d)
readonly('unknown row denied',lambda:cli('archive-balance',prefix,4998,watch,code=2),d)
p=Path(str(prefix)+'-active.manifest');raw=p.read_bytes();bad=bytearray(raw);bad[-1]^=1;p.write_bytes(bad)
readonly('corrupt archive manifest refuses',lambda:cli('archive-balance',prefix,5000,watch,code=2),d);p.write_bytes(raw)
# A real referenced physical object is read by archive reopen, root verifies
# exact bytes. Damage one content-addressed path from the active manifest.
obj=next(x for x in sorted(d.glob('historical-shard-*'))if x.is_file()) if list(d.glob('historical-shard-*'))else None
# Use active manifest exact physical object digest path layout from disk.blood.
# Find one active entry digest in the pointer and damage that object.
digest=raw[160+8+2:160+8+2+32].hex()
matches=[x for x in d.iterdir()if x.name.endswith(digest)]
if len(matches)==1:
    obj=matches[0];orig=obj.read_bytes();bad=bytearray(orig);bad[-1]^=1;obj.write_bytes(bad)
    readonly('corrupt referenced archive object refuses',lambda:cli('archive-balance',prefix,5000,watch,code=2),d);obj.write_bytes(orig)
else:
    raise AssertionError(('active object not located',digest,[p.name for p in d.iterdir()][:5]))
print(json.dumps({'native_subprocess_checks':len(passed),'wallet_readonly_checks':[x for x in passed if x[0]==wallet.name],
    'actual_archive_rows':[a0['count'],a1['count']],'current_balance_availability':'UnavailableUnsynced',
    'all_read_only_file_hashes_unchanged':True,'no_signing_broadcast_or_network':True},indent=2))
