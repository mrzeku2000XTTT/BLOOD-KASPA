#!/usr/bin/env python3
"""Use existing native read-only roles, on exact authorized copies only.
No capture generation or peer startup; native composer invokes bounded
fixed child commands and parses actual status outputs."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,subprocess,sys
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
from types import SimpleNamespace
iso=SimpleNamespace(**runpy.run_path(str(P/'peer-rust-reference-loopback/isolation.py'),run_name='verified_isolation'))
sha=lambda b:hashlib.sha256(b).hexdigest()
def pref(p):return {f.name[len(p.name)+1:]:f.read_bytes()for f in sorted(p.parent.glob(p.name+'-*'))if f.is_file()}
def copy_pref(dst,items):
 for n,b in items.items():
  f=dst.parent/(dst.name+'-'+n);f.write_bytes(b);f.chmod(0o444)
def no_listeners():
 for p in ('/proc/net/tcp','/proc/net/tcp6'):
  assert not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path(p).read_text().splitlines()[1:])
def main():
 a=argparse.ArgumentParser()
 for n in ('reader','cold-bin','current-bin','cold-run','cold-receipt','local319','current-prefix','roster','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1;isolation,check=iso.activate(o.outer_namespace);no_listeners()
 cp=o.cold_run/'peer-full';ip=o.cold_run/'isolated-cold-copy';actual=json.loads(o.cold_receipt.read_text());prior=json.loads((P/'archive-scope7-cold-rpc/VERIFICATION.json').read_text());co=actual['cold_inverse'];binding=actual['mixed_archive_joint']['binding'];high=actual['mixed_archive_joint']['high'];low=co['active_low'];hs,ls=[x['physical_status']for x in prior['statuses']]
 assert hs==high and ls==low and prior['fresh_record']==co['fresh_receipt']and prior['old_record']==co['old_sparse']and prior['mixed_identity']==binding['mixed_identity'] and prior['exact_responses']==16
 # Actual prior cold physical digests already independently original-source
 # verified, recheck exact every authorized source object's independent pin.
 oh=pref(cp/'joint');ol=pref(ip/'joint');op=pref(cp/'record');fp=pref(cp/'coldproof');cur=pref(o.current_prefix)
 assert len(oh)==108 and len(ol)==156 and len(op)==len(fp)==2 and len(cur)==109
 assert sha(oh['active.manifest'])==high['jointGeneration']and sha(ol['active.manifest'])==low['jointGeneration']
 assert sha(op['sparse-object-'+co['old_sparse']])==co['old_sparse'] and sha(fp['cold-object-'+co['fresh_receipt']])==co['fresh_receipt']
 for k,v in actual['mixed_archive_joint']['expected_object_hashes'].items():assert sha(oh[k])==v
 for k,v in co['immutable_objects'].items():assert sha(ol[k])==v
 cold_source=(cp/'local-prefix.bin').read_bytes();side=o.local319.read_bytes();roster=o.roster.read_bytes()
 assert sha(cold_source)==json.loads((P/'archive-sparse-peer-restart/ORACLE.json').read_text())['source_sha'] and sha(side)==actual['companion_sha256'] and sha(roster)==json.loads((P/'tn10-public-capture32-adapter/fixture-manifest.json').read_text())['files']['expanded32.roster']['sha256']
 cn=o.cold_bin.read_bytes();tn=o.current_bin.read_bytes();assert sha(cn)==actual['cold_reader_binary_sha256'] and sha(tn)==json.loads((P/'tn10-unified-state-readiness/READINESS-VERIFICATION.json').read_text())['binary_sha256']
 base=o.run_root/'authorized';base.mkdir()
 for name,b in [('cold',cn),('current',tn),('local',cold_source),('side',side),('roster',roster)]:
  x=base/name;x.write_bytes(b);x.chmod(0o555 if name in ('cold','current')else 0o444)
 for name,b in [('old',op),('fresh',fp),('high',oh),('inverse',ol),('tn10',cur)]:copy_pref(base/name,b)
 before={p.name:sha(p.read_bytes())for p in base.iterdir()if p.is_file()}
 def unchanged():
  assert {p.name:sha(p.read_bytes())for p in base.iterdir()if p.is_file()}==before
  assert pref(cp/'joint')==oh and pref(ip/'joint')==ol and pref(cp/'record')==op and pref(cp/'coldproof')==fp and pref(o.current_prefix)==cur
  no_listeners();check()
 fixed=[str(o.reader),'status',str(base/'cold'),str(base/'current'),str(base/'local'),str(base/'old'),co['old_sparse'],str(base/'fresh'),co['fresh_receipt'],str(base/'side'),str(base/'high'),high['jointGeneration'],str(base/'inverse'),low['jointGeneration'],str(base/'tn10'),str(base/'roster'),'--offline-readiness-only']
 oracle=json.loads((P/'tn10-current-checkpoint-import-gate/oracle.json').read_text());t=next(x for x in oracle['current']if x['profile']==32)
 results=[]
 def run_case(name,args,ok=True,expected=2):
  home=o.run_root/name;env=iso.isolated_env(home);q=subprocess.Popen(args,cwd=home,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL)
  out,err=q.communicate(timeout=180)
  if not ok:
   assert q.returncode==expected and out==b''and err,(name,q.returncode,out,err);unchanged();results.append(dict(case=name,pid=q.pid,rc=expected,refused_before_any_claim=True,files_unchanged=True));print('native refusal',name,flush=True);return None
  assert q.returncode==0 and err==b'',(name,q.returncode,out,err)
  x=json.loads(out);assert x['coordinator_pid']==q.pid and x['event']=='unified-offline-readiness' and x['cold_binary_sha256']==sha(cn)and x['current_binary_sha256']==sha(tn)and x['scopes_not_merged']and not any(x[k]for k in ('archive_redialed','current_synced','current_admission_allowed','active_current_write_allowed'))
  for key,orig in [('archive_high',high),('archive_inverse',low)]:
   y=x[key]
   m={'revision':'revision','row':'row','block_id':'id','root':'root','sequence':'sequence','utxos':'count','selected_height':'highest','joint_generation':'jointGeneration','state_generation':'stateGeneration','checkpoint':'checkpointPin','selected_path':'pathPin','source_pin':'chainSource','mixed_identity':'proofReceipt'}
   assert all(y[k]==orig[v]for k,v in m.items())
   assert y['source_receipt']==binding['source_receipt']and y['old_record']==co['old_sparse']and y['fresh_record']==co['fresh_receipt']and y['cold_receipt_events']==158 and y['archival_only']and not y['current_authority']and y['verified_cold_scope']==7
  assert len({q.pid,x['archive_high']['cold_reader_pid'],x['archive_inverse']['cold_reader_pid']})==3
  y=x['current'];m={'review':'review_pin','source':'source_pin','generation':'generation','catalogue':'catalogue','checkpoint':'checkpoint_pin','target':'target','declared_pruning':'declared_pruning','declared_accepted_past_root':'declared_accepted_past_root','declared_sequence':'declared_sequence','visible_headers':'visible_count','isolated_bodies':'isolated_bodies','candidate_evidence':'evidence_count','input_references':'input_refs','missing_direct':'missing_authenticated_direct'}
  assert all(y[k]==t[v]for k,v in m.items())and y['genesis']==oracle['local']['genesis']and y['genesis_root']==oracle['local']['root']and y['local_genesis_review']==oracle['local']['review_pin']and y['blocker']=='MissingCurrentPredecessorAuthority' and y['pruning_refusal']=='MissingPoint' and y['persistence_refusal']=='UnadoptedPruning' and y['actual_fixed_proof']and not y['current_import_allowed']and not y['active_state_write_allowed']
  unchanged();results.append(dict(case=name,pid=q.pid,rc=0,report=x,stdout_sha256=sha(out),files_unchanged=True));print('native composed archive high/inverse + fresh current blocker',q.pid,y['blocker'],flush=True);return x
 run_case('actual-native-status',fixed)
 # Native process role binding and all cross-scope/corruption/stale cases
 # must refuse. Input sources remain exact; no change to actual copies.
 def changed(i,x):a=fixed.copy();a[i]=str(x);return a
 run_case('wrong-role',changed(2,base/'current'),False)
 run_case('wrong-high-pointer',changed(11,'ff'*32),False)
 run_case('wrong-inverse-pointer',changed(13,'ee'*32),False)
 run_case('wrong-fresh-pin',changed(8,'ff'*32),False)
 run_case('wrong-command',changed(1,'inverse'),False,3)
 bad=o.run_root/'bad-roster';bad.write_bytes(roster[:-1]+bytes([roster[-1]^1]));run_case('wrong-roster',changed(15,bad),False)
 bad=o.run_root/'current-corrupt';bad.mkdir();badcur=dict(cur);raw=bytearray(badcur['genesis']);raw[9]^=1;badcur['genesis']=bytes(raw);copy_pref(bad/'tn10',badcur)
 run_case('current-genesis-corrupt',changed(14,bad/'tn10'),False)
 assert pref(bad/'tn10')==badcur
 # Verify final repeated native status after negatives.
 run_case('repeat-native-status',fixed)
 out=dict(scope='native Blood process-level read-only status composition using pinned actual Blood cold+current readers, never state authority',isolation=isolation,reader_sha256=sha(o.reader.read_bytes()),cold_binary_sha256=sha(cn),current_binary_sha256=sha(tn),prior_cold_receipt_sha256=sha(o.cold_receipt.read_bytes()),prior_verified_cold_rpc_sha256=sha((P/'archive-scope7-cold-rpc/VERIFICATION.json').read_bytes()),current_independent_oracle_sha256=sha((P/'tn10-current-checkpoint-import-gate/oracle.json').read_bytes()),actual_cases=results,authorized_copied_files=len(before),archive_high_files=108,archive_inverse_files=156,current_files=109,source_receipt_files=4,all_original_and_copied_files_unchanged=True,public_network=False,archive_redial=False,current_synced=False,current_admission=False,active_current_write=False)
 o.receipt.write_text(json.dumps(out,indent=2)+'\n');print('all',len(results),'native composition checks exact; no network/listeners or writes',flush=True)
if __name__=='__main__':main()
