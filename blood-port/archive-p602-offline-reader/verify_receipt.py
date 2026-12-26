#!/usr/bin/env python3
"""Compare native offline receipt with independent prior ACTUAL scope5 process receipt."""
from pathlib import Path
import argparse,json,hashlib
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def verify(path):
 raw=path.read_bytes();r=json.loads(raw)
 previous=(P/'archive-p602-durable-oracle/VERIFICATION.json').read_bytes()
 a=json.loads(previous);assert sha(previous)=='ec5983534bda2f767d1a92e250b6c4f0865fb92f784eec2b1e07161057791d52'
 assert len(r['original_file_hashes'])==r['original_file_count']==52
 for case in ('inverse','cold-inverse','inverse-idempotent'):
  s=next(x for x in a['cases']if x['case']==case)
  assert s['actual_events']==333 and s['state_files']==52 and s['state_hashes']==r['original_file_hashes']
  assert s['state_status']['digest']==r['history'][-1]['generation']
 assert r['case_count']==24 and r['positive_count']==7 and r['negative_count']==17
 assert r['inverse_canonical_rows_identical'] and r['all_canonical_rows_paged_and_equal'] and r['original_bytes_unchanged'] and r['input_bytes_unchanged'] and r['network_namespace_separate'] and r['no_external_route']
 assert [x['utxoRows']for x in r['history']]==[987,1096,987]
 assert [(x['removed'],x['added'])for x in r['history']]==[(0,0),(6,115),(115,6)]
 assert not r['current_admission_allowed'] and not r['active_current_state_write_allowed'] and not r['current_spendability_known']
 return dict(scope='cross-check with three previous actual native333 inverse process receipts, not a generated store',previous_actual_receipt_sha256=sha(previous),new_offline_receipt_sha256=sha(raw),file_count=52,actual_prior_inverse_process_cases=['inverse','cold-inverse','inverse-idempotent'],all_physical_hashes_equal=True,all_current_flags_false=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();z=verify(a.receipt);out=json.dumps(z,indent=2,sort_keys=True)+'\n'
 if a.out:a.out.write_text(out)
 print(out,end='')
