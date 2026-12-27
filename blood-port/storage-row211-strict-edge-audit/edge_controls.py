#!/usr/bin/env python3
"""Independent bounded parser/rule-shape oracle. Synthetic rehashed headers are test values, never valid admissions."""
from pathlib import Path
import hashlib,itertools,json,sys,struct,argparse
pa=argparse.ArgumentParser();pa.add_argument('raw_reference',type=Path);pa.add_argument('verified_reference',type=Path);pa.add_argument('expected_layout',type=Path);pa.add_argument('--future-fixture-dir',type=Path);args=pa.parse_args()
A,R,L=args.raw_reference,args.verified_reference,args.expected_layout;h=lambda b:hashlib.sha256(b).hexdigest()
fixture_rows=[]
rr=json.loads(R.read_text());l=json.loads(L.read_text())
raw=A.read_bytes();assert h(raw)==rr['raw_output_sha']
d=dict(x.split('=',1)for x in raw.decode().splitlines());hb=bytes.fromhex(d['HEADER211']);gbs=sorted({bytes.fromhex(d[f'GD_RAW_{i}'])for i in range(24)},key=h)
assert len(gbs)==4 and h(hb)==l['predicted_header_layout_sha']
le=lambda n,w=8:int(n).to_bytes(w,'little');vec=lambda v:le(len(v))+b''.join(v)
origin=bytes([254])*32;none=bytes(32)
class Bad(Exception):pass
def need(q):
 if not q:raise Bad()
