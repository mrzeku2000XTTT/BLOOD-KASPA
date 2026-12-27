"""Reconstruct per-key SMT bytes and full UTXO images independently of Blood's disk writer."""
import runpy,sys,json,gzip,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
le=lambda n:n.to_bytes(8,'little')
hx=bytes.fromhex
def oracle(root,w,fix):
 p=root/'blood-port';sm=p/'smt-incremental-batch';f=runpy.run_path(str(sm/'fixture.py'),run_name='original_nested_fixture')
 c=json.loads((p/'archive-qualified-smt-batch/FIXTURES.json').read_text())['case']
 ls={l['key']:l for l in c['lanes']};wire=[]
 for s in c['steps']:
  _,before=f['canon'](ls);up={}
  for e in s['edits']:ls[e['key']]=dict(key=e['key'],tip=e['tip'],score=s['blue']);up[hx(e['key'])]=hx(e['tip'])
  root_hash,after=f['canon'](ls);assert root_hash==s['canonical_root'];rev=(2**64-1-s['blue']).to_bytes(8,'big');bh=hx(s['block'])
  pairs=[(bytes([71,d])+k+rev+bh,after.get((d,k),b''))for d,k in sorted(set(before)|set(after))if after.get((d,k))!=before.get((d,k))]
  pairs += [(b'I'+k+rev+bh,up[k]) for k in sorted(up)]
  pairs += [(b'J'+rev+b'\0'+bh,bytes([s['max_depth']])+b''.join(sorted(up)))]
  m=s['metadata'];pairs += [(b'L'+bh,hx(m['payload'])+le(m['count'])+hx(m['shortcut']))]
  out=f['wire'](pairs);assert hashlib.sha256(out).hexdigest()==s['rows_sha256'];wire.append(out)
 q=runpy.run_path(str(p/'historical-transaction-replay-later/generate_vectors.py'),run_name='independent_archive')
 with gzip.open(root/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','rt')as g:
  cfg=json.loads(next(g));blocks=[json.loads(next(g))for _ in range(661)]
 assert cfg['skip_proof_of_work'];steps,states,order,stats=q['replay']('Custom450',blocks,660,321,{657,660},None)
 assert not stats['declined_source_evaluations']
 for j,row in enumerate([657,660]):
  rs=sorted((q['rb'](r)for r in states[row]),key=lambda b:b[:36]);state=le(len(rs))+b''.join(le(len(r))+r for r in rs)
  h=blocks[row]['header'];img=b'BKASJ001'+le(row)+hx(h['hash'])+hx(h['utxoCommitment'])+hx(h['acceptedIdMerkleRoot'])+le(len(state))+state+b''.join(wire[:j+1])
  (fix/f'expected-{row}.bin').write_bytes(img)
 src='namespace kaspa.archive_virtual_selection\npriv fn joint_original_batches()->Vec<Vec<u8>>{['+','.join('['+','.join(map(str,r))+']'for r in wire)+']}\n';(w/'virtual/joint_original_test.blood').write_text(src)
if __name__=='__main__':oracle(*[Path(x).resolve() for x in sys.argv[1:]])
