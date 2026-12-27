#!/usr/bin/env python3
"""Test the real offline native CLI plus SIGKILL during its journal writes. Independent file and hash reference."""
import argparse,binascii,hashlib,json,os,shutil,signal,struct,subprocess,time
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('exe',type=Path);P.add_argument('probe',type=Path);P.add_argument('port',type=Path);P.add_argument('new_scratch',type=Path);P.add_argument('--receipt',type=Path);a=P.parse_args()
E=a.exe.resolve();P=a.port.resolve();W=a.new_scratch.resolve()
interfaces=[r.split(':',1)[0].strip()for r in Path('/proc/net/dev').read_text().splitlines()[2:]]
assert interfaces==['lo'],('run in an empty, isolated network namespace',interfaces)
assert all(r.split()[0]=='lo'for r in Path('/proc/net/route').read_text().splitlines()[1:] if r.strip())
W.mkdir(mode=0o700)
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda x,n:int(x).to_bytes(n,'little')
crc=lambda b:le(binascii.crc32(b),4)
def gen(n,m):
 c=hashlib.sha256(b'KBDIFROW'+le(len(m),2)+b''.join(le(len(k),2)+k+le(len(v),4)+v for k,v in sorted(m.items()))).digest()
 return sha(b'KBDIFGEN'+le(n,8)+c),c.hex()
def cp(n,m):
 b=b'KBDIFDB1'+bytes([1])+le(n,8)+le(len(m),4)+b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
 return b+crc(b)
def walhead(n,m):
 b=b'KBPWAL01'+le(n,8)+crc(cp(n,m)[:-4]);return b+crc(b)
def write_rows(m):
 return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
def frame(n,m,after):
 removes={k:v for k,v in m.items() if k not in after or v!=after[k]};adds={k:v for k,v in after.items() if k not in m or m[k]!=v}
 nc=cp(n+1,after);body=le(n,8)+le(n+1,8)+crc(cp(n,m)[:-4])+crc(nc[:-4])+le(len(removes),2)+le(len(adds),2)+le(len(nc),4)+write_rows(removes)+write_rows(adds)+nc
 head=b'FRM1'+le(len(body),4);raw=head+crc(head)+body;raw+=crc(raw)
 return bytes(y for x in raw for y in [0xa0|(x>>4),0xa0|(x&15)])
calls=[];cuts=[]
def call(args,code=0,tag=None):
 p=subprocess.run([str(E),*map(str,args)],capture_output=True,timeout=25)
 assert p.returncode==code,(tag,args[:2],p.returncode,p.stdout[:300],p.stderr[:500])
 calls.append((tag or args[0],code))
 return p.stdout.decode().strip()
def check_status(d,rev,m,incomplete=False):
 z=dict(x.split('=',1)for x in call(['status',d]).split());g,c=gen(rev,m)
 assert z['revision']==str(rev) and z['rows']==str(len(m)) and z['generation']==g and z['content']==c and z['incomplete']==str(incomplete).lower() and z['current_admission']=='false',z
def pairs(d):return ((d/'versioned-diff.cp').read_bytes(),(d/'versioned-diff.wal').read_bytes())
def nochange(d,args,code):
 before=pairs(d);call(args,code);assert pairs(d)==before
def copy(d,label):
 t=W/label;shutil.copytree(d,t);return t
o=json.loads((P/'utxo-diff-versioned-batch/oracle.json').read_text());case=next(x for x in o['cases'] if x['name']=='explicit-direct-migration')
old=bytes.fromhex(case['base'][0]['raw']);new=bytes.fromhex(case['commands'][0]['raw'])
ids=[bytes.fromhex(case['commands'][0]['hash']),bytes([0x44])*32]
def k(i):return b'\x19'+i
m={k(ids[0]):old,k(ids[1]):old,b'\x1c\x01':b'\x7f',k(b'\xff'*32)+b'\x07':b'\xa5'}
n={k(ids[0])+b'\x01':new,k(ids[1])+b'\x01':new,b'\x1c\x01':b'\x7f',k(b'\xff'*32)+b'\x07':b'\xa5'}
i=[h.hex()for h in reversed(ids)]
def initialize(d,rows,label):
 d.mkdir();w=W/(label+'.snapshot');w.write_bytes(cp(0,rows));call(['seed',d,w,gen(0,rows)[0]]);check_status(d,0,rows);assert pairs(d)==(cp(0,rows),walhead(0,rows));return w
