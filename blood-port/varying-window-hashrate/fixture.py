#!/usr/bin/env python3
"""Actual original header-only GHOSTDAG metadata and independent window math.
No live status; skip-PoW historical sources only."""
from pathlib import Path
import gzip,json,hashlib,struct,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n:int(n).to_bytes(8,'little')
ORIGIN=65535
SOURCES={'custom':('goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'),'goref':('goref-notx-5000-blocks','6447382735fc5b4f7f1e7d54f67a3c63e76935694a3ecab32b60937a52447077')}
N=1200
def rows(which):
 name,pin=SOURCES[which];p=R/'testing/integration/testdata/dags_for_json_tests'/name/'blocks.json.gz';assert sha(p.read_bytes())==pin
 with gzip.open(p,'rt')as f:cf=json.loads(next(f));hh=[json.loads(next(f))['header']for _ in range(N)]
 assert cf['skip_proof_of_work']
 ix={h['hash']:i for i,h in enumerate(hh)};ids=list(ix)
 score=[x['blueScore']for x in hh];work=[int(x['blueWork'],16)for x in hh];daa=[x['daaScore']for x in hh]
 ranks=[(w,bytes.fromhex(h))for w,h in zip(work,ids)]
 def target(bits):
  m=bits&0xffffff;e=bits>>24
  return m>>(8*(3-e))if e<=3 else m<<(8*(e-3))
 own=[(1<<256)//(target(h['bits'])+1)for h in hh]
 k=cf['blockrate']['ghostdag_k'];past=[];ctx=[];out=[];full=cf['difficulty_window_size']*cf['blockrate']['difficulty_sample_rate']
 for i,h in enumerate(hh):
  ps=[ix[z]for z in h['parentsByLevel'][0]]if h['parentsByLevel']else []
  ant={i}
  for j in ps:ant|=past[j]
  past.append(ant)
  if not ps:sp=ORIGIN;b=[];r=[];ctx.append({});assert i==0
  else:
   sp=max(ps,key=ranks.__getitem__)
   b=[sp];r=[];bc=ctx[sp].copy();bc[sp]=0
   for j in sorted(ant-past[sp]-{i},key=ranks.__getitem__):
    touched=[q for q in bc if q not in past[j] and j not in past[q]]
    if len(b)>=k+1 or len(touched)>k or any(bc[q]>=k for q in touched):r.append(j)
    else:
     bc[j]=len(touched);b.append(j)
     for q in touched:bc[q]+=1
   ctx.append(bc)
   assert score[i]==score[sp]+len(b) and work[i]==work[sp]+sum(own[j]for j in b),(which,i)
   assert daa[i]==daa[sp]+sum(j!=0 and score[j]>=max(0,score[i]-full)for j in b+r),(which,i)
  out.append(dict(id=ids[i],score=score[i],work=work[i],timestamp=h['timestamp'],daa=daa[i],bits=h['bits'],sp=sp,blue=b,red=r,mergeset=([sp]+sorted(b[1:]+r,key=ranks.__getitem__,reverse=True))if ps else []))
 return cf,out
def reference(rows,start,cap,full):
 rank=lambda i:(rows[i]['work'],bytes.fromhex(rows[i]['id']))
 if cap==0:return 0,[]
 if rows[start]['sp']==ORIGIN:return 1,[]
 if rows[start]['sp']==0:return 0,[]
 # independent full selected-prefix set then highest top-k; actual source
 # genesis stopping/complete retained source and origin insufficient cases.
 allrows=set();at=start
 while True:
  sp=rows[at]['sp']
  if sp==ORIGIN:return (0 if len(allrows)>=cap else 1),sorted(allrows,key=rank)[-cap:]
  if sp==0:return 0,sorted(allrows,key=rank)[-cap:]
  low=max(0,rows[at]['score']-full)
  for j in rows[at]['mergeset']:
   if j!=0 and rows[j]['score']>=low:
    assert j not in allrows
    allrows.add(j)
  at=sp
def estimate(rows,rs):
 if len(rs)<1000:return 2,len(rs),0,0,0
 ts=[rows[j]['timestamp']for j in rs];work=[rows[j]['work']for j in rs];m=min(ts);M=max(ts)
 if m==M:return 3,len(rs),m,M,0
 dur=(M-m)//1000
 return 0,len(rs),m,M,((max(work)-min(work))//dur)&((1<<64)-1)if dur else 0
def cases(which,rows):
 # custom original RPC cap450 prevents requesting 1000, direct internal
 # varying-window math still well-defined; GoRef original P=1080000.
 return [(0,0),(0,1),(1,10),(206,0),(206,10),(206,32),(320,27),(602,100),(855,450),(1052,999),(1052,1000),(1199,1000),(1199,1200),(1199,10000)]
def direct_controls():
 # exact independent numeric edge controls, not actual headers/network estimates
 return [(999,0,1000,0,999),(1000,0,0,0,999),(1000,0,999,1,999),(1000,0,1000,1,999),(1000,0,1999,1,999),(1000,0,2000,1,999),(1000,9,10009,17,1<<180),(1000,MAX-10000,MAX,1<<100,(1<<192)-1)]
MAX=(1<<64)-1
def generate(stage,write):
 stage.mkdir(parents=True,exist_ok=True);text=['KBVWREF1','2'];blob=b'KBVWBLD1'+le(2);reports=[]
 for which in SOURCES:
  cf,r=rows(which);full=cf['difficulty_window_size']*cf['blockrate']['difficulty_sample_rate'];q=cases(which,r);Pdepth=cf['blockrate']['pruning_depth']
  text.append(f'{len(r)} {cf["difficulty_window_size"]} {cf["blockrate"]["difficulty_sample_rate"]} {Pdepth}')
  blob+=le(len(r))+le(full)+le(Pdepth)
  for h in r:
   text.append(' '.join(map(str,[h['id'],f'{h["work"]:048x}',h['score'],h['timestamp'],h['daa'],h['bits'],h['sp'],len(h['blue']),*h['blue'],len(h['red']),*h['red']])))
   blob+=bytes.fromhex(h['id'])+h['work'].to_bytes(24,'big')+b''.join(map(le,[h['score'],h['timestamp'],h['daa'],h['sp'],len(h['mergeset']),*h['mergeset']]))
  text.append(str(len(q)));blob+=le(len(q));rep=[]
  for at,cap in q:
   code,rs=reference(r,at,cap,full);e=estimate(r,rs)if code==0 else (1,len(rs),0,0,0)
   text.append(f'{at} {cap}')
   blob+=b''.join(map(le,[at,cap,code,*e,len(rs),*rs]))
   rep.append(dict(row=at,cap=cap,window_error=code,estimate_error=e[0],count=len(rs),min_timestamp=e[2],max_timestamp=e[3],estimate=e[4],roster_sha256=sha(b''.join(map(le,rs)))))
  reports.append(dict(source=which,source_sha256=SOURCES[which][1],rows=len(r),full_daa=full,pruning_depth=Pdepth,red_rows=sum(len(h['red'])for h in r),results=rep))
 controls=direct_controls();text.append(str(len(controls)));blob+=le(len(controls));dr=[]
 for count,mi,ma,lo,hi in controls:
  text.append(f'{count} {mi} {ma} {lo:048x} {hi:048x}')
  code=2 if count<1000 else 3 if mi==ma else 0;dur=(ma-mi)//1000;rate=((hi-lo)//dur)&MAX if code==0 and dur else 0
  blob+=le(count)+le(mi)+le(ma)+lo.to_bytes(24,'big')+hi.to_bytes(24,'big')+le(code)+le(rate)
  dr.append([count,mi,ma,f'{lo:048x}',f'{hi:048x}',code,rate])
 t=('\n'.join(text)+'\n').encode();(stage/'input.txt').write_bytes(t);(stage/'fixture.bin').write_bytes(blob)
 rec=dict(scope='Actual original historical header/blue-work/score/mergeset contexts derived from skip-PoW source; no consensus admission. Synthetic extrema controls separate.',input_sha256=sha(t),blood_fixture_sha256=sha(blob),archive_cases=reports,direct_controls=dr)
 m=json.dumps(rec,sort_keys=True,indent=2)+'\n'
 if write:(H/'FIXTURES.json').write_text(m)
 else:assert m==(H/'FIXTURES.json').read_text()
 print('source fixtures',[(x['source'],x['red_rows'],[c['estimate']for c in x['results']if c['estimate_error']==0])for x in reports])
 return rec
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();generate(a.stage,a.write)
