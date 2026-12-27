#!/usr/bin/env python3
"""Small actual native file journal range-clear and process-death tests."""
from pathlib import Path
import sys,json,hashlib,binascii,subprocess,shutil,time,signal,os
E,B,W=(Path(x).resolve()for x in sys.argv[1:4]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda x,n:int(x).to_bytes(n,'little')
crc=lambda b:le(binascii.crc32(b),4)
def gen(n,m):
 c=hashlib.sha256(b'KBDIFROW'+le(len(m),2)+b''.join(le(len(k),2)+k+le(len(v),4)+v for k,v in sorted(m.items()))).digest()
 return sha(b'KBDIFGEN'+le(n,8)+c),c.hex()
def rows(m):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
def cp(n,m):
 b=b'KBDIFDB1'+b'\x01'+le(n,8)+le(len(m),4)+rows(m);return b+crc(b)
def wal(n,m):
 b=b'KBPWAL01'+le(n,8)+crc(cp(n,m)[:-4]);return b+crc(b)
def frame(n,m,next):
 rm={k:v for k,v in m.items()if next.get(k)!=v};ad={k:v for k,v in next.items()if m.get(k)!=v}
 image=cp(n+1,next);body=le(n,8)+le(n+1,8)+crc(cp(n,m)[:-4])+crc(image[:-4])+le(len(rm),2)+le(len(ad),2)+le(len(image),4)+rows(rm)+rows(ad)+image
 head=b'FRM1'+le(len(body),4);raw=head+crc(head)+body;raw+=crc(raw)
 return bytes(y for x in raw for y in [0xa0|(x>>4),0xa0|(x&15)])
def report(rev,m):
 # Independent prefix-range oracle: original [0x19,0x1a) is equivalent
 # to starts_with(0x19). In the actual schema unknown suffix is opaque.
 next={k:v for k,v in m.items()if not k.startswith(b'\x19')}
 assert next=={k:v for k,v in m.items()if not b'\x19'<=k<b'\x1a'}
 old=gen(rev,m)[0];nxt=gen(rev+1,next)[0];nr=len(m)-len(next);np=len(next)
 pin=sha(b'KBRNGPL1'+bytes.fromhex(old+nxt)+b'\x19\x1a'+le(nr,8)+le(np,8))
 return dict(lower='19',upperExclusive='1a',before=old,after=nxt,plan=pin,fromRevision=rev,toRevision=rev+1,removed=nr,preserved=np,currentAdmission=False),next
def page(rev,m,offset,limit):
 a=[(k,v)for k,v in sorted(m.items())if k.startswith(b'\x19')];end=min(offset+limit,len(a))
 return dict(generation=gen(rev,m)[0],revision=rev,count=len(a),offset=offset,next=end if end<len(a)else None,rows=[dict(key=k.hex(),valueSha=sha(v),length=len(v))for k,v in a[offset:end]],currentAdmission=False)
calls=[];cuts=[]
def run(args,code=0):
 p=subprocess.run([E,*map(str,args)],capture_output=True,timeout=30)
 assert p.returncode==code,(args,p.returncode,p.stderr[:300],p.stdout[:300]);calls.append((args[0],code));return p.stdout
def tree(d):
 # Include link locations and file bytes; never follow hostile symlinks.
 return {p.name:('link:'+os.readlink(p))if p.is_symlink()else sha(p.read_bytes())for p in d.iterdir()if p.is_file()or p.is_symlink()}
def pairs(d):return ((d/'versioned-diff.cp').read_bytes(),(d/'versioned-diff.wal').read_bytes())
def unchanged(d,args,code=0,want=None):
 before=tree(d);s=run(args,code);assert tree(d)==before
 if want is not None:assert json.loads(s)==want,(json.loads(s),want)
def clone(src,name):
 d=W/('diff-column-lab-'+name);shutil.copytree(src,d);return d
def clear(d,r):return ['column-clear',d,r['before'],r['after'],r['plan'],'--offline-diff-column-purge']
def check_pages(d,rev,m):
 n=sum(k.startswith(b'\x19')for k in m);g=gen(rev,m)[0]
 for off in range(0,n+1,2):
  unchanged(d,['column-page',d,g,off,2],want=page(rev,m,off,2))
 if n%2:unchanged(d,['column-page',d,g,n,2],want=page(rev,m,n,2))
def key(n,s=b''):return b'\x19'+bytes([n])*32+s
m={key(0):b'malformed legacy value',key(0,b'\x01'):b'',key(0,b'\x07'):bytes(range(256))*2,key(1):b'legacy',key(255):bytes(range(256))*3,key(255,b'\xff'):b'opaque future version',
   b'\x14'+le(4,8):b'X'*32,b'\x15'+b'Y'*32:le(4,8),b'\x16':le(4,8),b'\x1b'+b'Z'*32+b'\x00':b'z'*27,b'\x1c\x01':b'preserve singleton'}
r,next=report(0,m);r2,n2=report(1,next);assert n2==next
w=W/'witness';w.write_bytes(cp(0,m));d=W/'diff-column-lab-seed';d.mkdir()
run(['seed',d,w,r['before']]);assert pairs(d)==(cp(0,m),wal(0,m));check_pages(d,0,m)
unchanged(d,['column-clear-plan',d,r['before']],want=r)
bad='00'*32
unchanged(d,['column-clear-plan',d,bad],5)
unchanged(d,['column-page',d,r['after'],0,2],5)
unchanged(d,['column-page',d,r['before'],0,17],5)
unchanged(d,['column-page',d,r['before'],7,1],5)
unchanged(d,['column-page',d,r['before'],0,0],5)
unchanged(d,['column-page',d,r['before'],'00',1],2)
unchanged(d,['column-clear',d,r['before'],r['after'],bad,'--offline-diff-column-purge'],5)
unchanged(d,['column-clear',d,r['before'],bad,r['plan'],'--offline-diff-column-purge'],5)
unchanged(d,['column-clear',d,r['before'],r['after'],r['plan']],2)
clean=clone(d,'clean')
assert json.loads(run(clear(clean,r)))==r
exact=wal(0,m)+frame(0,m,next);assert pairs(clean)==(cp(0,m),exact);check_pages(clean,1,next)
unchanged(clean,clear(clean,r),5);unchanged(clean,['column-page',clean,r['before'],0,2],5)
assert run(['export-witness',clean,r['after']])==cp(1,next)
unchanged(clean,['column-clear-plan',clean,r2['before']],want=r2);assert json.loads(run(clear(clean,r2)))==r2
assert pairs(clean)==(cp(0,m),exact+frame(1,next,next));check_pages(clean,2,next)
run(['checkpoint',clean,r2['after']]);assert pairs(clean)==(cp(2,next),wal(2,next));check_pages(clean,2,next)
# root canonical-name, directory link/alias and both leaf link classes.
wrong=W/'not-a-column-lab';shutil.copytree(d,wrong);unchanged(wrong,['column-clear-plan',wrong,r['before']],4)
alias=W/'diff-column-lab-symlink';alias.symlink_to(d,target_is_directory=True)
unchanged(d,['column-clear-plan',alias,r['before']],4)
unchanged(d,['column-clear-plan',str(d)+'/../'+d.name,r['before']],4)
for name in ('versioned-diff.cp','versioned-diff.wal'):
 q=clone(d,'symlink-'+name.replace('.','-'));p=q/name;p.unlink();p.symlink_to(d/name);unchanged(q,['column-clear-plan',q,r['before']],4);unchanged(q,clear(q,r),4)
 q=clone(d,'hardlink-'+name.replace('.','-'));p=q/name;os.link(p,q/'outside-alias');unchanged(q,['column-page',q,r['before'],0,1],4);unchanged(q,clear(q,r),4)
q=clone(d,'missing-wal');(q/'versioned-diff.wal').unlink();unchanged(q,clear(q,r),4)
q=clone(d,'corrupt-wal');p=q/'versioned-diff.wal';x=bytearray(p.read_bytes());x[-1]^=1;p.write_bytes(x);unchanged(q,clear(q,r),4)
# Each successful physical sector write is followed by actual Fs.sync Stable.
# Test-only prior barrier pauses immediately after its exact sync, then kill.
initial=wal(0,m);full=frame(0,m,next);complete=initial+full;lengths=[];at=len(initial)
while at<len(complete):at+=min(512-at%512,len(complete)-at);lengths.append(at)
def kill(d,off):
 gate=d/f'versioned-diff.wal.stop-{off}';marker=d/'versioned-diff.wal.at-barrier';gate.touch()
 p=subprocess.Popen([B,*map(str,clear(d,r))],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  deadline=time.monotonic()+30
  while not marker.exists():
   assert p.poll()is None,(p.returncode,p.communicate())
   if time.monotonic()>deadline:raise RuntimeError('missing stable write barrier')
   time.sleep(.005)
  assert marker.read_bytes()==b'AFTER_STABLE_SYNC'
  p.kill();out,err=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not out
 finally:
  if p.poll()is None:p.kill();p.wait()
 gate.unlink();marker.unlink()
for nth in range(1,len(lengths)+1):
 q=clone(d,f'cut-{nth}');off=lengths[nth-1];kill(q,off);assert pairs(q)==(cp(0,m),complete[:off])
 incomplete=off!=len(complete)
 if incomplete:
  unchanged(q,['column-page',q,r['before'],0,2],6);unchanged(q,['column-clear-plan',q,r['before']],6);unchanged(q,clear(q,r),6)
  unchanged(q,['reconcile-incomplete',q,r['before'],bad,'--discard-unacknowledged-test-tail'],5)
  run(['reconcile-incomplete',q,r['before'],sha(complete[:off]),'--discard-unacknowledged-test-tail'])
  assert pairs(q)==(cp(0,m),initial);assert json.loads(run(clear(q,r)))==r
  assert pairs(q)==(cp(0,m),complete)
 else:unchanged(q,clear(q,r),5)
 check_pages(q,1,next)
 cuts.append(dict(stable_boundary=nth,wal_length=off,incomplete=incomplete))
assert pairs(d)==(cp(0,m),initial) and w.read_bytes()==cp(0,m)
receipt=dict(synthetic_lab_only=True,current_admission=False,live_database=False,native_calls=len(calls),success=sum(c==0 for _,c in calls),expected_refusals=sum(c!=0 for _,c in calls),real_sigkills=len(cuts),cuts=cuts,stable_write_boundaries_total=len(lengths),base_generation=r['before'],purged_generation=r['after'],no_op_generation=r2['after'],removed=r['removed'],preserved=r['preserved'],complete_wal_sha256=sha(complete),plan_sha256=r['plan'],exact_bytes=True)
(W/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True,indent=2))
