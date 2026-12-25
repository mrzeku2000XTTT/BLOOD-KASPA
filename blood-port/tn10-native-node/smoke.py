#!/usr/bin/env python3
"""Separate actual native node subprocesses and real process-kill recovery.
Only scratch evidence; no live peer, network or accepted current state."""
from pathlib import Path
import hashlib,json,sys,subprocess,selectors,os
exe=Path(sys.argv[1]).resolve();crash=Path(sys.argv[2]).resolve()
root=Path(sys.argv[3]).resolve()/'native-node-smoke';root.mkdir()
m=json.load(open(sys.argv[4]));checks=[]
def tree(d):
 return {str(p.relative_to(d)):hashlib.sha256(p.read_bytes()).hexdigest()for p in d.rglob('*')if p.is_file()}
def cmd(*args,fail=False):
 p=subprocess.run([str(exe),'--offline-node',*map(str,args)],input='',text=True,capture_output=True,cwd=root,timeout=180)
 if fail:
  assert p.returncode==2,(args,p.returncode,p.stdout,p.stderr)
  checks.append(['denied',str(args[0]),p.stderr.strip()]);return p.stderr
 assert p.returncode==0,(args,p.returncode,p.stdout,p.stderr)
 out=[json.loads(l)for l in p.stdout.splitlines() if l.strip()]
 checks.append(['ok',str(args[0]),len(out)]);return out
def read_line(p,timeout=90):
 sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ)
 try:
  assert sel.select(timeout),(p.args,'no first line')
  line=p.stdout.readline().strip()
  assert line,(p.args,p.poll(),p.stderr.read() if p.poll() is not None else '')
  return line
 finally:sel.close()
