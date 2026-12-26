#!/usr/bin/env python3
"""Cold independent actual scope5 WAL/physical UTXO decode, no writer."""
from pathlib import Path
import argparse,hashlib,json,runpy,struct
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,s=8:n.to_bytes(s,'little')
def main():
 p=argparse.ArgumentParser();p.add_argument('--prefix',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 d=json.loads((H/'oracle.json').read_text());parser=runpy.run_path(str(P/'archive-intermediate-joint-reader/physical_oracle.py'),run_name='prior_independent_redo_parser');mu=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='prior_independent_mu_oracle');actual=parser['tree'](a.prefix)
 expect=dict(d['immutable_objects'],**{'active.manifest':d['generations'][-1]['digest']});assert {n:sha(b)for n,b in actual.items()}==expect
 summary=[];all_rows=[]
 for g in d['generations']:
  m=actual['manifest-'+g['digest']];assert m[:8]==b'KBBSH001'and m[16]==5 and len(m)==801 and sha(m)==g['digest']
  rows=[]
  for slot,name in enumerate(g['objects']):
   b,rs=parser['unpack_redo'](actual[name],g['revision']);assert sha(b)==g['imageDigests'][slot] and len(rs)==g['shardCounts'][slot]
   for k,v in rs.items():
    assert 34<=len(k)<=37 and k[0]==27 and(k[1]>>4)==slot and(len(k)==34 or k[-1]!=0)
    tx=k[1:33];ix=int.from_bytes(k[33:],'little');amt,sv,ln=struct.unpack_from('<QHQ',v,0);script=v[18:18+ln];daa,coin=struct.unpack_from('<QB',v,18+ln);assert len(v)==28+ln and v[-1]==0 and coin in(0,1)
    rows.append(tx+struct.pack('<IQQBHQ',ix,daa,amt,coin,sv,ln)+script)
  assert len(rows)==g['count']and len({x[:36]for x in rows})==len(rows)and mu['muhash'](rows)==g['root']
  sorted_digest=sha(b''.join(le(len(x))+x for x in sorted(rows)));assert sorted_digest==g['canonicalSortedDigest']
  canonical=sorted(rows,key=lambda b:b[:36]);assert sha(le(len(canonical))+b''.join(le(len(x))+x for x in canonical))==g['checkpointPin'];all_rows.append(canonical)
  summary.append(dict(revision=g['revision'],row=g['row'],count=len(rows),root=g['root'],checkpoint_pin=g['checkpointPin'],ordered_digest=sorted_digest,manifest=g['digest']))
 assert all_rows[0]==all_rows[2]and len(actual)==52 and parser['tree'](a.prefix)==actual
 result=dict(scope='independent actual persisted scope5 archival rows and MuHash, no current',file_count=52,generations=summary,inverse_full_rows_identical=True,original_bytes_unchanged=True,prior_decoder_sha256=sha((P/'archive-intermediate-joint-reader/physical_oracle.py').read_bytes()),oracle_sha256=sha((H/'oracle.json').read_bytes()),current_admission_allowed=False,active_current_state_write_allowed=False)
 a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS independently decoded actual p602 scope5 all three full roots; inverse exact same canonical rows',flush=True)
if __name__=='__main__':main()
