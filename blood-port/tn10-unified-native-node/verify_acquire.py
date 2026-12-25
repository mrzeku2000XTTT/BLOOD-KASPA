#!/usr/bin/env python3
"""Run actual unified executable and original 9-row runtime roster through
all 16 independently derived native sync and multiroute receipts."""
from pathlib import Path
import argparse,hashlib,json,subprocess
H=Path(__file__).resolve().parent;P=H.parent
S=P/'tn10-native-catalog-extension';M=P/'tn10-multiroute-context-acquisition'
def verify(exe,w):
 m=json.load(open(S/'fixture-manifest.json'));d=json.load(open(M/'source-receipt.json'));ref=m['pools'][-1]['pin']
 assert d['reference_pin']==ref and len(m['generations'])==len(d['phase_reports'])==16
 fixture=w/'fixtures';fixture.mkdir(parents=True,exist_ok=True)
 subprocess.run(['python3',str(S/'generate.py'),'--check','--emit',str(fixture)],check=True,timeout=180)
 prefix=w/'private-node';r=fixture/'expanded.roster';pin=m['files']['expanded.roster']['sha256']
 sha=lambda b:hashlib.sha256(b).hexdigest()
 def file(name):return str(fixture/name),m['files'][name]['sha256']
 def tree():return {x.name:sha(x.read_bytes())for x in prefix.parent.glob(prefix.name+'-*')if x.is_file()}
 counts={'passed':0,'negative':0}
 def cmd(*args,rev=None,bad=False):
  original=tree();z=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(r),pin,*map(str,args)],capture_output=True,text=True,timeout=240)
  if bad:
   assert z.returncode==2,(args,z.returncode,z.stdout,z.stderr);assert tree()==original
   counts['negative']+=1;print('PASS no-write refusal',args[0],z.stderr.strip(),flush=True);return None
  assert z.returncode==0,(args,z.returncode,z.stdout,z.stderr)
  counts['passed']+=1;x=json.loads(z.stdout)
  if rev is None:return x
  e=m['generations'][rev];f=d['phase_reports'][rev];n=x['native'];a=n['progress'];q=x['multiroute']
  assert n['cleanShutdown'] and n['genesisVerified'] and n['localKnownStatusRows']==1 and not n['synced'] and not n['networkStarted'] and not n['currentAdmissionAllowed'] and not n['currentActiveUtxo']
  assert a['generationRevision']==rev and a['generationDigest']==e['generation'] and a['catalogDigest']==e['catalog'] and a['checkpointPin']==e['checkpoint_pin'] and a['sourcePin']==e['source_pin']
  assert a['visibleHeaders']==e['source_count'] and a['isolatedBodies']==e['isolated_bodies'] and a['highWater']==e['high_water'] and a['stagedCount']==e['staged'] and a['conditionalLinks']==e['suffix_links']
  assert [(x['route'],x['id'],x['state']=='Staged')for x in a['routes']]==[(x['route'],x['id'],x['staged'])for x in e['routes']]
  assert all(not x['transmissionAllowed']for x in a['routes'])
  assert q['referencePin']==ref and q['closurePin']==f['closure_pin'] and q['phasePin']==f['phase_pin'] and q['visibleCount']==len(f['pool'])
  assert q['targetCount']==len(f['targets']) and q['externalDirect']==f['external_direct'] and q['externalHigher']==f['external_higher'] and q['declaredPruning']==f['pruning']
  assert q['capturedMissingDirect']==f['captured'] and q['uncapturedMissingDirect']==f['uncaptured']
  assert q['nextRoute']==f['chosen_route'] and q['nextId']==f['chosen_id'] and q['canCommitStaged']==f['can_commit']
  assert q['awaitingUncaptured']==f['awaiting_uncaptured'] and q['awaitingCapturedBlocked']==f['awaiting_blocked']
  assert q['nonlinearContextCount']==0 and not any(q[k]for k in ['actualHistoryAuthorized','currentAdmission','activeUtxo','transmissionAllowed'])
  if args[0]=='batch-status':assert tree()==original
  print('PASS native gen',rev,'visible',q['visibleCount'],'next',q['nextRoute'],'staged',q['stagedCount'],'external',q['awaitingUncaptured'],flush=True)
  return x
 pins=[x['pin']for x in m['pools']];target=d['phase_reports'][0]['target']
 cmd('init');cmd('batch-seed',ref,pins[0],target,1,400,rev=0)
 cmd('batch-body',ref,target,*file('body8.bin'),rev=1)
 cmd('batch-receive',ref,*file('reply7.wire'),rev=2)
 cmd('batch-expand',ref,pins[1],401,rev=3)
 cmd('batch-retire',ref,402,rev=4)
 cmd('batch-receive',ref,*file('reply6.wire'),rev=5)
 cmd('batch-expand',ref,pins[2],403,rev=6)
 cmd('batch-receive',ref,*file('reply5.wire'),bad=True)
 cmd('batch-receive',ref,*file('reply4.wire'),rev=7)
 cmd('batch-expand',ref,pins[3],405,bad=True) # row5 not staged yet
 cmd('batch-receive',ref,*file('reply5.wire'),rev=8)
 cmd('batch-expand',ref,pins[3],405,rev=9)
 cmd('batch-receive',ref,*file('reply3.wire'),rev=10)
 cmd('batch-receive',ref,*file('reply1.wire'),rev=11)
 cmd('batch-receive',ref,*file('reply2.wire'),rev=12)
 cmd('batch-expand',ref,pins[4],408,rev=13)
 cmd('batch-receive',ref,*file('reply0.wire'),rev=14)
 cmd('batch-expand',ref,pins[5],413,rev=15)
 final=cmd('batch-status',ref,rev=15)
 cmd('batch-receive',ref,*file('reply0.wire'),bad=True)
 cmd('batch-status',pins[0],bad=True) # incomplete reference cannot cover 9 rows
 cmd('batch-status','00'*32,bad=True)
 assert final['multiroute']['nextRoute'] is None and final['multiroute']['awaitingUncaptured']==4
 # legacy strict status still authentically reads same dynamic store.
 legacy=cmd('status');assert legacy['progress']['generationDigest']==final['native']['progress']['generationDigest']
 print('Unified external 9-row runtime acquisition verified:',counts,flush=True)
 out=dict(source_manifest_sha256=sha((S/'fixture-manifest.json').read_bytes()),multiroute_receipt_sha256=sha((M/'source-receipt.json').read_bytes()),
  scope='actual offline runtime acquisition, no current admission or transmission',final=final,checks=counts,files=tree())
 (w/'acquire-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
 return prefix,r,pin,ref
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('binary',type=Path);a.add_argument('workspace',type=Path);o=a.parse_args();o.workspace.mkdir(parents=True,exist_ok=True);verify(o.binary,o.workspace)
