#!/usr/bin/env python3
"""Separate native cold starts; no archive provisioning or mutation."""
import sys,json,hashlib,subprocess,tempfile
from pathlib import Path
exe,old,new,tn,node_manifest,event_receipt=map(Path,sys.argv[1:])
def read(p,w):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==w,p;return json.loads(b)
v=read(event_receipt,'b43d9c814af79e1844677aed4868bd5ec24c942bec1ac47a1854c101ca17b978')['watch_event_cli']
m=read(node_manifest,'935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625')
watch,absent,tnwatch=m['archive'][0]['address'],m['archive'][0]['absent_address'],m['tn10_watch']
roots=set(p.parent.resolve()for p in [old,new,tn])
def tree():
 return {str(f):hashlib.sha256(f.read_bytes()).hexdigest()for p in roots for f in sorted(p.rglob('*'))if f.is_file()}
start=tree()
checks=[]
def call(*args,rc=0,error=None):
 b=tree();r=subprocess.run([str(exe),*map(str,args)],text=True,capture_output=True,input='',timeout=300);assert tree()==b
 assert r.returncode==rc,(args,r.returncode,r.stdout[:200],r.stderr[:500]);checks.append([args[0],rc])
 if rc==2:
  assert not r.stdout.strip() and r.stderr.strip()
  if error is not None:assert error in r.stderr,(r.stderr,error)
  return None
 if args[0]=='--help':return r.stdout
 assert not r.stderr
 return json.loads(r.stdout)
def totals(b):
 return dict(matureSompi=b['matureSompi'],pendingSompi=b['pendingSompi'],stasisSompiDiagnostic=b['stasisSompiDiagnostic'],
  matureCount=b['matureUtxoCount'],pendingCount=b['pendingUtxoCount'],stasisCount=b['stasisUtxoCount'])
zero=dict(matureSompi='0',pendingSompi='0',stasisSompiDiagnostic='0',matureCount=0,pendingCount=0,stasisCount=0)
def adjust(b,name,val):
 a=dict(b);a[name]=str(int(a[name])+val);return a
def base(f,record):
 assert f['mode']=='historical-watch-reconciliation' and f['orderEvidence']=='UnknownEndpointOnly'
 assert f['historicalOnly'] is True and all(f[x] is False for x in ['currentAuthority','ownershipVerified','liveBalanceAvailable','actualNotificationOrderKnown','persistentWrites','explicitResnapshotApplied'])
 for x in ['beforeRow','afterRow','beforeRoot','afterRoot','beforeDaa','afterDaa']:assert f[x]==record[x]
def trial(t,expect,daa,utxo,insert,ignore,stale_insert,stale_ignore,stale_matches,disagree):
 assert t['refusal'] is None and t['matchesTarget']==expect and t['classifierDisagrees']==disagree and t['daaTransitions']==daa and t['utxoTransitions']==utxo and t['traceLength']==daa+utxo
 fresh=t['freshScan'];stale=t['staleScan']
 assert fresh['refusal'] is None and fresh['inserted']==insert and fresh['ignored']==ignore and fresh['discoveryGroups']==0 and fresh['matchesTarget']==expect
 assert stale['refusal'] is None and stale['inserted']==stale_insert and stale['ignored']==stale_ignore and stale['matchesTarget']==stale_matches
 return fresh,stale
assert 'archive-watch-reconcile' in call('--help')
args=['archive-watch-reconcile',old,4996,new,5000,watch,absent]
f=call(*args);base(f,v['forward'])
assert f['decision']=='BothExact' and f['sameFinalState'] is True and f['sameTrace'] is False and f['requiresResnapshot'] is False and f['affectedOutpoints']==11
assert f['beforeTotals']==totals(v['forward']['beforeBalance']) and f['targetTotals']==totals(v['forward']['afterBalance'])
for name in ('daaFirst','utxoFirst'):
 fr,st=trial(f[name],True,3,8,0,9,2,3,False,0)
 assert f[name]['notificationFull']==f['targetTotals']==fr['candidateFull']
 assert int(st['candidateFull']['matureSompi'])-int(f['targetTotals']['matureSompi'])==88000000002
 assert st['candidateFull']['matureCount']==f['targetTotals']['matureCount']+2 and st['discoveryGroups']==2
