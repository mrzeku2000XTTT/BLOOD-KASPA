"""Independent top-down proof vectors from original archival lane facts, not the new disk reader."""
from pathlib import Path
import runpy,json,hashlib,sys
sys.dont_write_bytecode=True
def vectors(root,out):
 p=root/'blood-port';f=json.loads((p/'archive-qualified-smt-batch/FIXTURES.json').read_text())['case']
 refs=p/'archive-dynamic-joint-rpc-lane-proof/RUST-REFERENCE.json'
 ref=json.loads(refs.read_text());assert ref['all_exact'] and ref['vector_count']==182
 old=runpy.run_path(str(p/'archive-dynamic-joint-rpc-lane-proof/rpc_oracle.py'),run_name='existing_canonical_proof')
 m=runpy.run_path(str(p/'smt-incremental-batch/fixture.py'),run_name='separate_source_tree')
 x={l['key']:l for l in f['lanes']};result=[];data=[]
 for row,s in zip((657,660),f['steps']):
  for e in s['edits']:x[e['key']]=dict(key=e['key'],tip=e['tip'],score=s['blue'])
  items=[(bytes.fromhex(k),m['leaf'](l))for k,l in x.items()];rootid=bytes.fromhex(s['canonical_root'])
  assert m['canon'](x)[0]==rootid.hex()
  keys=[k for k,v in items]
  # actual member, same-prefix foreign keys, deep foreign terminal, and numerous empty-branch probes.
  probes=list(dict.fromkeys(keys+[k[:-1]+bytes([k[-1]^1])for k in keys]+[bytes([i])*32 for i in range(0,256,17)]))
  for key in probes:
   raw,expected=old['canonical_proof'](items,key);assert old['verify_root'](key,expected,raw)==rootid
   l=x.get(key.hex());assert (l is not None)==(expected is not None)
   result.append(dict(row=row,key=key.hex(),proof=raw.hex(),tip=l['tip']if l else None,score=l['score']if l else None))
  assert {y['proof'][64:66]for y in result if y['row']==row}=={'00','01','02'}
 arr=lambda b:'['+','.join(map(str,b))+']'
 lines=['namespace kaspa.archive_virtual_selection','priv struct ColdVector{row:u64,key:Vec<u8>,wire:Vec<u8>,tip:Option<Vec<u8>>,score:Option<u64>}','priv fn cold_vectors()->Vec<ColdVector>{[']
 for y in result:
  lines.append('ColdVector{row:%s,key:%s,wire:%s,tip:%s,score:%s},'%(y['row'],arr(bytes.fromhex(y['key'])),arr(bytes.fromhex(y['proof'])),'.Some('+arr(bytes.fromhex(y['tip']))+')'if y['tip']else'.None','.Some(%s)'%y['score']if y['score'] else'.None'))
 (out/'vectors.blood').write_text('\n'.join(lines+ [']}'])+'\n')
 (out/'vectors.json').write_text(json.dumps(result,indent=2)+'\n')
 return result
