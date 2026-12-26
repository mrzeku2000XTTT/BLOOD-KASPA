#!/usr/bin/env python3
"""Independent small pure cache policy oracle; controlled random draws only."""
from pathlib import Path
import hashlib,json,argparse
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();MAX=(1<<64)-1;le=lambda n:int(n).to_bytes(8,'little')
# m, budget, max, min, size unit, downscale, deterministic noise draws
BUILD=[
 (0,200_000_000,2000,0,661*56,0,[0]),(0,20_000_000,2000,0,661*56,0,[15]),(0,1000,17,4,56,1,[6]),(0,10,3,7,56,0,[4]),(0,0,3,0,56,0,[]),
 (0,MAX,100,2,0,64,[7]),(0,MAX,100,0,0,64,[]),
 (1,3000,MAX,2,0,0,[15,14]),(1,0,MAX,4,0,0,[9]),(1,512,MAX,0,0,2,[3]),
 (2,1000,100,3,56,0,[15,1]),(2,MAX,8,0,0,0,[9]),(2,100,MAX,4,56,1,[5]),(2,0,MAX,0,56,0,[]),
 (0,MAX,2000,0,0,0,[15]),(0,MAX,1,0,0,3,[])
]
WINDOW=[(0.1,2000,661,27,[0,0]),(0.1,2000,661,27,[15,15]),(0.25,2000,661,27,[7,12]),(1.0,2000,661,27,[0,0]),(10.0,2000,661,27,[15,15]),(0.1,4,661,27,[0,1]),(1.0,2000,32,27,[3,7]),(0.1,0,661,27,[]),(0.11,2000,661,27,[2,8])]
# op Insert0 Update1 Remove2 Clear3
STATES=[
 (0,3,0,[(0,1,9,[]),(0,2,8,[]),(0,3,7,[]),(0,2,99,[0]),(0,4,6,[]),(0,4,5,[2]),(1,2,55,[]),(1,9,2,[]),(2,2,0,[]),(2,99,0,[]),(3,0,0,[])]),
 (2,10,2,[(0,1,7,[]),(0,2,6,[]),(0,3,5,[0]),(0,4,20,[2]),(1,2,1,[]),(0,5,9,[1]),(0,2,70,[0]),(1,5,100,[]),(2,5,0,[]),(3,0,0,[])]),
 (1,10,0,[(0,1,100,[0]),(0,2,3,[]),(0,3,3,[]),(0,4,8,[0,0]),(1,4,20,[0]),(0,7,5,[]),(0,7,4,[]),(2,7,0,[])]),
 (0,0,0,[(0,3,99,[]),(1,3,1,[]),(2,3,0,[]),(3,0,0,[])]),
 (1,0,4,[(0,1,100,[]),(1,1,2,[]),(2,1,0,[])])
]
def draw(t,n,r):
 q=t[len(r)];assert 0<=q<n,(t,n,r);r.append(n);return q
