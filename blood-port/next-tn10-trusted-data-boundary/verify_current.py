#!/usr/bin/env python3
"""Run the previous exact actual local proof/level test plus the new handoff."""
import hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;prev=H.parent/'next-tn10-pruning-proof-comparison/local_verify.py'
raw=prev.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ce878d567c09d3e6c1302400f60ba23fffb58975b112f75cb6fb3bb5b1203696'
code=raw.decode()
# Append assertions to the already verified real-fixture test, not replace it.
anchor="  'assert !local_summary(a).current_history_authenticated && !local_summary(a).proof_adoption_allowed',"
extra="""
  'let .Ok(now)=kaspa.tn10_trusted_boundary.review_after_cropped(a,c,view,1,inputs[1].claimed_hash,pin) else{assert false;return}',
  'assert now.requested_point==inputs[1].claimed_hash && now.local_defender_point==summary.genesis_id && now.defender_proof_pin==pin',
  'assert now.available_levels==1 && now.required_levels==251 && now.qualifying_levels==0 && now.missing_proof_levels==250',
  'assert now.needs_complete_current_proof && !now.actual_current_proof_authenticated && now.next_trusted_request.is_none()',
  'assert !now.trusted_body_acceptance_allowed && !now.history_import_allowed',
  'assert kaspa.tn10_trusted_boundary.review_after_cropped(a,c,view,1,summary.genesis_id,pin) is .Err(.WrongPoint)',"""
assert code.count(anchor)==1
code=code.replace(anchor,anchor+extra)
# inputs may have been borrowed by open_slice; actual typed row identity
# remains exact from the same supplied canonical header.
copy="  shutil.copyfile(H/'local_gate.blood',w/'node/pruning_local_gate.blood')"
assert code.count(copy)==1
code=code.replace(copy,copy+"\n  shutil.copyfile(BOUNDARY/'slice_identity.blood',w/'pruning/checked_slice_identity.blood')\n  shutil.copyfile(BOUNDARY/'current_boundary.blood',w/'node/trusted_boundary.blood')\n  print('actual proof-to-trusted handoff explicitly blocked; no request bytes or body authority',flush=True)")
sys.dont_write_bytecode=True
exec(compile(code,str(prev),'exec'),{'__file__':str(prev),'__name__':'__main__','BOUNDARY':H})