seed=W/'seed';w=initialize(seed,m,'original');g0=gen(0,m)[0];g1=gen(1,n)[0];g2=gen(2,m)[0];bad='00'*32
def fw(d):return ['migrate',d,w,g0,g1,*i]
def rv(d):return ['undo',d,w,g1,g2,*i]
d=copy(seed,'clean')
nochange(d,['migrate',d,w,bad,g1,*i],5);nochange(d,['migrate',d,w,g0,bad,*i],5);nochange(d,['migrate',d,w,g0,g1,i[0],i[0]],5);nochange(d,['migrate',d,w,g0,g1,bad],5)
nochange(d,['migrate',d,w,g0,g1],2);nochange(d,['migrate',d,w,g0,g1,*([i[0]]*17)],2)
nochange(d,['seed',d,w,g0],7);call(fw(d));check_status(d,1,n)
c0=cp(0,m);w0=walhead(0,m);fwd=frame(0,m,n);undo=frame(1,n,m)
assert pairs(d)==(c0,w0+fwd)
nochange(d,fw(d),5);forward_base=copy(d,'forward');call(rv(d));check_status(d,2,m);assert pairs(d)==(c0,w0+fwd+undo)
nochange(d,rv(d),5);nochange(d,fw(d),5)
def export(d,g,expected):
 r=subprocess.run([str(E),'export-witness',str(d),g],capture_output=True,timeout=20)
 assert r.returncode==0 and r.stdout==expected
 calls.append(('export-witness',0));return r.stdout
