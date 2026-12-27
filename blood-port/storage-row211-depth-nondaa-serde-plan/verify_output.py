"""Independent raw byte verification of future actual original-type serializer output."""
import argparse,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
def verify(raw:bytes,plan):
 d={}
 for l in raw.decode().splitlines():
  k,v=l.split('=',1);assert k not in d;d[k]=v
 for k in ('ROW211','PROCESSING_POINT','DECLARED_POINT'):assert d.pop(k)==plan[k.lower()]
 origin=bytes([254])*32;none=bytes(32)
 assert bytes.fromhex(d.pop('ORIGIN'))==origin and bytes.fromhex(d.pop('NONE'))==none
 parents=[bytes.fromhex(x)for x in plan['direct_parents']];assert len(set(parents))==3
 def decode_set(x,k):
  assert len(x)>=8 and int.from_bytes(x[:8],'little')==k and len(x)==8+32*k
  v=[x[8+32*i:8+32*(i+1)]for i in range(k)];assert len(set(v))==k
  return set(v)
 non_daa=bytes.fromhex(d.pop('SET_EMPTY'));assert decode_set(non_daa,0)==set()and SHA(non_daa)==plan['expected_empty_non_daa_sha256']
 single=bytes.fromhex(d.pop('SET_SINGLE'));assert decode_set(single,1)=={parents[0]}
 perms=[]
 for i in range(6):
  b=bytes.fromhex(d.pop(f'SET_PERM_{i}'));assert decode_set(b,3)==set(parents);perms.append(b)
 dup=bytes.fromhex(d.pop('DUP_SEQUENCE'))
 assert dup==int(2).to_bytes(8,'little')+parents[0]*2 and d.pop('DUP_DECODE_LEN')=='1' and d.pop('HUGE_COUNT_REFUSE')=='1'
 declared=[bytes.fromhex(x)for x in plan['declared_depth_roots']]
 point=bytes.fromhex(plan['processing_point'])
 wanted={'MODELED_ORIGIN':origin+origin,'NONE':none+none,'DECLARED':b''.join(declared),'DECLARED_SINGLE':origin+declared[1],
 'PROCESSING':point+origin,'NUMERIC_SENTINEL':(3056).to_bytes(32,'little')+origin}
 depth={k:bytes.fromhex(d.pop('DEPTH_'+k))for k in wanted}
 assert depth==wanted and all(len(v)==64 for v in depth.values()) and SHA(depth['MODELED_ORIGIN'])==plan['expected_modeled_origin_depth_sha256']
 assert all(v!=depth['MODELED_ORIGIN']for k,v in depth.items()if k!='MODELED_ORIGIN')
 for k,v in {'SET_PREFIX_REFUSALS':'672','DEPTH_PREFIX_REFUSALS':'384','SET_TRAILING_STRICT_REFUSALS':'8','SET_TRAILING_DEFAULT_ACCEPTS':'8',
 'DEPTH_TRAILING_STRICT_REFUSALS':'6','DEPTH_TRAILING_DEFAULT_ACCEPTS':'6'}.items():assert d.pop(k)==v
 assert not d
 return dict(output_sha256=SHA(raw),actual_set_serializations=8,actual_depth_serializations=6,actual_prefix_refusals=1056,
 strict_trailing_refusals=14,default_trailing_accepts=14,duplicate_set_sequence_dedup=True,huge_count_refused=True,
 exact_empty_set_sha256=SHA(non_daa),exact_modeled_origin_depth_sha256=SHA(depth['MODELED_ORIGIN']),
 original_parent_single_sha256=SHA(single),actual_three_parent_permutation_raw_sha256=sorted({SHA(x)for x in perms}),
 actual_depth_hashes={k:SHA(v)for k,v in depth.items()},source_modeled_processing_context_not_original_stored=True,
 actual_original_set_serializer='hashbrown 0.15.5 Arc<BlockHashSet> serde 1.0.228 bincode 1.3.3',
 actual_original_depth_serializer='exact source-extracted BlockDepthInfo/Hash binary serde',
 actual_physical_03_04_count=0,full_original_node_executed=False,current_admission=False,actual_status=False,actual_write=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('actual_output',type=Path);a=p.parse_args()
 print(json.dumps(verify(a.actual_output.read_bytes(),json.loads((H/'SOURCE-PLAN.json').read_bytes())),sort_keys=True,indent=2))
