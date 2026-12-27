"""Read-only Git tree and upstream pin audit of configured-daemon/chain-v2 source ledgers."""
import argparse,hashlib,json,subprocess,posixpath as pp,pathlib as P
sha=lambda b:hashlib.sha256(b).hexdigest()
UP='2607c4629fe3eddad4e957247c6955358fc96e04'
HEAD='f874333523cfecdf7c25ccf083117425e1d1a245'
TREE='879fb47af50f71061d9b5bf227eefa76c79c9aeb'
ROOT='blood-port'
# All explicitly named priority prior owners in the chain-v2 stage lineage.
chain={
'receipt-qualified-chain-v2-rpc':{'COLOR-PRIOR-SHA256.txt':'receipt-qualified-color-rpc'},
'receipt-qualified-color-rpc':{'REWARD-PRIOR-SHA256.txt':'receipt-qualified-reward-rpc'},
'receipt-qualified-reward-rpc':{'DISPATCH-PRIOR-SHA256.txt':'receipt-qualified-node-rpc-dispatch'},
'receipt-qualified-node-rpc-dispatch':{'RPC-PRIOR-SHA256.txt':'receipt-qualified-index-rpc','CURRENT-SOURCE-SHA256.txt':''},
'receipt-qualified-index-rpc':{'QUERY-PRIOR-SHA256.txt':'receipt-qualified-index-query','RPC-SOURCE-SHA256.txt':''},
'receipt-qualified-index-query':{'CRASH-PRIOR-SHA256.txt':'receipt-qualified-index-crash'},
'receipt-qualified-index-crash':{'PRIOR-SHA256.txt':'receipt-qualified-persistent-index'},
'receipt-qualified-persistent-index':{'PARTITION-SHA256.txt':'archive-sequence-receipt-partition','STORAGE-SOURCE-SHA256.txt':''},
'archive-sequence-receipt-partition':{'PRIOR-SHA256.txt':'receipt-qualified-archive-sequence'},
'receipt-qualified-archive-sequence':{'ARCHIVE-SOURCE-SHA256.txt':'','JOIN-SHA256.txt':'header-bound-sequence-join'},
'header-bound-sequence-join':{},
'header-bound-lane-context':{},'covenant-lane-body-guard':{},'user-lane-script-context':{},'chain-seq-script-context':{},
'tn10-configured-loopback-node':{},'tn10-unified-native-node':{},'daemon-service-binding':{},'daemon-config-inspect':{}}
class Git:
 def __init__(self,path,ref):
  self.cmd=['git','-C',str(path)];self.ref=ref;self.files=set(self.call('ls-tree','-r','--name-only',ref).decode().splitlines());self.cache={}
 def call(self,*args):return subprocess.check_output([*self.cmd,*args])
 def read(self,p):
  if p not in self.files:return None
  if p not in self.cache:self.cache[p]=self.call('show',self.ref+':'+p)
  return self.cache[p]
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=P.Path);p.add_argument('--rust',required=True,type=P.Path);p.add_argument('--output',required=True,type=P.Path);p.add_argument('--configured-ledger-out',type=P.Path)
 a=p.parse_args();assert not a.output.exists()
 main=Git(a.repo,HEAD);rust=Git(a.rust,UP);assert main.call('rev-parse',HEAD+'^{tree}').decode().strip()==TREE
 refs=[];issues=[];counts={};ledgers=[]
 def checked(ledger,target,h,prefer_rust=False):
  b=rust.read(target) if prefer_rust else main.read(target)
  location='rust'if prefer_rust else 'repository'
  if b is None and not prefer_rust:b=rust.read(target);location='rust'
  actual=None if b is None else sha(b)
  r={'ledger':ledger,'path':target,'where':location,'expected':h,'actual':actual,'status':'match' if actual==h else ('missing' if b is None else 'mismatch')}
  refs.append(r)
  if r['status']!='match':issues.append(r)
  return r
 def ledger_for(pkg,filename,base,upstream=False):
  p=pp.join(ROOT,pkg,filename);b=main.read(p);assert b is not None,p
  ledgers.append({'path':p,'sha256':sha(b)})
  count=0
  for line in b.decode().splitlines():
   h,n=line.split('  ',1)
   # Existing binding package uses explicit rust/ namespace; all other
   # ordinary paths follow documented stage/verification base.
   target=n[5:] if n.startswith('rust/') else pp.normpath(pp.join(base,n))
   checked(p,target,h,prefer_rust=upstream or n.startswith('rust/'))
   count+=1
  counts[p]=count
 for pkg,ls in chain.items():
  prefix=pp.join(ROOT,pkg)
  for file,owner in ls.items():ledger_for(pkg,file,pp.join(ROOT,owner))
  for file in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt'):
   if pp.join(prefix,file)in main.files:ledger_for(pkg,file,prefix)
  if pp.join(prefix,'RUST-SOURCE-SHA256.txt')in main.files:ledger_for(pkg,'RUST-SOURCE-SHA256.txt','',True)
 # Official public corpus checked read-only against actual pinned Rust tree.
 # These are expected hydration inputs, not tracked Blood implementation.
 manifest_name='blood-port/cli-replay/public-corpus-sha256.json'
 cb=main.read(manifest_name);manifest=json.loads(cb)
 missing_public=[];mismatched_public=[]
 for n,h in manifest.items():
  b=main.read(n)
  if b is None:missing_public.append(n)
  elif sha(b)!=h:mismatched_public.append(n)
  checked(manifest_name,n,h,True)
 # Legacy compatibility path may be absent in Git, loader restores exact
 # known public core bytes, not runtime wallet material.
 legacy='blood-port/wallet/address.blood';core='blood-port/core-workspace/address/address.blood'
 legacy_h='5220f39990d86a9534267469d9153c96c230b58088f790c5b3f219c9875be8d9'
 legacy_present=main.read(legacy)is not None
 checked(manifest_name,core,legacy_h)
 if legacy_present:checked(manifest_name,legacy,legacy_h)
 # Generated stage ledger belongs to actual configured owner, not stale
 # 368-file unified stage. Preserve exact published bytes for side script.
 configured='blood-port/tn10-configured-loopback-node/STAGED-SHA256.txt'
 l=main.read(configured);assert sha(l)=='bc0b5af3e80007db30b3f6f4b88ea9189e46f2834bc5039486836abc3ea9034f'
 if a.configured_ledger_out:assert not a.configured_ledger_out.exists();a.configured_ledger_out.write_bytes(l)
 # All newer PR124/125 package file ledgers specifically audited without
 # pulling their distinct compatibility/row211 runtime into this command.
 newer=['blood-port/receipt-qualified-chain-v2-rpc/PACKAGE-SHA256.txt','blood-port/archive-received-row211-readonly/RELEASE-PACKAGE-SHA256.txt','blood-port/stable-trusted-catchup-codec/SOURCE-SHA256.txt']
 for path in newer[1:]:
  b=main.read(path);assert b is not None,path
  pkg=pp.dirname(path).split('/')[-1]
  ledger_for(pkg,pp.basename(path),pp.dirname(path))
 report={'exact_pr125_head':HEAD,'tree':TREE,'rust_pin':UP,'source_ledgers':ledgers,'ledger_entry_counts':counts,
 'checked_references':len(refs),'successful_refs':sum(x['status']=='match'for x in refs),'unresolved_or_mismatched_refs':issues,
 'corpus_manifest_entries':len(manifest),'public_corpus_missing_in_git':missing_public,'public_corpus_mismatched_in_git':mismatched_public,
 'public_corpus_all_resolved_from_rust':all(x['status']=='match'for x in refs if x['ledger']==manifest_name),'legacy_codec_present_in_git':legacy_present,
 'legacy_codec_hydration_source':core,'configured_stage_ledger':configured,'configured_stage_ledger_sha256':sha(l),
 'compile_or_stage_executed':False,'refs':refs}
 a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print('Checked',len(refs),'references:',report['successful_refs'],'matched',len(issues),'unresolved; corpus missing in Git',len(missing_public),'mismatched',len(mismatched_public),'legacy tracked',legacy_present)
 for i in issues:print(i['status'],i['ledger'],i['path'],i['expected'],i['actual'])
if __name__=='__main__':main()