export(d,g2,cp(2,m));nochange(d,['export-witness',d,bad],5)
d2=copy(d,'continued');w2=W/'revision2.snapshot';w2.write_bytes(export(d2,g2,cp(2,m)))
g3=gen(3,n)[0];g4=gen(4,m)[0];call(['migrate',d2,'--from-journal',g2,g3,*i]);check_status(d2,3,n)
nochange(d2,['checkpoint',d2,bad],5);call(['checkpoint',d2,g3]);assert pairs(d2)==(cp(3,n),walhead(3,n));check_status(d2,3,n)
call(['undo',d2,w2,g3,g4,*i]);check_status(d2,4,m);export(d2,g4,cp(4,m));assert pairs(d2)==(cp(3,n),walhead(3,n)+frame(3,n,m))
# Same bytes after inverse cannot revive an old witness even with fresh current pin.
nochange(d,['migrate',d,w,g2,g1,*i],5)
a_bad=dict(m);a_bad[k(ids[0])+b'\x07']=b'opaque';du=W/'dual-unknown';wu=initialize(du,a_bad,'unknown');nochange(du,['migrate',du,wu,gen(0,a_bad)[0],g1,*i],5)
a_bad=dict(m);a_bad[k(ids[0])+b'\x01']=new;du=W/'dual-current';wu=initialize(du,a_bad,'dual');nochange(du,['migrate',du,wu,gen(0,a_bad)[0],g1,*i],5)
a_bad=dict(m);a_bad[k(ids[0])]=b'bad';dm=W/'bad-codec';wm=initialize(dm,a_bad,'bad-codec');nochange(dm,['migrate',dm,wm,gen(0,a_bad)[0],g1,*i],5)
# wrong valid witness (not just a malformed file)
nochange(seed,['migrate',seed,wm,g0,g1,*i],5)
def kill_after_stable(d,args,offset):
 # The compile-time test build adds only a marker and wait after the REAL stable sync.
 # Production build is used independently for all other operations, including recovery.
 gate=d/f'versioned-diff.wal.stop-{offset}';gate.touch();marker=d/'versioned-diff.wal.at-barrier'
 p=subprocess.Popen([str(a.probe.resolve()),*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  stop=time.monotonic()+30
  while not marker.exists():
   if p.poll() is not None:raise AssertionError((p.returncode,p.communicate(),offset))
   if time.monotonic()>stop:raise RuntimeError('native process did not reach the stable-write barrier')
   time.sleep(.005)
  assert marker.read_bytes()==b'AFTER_STABLE_SYNC'
  p.kill();stdout,stderr=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not stdout
 finally:
  if p.poll() is None:p.kill();p.wait()
 gate.unlink();marker.unlink()
for name,init,src,dst,rev,command,full in [('forward',seed,m,n,0,fw,fwd),('inverse',forward_base,n,m,1,rv,undo)]:
 before= pairs(init)[1];after=before+full
 offsets=[];left=len(full);at=len(before)
 while left:
  width=min(512-at%512,left);at+=width;left-=width;offsets.append(at)
 for nth in range(1,len(offsets)+1):
  d=copy(init,f'kill-{name}-{nth}');kill_after_stable(d,command(d),offsets[nth-1])
  c,x=pairs(d);assert c==c0 and x==after[:offsets[nth-1]],(name,nth,len(x))
  interrupted=nth<len(offsets)
  if interrupted:
   check_status(d,rev,src,True);nochange(d,command(d),6);nochange(d,['checkpoint',d,gen(rev,src)[0]],6);nochange(d,['export-witness',d,gen(rev,src)[0]],6)
   nochange(d,['reconcile-incomplete',d,gen(rev,src)[0],bad,'--discard-unacknowledged-test-tail'],5)
   nochange(d,['reconcile-incomplete',d,bad,sha(x),'--discard-unacknowledged-test-tail'],5)
   call(['reconcile-incomplete',d,gen(rev,src)[0],sha(x),'--discard-unacknowledged-test-tail'])
   assert pairs(d)==(cp(rev,src),walhead(rev,src));call(command(d));check_status(d,rev+1,dst)
   assert pairs(d)==(cp(rev,src),walhead(rev,src)+full)
  else:
   check_status(d,rev+1,dst);nochange(d,command(d),5)
   nochange(d,['reconcile-incomplete',d,gen(rev+1,dst)[0],sha(x),'--discard-unacknowledged-test-tail'],6)
  cuts.append(dict(direction=name,at_fsync=nth,synccount=len(offsets),wal_after_kill=len(x),incomplete=interrupted))
# A valid-checksum, wrong generation image and complete byte damage fail closed.
d=copy(forward_base,'crc-corrupt');f=d/'versioned-diff.wal';b=bytearray(f.read_bytes());b[-1]^=1;f.write_bytes(b);nochange(d,['status',d],4);nochange(d,rv(d),4)
d=copy(forward_base,'wrong-base');(d/'versioned-diff.cp').write_bytes(cp(0,{b'\x1c\x01':b'different'}));nochange(d,['status',d],4);nochange(d,rv(d),4)
d=copy(seed,'missing-wal');(d/'versioned-diff.wal').unlink();call(['status',d],4);call(fw(d),4);assert not (d/'versioned-diff.wal').exists()
result=dict(test='actual native offline file journal with versioned original physical keys; supervised SIGKILL immediately after real Stable fsync in instrumented barrier build; not power loss or live DB',calls=len(calls),ordinary_success=sum(x[1]==0 for x in calls),expected_refusals=sum(x[1]!=0 for x in calls),killed_processes=len(cuts),cuts=cuts,source_generation=g0,successor_generation=g1,rollback_generation=g2,initial_checkpoint_sha256=sha(c0),complete_wal_sha256=sha(w0+fwd+undo),reference_queue_output_sha256=o['original_output_sha256'],explicit_migrations=2,expected_unrelated_rows=2,files_verified_byte_for_byte=True,current_authority=False)
print(json.dumps(result,sort_keys=True,indent=2))
if a.receipt:a.receipt.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
