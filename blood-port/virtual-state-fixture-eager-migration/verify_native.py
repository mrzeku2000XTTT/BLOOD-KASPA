#!/usr/bin/env python3
"""Independent exact native singleton migration byte oracle + actual stable cut kills."""
from pathlib import Path
import hashlib,binascii,json,subprocess,time,signal,os,sys,shutil
E,B,SEED,V,W=(Path(x).resolve()for x in sys.argv[1:6]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
h=lambda x:hashlib.sha256(x).hexdigest();le=lambda x,n:int(x).to_bytes(n,'little');crc=lambda x:le(binascii.crc32(x),4)
L=b'\x1c';K=b'\x1c\x01';other={b'\x16':le(7,8),b'\x1b'+b'x'*32+b'\0':b'q'*61}
cases=json.loads((V/'REFERENCE-RECEIPT.json').read_text())['cases'];assert len(cases)==5
def rows(m):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
def cp(n,m):
 b=b'KBSGLDB1'+b'\x01'+le(n,8)+le(len(m),4)+rows(m);return b+crc(b)
def gen(n,m):return h(b'KBSGLGEN'+cp(n,m))
def wal(m):
 b=b'KBPWAL01'+le(0,8)+crc(cp(0,m)[:-4]);return b+crc(b)
def frame(n,m,next):
 rm={k:v for k,v in m.items()if next.get(k)!=v};ad={k:v for k,v in next.items()if m.get(k)!=v};image=cp(n+1,next)
 body=le(n,8)+le(n+1,8)+crc(cp(n,m)[:-4])+crc(image[:-4])+le(len(rm),2)+le(len(ad),2)+le(len(image),4)+rows(rm)+rows(ad)+image
 header=b'FRM1'+le(len(body),4);raw=header+crc(header)+body;raw+=crc(raw)
 return bytes(y for x in raw for y in [0xa0|(x>>4),0xa0|(x&15)])
def expected(n,m,c):
 legacy=c['legacy'];raw=m[L if legacy else K];projected=bytes.fromhex(c['projected']);assert raw==bytes.fromhex(c['raw'])
 dest={k:v for k,v in m.items()if not(legacy and k==L)}
 if legacy:dest[K]=projected
 nxt=n+legacy;a=gen(n,m);b=gen(nxt,dest)
 pin=h(b'KBSGLVF1'+bytes([0 if legacy else 1])+bytes.fromhex(a+b+h(raw)+h(projected)))
 return dict(before=a,after=b,plan=pin,**{'from':n,'to':nxt},origin='legacy'if legacy else'live',rawSha=h(raw),projectedSha=h(projected),physicalOps=2 if legacy else 0,fixtureOnly=True,currentAdmission=False),dest
calls=[];kills=[];reports=[];historical=0
def run(args,code=0,exe=E):
 p=subprocess.run([exe,*map(str,args)],capture_output=True,timeout=30)
 assert p.returncode==code,(args,p.returncode,p.stderr[:300],p.stdout[:500]);calls.append((str(args[0]),code,exe==SEED));return p.stdout
def files(d):return {p.name:'link:'+os.readlink(p)if p.is_symlink()else h(p.read_bytes())for p in d.iterdir()if p.is_file()or p.is_symlink()}
def pairs(d):return ((d/'singleton.cp').read_bytes(),(d/'singleton.wal').read_bytes())
def unchanged(d,args,code=0,want=None,exe=E):
 before=files(d);r=run(args,code,exe);assert files(d)==before,(args,files(d),before)
 if want is not None:assert json.loads(r)==want,(args,json.loads(r),want)
 return r
def init(name,items,exact=True):
 d=W/(('singleton-history-lab-virtual-fixture-'if exact else'singleton-history-lab-nonfixture-')+name);d.mkdir();m={**other,**items}
 s=W/('seed-'+name);s.write_bytes(cp(0,m));run(['seed',d,s,gen(0,m),'--synthetic-owner'],exe=SEED)
 assert pairs(d)==(cp(0,m),wal(m));return d,m
def args(d,r):return ['fixture-apply',d,r['before'],r['after'],r['plan'],'--source-derived-fixture-only']
def hist(d,active,n,m,c):
 global historical
 b=unchanged(d,['typed-owner-review',d,active,n,gen(n,m)])
 v=json.loads(b);assert v['active']==active and v['generation']==gen(n,m) and v['revision']==n and not v['currentAdmission'] and v['readOnly']
 assert v['origin']==('legacy'if c['legacy']else'live') and v['rawSha']==h(bytes.fromhex(c['raw'])) and v['projectedSha']==h(bytes.fromhex(c['projected'])) and v['failure']is None
 historical+=1
def apply(d,n,m,c):
 r,dst=expected(n,m,c);before=pairs(d)
 unchanged(d,['fixture-plan',d,r['before']],want=r)
 assert json.loads(run(args(d,r)))==r
 assert pairs(d)==(before[0],before[1]+(frame(n,m,dst)if r['physicalOps']else b''))
 return r,dst
def cur(c):return {**c,'raw':c['projected'],'legacy':False}
for i,c in enumerate(cases):
 d,m=init(c['name'],{L if c['legacy']else K:bytes.fromhex(c['raw'])})
 r,dst=expected(0,m,c);bad='00'*32
 unchanged(d,['fixture-plan',d,bad],5)
 unchanged(d,['fixture-apply',d,r['before'],bad,r['plan'],'--source-derived-fixture-only'],5)
 unchanged(d,['fixture-apply',d,r['before'],r['after'],bad,'--source-derived-fixture-only'],5)
 unchanged(d,args(d,r)[:-1],2)
 unchanged(d,args(d,r)+['unexpected'],2)
 hist(d,r['before'],0,m,c)
 assert apply(d,0,m,c)==(r,dst)
 if c['legacy']:
  assert L not in dst and dst[K].hex()==c['projected']
  unchanged(d,args(d,r),5)
  hist(d,r['after'],0,m,c);hist(d,r['after'],1,dst,cur(c))
  assert apply(d,1,dst,cur(c))[1]==dst
 else:
  assert dst==m and pairs(d)==(cp(0,m),wal(m))
  hist(d,r['after'],0,m,c)
 reports.append(dict(name=c['name'],before=r['before'],after=r['after'],raw_sha=r['rawSha'],projected_sha=r['projectedSha'],wal_sha=h(pairs(d)[1]),bytes=len(pairs(d)[1]),physical_steps=r['physicalOps']))
# Exact live value wins over legacy. No physical delete on live read.
c=cases[3];d,m=init('dual-live',{L:bytes.fromhex(cases[0]['raw']),K:bytes.fromhex(c['raw'])});r,dst=apply(d,0,m,c);assert dst==m and r['physicalOps']==0;hist(d,r['after'],0,m,c)
# Missing/corrupt live never silently falls back; valid but unpinned
# typed row also refuses rather than broadening source-derived parity.
for name,items,code in [('missing',{},9),('malformed-legacy',{L:b'\xcc'},10),('corrupt-live',{L:bytes.fromhex(cases[0]['raw']),K:b'\xcc'},10)]:
 d,m=init(name,items);unchanged(d,['fixture-plan',d,gen(0,m)],code)
for k,c in [(L,cases[0]),(K,cases[3])]:
 z=bytearray(bytes.fromhex(c['raw']));z[8]^=1;p=W/f'valid-unpinned-{k.hex()}.row';p.write_bytes(z)
 assert json.loads(run(['inspect',k.hex(),p]))['currentAdmission']is False
 d,m=init('unknown-'+k.hex(),{k:bytes(z)});unchanged(d,['fixture-plan',d,gen(0,m)],11)
d,m=init('wrong-scope',{L:bytes.fromhex(cases[0]['raw'])},False);unchanged(d,['fixture-plan',d,gen(0,m)],4)
d,m=init('hardlink',{L:bytes.fromhex(cases[0]['raw'])});os.link(d/'singleton.cp',d/'alias');unchanged(d,['fixture-plan',d,gen(0,m)],4)
d,m=init('symlink',{L:bytes.fromhex(cases[0]['raw'])});p=d/'singleton.wal';bak=W/'backing-wal';p.rename(bak);p.symlink_to(bak);unchanged(d,['fixture-plan',d,gen(0,m)],4)
d,m=init('corrupt-after',{L:bytes.fromhex(cases[0]['raw'])});r,dst=apply(d,0,m,cases[0]);p=d/'singleton.wal';z=bytearray(p.read_bytes());z[-1]^=1;p.write_bytes(z)
unchanged(d,['typed-owner-review',d,r['after'],0,r['before']],4);unchanged(d,['fixture-plan',d,r['after']],4)
# Real stable sync kill at every physical frame cut on smallest legacy
# original source-derived row. Complete acknowledged state at final
# cut; previous legacy state at incomplete cuts, with exact quarantine
# by existing synthetic owner (not a permissive typed migration).
d,m=init('crash-base',{L:bytes.fromhex(cases[0]['raw'])});c=cases[0];r,dst=expected(0,m,c);base=wal(m);full=base+frame(0,m,dst)
cuts=[];a=len(base)
while a<len(full):a+=min(512-a%512,len(full)-a);cuts.append(a)
for i,cut in enumerate(cuts,1):
 q=W/f'singleton-history-lab-virtual-fixture-cut-{i}';shutil.copytree(d,q)
 gate=q/f'singleton.wal.stop-{cut}';marker=q/'singleton.wal.at-barrier';gate.touch()
 p=subprocess.Popen([B,*map(str,args(q,r))],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  end=time.monotonic()+30
  while not marker.exists():
   assert p.poll()is None,(i,p.returncode,p.communicate())
   assert time.monotonic()<end,(i,'no barrier');time.sleep(.005)
  assert marker.read_bytes()==b'AFTER_STABLE_SYNC'
  p.kill();out,err=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not out
 finally:
  if p.poll()is None:p.kill();p.wait()
 gate.unlink();marker.unlink();assert pairs(q)==(cp(0,m),full[:cut])
 incomplete=cut<len(full);active=r['before']if incomplete else r['after']
 recover=dict(generation=active,walSha=h(full[:cut]),validBytes=len(base)if incomplete else len(full),totalBytes=cut,incomplete=incomplete,revision=0 if incomplete else 1,currentAdmission=False)
 unchanged(q,['recover-info',q],want=recover,exe=SEED)
 if incomplete:
  unchanged(q,['fixture-plan',q,active],6);unchanged(q,args(q,r),6);unchanged(q,['typed-owner-review',q,active,0,r['before']],6)
  ret=run(['reconcile',q,active,h(full[:cut]),'--preserve-incomplete-history'],exe=SEED);assert not json.loads(ret)['incomplete']
  quarantine=q/f'quarantine-{h(full[:cut])}.wal';assert quarantine.read_bytes()==full[:cut]
  assert pairs(q)==(cp(0,m),base)
  hist(q,active,0,m,c);assert apply(q,0,m,c)==(r,dst);assert quarantine.read_bytes()==full[:cut]
 else:unchanged(q,args(q,r),5)
 assert pairs(q)==(cp(0,m),full)
 hist(q,r['after'],0,m,c);hist(q,r['after'],1,dst,cur(c))
 assert apply(q,1,dst,cur(c))[1]==dst
 kills.append(dict(cut=cut,incomplete=incomplete,exact_final_wal_sha=h(full)))
assert pairs(d)==(cp(0,m),base)
receipt=dict(fixture_only=True,current_admission=False,full_serde_bincode_library_executed=False,source_derived_legacy_migrations=3,source_derived_direct_current_cases=2,native_calls=len(calls),success=sum(code==0 for _,code,_ in calls),expected_refusals=sum(code!=0 for _,code,_ in calls),previous_seed_recovery_calls=sum(seed for _,_,seed in calls),historical_reads=historical,real_sigkills=len(kills),all_complete_history_and_unrelated_rows_preserved=True,crash_cuts=kills,records=reports)
(W/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True,indent=2))