def start(*args):
 p=subprocess.Popen([str(exe),'--offline-node',*map(str,args)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=root)
 return p,json.loads(read_line(p))
def kill(p):
 if p.poll() is None:p.kill()
 p.wait(timeout=30)
def marker(s,name):
 v=m['markers'][name];l=s['lifecycle']
 assert (l['epoch'],l['cleanShutdown'],l['digest'])==(v['epoch'],v['clean'],v['digest']),(name,l,v)
def closed(s):
 assert s['mode']=='offline-native-node' and not s['synced'] and not s['publicNetworkStarted'] and not s['currentAdmissionAllowed'] and not s['currentActiveUtxo']
 g=s['genesis'];assert g['id']==m['genesis'] and g['utxoRoot']==m['empty_utxo_root']
 assert g['referenceCapturePin']==m['capture_pin'] and g['genesisProofPin']==m['genesis_proof_pin'] and g['genesisImageDigest']==m['genesis_image_sha256']
 assert g['localKnownStatusRows']==1 and g['localGenesisUtxoCount']==0 and g['pureP2pReplyVerified'] and not g['currentHistoryAuthenticated']
def progressed(s,rev):
 a=s['currentProgress'];assert a['generationRevision']==rev
 assert a['generationDigest']==m['generation'+str(rev)] and a['catalogDigest']==m['catalog'+str(rev)] and a['checkpointPin']==m['checkpoint'+str(rev)]
 assert a['target']==m['target'] and not a['currentHistoryAuthenticated'] and not a['currentAdmissionAllowed'] and not a['canImportCurrentCache']
 exp=m['routes'+str(rev)]
 assert [(r['route'],r['id'],r['state'])for r in a['routes']]==[(r['route'],r['id'],'Staged'if r['staged']else'Awaiting')for r in exp]
 assert all(not r['transmitAllowed'] and r['historicalOnly']for r in a['routes'])
 assert not a['transactionEvidenceAvailable']
 return a
d=root/'ordinary';d.mkdir();prefix=d/'node'
assert 'not initialized' in cmd('status',prefix,fail=True)
init=cmd('init',prefix);assert len(init)==2;closed(init[0]);closed(init[1]);marker(init[0],'init_started');marker(init[1],'init_stopped')
assert init[1]['currentProgress'] is None
before=tree(d)
s=cmd('status',prefix)[0];marker(s,'init_stopped');closed(s);assert tree(d)==before
cmd('init',prefix,fail=True);assert tree(d)==before
ing=cmd('ingest-recorded-evidence',prefix)
assert len(ing)==2;marker(ing[0],'ingest_started');marker(ing[1],'ingest_stopped');closed(ing[1]);a=progressed(ing[1],6)
assert a['sourceCount']==3 and a['sourceRow']==2 and a['conditionalSuffixLinks']==2 and a['routeHighWater']==404 and a['isolatedBodies']==3
before=tree(d)
s=cmd('status',prefix)[0];marker(s,'ingest_stopped');closed(s);progressed(s,6)
row=cmd('query',prefix,'row',2)[0]
assert row['id']==m['target'] and row['knownAncestorRows']==2 and not row['admittedCurrent'] and not row['writeAllowed'] and row['localStatus']=='MissingAuthenticatedStatus'
assert row['body'] is not None and row['body']['transactionCount']==1 and 'DurableCurrentTn10Authority'in row['requiredBarriers']
assert cmd('query',prefix,'routes')[0]==a['routes']
parents=cmd('query',prefix,'parents',0,64)[0]
assert len(parents)==a['uniqueParentRefs'] and all(not x['visible'] for x in parents)
cmd('query',prefix,'missing-inputs',0,64,fail=True);cmd('query',prefix,'row',99,fail=True)
cmd('ingest-recorded-evidence',prefix,fail=True)
assert tree(d)==before
# Real process kill while the actual unified node holds a dirty lifecycle.
p,started=start('run',prefix)
try:
 marker(started,'run_started');closed(started);progressed(started,6)
 snap=tree(d)
 st=cmd('status',prefix)[0];marker(st,'run_started');assert not st['lifecycle']['cleanShutdown']
 cmd('run',prefix,fail=True);cmd('recover',prefix,fail=True)
 assert tree(d)==snap
finally:kill(p)
assert tree(d)==snap
recovered=cmd('recover',prefix,'--prior-process-stopped')
assert len(recovered)==2
marker(recovered[0],'recover_started');marker(recovered[1],'recover_stopped');closed(recovered[0]);closed(recovered[1]);progressed(recovered[1],6)
assert recovered[0]['lifecycle']['origin']=='UncleanRestart' and not recovered[0]['lifecycle']['intentReconciled']
post=tree(d);assert cmd('status',prefix)[0]['lifecycle']['digest']==m['markers']['recover_stopped']['digest'];assert tree(d)==post
# Corrupt genuine persisted genesis only in private fixture; fail closed
# before changing the lifecycle marker. Restore exact original for test.
g=Path(str(prefix)+'-genesis');raw=g.read_bytes()
bad=bytearray(raw);bad[9]^=1;g.write_bytes(bad);corrupt=tree(d)
cmd('run',prefix,fail=True);cmd('status',prefix,fail=True);assert tree(d)==corrupt
g.write_bytes(raw);assert tree(d)==post
# Original separate progress-store native crash driver stages real
# candidate-ahead durable commit using the same original fixture while
# this actual node has a dirty lifecycle. Both scratch processes are
# killed before recovery. Read-only must refuse, explicit recover
# reconciles the independently validated pending intent.
d2=root/'cross-store';d2.mkdir();pr=d2/'node'
cmd('init',pr)
run,opened=start('run',pr)
cr=None
try:
 marker(opened,'cross_run_started')
 cr=subprocess.Popen([str(crash),'stage',str(pr)+'-sync',str(pr)+'-catalog'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=root)
 assert read_line(cr)=='CATALOGUE_AHEAD_SYNC_POINTER_OLD'
finally:
 if cr is not None:kill(cr)
 kill(run)
x=tree(d2)
assert 'recovery required' in cmd('status',pr,fail=True).lower()
cmd('run',pr,fail=True);assert tree(d2)==x
rec=cmd('recover',pr,'--prior-process-stopped');assert len(rec)==2
marker(rec[0],'cross_recover_started');marker(rec[1],'cross_recover_stopped')
closed(rec[0]);closed(rec[1]);a=progressed(rec[1],3)
assert rec[0]['lifecycle']['intentReconciled'] and rec[0]['lifecycle']['origin']=='UncleanRestart'
assert a['conditionalSuffixLinks']==1 and a['sourceCount']==2 and a['sourceRow']==1
x=tree(d2);rb=cmd('status',pr)[0];marker(rb,'cross_recover_stopped');progressed(rb,3)
r=cmd('query',pr,'row',1)[0];assert r['id']==m['target'] and not r['admittedCurrent'] and not r['writeAllowed']
assert tree(d2)==x
print('PASS real unified native lifecycle, exact recorded evidence ingest, loss-of-process and actual candidate-ahead cross-store recovery, 0 current admission')
print(json.dumps({'subprocess_checks':len(checks),'checks':checks,'ordinary_final_marker':m['markers']['recover_stopped']['digest'],'cross_store_final_marker':m['markers']['cross_recover_stopped']['digest'],'ordinary_files':len(post),'cross_store_files':len(x)},indent=2))
