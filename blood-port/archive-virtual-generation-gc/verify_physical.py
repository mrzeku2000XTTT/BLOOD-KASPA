#!/usr/bin/env python3
"""Independent exact final GC copies and retained rollback artifact bytes,
plus real native previous writer restage/republish receipts."""
from pathlib import Path
import argparse,json
from oracle import build,sha,marker,rel,AUTH
H=Path(__file__).resolve().parent;P=H.parent
def tree(root):return {str(x.relative_to(root)):x.read_bytes()for x in root.rglob('*')if x.is_file()and not x.is_symlink()}
def main():
 a=argparse.ArgumentParser()
 for n in ('runtime','actual-virtual','actual-candidate','local','supplement','receipt','out'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();D,V,T=build();r=json.loads(o.receipt.read_text());assert r['ledger_pin']==D['ledgerPin']
 orig=tree(o.actual_virtual);assert orig==T[-1] and len(orig)==204 and {k:sha(v)for k,v in orig.items()}==V['final_file_hashes']
 c=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());actual={x.name.removeprefix(o.actual_candidate.name+'-'):sha(x.read_bytes())for x in o.actual_candidate.parent.glob(o.actual_candidate.name+'-*')};assert actual==c['final_file_hashes']and len(actual)==157
 b=json.loads((P/'archive-dynamic-body-index/oracle.json').read_text());assert sha(o.local.read_bytes())==b['source_local_sha256']and sha(o.supplement.read_bytes())==b['source_complement_sha256']
 def auth(i):
  p=D['plans'][i];x,pin=marker(p['proof'],p['candidate'],p['active'],p['staged'],p['ledgerPin']);assert sha(x)==p['authorizationSha256']and pin==p['planPin'];return x
 def check(label,index,files):
  p=o.runtime/('virtual-commit-lab-gc-'+label);a=tree(p);expected=dict(files,**{AUTH:auth(index)})
  assert a==expected and len(a)==len(expected);return a
 for label in ('initial-orphan','initial-full'):check(label,0,{})
 high=check('high-primary',1,T[1]);inverse=check('inverse-primary',2,T[2]);partial=check('high-partial',1,T[0])
 assert high['joint-active.manifest']==T[1]['joint-active.manifest']and inverse['joint-active.manifest']==T[2]['joint-active.manifest']and partial['joint-active.manifest']==T[0]['joint-active.manifest']
 # Complete committed union retained exactly; mask and next-shared counts
 # independently rederived from every native physical component manifest.
 protected=[];shared=[];removed=[];bytesum=[]
 for i,p in enumerate(D['plans']):
  cm=(1<<i)-1;bit=1<<i;specs=D['specs']
  keep=[x for x in specs if x['mask']&cm];cross=[x for x in keep if x['mask']&bit];drop=[x for x in specs if not(x['mask']&cm)and x['mask']&bit]
  assert len(keep)==p['protectedFiles']and len(cross)==p['sharedWithStaged']and len(drop)==p['eligibleFiles']and [rel(x)for x in drop]==p['eligibleNames']
  assert [x['kind']for x in drop[:6]]==[0,1,1,1,1,1] and all(x['kind']==2 for x in drop[6:])
  for x in keep:
   k=rel(x);assert sha(orig[k])==x['digest']and len(orig[k])==x['length']
   if i==1:assert high[k]==orig[k] and partial[k]==orig[k]
   if i==2:assert inverse[k]==orig[k] and high[k]==orig[k]
  protected.append(len(keep));shared.append(len(cross));removed.append(len(drop));bytesum.append(sum(x['length']for x in drop))
 exact_total=sum(removed)+2;exact_bytes=sum(bytesum)+len(orig[V['first_shards'][0]])+len(orig[V['first_shards'][1]])
 assert r['reclaimed_files']==exact_total and r['reclaimed_bytes']==exact_bytes
 names={x['case']:x for x in r['cases']};assert names['actual-native-writer-restages-high-after-gc']['returncode']==names['actual-native-writer-restages-inverse-after-gc']['returncode']==0
 assert all(x['active_pointer_unchanged'] for x in r['cases'] if not x['mode'].startswith('previous-native-writer-'))
 out=dict(scope='Independent actual retained bytes after native GC + previous native writer exact high/inverse republication',native_receipt_sha256=sha(o.receipt.read_bytes()),original_virtual_files=len(orig),original_candidate_files=len(actual),protected_by_revision=protected,shared_with_staged_by_revision=shared,full_stage_reclaim_counts=removed,actual_reclaimed_files=exact_total,actual_reclaimed_bytes=exact_bytes,initial_complete_and_partial_empty=True,partial_high_retained_low_exact=True,high_republished_exact=True,inverse_republished_exact=True,original_source_bytes_unchanged=True,all_rollback_references_preserved=True,active_pointer_unchanged_for_all_gc_actions=True,currentAdmission=False,currentStateWrite=False)
 o.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS independently retained exact committed lineage and native re-publication',exact_total,'reclaimed',exact_bytes,'bytes',flush=True)
if __name__=='__main__':main()
