#!/usr/bin/env python3
"""Actual bounded singleton owner, full retained history and interrupted-tail quarantine."""
import sys,hashlib,binascii,json,subprocess,shutil,time,signal,os
from pathlib import Path
E,B,W=(Path(x).resolve()for x in sys.argv[1:4]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
h=lambda x:hashlib.sha256(x).hexdigest()
le=lambda x,n:int(x).to_bytes(n,'little')
crc=lambda x:le(binascii.crc32(x),4)
def rows(m):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
def cp(n,m):
 b=b'KBSGLDB1'+b'\x01'+le(n,8)+le(len(m),4)+rows(m);return b+crc(b)
def gen(n,m):return h(b'KBSGLGEN'+cp(n,m))
def wal(n,m):
 b=b'KBPWAL01'+le(n,8)+crc(cp(n,m)[:-4]);return b+crc(b)
def frame(n,m,next):
 rm={k:v for k,v in m.items()if next.get(k)!=v};ad={k:v for k,v in next.items()if m.get(k)!=v};image=cp(n+1,next)
 body=le(n,8)+le(n+1,8)+crc(cp(n,m)[:-4])+crc(image[:-4])+le(len(rm),2)+le(len(ad),2)+le(len(image),4)+rows(rm)+rows(ad)+image
 header=b'FRM1'+le(len(body),4);raw=header+crc(header)+body;raw+=crc(raw);return bytes(y for x in raw for y in [0xa0|(x>>4),0xa0|(x&15)])
L=b'\x1c';K=b'\x1c\x01';current=lambda n:bytes([187,n]);legacy=lambda n:bytes([170,n])
def decode(m):
 reads=[K]
 if K in m:return ('live',m[K][1],None,reads)if len(m[K])==2 and m[K][0]==187 else ('live',None,'Decode',reads)
 reads.append(L)
 if L in m:return ('legacy',(m[L][1]+10)%256,None,reads)if len(m[L])==2 and m[L][0]==170 else ('legacy',None,'Decode',reads)
 return 'none',None,'Missing',reads
def expected(n,m,action,arg=0):
 # Independent original singleton method ordering, physical effects
 # applied in one local atomic frame, not original's separate writes.
 origin='none';value=None;reads=[];ops=[]
 if action in (0,2):
  origin,x,err,reads=decode(m);assert err is None
  value=x if action==0 else (x+arg)%256
  v=current(value)
  if action==0:
   if origin=='legacy':ops.extend([(0,K,v),(1,L,None)])
   ops.append((2,b'',v))
  else:ops.extend([(2,b'',v),(0,K,v)])
 elif action==1:ops.extend([(2,b'',current(arg)),(0,K,current(arg))])
 elif action==3:ops.extend([(2,b'',None),(1,K,None),(1,L,None)])
 result=dict(m);intent=b'KBSGLINT'
 for kind,key,data in ops:
  intent+=bytes([kind])+le(len(key),2)+key+(b'\0'if data is None else b'\1'+le(len(data),4)+data)
  if kind==0:result[key]=data
  if kind==1:result.pop(key,None)
 count=sum(k!=2 for k,_,_ in ops)
 nxt=n+bool(count);a=gen(n,m);bb=gen(nxt,result);pin=h(b'KBSGLPIN'+bytes([action,arg])+bytes.fromhex(a+bb)+hashlib.sha256(intent).digest())
 return dict(before=a,after=bb,plan=pin,**{'from':n,'to':nxt},action=action,origin=origin,value=value,reads=[b.hex()for b in reads],physicalOps=count,currentAdmission=False),result
def view(active,n,m,frames):
 _,value,error,_=decode(m)
 return dict(active=active,generation=gen(n,m),revision=n,rows=len(m),live=m[K].hex()if K in m else None,legacy=m[L].hex()if L in m else None,value=value,failure=error,frames=frames,currentAdmission=False)
calls=[];kills=[];hist=0
def run(args,code=0):
 p=subprocess.run([E,*map(str,args)],capture_output=True,timeout=20)
 assert p.returncode==code,(args,p.returncode,p.stderr[:300],p.stdout[:300]);calls.append((args[0],code));return p.stdout
def files(d):return {p.name:'link:'+os.readlink(p)if p.is_symlink()else h(p.read_bytes())for p in d.iterdir()if p.is_file()or p.is_symlink()}
def pairs(d):return ((d/'singleton.cp').read_bytes(),(d/'singleton.wal').read_bytes())
def unchanged(d,a,code=0,want=None):
 before=files(d);r=run(a,code);assert files(d)==before
 if want is not None:assert json.loads(r)==want,(a,json.loads(r),want)
def read_history(d,active,n,m,frames):
 global hist
 unchanged(d,['history',d,active,n,gen(n,m)],want=view(active,n,m,frames));hist+=1
def init(name,m):
 d=W/('singleton-history-lab-'+name);d.mkdir()
 s=W/('seed-'+name);s.write_bytes(cp(0,m));run(['seed',d,s,gen(0,m),'--synthetic-owner']);assert pairs(d)==(cp(0,m),wal(0,m));return d
def clone(src,name):
 dst=W/('singleton-history-lab-'+name);shutil.copytree(src,dst);return dst
names=['read','write','update','remove']
def applyargs(d,r,arg):return ['apply',d,r['before'],r['after'],r['plan'],names[r['action']],arg,'--synthetic-owner']
def apply(d,n,m,act,arg=0):
 r,next=expected(n,m,act,arg)
 unchanged(d,['plan',d,r['before'],names[act],arg],want=r)
 before=pairs(d)
 assert json.loads(run(applyargs(d,r,arg)))==r
 assert pairs(d)==(before[0],before[1]+(frame(n,m,next)if r['physicalOps']else b''))
 return r['to'],next
other={b'\x16':le(7,8),b'\x1b'+b'x'*32+b'\0':b'q'*600}
m0={L:legacy(250),**other};d=init('sequence',m0);base=pairs(d)
r1,m1=expected(0,m0,0)
bad='00'*32
unchanged(d,['history',d,gen(0,m0),1,gen(1,m1)],8)
unchanged(d,['history',d,bad,0,gen(0,m0)],5)
unchanged(d,['history',d,gen(0,m0),0,bad],5)
unchanged(d,['apply',d,r1['before'],r1['after'],bad,'read',0,'--synthetic-owner'],5)
unchanged(d,['apply',d,r1['before'],bad,r1['plan'],'read',0,'--synthetic-owner'],5)
unchanged(d,['apply',d,r1['before'],r1['after'],r1['plan'],'read',0],2)
read_history(d,gen(0,m0),0,m0,0)
n,m=apply(d,0,m0,0);assert (n,m)==(1,m1)
prior=clone(d,'prior')
n,m=apply(d,n,m,0);assert n==1 and m==m1 # read live does not append
n,m=apply(d,n,m,1,77);m2=m.copy();assert n==2
n,m=apply(d,n,m,2,250);m3=m.copy();assert n==3 and m[K]==current(71)
n,m=apply(d,n,m,3);m4=m.copy();assert n==4 and m==other
allm=[m0,m1,m2,m3,m4];g4=gen(4,m4)
for i,x in enumerate(allm):read_history(d,g4,i,x,4)
unchanged(d,['history',d,g4,5,bad],8)
unchanged(d,['history',d,gen(2,m2),0,gen(0,m0)],5)
unchanged(d,applyargs(d,r1,0),5)
unchanged(d,['plan',d,g4,'read',0],9)
unchanged(d,['plan',d,g4,'update',1],9)
# Stale archive view cannot hide corruption in a later complete frame.
dam=clone(d,'corrupt-later');p=dam/'singleton.wal';z=bytearray(p.read_bytes());z[-1]^=1;p.write_bytes(z);unchanged(dam,['history',dam,g4,0,gen(0,m0)],4)
dam=clone(d,'missing');(dam/'singleton.wal').unlink();unchanged(dam,['history',dam,g4,0,gen(0,m0)],4)
dam=clone(d,'rotated');(dam/'singleton.cp').write_bytes(cp(2,m2));unchanged(dam,['history',dam,g4,0,gen(0,m0)],4)
dam=clone(d,'link');p=dam/'singleton.wal';p.unlink();p.symlink_to(d/'singleton.wal');unchanged(dam,['history',dam,g4,0,gen(0,m0)],4)
dam=clone(d,'hardlink');os.link(dam/'singleton.cp',dam/'alias');unchanged(dam,['history',dam,g4,0,gen(0,m0)],4)
# Original update through legacy fallback keeps legacy; live read wins.
u=init('legacy-update',m0);n,dual=apply(u,0,m0,2,17);assert n==1 and L in dual and dual[K]==current(21)
n2,dual2=apply(u,n,dual,0);assert n2==1 and dual2==dual
read_history(u,gen(1,dual),0,m0,1);read_history(u,gen(1,dual),1,dual,1)
n3,empty=apply(u,1,dual,3);assert n3==2 and empty==other
# Present corrupt live refuses legacy fallback without touching disk.
badm={K:b'\xcc',L:legacy(20),**other};cb=init('bad-live',badm);read_history(cb,gen(0,badm),0,badm,0)
unchanged(cb,['plan',cb,gen(0,badm),'read',0],10);unchanged(cb,['plan',cb,gen(0,badm),'update',1],10)
# Actual stable write interruption after one already acknowledged frame.
r2,new=expected(1,m1,1,77);w0=pairs(prior)[1];full=w0+frame(1,m1,new)
lengths=[];at=len(w0)
while at<len(full):at+=min(512-at%512,len(full)-at);lengths.append(at)
def kill(q,a,gate,marker,expected):
 gate.touch();p=subprocess.Popen([B,*map(str,a)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  stop=time.monotonic()+30
  while not marker.exists():
   assert p.poll()is None,(p.returncode,p.communicate())
   if time.monotonic()>stop:raise RuntimeError('barrier not reached')
   time.sleep(.005)
  assert marker.read_bytes()==expected
  p.kill();out,err=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not out
 finally:
  if p.poll()is None:p.kill();p.wait()
 gate.unlink();marker.unlink()
for nth,off in enumerate(lengths,1):
 q=clone(prior,f'cut-{nth}');kill(q,applyargs(q,r2,77),q/f'singleton.wal.stop-{off}',q/'singleton.wal.at-barrier',b'AFTER_STABLE_SYNC')
 assert pairs(q)==(cp(0,m0),full[:off]);incomplete=off<len(full);generation=gen(1,m1)if incomplete else gen(2,new)
 info=dict(generation=generation,walSha=h(full[:off]),validBytes=len(w0)if incomplete else len(full),totalBytes=off,incomplete=incomplete,revision=1 if incomplete else 2,currentAdmission=False)
 unchanged(q,['recover-info',q],want=info)
 if incomplete:
  unchanged(q,['history',q,gen(1,m1),0,gen(0,m0)],6)
  unchanged(q,applyargs(q,r2,77),6)
  a=['reconcile',q,gen(1,m1),h(full[:off]),'--preserve-incomplete-history'];quarantine=q/f'quarantine-{h(full[:off])}.wal'
  unchanged(q,['reconcile',q,gen(1,m1),bad,'--preserve-incomplete-history'],5)
  if nth==1:
   quarantine.write_bytes(b'wrong');unchanged(q,a,5);quarantine.unlink()
   # Crash after stable exact quarantine, before replacement; same raw
   # incomplete WAL and previously complete history must still exist.
   kill(q,a,q/'STOP-AFTER-QUARANTINE',q/'QUARANTINE-READY',b'QUARANTINE-STABLE')
   assert quarantine.read_bytes()==full[:off] and pairs(q)==(cp(0,m0),full[:off])
   kills.append(dict(kind='quarantine-before-replace',raw_wal=off,complete_prefix=len(w0)))
  rr=json.loads(run(a));assert rr['generation']==gen(1,m1) and rr['walSha']==h(w0) and not rr['incomplete']
  assert pairs(q)==(cp(0,m0),w0) and quarantine.read_bytes()==full[:off]
  read_history(q,gen(1,m1),0,m0,1);read_history(q,gen(1,m1),1,m1,1)
  n,x=apply(q,1,m1,1,77);assert n==2 and x==new and pairs(q)==(cp(0,m0),full)
  assert quarantine.read_bytes()==full[:off]
 else:unchanged(q,applyargs(q,r2,77),5);unchanged(q,['reconcile',q,gen(2,new),h(full),'--preserve-incomplete-history'],5)
 for i,x in enumerate([m0,m1,new]):read_history(q,gen(2,new),i,x,2)
 kills.append(dict(kind='stable-append',boundary=nth,raw_wal=off,incomplete=incomplete))
assert pairs(prior)==(cp(0,m0),w0) and pairs(d)==(cp(0,m0),wal(0,m0)+b''.join(frame(i,allm[i],allm[i+1])for i in range(4)))
# Exact 64-frame capacity keeps revision zero and every acknowledged
# generation, refuses rather than rotating history out of existence.
capm={K:current(0),b'\x16':le(1,8)};capdir=init('history-cap',capm)
initial_cap=capm.copy();seq=[capm.copy()]
for i in range(1,65):
 rev,capm=apply(capdir,i-1,capm,1,i);assert rev==i;seq.append(capm.copy())
gcap=gen(64,capm);capwal=wal(0,initial_cap)+b''.join(frame(i,seq[i],seq[i+1])for i in range(64))
assert pairs(capdir)==(cp(0,initial_cap),capwal)
for i in (0,1,32,63,64):read_history(capdir,gcap,i,seq[i],64)
r65,_=expected(64,capm,1,65)
unchanged(capdir,['plan',capdir,gcap,'write',65],2)
unchanged(capdir,applyargs(capdir,r65,65),2)
unchanged(capdir,['history',capdir,gcap,65,r65['after']],8)
rev,unchanged_cap=apply(capdir,64,capm,0);assert rev==64 and unchanged_cap==capm
assert pairs(capdir)==(cp(0,initial_cap),capwal)
receipt=dict(synthetic_lab_only=True,current_admission=False,latest_generation=g4,all_generations=[gen(i,x)for i,x in enumerate(allm)],all_retained_native_history_reads=hist,native_calls=len(calls),success=sum(c==0 for _,c in calls),expected_refusals=sum(c!=0 for _,c in calls),real_sigkills=len(kills),crash_cuts=kills,all_complete_history_preserved=True,capacity_generations=65,capacity_full_wal_sha256=h(capwal),full_sequence_wal_sha256=h(pairs(d)[1]),complete_prefix_sha256=h(w0))
(W/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True,indent=2))
