#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,struct,argparse,sys,importlib.util
H=Path(__file__).resolve().parent;P=H.parent
spec=importlib.util.spec_from_file_location('varying_fixture',P/'varying-window-hashrate/fixture.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n:int(n).to_bytes(8,'little')
cfg,all_rows=v.rows('custom');rows=all_rows[:321];N=len(rows);rules=[32,16,2,27,10,1000,20];max_target=(1<<255)-1;cap=[32,27];interval=[2,10]
rank=lambda r:(rows[r]['work'],bytes.fromhex(rows[r]['id']))
def samples(r,k):
 x=rows[r];sp=x['sp']
 if sp==0:return [],[0]
 floor=max(0,x['score']-64);a=[];non=[];idx=0
 for q in x['mergeset']:
  if rows[q]['score']<floor:non.append(q)
  else:
   idx+=1
   if (rows[sp]['daa']+idx)%interval[k]==0:a.append(q)
 return a,non
def top(a,k):return sorted(set(a),key=rank)[-cap[k]:]
full=[[[]for _ in rows]for _ in (0,1)]
def target(bits):
 m=bits&0xffffff;e=bits>>24
 return m>>(8*(3-e))if e<=3 else m<<(8*(e-3))
def compact(x):
 size=(x.bit_length()+7)//8
 word=x<<(8*(3-size))if size<=3 else x>>(8*(size-3))
 if word&0x800000:word>>=8;size+=1
 return size<<24|word
def numeric(r,k,rs):
 sp=rows[r]['sp'];ts=sorted(rows[q]['timestamp']for q in rs)
 if k==1:
  if not ts:return rows[sp]['timestamp']
  count=min(11,len(ts));end=(len(ts)+count+1)//2
  return (sum(ts[end-count:end])+count//2)//count
 if len(rs)<16:return rows[sp]['bits']
 rem=min(rs,key=lambda q:(rows[q]['timestamp'],rank(q)))
 mean=sum(target(rows[q]['bits'])for q in rs if q!=rem)//(len(rs)-1)
 return compact(min(max_target,mean*max(1,ts[-1]-ts[0])//(2000*(len(rs)-1))))
for r in range(1,N):
 sp=rows[r]['sp']
 for k in (0,1):
  a,_=samples(r,k);full[k][r]=top(full[k][sp]+a,k)
 assert numeric(r,0,full[0][r])==rows[r]['bits'] and numeric(r,1,full[1][r])<rows[r]['timestamp']
banks=[{},{}]
def query(r,k):
 sp=rows[r]['sp'];a,non=samples(r,k);probes=[];h=[];stop=0;anc=65535;merged=0
 if sp==0:return dict(rows=[],probes=[],local=a,non=non,stop=0,ancestor=anc,merged=0,numeric=numeric(r,k,[]),reused=0)
 probes.append(sp)
 if sp in banks[k]:
  p=banks[k][sp];h=top(a+p,k);stop=3 if not a else 4;anc=sp;merged=len(p)
 else:
  h=top(a,k);cur=sp
  while True:
   parent=rows[cur]['sp']
   if parent==0:stop=0;break
   if len(h)==cap[k] and rank(parent)<rank(h[0]):stop=2;break
   x,_=samples(cur,k);h=top(h+x,k);probes.append(parent)
   if parent in banks[k]:
    p=banks[k][parent];h=top(h+p,k);stop=5;anc=parent;merged=len(p);break
   cur=parent
 assert h==full[k][r],(r,k,h,full[k][r])
 return dict(rows=h,probes=probes,local=a,non=non,stop=stop,ancestor=anc,merged=merged,numeric=numeric(r,k,h),reused=int(stop==3))
ops=[]
def add(op,row,k=0,old=0):
 if op in [0,1]:
  rep=query(row,k)
  if op==0:banks[k][row]=rep['rows']
 elif op==2:
  rep=dict(existed=any(row in b for b in banks))
  for b in banks:b.pop(row,None)
 elif op==3:
  hit=row in banks[1];rep=dict(value=numeric(row,1,full[1][row]),probes=[row]+([]if hit else query(row,1)['probes']))
  if not hit:banks[1][row]=full[1][row]
 elif op==4:
  done=[];probes=[[],[]]
  if row!=old:
   for j in [0,1]:
    if row not in banks[j]:
     done.append(j);q=query(row,j);probes[j]=q['probes'];banks[j][row]=q['rows']
  rep=dict(done=done,probes=probes)
 else:raise AssertionError(op)
 ops.append(dict(op=op,row=row,kind=k,old=old,report=rep,counts=list(map(len,banks))))
r=320;sp=rows[r]['sp'];deep=rows[rows[sp]['sp']]['sp'];assert deep>0
add(1,r,0);add(1,r,1)
add(0,sp,0);add(0,sp,1);add(1,r,0);add(1,r,1)
assert ops[-2]['report']['stop']==4 and ops[-1]['report']['stop']==3
add(2,sp);add(0,deep,0);add(1,r,0);add(1,r,1);assert ops[-2]['report']['stop']==5
add(0,deep,1);add(1,r,1);assert ops[-1]['report']['stop']==5
add(2,deep);add(1,r,0);add(1,r,1)
# Short inherited caches, then warm known-owner PMT, changed/unchanged sink.
r=20;sp=rows[r]['sp'];deep=rows[rows[sp]['sp']]['sp'];assert deep>0
add(0,deep,0);add(0,deep,1);add(1,r,0);add(1,r,1);assert ops[-1]['report']['stop']==5
add(2,deep);add(1,1,0);add(1,1,1)
add(3,283);add(3,283);add(4,320,old=319);add(4,320,old=319);add(2,320);add(4,320,old=320);add(4,320,old=319)
# Cache-source identity uses exactly same stable fields as Blood.
raw=b'KBSWCS01'+b''.join(map(le,[0,N,*rules]))+max_target.to_bytes(32,'big')
for h in rows:
 raw+=bytes.fromhex(h['id'])+h['work'].to_bytes(24,'big')+b''.join(map(le,[h['bits'],h['score'],h['timestamp'],h['daa'],h['sp'],len(h['mergeset']),*h['mergeset']]))
pin=hashlib.sha256(raw).digest()
def generate(out,write):
 out.mkdir(parents=True,exist_ok=True);t=['KBSWCREF',str(N)];b=b'KBSWCB01'+pin+le(N)
 for h in rows:
  t.append(' '.join(map(str,[h['id'],f'{h["work"]:048x}',h['score'],h['timestamp'],h['daa'],h['bits'],h['sp'],len(h['blue']),*h['blue'],len(h['red']),*h['red']])))
  b+=bytes.fromhex(h['id'])+h['work'].to_bytes(24,'big')+b''.join(map(le,[h['bits'],h['score'],h['timestamp'],h['daa'],h['sp'],len(h['mergeset']),*h['mergeset']]))
 t.append(str(len(ops)));b+=le(len(ops))
 for x in ops:
  q=x['report'];t.append(' '.join(map(str,[x['op'],x['row'],x['kind'],x['old']])))
  b+=b''.join(map(le,[x['op'],x['row'],x['kind'],x['old'],*x['counts']]))
  def L(a):return le(len(a))+b''.join(map(le,a))
  if x['op'] in (0,1):b+=b''.join(map(le,[q['stop'],q['ancestor'],q['merged'],q['numeric'],q['reused']]))+L(q['rows'])+L(q['probes'])+L(q['local'])+L(q['non'])
  elif x['op']==2:b+=le(q['existed'])
  elif x['op']==3:b+=le(q['value'])+L(q['probes'])
  else:b+=L(q['done'])+L(q['probes'][0])+L(q['probes'][1])
 text=('\n'.join(t)+'\n').encode();(out/'input.txt').write_bytes(text);(out/'fixture.bin').write_bytes(b)
 rec=dict(original_source_sha256=v.SOURCES['custom'][1],source_rows=N,source_pin=pin.hex(),input_sha256=sha(text),fixture_sha256=sha(b),ops=ops,scope='Original Custom450 archive skip-PoW header-only derived GHOSTDAG; cache actions are conditional modeled memory operations, no real pruning/status')
 s=json.dumps(rec,sort_keys=True,indent=2)+'\n'
 if write:(H/'FIXTURES.json').write_text(s)
 else:assert s==(H/'FIXTURES.json').read_text()
 print('exact cache fixture',N,len(ops),pin.hex())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--write',action='store_true');x=p.parse_args();generate(x.stage,x.write)
