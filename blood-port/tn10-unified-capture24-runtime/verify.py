#!/usr/bin/env python3
"""Same verified native unified executable, new independently pinned
24-header corpus and five separate runtime producer replies. No source
or static fixture changes to the executable."""
from pathlib import Path
import argparse,hashlib,json,subprocess
H=Path(__file__).resolve().parent;P=H.parent;A=P/'tn10-public-capture24-adapter'
def run(exe,w):
 sha=lambda b:hashlib.sha256(b).hexdigest()
 m=json.load(open(A/'fixture-manifest.json'));ref=m['reference_pin'];target=m['target_id'];prefix=w/'node'
 assert len(m['generations'])==8 and m['storage_cap']==64
 subprocess.run(['python3',str(A/'generate.py'),'--check','--split',str(w/'split')],check=True,timeout=180)
 producer=w/'split'/'producer';consumer=w/'split'/'consumer'
 roster=consumer/'expanded24.roster';roster_pin=m['files']['expanded24.roster']['sha256']
 assert sha(roster.read_bytes())==roster_pin
 def file(name):return str((producer if name.startswith('reply') else consumer)/name),m['files'][name]['sha256']
 def tree():return {p.name:sha(p.read_bytes())for p in prefix.parent.glob(prefix.name+'-*')if p.is_file()}
 counts={'positive':0,'negative':0};results=[]
 def cmd(*args,rev=None,bad=False):
  before=tree();z=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster),roster_pin,*map(str,args)],capture_output=True,text=True,timeout=420)
  if bad:
   assert z.returncode==2,(args,z.returncode,z.stderr,z.stdout)
   assert tree()==before;counts['negative']+=1;print('PASS no-write refusal',args[0],z.stderr.strip(),flush=True);return
  assert z.returncode==0,(args,z.returncode,z.stderr,z.stdout);counts['positive']+=1;x=json.loads(z.stdout)
  if rev is None:return x
  n=x['native'];g=n['progress'];q=x['multiroute'];e=m['generations'][rev];m0=e['multiroute']
  assert n['cleanShutdown'] and n['genesisVerified'] and n['localKnownStatusRows']==1 and not any(n[k]for k in ['synced','networkStarted','currentAdmissionAllowed','currentActiveUtxo'])
  assert g['generationRevision']==rev and g['generationDigest']==e['generation'] and g['catalogDigest']==e['catalog'] and g['checkpointPin']==e['checkpoint_pin'] and g['sourcePin']==e['source_pin']
  assert g['visibleHeaders']==e['source_count'] and g['isolatedBodies']==e['isolated_bodies'] and g['stagedCount']==e['staged'] and g['highWater']==e['high_water'] and g['conditionalLinks']==e['suffix_links']
  assert [(r['route'],r['id'],r['state']=='Staged')for r in g['routes']]==[(r['route'],r['id'],r['staged'])for r in e['routes']]
  assert all(not r['transmissionAllowed']for r in g['routes'])
  assert q['referencePin']==ref and q['visibleCount']==e['source_count'] and q['closurePin']==m0['closure_pin'] and q['phasePin']==m0['phase_pin']
  assert q['externalDirect']==m0['direct'] and q['externalHigher']==m0['higher'] and q['declaredPruning']==m0['pruning']
  assert q['capturedMissingDirect']==m0['captured'] and q['uncapturedMissingDirect']==m0['uncaptured']
  assert q['nextRoute']==m0['next_route'] and q['nextId']==m0['next_id']
  assert q['nonlinearContextCount']==0 and not any(q[k]for k in ['actualHistoryAuthorized','currentAdmission','activeUtxo','transmissionAllowed'])
  if args[0]=='batch-status':assert tree()==before
  results.append(dict(revision=rev,visible=e['source_count'],isolated=e['isolated_bodies'],staged=e['staged'],generation=e['generation'],catalog=e['catalog'],checkpoint=e['checkpoint_pin'],phase=q['phasePin'],next_route=q['nextRoute']))
  print('PASS',rev,'visible',q['visibleCount'],'staged',q['stagedCount'],'next',q['nextRoute'],flush=True)
  return x
 cmd('init')
 p0=m['pools'][0]['pin'];p1=m['pools'][1]['pin']
 cmd('batch-seed',ref,p0,target,1,m['first_route'],rev=0)
 cmd('batch-body',ref,target,*file('body23.bin'),rev=1)
 # wrong requested dependency before current chosen route
 cmd('batch-receive',ref,*file('reply19.wire'),bad=True)
 for i,row in enumerate((17,19,21,9,11),2):
  cmd('batch-receive',ref,*file(f'reply{row}.wire'),rev=i)
  if i==2:cmd('batch-expand',ref,p1,m['next_expansion_route'],bad=True)
 cmd('batch-expand',ref,p1,m['next_expansion_route'],rev=7)
 final=cmd('batch-status',ref,rev=7)
 cmd('batch-receive',ref,*file('reply11.wire'),bad=True)
 assert final['multiroute']['awaitingUncaptured']==5 and final['multiroute']['nextRoute'] is None
 assert final['native']['progress']['isolatedBodies']==6
 (w/'receipt.json').write_text(json.dumps(dict(scope='same native release; external runtime data only, no current authority',binary_sha256=sha(exe.read_bytes()),source_manifest_sha256=sha((A/'fixture-manifest.json').read_bytes()),checks=counts,results=results,final=final,files=tree()),indent=2)+'\n')
 print('PASS actual 19→24 runtime source, five true original responses, 8 exact durable receipts; no current admission',counts,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('workspace',type=Path);a=p.parse_args();a.workspace.mkdir(parents=True,exist_ok=True);run(a.binary,a.workspace)
