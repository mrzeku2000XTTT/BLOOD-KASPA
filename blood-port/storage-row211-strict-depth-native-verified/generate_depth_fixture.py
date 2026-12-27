"""Source-only independent strict 03/04 fixture planner; no DB, compiler, or original raw file.
Reconstruct actual emitted exact bytes from known original byte shapes + retained actual digest roster;
do not mislabel synthetic extras as actual originals."""
import argparse,hashlib,itertools,json
from pathlib import Path
H=Path(__file__).resolve().parent
SHA=lambda x:hashlib.sha256(x).hexdigest()
def read(p,z=None):
 assert p.is_file()and not p.is_symlink(),p
 x=p.read_bytes()
 if z is not None:assert SHA(x)==z,p
 return x
def le(n,w=8):return int(n).to_bytes(w,'little')
def plan(ref,bp,old):
 for p,z in [(ref,'933892251d646f0cb45662f7d4f39af0339b81986c3b3281ba8767ac92c4d21a'),(bp,'be0797141fec78930d4a4ce60f046352bf9d667bff6b0951cbc91b91252bc204'),(old,'aa699aad2b7f9db494ee5dcd2b349a72922f592b241a199dc6340e71cd522fe5')]:
  for l in read(p/'PACKAGE-SHA256.txt',z).decode().splitlines():
   h,n=l.split('  ',1);read(p/n,h)
 r=json.loads(read(ref/'VERIFICATION.json','b60b3c964f44b036b3fe5852acc483452b93e1802b169cb9bca1eb12a4717a0d'))
 x=json.loads(read(ref/'RESULT-COMPARISON.json','15adad7fae7f615504d4d0afc77f4546d538234d7cd5b04c4cec0402734c3fed'))
 q=json.loads(read(bp/'SOURCE-PLAN.json','301c72f0653837887917f6444ac27e823aef3a799c44a2ddf001457c8b0b2cb6'))
 prev=json.loads(read(old/'VERIFICATION.json','5c7d6029d3c475d66cb72b4ae20901fa86ca7a22c2c73bf74515b970bf0acee1'))
 assert r['actual_original_serializer_executed']and r['actual_raw_outputs_byte_identical']and r['actual_physical_03_04_count']==0
 assert x['all_match_previous_blood_expected']and not x['actual_write']and not x['actual_status']and not x['current_admission']
 assert prev['supplied_layout_verified']and prev['actual_native_receipt']['modeled_03_04_only']and not prev['actual_physical_full_records']
 a,b=r['actual_runtime_receipts'];assert a==b and a['duplicate_set_sequence_dedup']
 assert x['processing_point']==q['processing_point']!=x['declared_point']==q['declared_point'] and x['row211']==q['row211']
 p=[bytes.fromhex(h)for h in q['direct_parents']];assert len(set(p))==3
 ori=bytes([254])*32;none=bytes(32);point=bytes.fromhex(q['processing_point']);dr,df=map(bytes.fromhex,q['declared_depth_roots'])
 def rawset(xs):return le(len(xs))+b''.join(xs)
 empty=rawset([]);depth=ori+ori
 assert SHA(empty)==a['exact_empty_set_sha256']==x['actual_original_hashbrown_03_empty_sha256']
 assert SHA(depth)==a['exact_modeled_origin_depth_sha256']==x['actual_original_modeled_04_origin_origin_sha256']
 ps=[rawset(v)for v in itertools.permutations(p)]
 assert sorted(map(SHA,ps))==a['actual_three_parent_permutation_raw_sha256']and len(set(ps))==6
 single=rawset(p[:1]);assert SHA(single)==a['original_parent_single_sha256']
 refs={'MODELED_ORIGIN':depth,'NONE':none+none,'DECLARED':dr+df,'DECLARED_SINGLE':ori+df,'PROCESSING':point+ori,'NUMERIC_SENTINEL':le(3056,32)+ori}
 assert {k:SHA(v)for k,v in refs.items()}==a['actual_depth_hashes']
 # Original profile diagnostic bound, not general original storage trait cap.
 # The exact current row211 sealed expected set is empty; even a structurally
 # valid nonempty set has no scope/admission authority.
 def strict03(raw):
  if len(raw)<8:return None
  n=int.from_bytes(raw[:8],'little')
  if n>64 or len(raw)!=8+32*n:return None
  ids=[raw[8+32*i:8+32*(i+1)]for i in range(n)]
  if len(set(ids))!=n:return None
  return sorted(ids)
 def strict04(raw):
  return (raw[:32],raw[32:])if len(raw)==64 else None
 def normalized(ids):return SHA(b'KBN211S1'+le(len(ids))+b''.join(ids))
 cases=[]
 def add(g,name,raw,origin=False):
  d=(strict03 if g==3 else strict04)(raw);shape=d is not None
  exact=raw==(empty if g==3 else depth)
  cases.append(dict(group=g,name=name,raw=raw,origin=int(origin),shape=int(shape),exact=int(exact),norm=normalized(d)if g==3 and shape else SHA(raw)if shape else '00'*32))
 add(3,'actual_empty',empty,True);add(3,'actual_single',single,True)
 for i,raw in enumerate(ps):add(3,f'actual_perm_{i}',raw,True)
 for k,raw in refs.items():add(4,'actual_'+k.lower(),raw,True)
 # Diagnostic synthetic structure controls; no original "valid" state claim.
 distinct=[i.to_bytes(32,'little')for i in range(1,66)]
 assert len(set(distinct))==65 and len({v[-8:]for v in distinct})==1 # FULL keys distinct, all BlockHasher tails collide
 for name,raw in [
 ('empty_bytes',b''),('short_count',empty[:7]),('zero_trailing',empty+b'\0'),('zero_hidden_id',empty+p[0]),
 ('huge_count',le(2**64-1)),('declared_two_one_id',le(2)+p[0]),('declared_one_two_ids',le(1)+p[0]+p[1]),
 ('actual_duplicate_sequence_shape_dedup_original',rawset([p[0],p[0]])),('duplicate_after_distinct',rawset([p[0],p[1],p[0]])),
 ('single_trailing',single+b'\0'),('nonempty_truncated',single[:-1]),('diagnostic_overcap_65',rawset(distinct)),
 ('diagnostic_bound64_distinct_same_tail',rawset(distinct[:64])),('same_tail_two_forward',rawset(distinct[:2])),
 ('same_tail_two_reverse',rawset(list(reversed(distinct[:2])))),('origin_set',rawset([ori])),('none_set',rawset([none]))]:add(3,name,raw)
 for name,raw in [('missing_depth',b''),('one_hash',depth[:32]),('short_depth',depth[:-1]),('trailing_depth',depth+b'\0'),
 ('swapped_declared_roots',df+dr),('none_then_origin',none+ori),('origin_then_none',ori+none),('declared_then_origin',dr+ori),('processing_then_none',point+none)]:add(4,name,raw)
 nr=sum(c['group']==3 for c in cases);dd=len(cases)-nr
 shape_ref=sum(not c['shape']for c in cases);scope_ref=sum(c['shape']and not c['exact']for c in cases)
 exact=sum(c['exact']for c in cases);orig=sum(c['origin']for c in cases)
 synth_shape=sum(not c['origin']and c['shape']for c in cases)
 spl=sum(len(c['raw'])for c in cases if c['group']==3 and c['origin']);dpl=sum(len(c['raw'])for c in cases if c['group']==4 and c['origin'])
 assert orig==14 and (spl,dpl)==(672,384) and exact==2
 for c in cases:
  if c['origin']:
   fn=strict03 if c['group']==3 else strict04
   assert all(fn(c['raw'][:i])is None for i in range(len(c['raw'])))
 np=normalized(sorted(p));assert all(c['norm']==np for c in cases if c['name'].startswith('actual_perm_'))
 counts=[len(cases),nr,dd,shape_ref,scope_ref,exact,orig,synth_shape,spl,dpl]
 blob=b'KBD211W2'+le(len(cases),2)
 rows=[]
 for i,c in enumerate(cases):
  # group, shape, exact modeled scope, actual-original emission flag,
  # original value/variant ordinal, exact norm pin, raw length and bytes.
  blob+=bytes([c['group'],c['shape'],c['exact'],c['origin']])+le(i,2)+bytes.fromhex(c['norm'])+le(len(c['raw']),4)+c['raw']
  rows.append({k:v for k,v in c.items()if k!='raw'}|dict(ordinal=i,bytes=len(c['raw']),raw_sha=SHA(c['raw'])))
 assert len(blob)<16384
 # Digest bound to previously actual cross pin and *prior actual supplied
 # full layout read pin*, new independent original reference receipt, source model.
 pins={}
 for rev,cross in prev['exact_layout_read_pins_checked_by_native_harness'].items():
  k=b'KBD211X2'+bytes.fromhex(cross+SHA(blob)+'15adad7fae7f615504d4d0afc77f4546d538234d7cd5b04c4cec0402734c3fed'+a['exact_empty_set_sha256']+a['exact_modeled_origin_depth_sha256']+np)+b''.join(le(i)for i in counts)
  pins[rev]=SHA(k)
 # Exact actual original outer output hash is not reconstructed as a file.
 return dict(scope='source-only strict03/04 fixture generated from actual original output digest roster plus synthetic controls, distinct from stored rows',fixture_sha=SHA(blob),bytes=len(blob),counts=counts,
 expected_strict_depth_read_pins=pins,actual_reference_comparison_sha='15adad7fae7f615504d4d0afc77f4546d538234d7cd5b04c4cec0402734c3fed',
 prior_blood_full_layout_actual_receipt_sha=prev['actual_native_receipt_sha256'],expected_unordered_set_norm=np,actual_original_set_digests=sorted([SHA(empty),SHA(single),*map(SHA,ps)]),
 actual_original_depth_digests=sorted(map(SHA,refs.values())),source_modeled_processing_point=q['processing_point'],source_declared_point=q['declared_point'],
 row211=q['row211'],original_reference_output_sha=x['actual_original_raw_output_sha256'],modeled_only=True,actual_physical_present=False,actual_status=False,actual_write=False,current_admission=False,
 source_only=True,new_blood_compiled=False,new_native_tested=False,rows=rows),blob
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('original_reference_result',type=Path);p.add_argument('original_reference_plan',type=Path);p.add_argument('prior_native_layout',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 r,b=plan(a.original_reference_result.resolve(),a.original_reference_plan.resolve(),a.prior_native_layout.resolve())
 if a.out:
  with a.out.open('xb')as f:f.write(b)
 print(json.dumps(r,sort_keys=True,indent=2))
