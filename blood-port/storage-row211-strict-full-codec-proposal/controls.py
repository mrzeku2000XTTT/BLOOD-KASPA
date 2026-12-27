#!/usr/bin/env python3
"""Independently parse pinned actual original bincode output, build refusal witnesses.
Default emits only hashes/result counts; --future-tests creates an unrun Blood test source.
"""
import argparse,json,hashlib,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('receipt',type=Path);p.add_argument('layout',type=Path);p.add_argument('--future-tests',type=Path);a=p.parse_args()
raw=a.raw.read_bytes();h=lambda x:hashlib.sha256(x).hexdigest()
r=json.loads(a.receipt.read_text());assert h(raw)==r['raw_output_sha']=='32ec486492d4e69d2366be78425b83c0fa240c31f6ddd3abfdc5a27b6430afb6'
layout=json.loads(a.layout.read_text());forms=dict(l.split('=',1)for l in raw.decode().splitlines())
header=bytes.fromhex(forms['HEADER211']);variants=sorted({bytes.fromhex(forms[f'GD_RAW_{i}'])for i in range(24)},key=h)
assert h(header)==r['full_row211_header_sha'] and [h(x)for x in variants]==r['gd_raw_shas']
le=lambda x,n=8:int(x).to_bytes(n,'little')
class Refuse(Exception):pass
def need(x):
 if not x:raise Refuse()
class Cursor:
 def __init__(self,b):self.b=b;self.p=0
 def read(self,n):
  need(0<=n<=len(self.b)-self.p);b=self.b[self.p:self.p+n];self.p+=n;return b
 def num(self,n):return int.from_bytes(self.read(n),'little')
 def ids(self,cap):
  n=self.num(8);need(n<=cap);v=[self.read(32)for _ in range(n)];need(len(v)==len(set(v)));return v
vec=lambda v:le(len(v))+b''.join(v)
def decode_header(b):
 try:
  need(250<=len(b)<=16384);c=Cursor(b);cached=c.read(32);ver=c.num(2);n=c.num(8);need(0<n<=255)
  levels=[];prior=[];prev=0;refs=0
  for _ in range(n):
   end=c.num(1);ps=c.ids(81);need(end>prev and len(ps)>0 and ps!=prior)
   refs+=(end-prev)*len(ps);need(refs<=384);levels.extend([ps]*(end-prev));prev=end;prior=ps
  roots=c.read(96);ts,bi,no,da=struct.unpack('<QIQQ',c.read(28));wb=c.read(24)[::-1].lstrip(b'\0');score=c.num(8);pp=c.read(32);lv=c.num(1);need(c.p==len(b))
  pre=le(ver,2)+le(len(levels))+b''.join(vec(ps)for ps in levels)+roots+struct.pack('<QIQQQ',ts,bi,no,da,score)+le(len(wb))+wb+pp
  need(len(pre)<=16384 and hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==cached)
  return (h(b),h(pre),lv)
 except Refuse:return None
def decode_gd(b):
 try:
  need(88<=len(b)<=16384);c=Cursor(b);compact=c.read(64);sp=compact[32:];blue=c.ids(21);red=c.ids(256);need(bool(blue)and blue[0]==sp and not(set(blue)&set(red)))
  n=c.num(8);need(n<=256);pairs={}
  for _ in range(n):
   key=c.read(32);v=c.num(2);need(v<=20 and key not in pairs);pairs[key]=v
  need(c.p==len(b));norm=b'KBH211G1'+compact+vec(blue)+vec(red)+le(n)+b''.join(k+le(v,2)for k,v in sorted(pairs.items()))
  return h(norm)
 except Refuse:return None
def put(b,at,x):return b[:at]+x+b[at+len(x):]
def flip(b,at):return put(b,at,bytes([b[at]^1]))
hc=Cursor(header);hc.read(34);nr=hc.num(8);runs=[]
for _ in range(nr):
 at=hc.p;cum=hc.num(1);n=hc.num(8);v=hc.read(n*32);runs.append((at,cum,n,v))
