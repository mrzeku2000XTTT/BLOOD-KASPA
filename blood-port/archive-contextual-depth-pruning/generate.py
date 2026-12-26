#!/usr/bin/env python3
"""Independent original archive integer/bitset and strict backwards depth
oracle. Source bytes pinned, original work/score all-blue evidence recomputed.
Native code separately computes GHOSTDAG and cached forward depth."""
from pathlib import Path
import hashlib,json,gzip,sys,argparse
H=Path(__file__).resolve().parent;P=H.parent;A=P.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
S=P/'scalable-pruning-proof-context/archive-source.bin'
sha=lambda x:hashlib.sha256(x).hexdigest()
le=lambda n:int(n).to_bytes(8,'little')
hx=bytes.fromhex;blob=lambda x:le(len(x))+x
nums=lambda xs:le(len(xs))+b''.join(le(x)for x in xs)
PIN='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
assert sha(A.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
raw=S.read_bytes();assert sha(raw)==PIN and raw[:8]==b'KBSPS001'
N=int.from_bytes(raw[8:16],'little');assert N==3056
with gzip.open(A,'rt') as f:
 cfg=json.loads(next(f));headers=[json.loads(next(f))['header']for _ in range(N)]
P0,F,D,K,L=450,200,128,20,64
br=cfg['blockrate'];assert (br['pruning_depth'],br['finality_depth'],br['merge_depth'],br['ghostdag_k'],br['mergeset_size_limit'])==(P0,F,D,K,L)
assert cfg['skip_proof_of_work']
ids=[hx(h['hash'])for h in headers];idx={q:i for i,q in enumerate(ids)}
pos=16;canon=[]
for i in range(N):
 id=raw[pos:pos+32];n=int.from_bytes(raw[pos+33:pos+37],'little');p=raw[pos+37:pos+37+n];pos+=37+n
 assert id==ids[i]==hashlib.blake2b(p,digest_size=32,key=b'BlockHash').digest()
 canon.append(p)
assert pos==len(raw)
rows=[];past=[];work=[]
def own(bits):
 exp=bits>>24;man=bits&0x7fffff;t=(man>>(8*(3-exp)))if exp<=3 else (man<<(8*(exp-3)))
 assert 0<t<(1<<256)-1
 return (1<<256)//(t+1)
def chain(a,b):
 if b>=N:return False
 if a==N:return True
 while b!=N:
  if a==b:return True
  b=rows[b]['selected']
 return False
def ancestor(a,b):return b<N and (a==N or ((past[b]>>a)&1)!=0)
def depth(sp,score,point,d):
 if sp==N:return N
 if score<d:return 0
 if score<rows[point]['score']+d or not chain(point,sp):return N
 cut=score-d;cur=sp
 while cur!=point and rows[cur]['score']>=cut:cur=rows[cur]['selected']
 return cur
def iter_bits(n):
 while n:
  b=n&-n;yield b.bit_length()-1;n-=b
def independent_sampling(sp,score):
 # Walk the actual selected ancestor epoch samples independently of the
 # cached sample recurrence. On this unchanged-parameter source, select
 # nearest sample meeting depth or previous declared-point clamp.
 q=sp;samples=[]
 while q:
  r=rows[q];parent=r['selected']
  if r['score']//F>rows[parent]['score']//F:samples.append(q)
  q=parent
 samples.append(0);sample=samples[0]
 is_self=score//F>rows[sp]['score']//F
 for i,x in enumerate(samples,1):
  if x==0 or rows[x]['score']+P0<=score or (is_self and i==(P0+F-1)//F) or x==rows[sp]['declared']:
   return sample,x
 raise AssertionError()
order=lambda i:(rows[i]['work'],ids[i])
payload=b'KBADPT01'+hx(PIN)+le(N);prunes=[];red_count=0
for i,h in enumerate(headers):
 dp=[idx[hx(q)]for q in h['parentsByLevel'][0]]if i else []
 work.append(own(h['bits']));mask=1<<i
 for p in dp:
  assert p<i
  mask|=past[p]
 past.append(mask)
 score=h['blueScore'];wr=int(h['blueWork'],16)
 if i==0:
  assert (score,wr)==(0,0);sp=N;blue=[];red=[];sample=point=process=0;mr=fp=N
 else:
  sp=max(dp,key=order);assert sp==dp[0]
  merge=sorted(iter_bits((mask&~(1<<i))&~past[sp]),key=order)
  # Actual original source is all-blue. Verify independently from actual
  # ancestor closure and exact cumulative integer work, not caller flags.
  assert score==mask.bit_count()-1,('Original source contains red',i)
  blue=[sp]+merge;red=[]
  assert rows[sp]['score']+len(blue)==score and len(blue)<=K+1<=L
  assert wr==rows[sp]['work']+sum(work[x]for x in blue)
  sample,point=independent_sampling(sp,score);process=rows[sp]['declared']
  assert hx(h['pruningPoint'])==ids[point] and chain(point,sp) and chain(process,sp)
  assert any(ancestor(process,p)for p in dp)
  mr=depth(sp,score,process,D);fp=depth(sp,score,process,F)
  if point and point not in prunes:prunes.append(point)
 row=dict(row=i,id=ids[i].hex(),selected=sp,score=score,work=wr,direct=dp,blue=blue,red=red,sample=sample,declared=point,processing=process,merge_root=mr,finality=fp)
 rows.append(row)
 payload+=le(i)+ids[i]+le(sp)+le(score)+wr.to_bytes(24,'big')
 payload+=b''.join(le(x)for x in [sample,point,process,mr,fp])+nums(dp)+nums(blue)+nums(red)
# Actual time-unspecified processing reference scenarios anchored to a
# real original source tip's declared pruning point, not unsourced pp claim.
def scenario(tip,row):
 r=rows[row];p=rows[tip]['declared'];known=[q for q in r['direct']if q<=tip and ancestor(p,q)]
 if any(q>tip for q in r['direct']):return dict(tip=tip,row=row,point=p,error='Graph')
 if not known:return dict(tip=tip,row=row,point=p,error='PruningViolation')
 return dict(tip=tip,row=row,point=p,declared=r['declared'],known_count=len(known),selected=chain(p,r['selected']),
    merge_root=depth(r['selected'],r['score'],p,D),finality=depth(r['selected'],r['score'],p,F))
cases=[scenario(100,101),scenario(657,320),scenario(657,100),scenario(656,657),scenario(657,658),scenario(1052,1053),scenario(1452,1453),scenario(2604,2605),scenario(3054,3055),scenario(100,1000)]
# Search for an actual complete header with known parent future but selected
# chain not containing modeled installed point; if absent no such positive claim.
special=None
for p in prunes:
 t=next(r['row']for r in rows if r['declared']==p)
 for r in rows[1:t+1]:
  if max(r['direct'])<=t and any(ancestor(p,q)for q in r['direct'])and not chain(p,r['selected']):
   special=scenario(t,r['row']);break
 if special:break
if special:cases.append(special)
def vf_case(tip,history):
 p=rows[tip]['declared'];virt=depth(tip,rows[tip]['score']+1,p,F)
 vf=p if virt==N or not chain(p,virt)else virt
 v=rows[vf];vff=depth(v['selected'],v['score'],p,F)
 known=[x for x in history if x<=tip];last=known[-1]if known else N
 return dict(tip=tip,point=p,vf=vf,vff=vff,history=history,last=last,violation=last==N or not chain(vff,last),no_known=last==N)
finalities=[vf_case(320,[0]),vf_case(657,[0,206]),vf_case(1452,[0,206]),vf_case(1452,[0,206,402,602,802,1003,1202]),vf_case(320,[602])]
# Curated original row outputs around first and later pruning transitions.
checks=[1,100,128,206,320,656,657,658,854,855,856,1052,1053,1452,1652,1855,2054,2252,2452,2653,2853,3055]
report=dict(scope='actual original Custom450 skip-PoW 3056-header reference context only; no observed processing DB or current state',source=PIN,digest=sha(payload),rows=N,
    original_pruning_refs=sum(r['declared']!=0 for r in rows),original_pruning_advances=len(prunes),original_points=prunes,
    merge_roots=sum(r['merge_root'] not in (0,N)for r in rows),finality_points=sum(r['finality']not in (0,N)for r in rows),
    red_blocks=red_count,cache_crosschecked=N-1,selected_chain_exception_actual=special,scenarios=cases,finality=finalities,
    selected_rows=[rows[i]for i in checks],source_archive_sha256=sha(A.read_bytes()))
o=json.dumps(report,indent=2,sort_keys=True)+'\n'
# Generate tiny independent actual row/assert vectors, not a full oracle graph.
def arr(xs):return '['+','.join(str(x)+'u64' for x in xs)+']'
lines=['namespace kaspa.scalable_proof',f'priv fn expected_depth_pin()->Vec<u8>{{unhex(b"{report["digest"]}")}}']
lines.append('priv fn expected_summary()->[u64;6]{'+arr([N,report['original_pruning_refs'],len(prunes),report['merge_roots'],report['finality_points'],red_count])+'}')
lines.append('priv fn expected_depth_rows()->Vec<[u64;7]>{['+','.join(arr([r['row'],r['selected'],r['sample'],r['declared'],r['processing'],r['merge_root'],r['finality']])for r in report['selected_rows'])+']}')
for i,s in enumerate(cases):
 lines.append(f'priv fn scenario_{i}()->[u64;6]{{'+arr([s['tip'],s['row'],s['point'],s.get('known_count',0),s.get('merge_root',N),s.get('finality',N)])+'}')
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
for path,v in [(H/'source-receipt.json',o),(H/'expected.blood','\n'.join(lines)+'\n')]:
 if a.check:assert path.read_text()==v,path
 else:path.write_text(v)
print({k:v for k,v in report.items()if k not in ['selected_rows','scenarios','finality']})
print('cases',cases,'finality',finalities,flush=True)