assert f['convergentAffectedModel']==f['explicitTargetSubsetDiagnostic']
assert f['convergentAffectedModel']['pendingCount']==5 and f['convergentAffectedModel']['stasisCount']==4
assert call(*args)==f
assert call('archive-watch-reconcile',old,4996,new,5000,absent,watch)==f
r=call('archive-watch-reconcile',new,5000,old,4996,watch,absent);base(r,v['reverse'])
assert r['decision']=='ConvergentSnapshotMismatch' and r['sameFinalState'] and r['sameTrace'] and r['requiresResnapshot'] and r['convergentAffectedModel'] is None and r['affectedOutpoints']==11
expect=r['targetTotals']
assert expect==totals(v['reverse']['afterBalance'])
for name in ('daaFirst','utxoFirst'):
 fr,st=trial(r[name],False,0,8,0,5,6,3,False,3)
 t=r[name]['notificationFull'];assert t==fr['candidateFull']
 assert int(t['pendingSompi'])-int(expect['pendingSompi'])==132000000003 and int(expect['stasisSompiDiagnostic'])-int(t['stasisSompiDiagnostic'])==132000000003
 assert t['pendingCount']==expect['pendingCount']+3 and t['stasisCount']==expect['stasisCount']-3
assert r['explicitTargetSubsetDiagnostic']['stasisCount']==3 and r['explicitTargetSubsetDiagnostic']['matureCount']==2
assert call('archive-watch-reconcile',new,5000,old,4996,absent,watch)==r
for a,row,b,row2,w in [(old,4996,old,4996,watch),(new,5000,new,5000,watch),(old,4996,new,5000,absent)]:
 e=call('archive-watch-reconcile',a,row,b,row2,w)
 assert e['decision']=='BothExact' and e['sameFinalState'] and e['sameTrace'] and not e['requiresResnapshot'] and e['affectedOutpoints']==0
 assert e['convergentAffectedModel']==zero
 for n in ['daaFirst','utxoFirst']:trial(e[n],True,0,0,0,0,0,0,True,0)
 if w==absent:assert e['beforeTotals']==e['targetTotals']==zero
# Existing public historical projection remains exact.
e=call('archive-watch-events',old,4996,new,5000,watch,absent)
for k in ['beforeRow','afterRow','beforeRoot','afterRoot','beforeDaa','afterDaa','removed','added','updated','maturityChanged','events']:
 assert e[k]==v['forward'][k],k
for k in ['beforeBalance','afterBalance']:
 b=dict(e[k]);b.pop('display');assert b==v['forward'][k]
a=call('archive-balance',new,5000,watch);assert not a['liveBalanceAvailable'] and a['utxoRoot']==v['forward']['afterRoot']
# Current-network refusal persists through the same native binary.
n=call('node-balance',tn,tnwatch,rc=3);assert n['balance'] is None and not n['liveBalanceAvailable'] and n['availability']=='UnavailableUnsynced'
for args,error in [
 (['archive-watch-reconcile',old,4996,new,4996,watch],'Archive active checkpoint'),
 (['archive-watch-reconcile',old,4997,new,5000,watch],'Only exact public archive rows'),
 (['archive-watch-reconcile',old,4996,new,5000,watch,watch],'Invalid or duplicate'),
 (['archive-watch-reconcile',old,4996,new,5000,tnwatch],'Invalid or duplicate'),
 (['archive-watch-reconcile',old,4996,new.parent/'absent-prefix',5000,watch],'Archive active checkpoint'),
 (['current-reconcile',tn,tnwatch],'Unsupported read-only'),
 (['sign',tn],'Unsupported read-only'),
 (['broadcast',tn],'Unsupported read-only')]:
 call(*args,rc=2,error=error)
# Create only an intentionally corrupted throwaway manifest, never touch the
# retained cold fixture or create a new competing data store.
with tempfile.TemporaryDirectory(prefix='wallet-reconcile-corrupt-')as tmp:
 p=Path(tmp)/'bad';raw=bytearray(Path(str(new)+'-active.manifest').read_bytes());raw[-1]^=1
 Path(str(p)+'-active.manifest').write_bytes(raw)
 call('archive-watch-reconcile',old,4996,p,5000,watch,rc=2,error='Archive active checkpoint')
assert tree()==start
print(json.dumps(dict(native_cold_subprocess_checks=len(checks),reconciliation_commands=sum(c[0]=='archive-watch-reconcile'for c in checks),
    real_forward=f,real_reverse=r,old_wallet_projection_preserved=True,unsynced_refused=True,all_cold_file_hashes_unchanged=True,
    no_current_balance_or_ownership=True,no_public_network_or_wallet_writes=True,checks=checks),indent=2))
