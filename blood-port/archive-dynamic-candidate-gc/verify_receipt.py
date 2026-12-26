#!/usr/bin/env python3
"""Independent exact recorded-process provenance and removed-role receipt."""
from pathlib import Path
import argparse,json
from verify_gc import sha,verify_fixture,raw_prefix,record_tree,P
def main():
 a=argparse.ArgumentParser()
 for n in ('receipt','runtime','actual-full','actual-restart','out'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();raw=o.receipt.read_bytes();r=json.loads(raw);full,restart=verify_fixture(o.actual_full,o.actual_restart)
 assert r['case_count']==39 and r['actual_gc_sigkills']==2 and r['actual_staging_sigkills']==5
 for c in r['cases']:
  p=o.runtime/('case-'+c['case']);assert sha((p/'stdout').read_bytes())==c['stdout_sha256']and (p/'stderr').read_text().strip()==c['diagnostic']
 def observed(label,barrier=False):
  b=(o.runtime/('case-'+label)/'stdout').read_bytes()
  if barrier:assert b.startswith(b'GC STABLE BARRIER ');b=b[len(b'GC STABLE BARRIER '):]
  return json.loads(b)
 labs=[]
 for name,plan,steps in [
  ('full-crashes','full-dry-plan',[('gc-kill-after-manifest-unlink',True),('gc-kill-after-first-object-unlink',True),('gc-resume-remaining',False)]),
  ('partial','partial-dry-plan',[('partial-reclaim',False)]),
  ('dedup','shared-ack-dry-plan',[('shared-ack-reclaim',False)]),
  ('actual-restart-copy','actual-restart-copy-plan',[('actual-restart-copy-reclaim',False)])]:
  p=observed(plan);original=p;removed=[];total=0
  for label,barrier in steps:
   z=observed(label,barrier);assert z['before']==p and z['activeUnchanged']
   dropped=[k for k in p['eligibleNames']if k not in z['after']['eligibleNames']]
   assert len(dropped)==z['removed'] and p['eligibleNames'][:len(dropped)]==dropped and p['eligibleBytes']-z['after']['eligibleBytes']==z['removedBytes']
   removed+=dropped;total+=z['removedBytes'];p=z['after']
  assert p['eligibleNames']==[]and p['eligibleBytes']==0 and removed==original['eligibleNames'] and total==original['eligibleBytes']
  if name=='full-crashes':assert removed[0].startswith('record-candidate-manifest-')
  if name=='dedup':assert original['protectedSharedObjects']==1
  if name=='partial':assert len(removed)==2 and all(x.startswith('record-candidate-object-')for x in removed)
  labs.append(dict(case=name,removed_pathnames=removed,removed_count=len(removed),removed_bytes=total,protected_shared_objects=original['protectedSharedObjects'],active_generation=original['active'],committed_objects=original['committedObjects'],committed_manifests=original['committedManifests']))
 # Actual separate-process native restart source and exact private GC copy.
 n=P/'archive-dynamic-restart-resume';netraw=(n/'VERIFICATION.json').read_bytes();net=json.loads(netraw);oracle=json.loads((n/'ORACLE.json').read_text())
 q=next(c for c in net['cases']if c['case']=='full')
 assert q['seed_sigkill_after_stable_commit'] and q['separate_requester_processes'] and q['seed_pid']!=q['resume_pid'] and q['physical_candidate_files_unchanged']==38 and q['independent_physical_bytes']and q['journal_pin']==oracle['generation']['digest']and q['anchor_pin']==oracle['anchor_hashes']['594'] and q['recorded_prefix_count']==11 and q['newly_received_count']==97 and not q['all_live_receive_claim']
 copy=record_tree(o.runtime/'candidate-gc-lab-actual-restart-copy')
 assert copy==restart[-1] and {k:sha(v)for k,v in copy.items()}==r['original_actual_restart_hashes']
 assert {k:sha(v)for k,v in full[-1].items()}==r['original_full_hashes'] and len(copy)==38
 result=dict(scope='actual process-death GC stable deletion boundaries, exact role/name and independent previous process restart provenance',native_gc_receipt_sha256=sha(raw),prior_actual_restart_receipt_sha256=sha(netraw),prior_actual_restart_anchor_sha256=q['anchor_pin'],actual_restart_distinct_processes=True,actual_restart_seed_sigkill=True,actual_restart_recorded_observations=37,actual_restart_recorded_bodies=11,actual_restart_new_receive_bodies=97,all_38_actual_restart_record_files_match_private_reclaimed_copy=True,all_actual_source_store_hashes_match=True,actual_gc_sigkills=2,actual_native_prior_staging_sigkills=r['actual_staging_sigkills'],all_committed_history_preserved=True,lab_results=labs,current_admission=False,real_current_state_write=False)
 o.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS exact GC removal roles and actual distinct process restart source',[(x['case'],x['removed_count'],x['removed_bytes'])for x in labs],flush=True)
if __name__=='__main__':main()
