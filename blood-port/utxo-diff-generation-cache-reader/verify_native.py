#!/usr/bin/env python3
"""Live in-process decoded cache versus separately launched actual native writers."""
import sys,hashlib,binascii,json,subprocess,shutil,time,os,select,signal
from pathlib import Path
E,B,P,W=(Path(x).resolve()for x in sys.argv[1:5]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
h=lambda b:hashlib.sha256(b).hexdigest();le=lambda x,n:int(x).to_bytes(n,'little');crc=lambda b:le(binascii.crc32(b),4)
def gen(n,m):
 c=hashlib.sha256(b'KBDIFROW'+le(len(m),2)+b''.join(le(len(k),2)+k+le(len(v),4)+v for k,v in sorted(m.items()))).digest();return h(b'KBDIFGEN'+le(n,8)+c)
def rows(m):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
def cp(n,m):
 b=b'KBDIFDB1'+b'\x01'+le(n,8)+le(len(m),4)+rows(m);return b+crc(b)
def wal(n,m):
 b=b'KBPWAL01'+le(n,8)+crc(cp(n,m)[:-4]);return b+crc(b)
def frame(n,m,next):
 rm={k:v for k,v in m.items()if next.get(k)!=v};ad={k:v for k,v in next.items()if m.get(k)!=v};image=cp(n+1,next)
 body=le(n,8)+le(n+1,8)+crc(cp(n,m)[:-4])+crc(image[:-4])+le(len(rm),2)+le(len(ad),2)+le(len(image),4)+rows(rm)+rows(ad)+image
 head=b'FRM1'+le(len(body),4);raw=head+crc(head)+body;raw+=crc(raw);return bytes(y for x in raw for y in [0xa0|(x>>4),0xa0|(x&15)])
def purge(n,m):
 next={k:v for k,v in m.items()if not k.startswith(b'\x19')};a=gen(n,m);b=gen(n+1,next)
 return b,h(b'KBRNGPL1'+bytes.fromhex(a+b)+b'\x19\x1a'+le(len(m)-len(next),8)+le(len(next),8)),next
def k(i,ext=b''):return b'\x19'+bytes([i])*32+ext
def id(i):return (bytes([i])*32).hex()
raw=(P/'utxo-diff-value/oracle.json').read_bytes();assert h(raw)=='05ae9e175c18ed379fb90c2446fb0aa13a6cb9caf1b3b2339f41ff699aab6696'
d=json.loads(raw)['cases'];legacy=bytes.fromhex(d[0]['ordered']);current=bytes.fromhex(d[0]['migrated']);post=bytes.fromhex(d[1]['ordered']);postcanon=bytes.fromhex(d[1]['canonical'])
empty=bytes.fromhex(d[3]['canonical'])
m={k(1):legacy,k(2):legacy,k(3,b'\x01'):post,k(4,b'\x09'):b'unknown',k(5):b'invalid',k(6):legacy,k(6,b'\x01'):post,b'\x1c\x01':b'neighbor'}
m1=dict(m);del m1[k(1)];m1[k(1,b'\x01')]=current
g0=gen(0,m);g1=gen(1,m1);g2,purgeplan,m2=purge(1,m1);gclear,clearplan,mc=purge(0,m)
bad='00'*32;seed=W/'diff-column-lab-seed';seed.mkdir();witness=W/'initial.snapshot';witness.write_bytes(cp(0,m))
normal_calls=[];records=[]
def call(args,code=0):
 p=subprocess.run([E,*map(str,args)],capture_output=True,timeout=30);assert p.returncode==code,(args,p.returncode,p.stderr[:300],p.stdout[:300])
 normal_calls.append((args[0],code));return p.stdout
def pairs(d):return ((d/'versioned-diff.cp').read_bytes(),(d/'versioned-diff.wal').read_bytes())
def clone(name):
 d=W/('diff-column-lab-'+name);shutil.copytree(seed,d);return d
call(['seed',seed,witness,g0]);baseline=pairs(seed);assert baseline==(cp(0,m),wal(0,m))
def reads(i,g,n,layout,hit,cached):
 if n==3:physical=post;canon=postcanon;case=d[1]
 else:physical=legacy if layout==0 else current;canon=current;case=d[0]
 return dict(step=i,generation=g,hash=id(n),currentSha=h(canon),physicalSha=h(physical),layout=layout,adds=len(case['add']),removes=len(case['remove']),hit=hit,cached=cached,currentAdmission=False)
def err(i,e):return dict(step=i,error=e,currentAdmission=False)
def wr(i,g,a,b):return dict(step=i,generation=g,invalidated=a,retained=b,currentAdmission=False)
def gets(pin,n):return f'get {pin} {id(n)}'
def move(src,dst,n=1):return f'migrate {src} {dst} {id(n)}'
def clear(src,dst,plan):return f'clear {src} {dst} {plan} --offline-diff-column-purge'
def script(label,steps):
 f=W/(label+'.req');f.write_text('\n'.join(steps)+'\n');return f
def compare(raw,expected,label):
 lines=raw.decode().splitlines();got=[json.loads(l)if l.startswith('{')else l for l in lines]
 assert got==expected,(label,len(got),len(expected),next(((a,b)for a,b in zip(got,expected)if a!=b),None),got)
 records.append(dict(suite=label,lines=len(got),read_hits=sum(isinstance(x,dict)and x.get('hit')is True for x in got),read_misses=sum(isinstance(x,dict)and x.get('hit')is False for x in got),refusals=sum(isinstance(x,dict)and 'error'in x for x in got),response_sha256=h(raw)))
def session(label,dir,steps,expected,cap=2,code=0):
 f=script(label,steps);out=call(['cache-session',dir,g0,cap,f],code);compare(out,expected,label)
d1=clone('integrated')
steps=[gets(g0,1),gets(g0,1),gets(g0,2),gets(g0,7),gets(g0,4),gets(g0,5),gets(g0,6),gets(bad,1),move(g0,bad),gets(g0,1),move(g0,g1),gets(g0,1),gets(g1,1),gets(g1,1),gets(g1,2),gets(g1,3),gets(g1,2),clear(g1,g2,purgeplan),gets(g1,3),gets(g2,3)]
expected=[f'CACHE_OPEN {g0}',reads(0,g0,1,0,False,1),reads(1,g0,1,0,True,1),reads(2,g0,2,0,False,2),err(3,'Missing'),err(4,'Layout'),err(5,'Codec'),err(6,'Layout'),err(7,'Binding'),err(8,'Stale'),reads(9,g0,1,0,True,2),wr(10,g1,1,1),err(11,'Binding'),reads(12,g1,1,1,False,2),reads(13,g1,1,1,True,2),reads(14,g1,2,0,True,2),reads(15,g1,3,1,False,2),reads(16,g1,2,0,False,2),wr(17,g2,2,0),err(18,'Binding'),err(19,'Missing')]
session('integrated',d1,steps,expected);assert pairs(d1)==(cp(0,m),wal(0,m)+frame(0,m,m1)+frame(1,m1,m2))
cold=clone('disabled');session('disabled',cold,[gets(g0,1),gets(g0,1)],[f'CACHE_OPEN {g0}',reads(0,g0,1,0,False,0),reads(1,g0,1,0,False,0)],cap=0);assert pairs(cold)==baseline
invalid=clone('explicit-flag');session('explicit-flag',invalid,[f'clear {g0} {gclear} {clearplan}'],[f'CACHE_OPEN {g0}'],code=2);assert pairs(invalid)==baseline
def hold(label,dir,steps,expected,writer):
 req=script(label,steps)
 p=subprocess.Popen([E,'cache-session',dir,g0,'2',req,'--test-hold'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
 raw=b'';marker=b'CACHE_HOLD '
 try:
  deadline=time.monotonic()+25
  while marker not in raw or not raw.endswith(b'\n'):
   if time.monotonic()>deadline:raise RuntimeError('missing actual warm reader marker')
   ready,_,_=select.select([p.stdout],[],[],.1)
   if ready:
    x=os.read(p.stdout.fileno(),4096)
    assert x,(p.poll(),raw,p.stderr.read());raw+=x
  assert pairs(dir)==baseline,raw
  writer(dir)
  p.stdin.close();p.stdin=None
  rest,stderr=p.communicate(timeout=30);assert p.returncode==0,(p.returncode,stderr,raw,rest)
 finally:
  if p.poll()is None:p.kill();p.wait()
 compare(raw+rest,expected,label)
d2=clone('external-migration')
hold('external-migration',d2,[gets(g0,1),gets(g0,1),'hold',gets(g0,1),gets(g0,1),f'bind {g0}',f'bind {g1}',gets(g1,1),gets(g1,1)],
 [f'CACHE_OPEN {g0}',reads(0,g0,1,0,False,1),reads(1,g0,1,0,True,1),'CACHE_HOLD 2',err(3,'Stale'),err(4,'Stale'),err(5,'Stale'),f'CACHE_BOUND 6 {g1}',reads(7,g1,1,1,False,1),reads(8,g1,1,1,True,1)],
 lambda q:call(['migrate',q,'--from-journal',g0,g1,id(1)]))
assert pairs(d2)==(cp(0,m),wal(0,m)+frame(0,m,m1))
d3=clone('external-clear')
hold('external-clear',d3,[gets(g0,2),gets(g0,2),'hold',gets(g0,2),f'bind {gclear}',gets(gclear,2)],
 [f'CACHE_OPEN {g0}',reads(0,g0,2,0,False,1),reads(1,g0,2,0,True,1),'CACHE_HOLD 2',err(3,'Stale'),f'CACHE_BOUND 4 {gclear}',err(5,'Missing')],
 lambda q:call(['column-clear',q,g0,gclear,clearplan,'--offline-diff-column-purge']))
exact=wal(0,m)+frame(0,m,mc)
assert pairs(d3)==(cp(0,m),exact)
def crash(q):
 gate=q/'versioned-diff.wal.stop-512';marker=q/'versioned-diff.wal.at-barrier';gate.touch()
 p=subprocess.Popen([B,'column-clear',q,g0,gclear,clearplan,'--offline-diff-column-purge'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  deadline=time.monotonic()+30
  while not marker.exists():
   assert p.poll()is None,(p.returncode,p.communicate())
   if time.monotonic()>deadline:raise RuntimeError('missing actual stable-write barrier')
   time.sleep(.005)
  assert marker.read_bytes()==b'AFTER_STABLE_SYNC';p.kill();out,err=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not out
 finally:
  if p.poll()is None:p.kill();p.wait()
 gate.unlink();marker.unlink()
d4=clone('partial-wal')
hold('partial-wal',d4,[gets(g0,1),'hold',gets(g0,1),gets(g0,1),f'bind {g0}',gets(g0,1)],
 [f'CACHE_OPEN {g0}',reads(0,g0,1,0,False,1),'CACHE_HOLD 1',err(2,'Incomplete'),err(3,'Stale'),err(4,'Incomplete'),err(5,'Stale')],crash)
assert pairs(d4)==(cp(0,m),exact[:512])
call(['reconcile-incomplete',d4,g0,h(exact[:512]),'--discard-unacknowledged-test-tail']);assert pairs(d4)==baseline
assert pairs(seed)==baseline and witness.read_bytes()==cp(0,m)
receipt=dict(synthetic_lab_only=True,current_admission=False,original_diff_fixture_sha256=h(raw),native_program_calls=len(normal_calls)+3,actual_external_writer_sessions=3,real_sigkills=1,all_file_images_exact=True,suites=records,external_migration_generation=g1,external_purge_generation=gclear,integrated_after_clear_generation=g2,integrated_wal_sha256=h(pairs(d1)[1]))
(W/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True,indent=2))