roots=hc.p;assert [i[1]for i in runs]==[1,3,4,5,7]
# Locate exact first direct-parent vector and consecutive singleton runs.
first=runs[0][0]+9;second=runs[1][0];third=runs[2][0]
cases_h=[
 ('actual_original_header',header,True,True),
 ('empty',b'',False,False),('trailing',header+b'\0',False,False),
 ('changed_cached_hash',flip(header,0),False,False),
 ('changed_root',flip(header,roots),False,False),
 ('first_cumulative_zero',put(header,runs[0][0],b'\0'),False,False),
 ('nonincreasing_cumulative',put(header,second,bytes([runs[0][1]])),False,False),
 ('adjacent_equal_runs',put(header,third+9,runs[1][3]),False,False),
 ('too_many_runs',put(header,34,le(256)),False,False),
 ('huge_parent_count',put(header,runs[0][0]+1,le(2**64-1)),False,False),
 ('duplicate_direct_parent',put(header,first+32,header[first:first+32]),False,False),
 ('wrong_block_level',put(header,len(header)-1,b'\1'),True,False),
 ('wrong_bits',flip(header,roots+96+8),False,False),
 ('wrong_blue_work',flip(header,roots+96+28),False,False),
]
gd=variants[0];c=Cursor(gd);compact=c.read(64);bl=c.ids(21);rl=c.ids(256);mo=c.p;n=c.num(8);assert n==4 and len(bl)==3 and len(rl)==0
entries=c.p;k=gd[entries:entries+32];v=gd[entries+32:entries+34]
cases_g=[(f'original_map_order_{i}',x,True,True)for i,x in enumerate(variants)]+[
 ('empty',b'',False,False),('trailing',gd+b'\0',False,False),
 ('wrong_selected',flip(gd,32),False,False),
 ('duplicate_blues',put(gd,72+32,gd[72:104]),False,False),
 ('huge_blues_count',put(gd,64,le(2**64-1)),False,False),
 ('huge_sparse_count',put(gd,mo,le(2**64-1)),False,False),
 ('duplicate_sparse_key',put(gd,mo,le(n+1))+k+v,False,False),
 ('oversized_size',put(gd,entries+32,le(21,2)),False,False),
 ('wrong_score',flip(gd,0),True,False),
 ('wrong_work',flip(gd,8),True,False),
 ('wrong_valid_sparse_size',put(gd,entries+32,le((int.from_bytes(v,'little')+1)%20,2)),True,False),
 ('other_sparse_key',put(gd,entries,bytes([0xab])*32),True,False),
]
for j in range(len(header)):need(decode_header(header[:j])is None)
for x in variants:
 for j in range(len(x)):need(decode_gd(x[:j])is None)
def valid_h(x):
 t=decode_header(x);return t is not None and t[0]==layout['predicted_header_layout_sha'] and t[2]==layout['block_level']
def valid_g(x):
 t=decode_gd(x);return t==layout['normalized_ghost_pin']
rows=[]
for group,cs,decode,exact in [('header',cases_h,decode_header,valid_h),('gd',cases_g,decode_gd,valid_g)]:
 for n,b,allow,want in cs:
  need((decode(b)is not None)==allow and exact(b)==want)
  rows.append(dict(group=group,case=n,len=len(b),sha256=h(b),structural_allowed=allow,exact_row211=want))
# Generate future unit tests only at new explicit path. No real capture/
# database artifact published. Input bytes came from derived serializer.
if a.future_tests:
 t=['''namespace kaspa.archive_complete
priv fn f211_test_bytes(a:[u8])->Vec<u8>{
 let v:Vec<u8>=[];for i in 0..a.len()/2 {
  let q=a[2*i];let r=a[2*i+1]
  v.push(((if q<=57{q-48}else{q-87})<<4)|(if r<=57{r-48}else{r-87}))
 };move v
}
''']
 ex_h=layout['predicted_header_layout_sha'];ex_g=layout['normalized_ghost_pin']
 for group,cs in [('header',cases_h),('gd',cases_g)]:
  for i,(n,b,allow,want)in enumerate(cs):
   t.append(f'test "strict original {group} {n}"{{\n let b=f211_test_bytes(b"{b.hex()}")')
   if not allow:t.append(f' assert f211_{"header" if group=="header"else"ghost"}_decode(b).is_none()\n}}')
   elif group=='header':
    t.append(f' let .Some(x)=f211_header_decode(b) else{{assert false;return}}\n assert (eqhex(sha(h211_header_layout(x)),b"{ex_h}")&&x.block_level==0)=={str(want).lower()}\n}}')
   else:t.append(f' let .Some(x)=f211_ghost_decode(b) else{{assert false;return}}\n assert eqhex(sha(h211_normalized_ghost(x)),b"{ex_g}")=={str(want).lower()}\n}}')
 t.append(f'test "strict original header every prefix"{{let b=f211_test_bytes(b"{header.hex()}");for i in 0..b.len(){{assert f211_header_decode(b[0..i]).is_none()}}}}')
 for i,x in enumerate(variants):t.append(f'test "strict original gd prefixes {i}"{{let b=f211_test_bytes(b"{x.hex()}");for j in 0..b.len(){{assert f211_ghost_decode(b[0..j]).is_none()}}}}')
 with a.future_tests.open('x')as f:f.write('\n'.join(t)+'\n')
print(json.dumps(dict(scope='Independent Python controls over ACTUAL original-source bincode reference output; Blood proposal UNCOMPILED',actual_raw_reference_sha=h(raw),controls=len(rows),header_valid_exact=1,gd_actual_valid_orders=len(variants),structural_refused=sum(not z['structural_allowed']for z in rows),structurally_valid_but_wrong_scope=sum(z['structural_allowed']and not z['exact_row211']for z in rows),truncated_header_prefixes=len(header),truncated_gd_prefixes=sum(len(x)for x in variants),rows=rows,compiled_blood=False,executed_blood=False,actual_status=False,actual_write=False,current_admission=False),sort_keys=True,indent=2))