def noise(x,m,t,r):return x+draw(t,16,r)*m if x else 0
def build(c):
 mode,b,m,mi,u,l,t=c;rs=[]
 b=(b>>l)if b!=MAX else MAX;m=(m>>l)if m!=MAX else MAX
 if mode==1:
  z=noise(b,512,t,rs);p=noise(mi,1,t,rs)
 else:
  x=m if b==MAX else min(m,b//u)
  if mode==0:z=noise(max(x,mi),1,t,rs);p=0
  else:z=noise(x,1,t,rs);p=noise(mi,1,t,rs)
 return [mode,z,p],rs
def win(x):
 scale,p,d,q,t=x;b=int(200_000_000*scale);a,ar=build((0,b,p,0,d*56,0,t));z,zr=build((0,b,p,0,q*56,0,t[len(ar):]));return [b,56,d*56,q*56],a,z,ar+zr
def simulate(c):
 mode,m,mi,ops=c;slots=[];tracked=0;out=[]
 for op,key,w,t in ops:
  ev=[];rs=[];removed=MAX
  def idx(q):return next((j for j,(k,z)in enumerate(slots)if k==q),None)
  def pop(j):
   nonlocal tracked
   a=slots[j];slots[j]=slots[-1];slots.pop()
   if mode!=0:tracked-=a[1]
   return a
  def trim():
   while tracked>m and len(slots)>mi:ev.append(pop(draw(t,len(slots),rs))[0])
  if m:
   if op==0:
    if mode==0 and len(slots)==m:ev.append(pop(draw(t,len(slots),rs))[0])
    j=idx(key)
    if mode!=0:tracked+=w
    if j is None:slots.append((key,w))
    else:
     if mode!=0:tracked-=slots[j][1]
     slots[j]=(key,w)
    if mode!=0:trim()
   elif op==1:
    j=idx(key)
    if j is not None:
     if mode!=0:tracked=tracked-slots[j][1]+w
     slots[j]=(key,w)
     if mode!=0:trim()
   elif op==2:
    j=idx(key)
    if j is not None:removed=pop(j)[0]
   else:slots=[];tracked=0
  assert len(rs)<=len(t)
  out.append(dict(keys=[k for k,z in slots],weights=[z for k,z in slots],tracked=tracked,evicted=ev,removed=removed,ranges=rs))
 return out
def data():
 # original reference input text and independently predicted output.
 text=['KBMCREF1',str(len(BUILD))];out=b'KBMCOUT1'+le(len(BUILD));report={}
 L=lambda a:le(len(a))+b''.join(map(le,a));nums=lambda a:' '.join(map(str,[len(a),*a]));V=lambda a:b''.join(map(le,a))
 for c in BUILD:
  text.append(' '.join(map(str,c[:-1]))+' '+nums(c[-1]));p,r=build(c);out+=V(p)+le(len(r))+L(r)
 text.append(str(len(WINDOW)));out+=le(len(WINDOW))
 for c in WINDOW:
  text.append(' '.join(map(str,c[:-1]))+' '+nums(c[-1]));x,p,z,r=win(c);out+=V(x+p+z)+le(len(r))+L(r)
 text.append(str(len(STATES)));out+=le(len(STATES))
 for c in STATES:
  m,a,b,ops=c;results=simulate(c);text.append(f'{m} {a} {b} {len(ops)}');out+=le(len(ops))
  for (op,k,w,t),r in zip(ops,results):
   text.append(f'{op} {k} {w} '+nums(t));out+=L(r['keys'])+L(r['weights'])+le(r['tracked'])+L(r['evicted'])+le(r['removed'])+le(len(r['ranges']))+L(r['ranges'])
 return ('\n'.join(text)+'\n').encode(),out
def gold():
 mode=['.Count','.Bytes','.Units'];act=['.Insert','.Update','.Remove','.Clear'];s=['namespace kaspa.window_policy']
 opt=lambda n:'.None'if n==MAX else f'.Some({n})'
 for k in range(0,len(BUILD),4):
  s.append(f'test "original builder group {k}"{{')
  for i,c in enumerate(BUILD[k:k+4],k):
   m,b,ma,mi,u,l,t=c;p,r=build(c)
   s.append(f' let b{i}=Builder{{budget:{opt(b)},max_items:{opt(ma)},unit_bytes:{".None"if u==0 else f".Some({u})"},min_items:{mi},mode:{mode[m]}}}')
   s.append(f' let .Ok(g{i})=build(downscale(b{i},{l}),{t})else{{assert false;return}}')
   s.append(f' assert g{i}.policy.mode=={mode[p[0]]}&&g{i}.policy.max_size=={p[1]}&&g{i}.policy.min_items=={p[2]}&&g{i}.consumed=={len(r)}&&g{i}.draw_ranges=={r}')
  s.append('}')
 for k in range(0,len(WINDOW),4):
  s.append(f'test "original window budget group {k}"{{')
  for i,c in enumerate(WINDOW[k:k+4],k):
   scale,p,d,q,t=c;x,a,b,r=win(c);s.append(f' let .Ok(w{i})=window_budget({scale},{p},{d},{q},{t})else{{assert false;return}}')
   s.append(f' assert w{i}.budget_per_bank=={x[0]}&&w{i}.sortable_block_bytes==56&&w{i}.daa_unit_bytes=={x[2]}&&w{i}.pmt_unit_bytes=={x[3]}&&w{i}.daa.max_size=={a[1]}&&w{i}.pmt.max_size=={b[1]}&&w{i}.consumed=={len(r)}&&w{i}.ranges=={r}')
  s.append('}')
 for i,c in enumerate(STATES):
  m,ma,mi,ops=c;s.append(f'test "original cache operation sequence {i}"{{')
  s.append(f' let .Ok(st)=empty(Policy{{mode:{mode[m]},max_size:{ma},min_items:{mi}}})else{{assert false;return}}')
  for j,((op,k,w,t),r) in enumerate(zip(ops,simulate(c))):
   s.append(f' let .Ok(x{j})=transition(st,{act[op]},{k},{w},{t})else{{assert false;return}}')
   s.append(f' let z{j}=transition_report(x{j});assert z{j}.keys=={r["keys"]}&&z{j}.weights=={r["weights"]}&&z{j}.tracked_size=={r["tracked"]}&&z{j}.evicted=={r["evicted"]}&&z{j}.removed=={opt(r["removed"])}&&z{j}.ranges=={r["ranges"]}&&z{j}.consumed=={len(r["ranges"])}')
   s.append(f' st=next_state(x{j})')
  s.append('}')
 return '\n'.join(s)+'\n'
def generate(d,write):
 d.mkdir(parents=True,exist_ok=True);t,b=data();(d/'input.txt').write_bytes(t);(d/'expected.bin').write_bytes(b)
 r=dict(builder_cases=len(BUILD),window_budget_cases=len(WINDOW),sequences=len(STATES),operations=sum(len(c[3])for c in STATES),input_sha256=sha(t),output_sha256=sha(b),window_results=[dict(scale=c[0],preferred=c[1],difficulty=c[2],pmt=c[3],result=win(c))for c in WINDOW],count_replacement_underfill='original Count removes random current slot before replacement',scope='pure policy arithmetic, deterministic draws and mock memory weight inputs; no consensus state')
 z=json.dumps(r,sort_keys=True,indent=2)+'\n';g=gold()
 if write:(H/'FIXTURES.json').write_text(z);(H/'gold.blood').write_text(g)
 else:assert z==(H/'FIXTURES.json').read_text() and g==(H/'gold.blood').read_text()
 print('policy oracle',r['builder_cases'],r['window_budget_cases'],r['operations'],r['output_sha256'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();generate(x.stage,x.write)
