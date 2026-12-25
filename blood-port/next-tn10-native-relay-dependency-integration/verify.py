"""Actual native dependency root and durable diagnostic pair plan,
separate native cold recovery; source originals/copies stay exact."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,tempfile
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(src,exe,store,fixtures,w):
 m=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 original=json.loads((src/'blood-port/tn10-unified-capture24-runtime/VERIFICATION.json').read_text())['files']
 o=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 fx=json.loads((fixtures/'manifest.json').read_text());roster=store/'split/consumer/expanded24.roster';rp=m['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
 def tree(p):return {x.name:sha(x.read_bytes())for x in p.glob('node-*')if x.is_file()}
 initial=tree(store);assert len(initial)==70 and initial==original
 state=w/'state';state.mkdir();home=w/'home';home.mkdir()
 for p in store.glob('node-*'):
  if p.is_file():shutil.copy2(p,state/p.name)
 env={'PATH':os.environ['PATH'],'HOME':str(home),'XDG_CONFIG_HOME':str(home),'XDG_DATA_HOME':str(home),'XDG_CACHE_HOME':str(home),'LANG':'C','LC_ALL':'C'}
 base=[exe,'--offline-acquire',state/'node',roster,rp,'offline-relay-dependency-review',m['reference_pin']]
 r19=fx['rows']['19']['id'];r17=fx['rows']['17']['id'];r21=fx['rows']['21']['id'];r23=fx['rows']['23']['id'];r16=fx['root16'];r22=fx['parent22']
 rows={'two-groups':[(r19,[r17],[r16],[r17],[r17,r16]),(r23,[r21],[r22],[],[r22])],
       'single-chain':[(r19,[r17],[r16],[r17],[r17,r16])],
       'target-no-pool':[(r19,[],[r17],[],[r17])],
       'unrelated-pool':[(r23,[r21],[r22],[],[r22])]}
 cases=[];pairs=[]
 def pair():
  p=Path(tempfile.mkdtemp(prefix='blood-relay-orphan-'));pairs.append(p);return p
 def pairtree(p):return {x.name:sha(x.read_bytes())for x in p.iterdir()if x.is_file()}
 def invoke(label,kind='two-groups',mode=None,path=None,expect=False,raw=None,pin_override=None,extra=None):
  b=fixtures/(kind+'.bin') if raw is None else w/(label+'.bin')
  if raw is not None:b.write_bytes(raw)
  pin=sha(b.read_bytes()) if pin_override is None else pin_override
  cmd=base+[b,pin]
  if mode is not None:cmd += [mode,path,'--diagnostic-pair-only']
  if extra is not None:cmd+=extra
  q=subprocess.run(list(map(str,cmd)),cwd=home,env=env,capture_output=True,text=True,timeout=90)
  assert tree(state)==initial==tree(store)and not list(home.iterdir())
  if not expect:
   assert q.returncode==2 and not q.stdout.strip(),(label,q.returncode,q.stdout,q.stderr)
   cases.append({'case':label,'refused':q.stderr.strip()});return None
  assert q.returncode==0,(label,q.stdout,q.stderr);v=json.loads(q.stdout);rr=rows[kind];n=len(rr)
  assert v['event']=='offline-relay-dependency-review'and v['generation']==o['generation']and v['sourcePin']==o['source_pin']and v['catalog']==o['catalogue']and v['candidateReviewPin']==o['review_pin']
  assert v['wireBundlePin']==pin and v['groupCount']==n
  for e,(target,pool,missing,anc,visited) in zip(v['rootReviews'],rr):
   assert (e['target'],e['poolIds'],e['missingRoots'],e['candidateAncestors'],e['visited'],e['authenticatedLocalBodies'])==(target,pool,missing,anc,visited,[])
   assert not any(e[k]for k in ('poolMembershipAuthenticated','independentMissingParentsAuthenticated','rootsRequestAllowed','consensusRetryAllowed','orphanInsertAllowed'))
  dig=[x['rosterDigest']for x in v['rootReviews']]
  for i,x in enumerate(v['stageReceipts']):
   assert x['revision']==i+1 and x['activeIds']==[q[0]for q in rr[:i+1]] and x['activeRosters']==dig[:i+1] and x['expired']==0 and x['seen']==i+1 and x['clockMs']==100+i*100
  for i,x in enumerate(v['expiryReceipts']):
   assert x['revision']==n+i+1 and x['activeIds']==[q[0]for q in rr[i+1:]] and x['activeRosters']==dig[i+1:] and x['expired']==i+1 and x['seen']==n and x['clockMs']==120100+i*100
  assert v['finalRetentionReceipt']==v['expiryReceipts'][-1]
  for z in v['stageReceipts']+v['expiryReceipts']:
   assert z['diagnosticOnly'] and not any(z[k]for k in ('actualPoolWritten','rootsRequestAllowed','consensusRetryAllowed','currentAdmissionAllowed','synced'))
  assert v['declaredReplayClockOnly'] and v['duplicateStageRefusedWithoutMutation'] and v['prematureExpiryRefusedWithoutMutation'] and v['postTransferAuthorityRechecked']
  assert v['diagnosticPairWritten']==(mode=='retain')and v['diagnosticPairRecovered']==(mode is not None)
  assert not any(v[k]for k in ('actualPoolWritten','rootsRequestAllowed','consensusRetryAllowed','orphanInsertAllowed','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced'))
  cases.append({'case':label,'receipt':v});return v
 try:
  p=pair();plan=invoke('baseline-two-group-plan',expect=True)
  retained=invoke('actual-durable-pair-create',mode='retain',path=p,expect=True)
  disk=pairtree(p);assert disk=={'relay-diagnostic.snap':retained['finalRetentionReceipt']['basePin'],'relay-diagnostic.wal':retained['finalRetentionReceipt']['walPin']}
  again=invoke('separate-process-cold-recover',mode='recover',path=p,expect=True)
  assert plan['finalRetentionReceipt']==retained['finalRetentionReceipt']==again['finalRetentionReceipt']==plan['expiryReceipts'][-1] and pairtree(p)==disk
  invoke('existing-pair-no-overwrite',mode='retain',path=p);assert pairtree(p)==disk
  invoke('other-bundle-cold-refused',kind='single-chain',mode='recover',path=p);assert pairtree(p)==disk
  for n in ('single-chain','target-no-pool','unrelated-pool'):invoke(n,kind=n,expect=True)
  for n in ('duplicate-pool','target-as-pool','duplicate-group'):invoke(n,kind=n)
  good=(fixtures/'two-groups.bin').read_bytes()
  invoke('wrong-pin',pin_override='00'*32)
  for name,data in [('truncated',good[:-1]),('trailing',good+b'\0'),('wrong-magic',b'BADDEP01'+good[8:]),('zero-groups',good[:8]+b'\x00\x00'+good[10:])]:invoke(name,raw=data)
  for what in ('checkpoint-corrupt','wal-truncated','wal-corrupt'):
   x=pair()
   for f in p.iterdir():shutil.copy2(f,x/f.name)
   f=x/('relay-diagnostic.snap'if what=='checkpoint-corrupt'else'relay-diagnostic.wal');data=bytearray(f.read_bytes())
   if what=='wal-truncated':data=data[:-1]
   else:data[-1]^=1
   f.write_bytes(data);before=pairtree(x)
   invoke(what,mode='recover',path=x);assert pairtree(x)==before
  invoke('extra-arg-refused',extra=['unexpected'])
  link=pair();link.rmdir();link.symlink_to(p,target_is_directory=True)
  try:invoke('directory-symlink-refused',mode='recover',path=link)
  finally:link.unlink()
  # Preserve exact cold-tested diagnostic bytes for independent inspection,
  # never a node-data image or authenticated current state.
  proof=w/'diagnostic-pair';proof.mkdir()
  for f in p.iterdir():shutil.copy2(f,proof/f.name)
  return {'nativeBinarySha256':sha(exe.read_bytes()),'cases':cases,'unchangedCurrentFiles':70,'diagnosticPairExactHashes':disk}
 finally:
  for p in pairs:
   if p.is_symlink():p.unlink()
   elif p.exists():shutil.rmtree(p)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','binary','store','fixtures','work','receipt'):p.add_argument(n,type=Path)
 a=p.parse_args();a.work.mkdir();r=run(a.source,a.binary,a.store,a.fixtures,a.work);a.receipt.write_text(json.dumps(r,indent=2)+'\n');print('PASS',len(r['cases']),'actual native dependency/retention controls; originals and copies all70 unchanged')