class Cursor:
 def __init__(self,b):self.b=b;self.p=0
 def read(self,n):
  need(0<=n<=len(self.b)-self.p);v=self.b[self.p:self.p+n];self.p+=n;return v
 def uint(self,n):return int.from_bytes(self.read(n),'little')
 def ids(self,cap):
  n=self.uint(8);need(n<=cap and n<=(len(self.b)-self.p)//32)
  v=[self.read(32)for _ in range(n)];need(len(v)==len(set(v)));return v
def pack_header(ver,runs,suffix):
 return bytes(32)+ver+le(len(runs))+b''.join(le(end,1)+vec(ps)for end,ps in runs)+suffix
def canonical_pre(ver,runs,suffix):
 prev=0;levels=[]
 for end,items in runs:
  need(end>prev and end<=255);levels.extend([items]*(end-prev));prev=end
 roots=suffix[:96];ts,bi,no,daa=struct.unpack('<QIQQ',suffix[96:124]);w=suffix[124:148][::-1].lstrip(b'\0');score=int.from_bytes(suffix[148:156],'little');pr=suffix[156:188]
 need(len(suffix)==189)
 return ver+le(len(levels))+b''.join(vec(ps)for ps in levels)+roots+struct.pack('<QIQQQ',ts,bi,no,daa,score)+le(len(w))+w+pr
def hash_header(pre):return hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()
def canonical_bincode(ver,runs,suf):
 b=pack_header(ver,runs,suf);return hash_header(canonical_pre(ver,runs,suf))+b[32:]
def header_fields(raw):
 c=Cursor(raw);cache=c.read(32);ver=c.read(2);n=c.uint(8);rs=[]
 for _ in range(n):
  k=c.uint(1);ps=c.ids(81);rs.append((k,ps))
 suf=c.read(189);need(c.p==len(raw))
 return cache,ver,rs,suf
def decoder_header(b):
 try:
  need(250<=len(b)<=16384);c=Cursor(b);cache=c.read(32);ver=c.read(2);n=c.uint(8);need(0<n<=255)
  prev=0;refs=0;old=[];rs=[]
  for i in range(n):
   end=c.uint(1);ps=c.ids(81);need(end>prev and bool(ps)and old!=ps and (i>0 or origin not in ps))
   refs+=(end-prev)*len(ps);need(refs<=384)
   rs.append((end,ps));prev=end;old=ps
  suf=c.read(189);need(c.p==len(b))
  w=suf[124:148][::-1].lstrip(b'\0');exact_size=182+8*prev+32*refs+len(w);need(exact_size<=16384)
  pre=canonical_pre(ver,rs,suf);need(len(pre)==exact_size and hash_header(pre)==cache)
  need(pack_header(ver,rs,suf)[32:]==b[32:])
  return (h(b),h(pre),suf[-1])
 except Bad:return None
def unpack_gd(b):
 c=Cursor(b);comp=c.read(64);bl=c.ids(1000);rd=c.ids(1000);n=c.uint(8)
 m=[(c.read(32),c.uint(2))for _ in range(n)];need(c.p==len(b));return comp,bl,rd,m
def mk_gd(comp,bl,rd,pairs):
 return comp+vec(bl)+vec(rd)+le(len(pairs))+b''.join(k+le(v,2)for k,v in pairs)
def decoder_gd(b):
 try:
  need(88<=len(b)<=16384);c=Cursor(b);comp=c.read(64);score=int.from_bytes(comp[:8],'little');sp=comp[32:]
  blue=c.ids(21);red=c.ids(64);need(bool(blue)and blue[0]==sp and len(blue)+len(red)<=64 and score>=len(blue) and not(set(blue)&set(red)))
  n=c.uint(8);need(n<=1+(len(blue)-1)*21 and n==(len(b)-c.p)//34 and (len(b)-c.p)%34==0)
  m={}
  for _ in range(n):
   k=c.read(32);v=c.uint(2);need(v<=20 and k not in m);m[k]=v
  need(c.p==len(b)and set(blue)<=set(m)and not(set(red)&set(m)))
  return h(b'KBH211G1'+comp+vec(blue)+vec(red)+le(n)+b''.join(k+le(v,2)for k,v in sorted(m.items())))
 except Bad:return None
cache,ver,runs,suf=header_fields(hb);orig_pre=canonical_pre(ver,runs,suf);assert hash_header(orig_pre)==cache
def put(b,at,x):return b[:at]+x+b[at+len(x):]
def synrs(r):return canonical_bincode(ver,r,suf)
# Same canonical hash, different physical noncanonical compression. Split
# original consecutive identical levels [2,3] into separate runs.
split=runs[:1]+[(2,runs[1][1]),runs[1]]+runs[2:]
b_split=synthetic_split=synrs(split)
assert canonical_pre(ver,split,suf)==orig_pre and b_split[:32]==hb[:32] and b_split!=hb
pb=runs[0][1];rot=[pb[1],pb[0],*pb[2:]]
different_order=[(runs[0][0],rot)]+runs[1:]
origin_ps=[origin,*pb[1:]]
none_ps=[none,*pb[1:]]
# A change only to serialized level is invisible to canonical hashing.
assert canonical_pre(ver,runs,suf[:-1]+b'\xff')==orig_pre
hcs=[
 ('actual_header',hb,True,True),
 ('split_identical_run_same_cached_hash',b_split,False,False),
 ('last_level_1_same_cached_hash',hb[:-1]+b'\1',True,False),
 ('last_level_255_same_cached_hash',hb[:-1]+b'\xff',True,False),
 ('different_direct_parent_order_rehashed',synrs(different_order),True,False),
 ('origin_direct_rehashed',synrs([(runs[0][0],origin_ps)]+runs[1:]),False,False),
 ('none_direct_rehashed',synrs([(runs[0][0],none_ps)]+runs[1:]),True,False),
 ('root_changed_rehashed',canonical_bincode(ver,runs,bytes([suf[0]^1])+suf[1:]),True,False),
 ('zero_work_rehashed',canonical_bincode(ver,runs,put(suf,124,bytes(24))),True,False),
 ('u192_high_bit_rehashed',canonical_bincode(ver,runs,put(suf,124,bytes(23)+b'\x80')),True,False),
 ('expanded_levels255',synrs([(255,[pb[0]])]),True,False),
 ('expanded_references384',synrs([(128,pb)]),True,False),
 ('expanded_references385_profile_cap',synrs([(128,pb),(129,[pb[0]])]),False,False),
 ('adjacent_same_set_different_order',synrs([(1,[pb[0],pb[1]]),(2,[pb[1],pb[0]])]),True,False),
 ('zero_direct_parents_rehashed',synrs([(1,[])]),False,False),
 ('zero_run_count',cache+ver+le(0)+suf,False,False),
 ('run_count256',put(hb,34,le(256)),False,False),
]
comp,b,r,m=unpack_gd(gbs[0]);assert len(b)==3 and len(r)==0 and len(m)==4
existing={k for k,v in m}
# Full-ID uniqueness, including keys that deliberately collide in original
# BlockHasher (it retains only last 8 bytes).
tail=b[0][-8:];same_tail=bytes([0x5a])*24+tail;assert same_tail not in existing
def syn(n):return hashlib.sha256(b"row211-synthetic-structural-only"+le(n)).digest()
olds=[(syn(i),i%21)for i in range(500)];assert not existing&{k for k,v in olds}
# Original shape at most 64 total mergeset, K20; at most 1+21*(blue-1) sparse.
# 21-blue map count421 is a structural upper bound, not a claim any graph realizes it.
b21=b+[syn(600+i)for i in range(18)];assert len(b21)==21
m421=[(k,0)for k in b21]+olds[:400];assert len(m421)==421
r61=[syn(800+i)for i in range(61)]
gcs=[]
actual=set(gbs)
for i,order in enumerate(itertools.permutations(m)):
 x=mk_gd(comp,b,r,order)
 gcs.append((f'{"actual" if x in actual else "synthetic"}_valid_map_order_{i}',x,True,True))
idx=next(i for i,(k,v) in enumerate(m)if k==b[0]);m_no_selected=[x for i,x in enumerate(m)if i!=idx]
oldkey=next(k for k,v in m if k not in b)
gcs.extend([
 ('same_blockhasher_tail_different_id',mk_gd(comp,b,r,m+[(same_tail,1)]),True,False),
 ('nonadjacent_duplicate_identical',mk_gd(comp,b,r,m+[m[0]]),False,False),
 ('nonadjacent_duplicate_conflicting',mk_gd(comp,b,r,m+[(m[0][0],(m[0][1]+1)%21)]),False,False),
 ('missing_selected_sparse_entry',mk_gd(comp,b,r,m_no_selected),False,False),
 ('empty_sparse',mk_gd(comp,b,r,[]),False,False),
 ('red_in_sparse',mk_gd(comp,b,[oldkey],m),False,False),
 ('size_zero',mk_gd(comp,b,r,[(k,0 if i==idx else v)for i,(k,v)in enumerate(m)]),True,False),
 ('size_exact_K20',mk_gd(comp,b,r,[(k,20 if i==idx else v)for i,(k,v)in enumerate(m)]),True,False),
 ('size_K_plus1',mk_gd(comp,b,r,[(k,21 if i==idx else v)for i,(k,v)in enumerate(m)]),False,False),
 ('size_u16_MAX',mk_gd(comp,b,r,[(k,65535 if i==idx else v)for i,(k,v)in enumerate(m)]),False,False),
 ('sparse_count43_for_three_blues',mk_gd(comp,b,r,m+olds[:39]),True,False),
 ('sparse_count44_exceeds_ordinary_bound',mk_gd(comp,b,r,m+olds[:40]),False,False),
 ('sparse_count421_for_21_blues',mk_gd(comp,b21,r,m421),True,False),
 ('sparse_count422_for_21_blues',mk_gd(comp,b21,r,m421+[olds[400]]),False,False),
 ('mergeset_total64_including_selected',mk_gd(comp,b,r61,m),True,False),
 ('mergeset_total65_including_selected',mk_gd(comp,b,r61+[syn(900)],m),False,False),
 ('blue_order_changed_after_selected',mk_gd(comp,[b[0],b[2],b[1]],r,m),True,False),
 ('score_below_blue_count',mk_gd(put(comp,0,le(2)),b,r,m),False,False),
 ('score_changed',mk_gd(put(comp,0,le(208)),b,r,m),True,False),
 ('trailing_byte',gbs[0]+b'\0',False,False),
 ('truncated_map_last_byte',gbs[0][:-1],False,False),
])
rows=[]
for group,cases,decode in [('header',hcs,decoder_header),('ghost',gcs,decoder_gd)]:
 for name,x,want_shape,want_exact in cases:
  got=decode(x);shape=got is not None
  exact=shape and ((got[0]==l['predicted_header_layout_sha'] and got[2]==0)if group=='header'else got==l['normalized_ghost_pin'])
  assert (shape,exact)==(want_shape,want_exact),(group,name,shape,exact)
  z=dict(group=group,case=name,value_sha=h(x),length=len(x),structural_profile_shape=shape,exact_sealed_scope=exact,origin='actual original emitted bytes' if x==hb or x in actual else 'synthetic parser control')
  rows.append(z);fixture_rows.append((z,x))
# Optional future local test fixture generation only into a NEW directory.
# Source-only audit invocation omits this; no private capture or DB bytes.
if args.future_fixture_dir:
 fd=args.future_fixture_dir;fd.mkdir(mode=0o700)
 for i,(z,x)in enumerate(fixture_rows):
  z=z.copy();base=f'{i:02d}-{z["group"]}-{z["case"]}.bin';(fd/base).write_bytes(x)
  z['file']=base;fixture_rows[i]=(z,x)
 (fd/'CASES.json').write_text(json.dumps([z for z,x in fixture_rows],sort_keys=True,indent=2)+'\n')
print(json.dumps(dict(scope='Independent Python shape/control oracle over actual original serializer reference and synthetic rehashed layout controls; corrective Blood source proposed only',actual_raw_reference_sha=h(raw),actual_header_exact=1,actual_raw_gd_orders=4,legal_map_raw_orders_tested=24,synthetic_legal_map_orders=20,total_controls=len(rows),profile_shape_refused=sum(not x['structural_profile_shape']for x in rows),shape_valid_but_wrong_scope=sum(x['structural_profile_shape']and not x['exact_sealed_scope']for x in rows),exact_scope=sum(x['exact_sealed_scope']for x in rows),same_hash_noncanonical_rle_split_refused=True,scope_caps=dict(parent_refs=384,max_levels=255,max_block_parents=81,ghostdag_k=20,mergeset_limit=64,ordinary_sparse_upper_bound=421),rows=rows,compiled_blood=False,executed_blood=False,actual_status=False,actual_write=False,current_admission=False),sort_keys=True,indent=2))
