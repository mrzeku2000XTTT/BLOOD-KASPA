#!/usr/bin/env python3
"""Exercise native query binary in separate processes with exact source
known answers and a previously seeded private scratch evidence catalog.
Runtime query does not write a single file."""
from pathlib import Path
import sys,subprocess,json,hashlib,gzip,collections
bin=Path(sys.argv[1]);scratch=Path(sys.argv[2]);seed=Path(sys.argv[3])
H=Path(__file__).resolve().parent;P=H.parent
f=json.load(open(H/'fixture-manifest.json'))
actual=json.load(gzip.open(P/'tn10-header-bundle-context/public-header-bundle.json.gz','rt'))
tx=json.load(open(P/'tn10-node-evidence-coordinator/fixture-manifest.json'))['selected']
base=json.load(open(P/'genesis-bootstrap/source-receipt.json'))['fixtures']['Testnet10']
front=json.load(open(P/'tn10-frontier-scheduler/source-receipt.json'))['scenarios']['full_plan']
checks=[]
def run(*args,fail=False):
    p=subprocess.run([str(bin),*map(str,args)],cwd=scratch,capture_output=True,text=True,timeout=180)
    if fail:assert p.returncode==2,(args,p.returncode,p.stdout,p.stderr);return
    assert p.returncode==0,(args,p.returncode,p.stdout,p.stderr)
    j=json.loads(p.stdout);checks.append((list(map(str,args)),hashlib.sha256(p.stdout.encode()).hexdigest()));return j
o='--offline-fixture'
g=run(o,'genesis')
assert g['id']==base['genesis_hash'] and g['utxoCommitment']==base['header_utxo_commitment'] and g['pureP2pGenesisReplyChecked'] and not g['currentPredecessorHistoryAuthenticated']
s=run(o,'status')
assert s['current']['headerPool']==251 and s['current']['visibleHeaders']==251 and s['current']['isolatedBodies']==14 and s['current']['frontierRequests']==42
assert s['current']['admittedBlocks']==0 and not s['current']['activeUtxo'] and not s['synced'] and not s['networkStarted']
assert s['transactionEvidence']['requirementsPin']==f['requirements_pin'] and s['transactionEvidence']['bodyIdentityPin']==f['body_identity_pin']
assert s['transactionEvidence']['inputReferences']==381 and s['transactionEvidence']['uniqueMissingOutpoints']==321
r=run(o,'row',26)
assert r['body']['isolated'] and r['body']['bodyDigest']==tx['body_digests']['26']
assert r['id']==actual['rows'][26]['id'] and r['declaredPruning']==actual['rows'][26]['header']['pruningPoint'] and not r['writeAllowed']
ranges=run(o,'parents',0,64)
assert len(ranges)==s['current']['uniqueParentRefs']==42
expected=collections.defaultdict(lambda:dict(directRows=[],higherRows=[],ancestorRows=[],declaredPruningRows=[]))
for w in front['waits']:
    r=w['row']
    for k,v in [('directRows',w['md']),('higherRows',w['mh']),('ancestorRows',w['front'])]:
        for h in v:expected[h][k].append(r)
    if not w['pp']:expected[actual['rows'][r]['header']['pruningPoint']]['declaredPruningRows'].append(r)
assert len(expected)==42
for x in ranges:
    assert x['id'] in expected and not x['inPinnedPool'] and not x['visible']
    for field,ids in expected[x['id']].items():assert x[field]==sorted(set(ids)),(x['id'],field)
route=run(o,'routes')
assert len(route)==5 and {x['id']for x in route}=={x['id']for x in front['requests']if x['kind']==0 and not x['local']}
assert all(not x['transmissionAllowed'] and x['state']=='Awaiting'for x in route)
m=run(o,'missing-inputs',0,64)
prior=json.load(open(P/'tn10-transaction-evidence/source-receipt.json'))
pr=[x for x in prior['missing_requirements'] if any(y['row']in f['selected_rows']for y in x['consumers'])]
# Exact sorted outpoint groups from independently computed full prior receipt,
# bounded consumers projected to the chosen supported source set.
for j,x in enumerate(m):
    a=pr[j];assert x['outpoint']==a['outpoint'];assert len(x['consumers'])==sum(y['row']in f['selected_rows']for y in a['consumers'])
    assert not x['unspentMembershipVerified']
for row in [26,65]:
    d=run(o,'tx',row,1);x=next(z for z in tx['complete']if z['row']==row)
    assert d['txId']==x['id'] and d['declaredAcceptedPastRoot']==x['own_declared_root']
    assert d['conditionalSelectedParent']['declaredUtxo']==x['selected_parent_declared_root']
    assert d['economics']['fee']==317600 and d['economics']['computedStorageMass']==x['storage']
    assert [p['digest']for p in d['signatures']]==[p['digest']for p in x['proofs']]
    assert d['availability']['authenticatedMembershipCount']==d['availability']['authenticatedAbsenceCount']==0 and not d['liveAdmissionAllowed']
run(o,'row',512,fail=True);run(o,'parents',0,0,fail=True);run('status',fail=True)
# Create evidence via a separate test-only executable. Production query
# itself has no filesystem mutation or recovery-repair command.
files=scratch/'query-recovery-fixture';files.mkdir()
prefix=files/'progress';cat=files/'candidates';fullcat=files/'full-candidates'
p=subprocess.run([str(seed),str(prefix),str(cat),str(fullcat)],cwd=scratch,capture_output=True,text=True,timeout=180)
assert p.returncode==0,(p.returncode,p.stdout,p.stderr);made=json.loads(p.stdout)
def digest_tree():return {str(p.relative_to(files)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files.rglob('*')if p.is_file()}
before=digest_tree()
z=run('--offline-recovery',prefix,cat,'status')
assert z==made and z['sourceCount']==3 and z['suffixLinks']==2 and z['sourcePin']==f['recovery_source_pins'][2]
assert z['historicalRoutesReplayOnly'] and not z['resumeAuthorized'] and not z['currentAdmissionAllowed']
rr=run('--offline-recovery',prefix,cat,'row',2);assert rr['id']==z['target'] and not rr['writeAllowed']
assert run('--offline-recovery',prefix,cat,'routes')==z['routes']
a=run('--offline-catalog',cat);assert not a['sourceRebound'] and not a['activeCurrentUtxo'] and a['manifestDigest']==z['catalogDigest']
run('--offline-recovery',prefix,files/'not-present','status',fail=True)
full=run(o,'catalog-rebind',fullcat)
assert full['sourceRebound'] and full['stagedEvidence']==14 and full['isolatedBodies']==14 and full['admittedCurrentBlocks']==0
unbound=run('--offline-catalog',fullcat)
assert not unbound['sourceRebound'] and unbound['manifestDigest']==full['manifestDigest']
run(o,'catalog-rebind',cat,fail=True)
assert before==digest_tree(),'read-only CLI unexpectedly mutated candidate/recovery files'
print('Native read-only cross-process CLI checks:',len(checks),'successful JSON commands, fail-closed wrong paths/args; all recovery files byte-identical')
print(json.dumps(dict(checks=checks,recovery_generation=z['generationDigest'],recovery_catalog=z['catalogDigest'],file_count=len(before)),indent=2))
