#!/usr/bin/env python3
from pathlib import Path
import hashlib,binascii,json,subprocess,time,signal,os,sys,shutil
E,B,H,REF,W=(Path(x).resolve()for x in sys.argv[1:6]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
h=lambda x:hashlib.sha256(x).hexdigest();le=lambda x,n:int(x).to_bytes(n,'little');crc=lambda x:le(binascii.crc32(x),4)
rows=json.loads((H/'REFERENCE-RECEIPT.json').read_text())['records'];assert len(rows)==13
def rawrows(m):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
def cp(n,m):
 b=b'KBHCDAT1'+b'\1'+le(n,8)+le(len(m),4)+rawrows(m);return b+crc(b)
def gen(n,m):return h(b'KBHCGEN1'+cp(n,m))
def wal(m):
 b=b'KBPWAL01'+le(0,8)+crc(cp(0,m)[:-4]);return b+crc(b)
def frame(n,m,dst):
 rm={k:v for k,v in m.items()if dst.get(k)!=v};ad={k:v for k,v in dst.items()if m.get(k)!=v};image=cp(n+1,dst)
 body=le(n,8)+le(n+1,8)+crc(cp(n,m)[:-4])+crc(image[:-4])+le(len(rm),2)+le(len(ad),2)+le(len(image),4)+rawrows(rm)+rawrows(ad)+image
 header=b'FRM1'+le(len(body),4);raw=header+crc(header)+body;raw+=crc(raw)
 return bytes(y for x in raw for y in [0xa0|(x>>4),0xa0|(x&15)])
def expected(n,m,c):
 k=bytes.fromhex(c['key']);v=bytes.fromhex(c['value']);assert k not in m
 dst=dict(m);dst[k]=v;a=gen(n,m);b=gen(n+1,dst);pin=h(b'KBHCPIN1'+bytes.fromhex(a+b+c['key']+c['value']+c['source_sha']))
 return dict(before=a,after=b,plan=pin,**{'from':n,'to':n+1},id=c['id'],key=c['key'],value=c['value'],archiveCompactOnly=True,currentAdmission=False),dst
calls=[];kills=[];history=0
def run(args,code=0):
 p=subprocess.run([E,*map(str,args)],capture_output=True,timeout=60);assert p.returncode==code,(args,p.returncode,p.stderr[:200],p.stdout[:300]);calls.append((args[0],code));return p.stdout
def files(d):return {p.name:'link:'+os.readlink(p)if p.is_symlink()else h(p.read_bytes())for p in d.iterdir()if p.is_file()or p.is_symlink()}
def pairs(d):return (d/'header-index.cp').read_bytes(),(d/'header-index.wal').read_bytes()
def unchanged(d,a,code=0,want=None):
 before=files(d);r=run(a,code);assert files(d)==before
 if want is not None:assert json.loads(r)==want,(a,json.loads(r),want)
def init(name,proper=True):
 d=W/(('compact-header-index-lab-'if proper else'wrong-index-')+name);d.mkdir()
 if proper:run(['init',d,gen(0,{}),'--archive-compact-only']);assert pairs(d)==(cp(0,{}),wal({}))
 else:unchanged(d,['init',d,gen(0,{}),'--archive-compact-only'],4)
 return d
def pre(c):return REF/f'row-{c["row"]}.pre'
def args(d,r,c):return ['apply',d,r['before'],r['after'],r['plan'],c['id'],pre(c),'--archive-compact-only']
def read(d,active,n,m,c,frames):
 global history
 k=bytes.fromhex(c['key']);v=m.get(k);want=dict(active=active,generation=gen(n,m),revision=n,frames=frames,id=c['id'],key=c['key'],value=v.hex()if v else None,fields={k:c[k]for k in('daa','timestamp','bits','blue')}if v else None,archiveCompactOnly=True,currentAdmission=False)
 unchanged(d,['lookup',d,active,n,gen(n,m),c['id']],want=want);history+=1
def apply(d,n,m,c):
 r,dst=expected(n,m,c);before=pairs(d)
 unchanged(d,['plan',d,r['before'],c['id'],pre(c)],want=r)
 assert json.loads(run(args(d,r,c)))==r
 assert pairs(d)==(before[0],before[1]+frame(n,m,dst))
 return r,dst
m={};images=[m];d=init('complete');bad='00'*32;report=[]
for n,c in enumerate(rows):
 r,dst=expected(n,m,c)
 if n==0:
  unchanged(d,['init',d,r['before'],'--archive-compact-only'],7)
  unchanged(d,['plan',d,bad,c['id'],pre(c)],5)
  unchanged(d,['plan',d,r['before'],rows[1]['id'],pre(c)],5)
  fake=W/'fake';fake.write_bytes(pre(c).read_bytes()+b'\0');unchanged(d,['plan',d,r['before'],c['id'],fake],5)
  link=W/'source-link';link.symlink_to(pre(c));unchanged(d,['plan',d,r['before'],c['id'],link],4)
  wrong=args(d,r,c);wrong[3]=bad;unchanged(d,wrong,5)
  wrong=args(d,r,c);wrong[4]=bad;unchanged(d,wrong,5)
  unchanged(d,args(d,r,c)[:-1],2)
  read(d,r['before'],0,m,c,0)
 if n==12:prior=W/'compact-header-index-lab-prior';shutil.copytree(d,prior)
 assert apply(d,n,m,c)==(r,dst)
 unchanged(d,args(d,r,c),5)
 unchanged(d,['plan',d,r['after'],c['id'],pre(c)],5)
 read(d,r['after'],n,m,c,n+1);read(d,r['after'],n+1,dst,c,n+1)
 images.append(dst);m=dst
 report.append(dict(row=c['row'],key=c['key'],value=c['value'],generation=r['after'],wal_sha=h(pairs(d)[1])))
allwal=wal({})+b''.join(frame(n,images[n],images[n+1])for n in range(13));final=gen(13,m)
assert pairs(d)==(cp(0,{}),allwal)
for n in (0,1,4,7,10,12,13):
 for i in (0,4,7,12):read(d,final,n,images[n],rows[i],13)
unknown=dict(id='ff'*32,key='09'+'ff'*32);read(d,final,13,m,unknown,13)
unchanged(d,['lookup',d,final,14,final,rows[0]['id']],8)
unchanged(d,['lookup',d,bad,0,gen(0,{}),rows[0]['id']],5)
unchanged(d,['lookup',d,final,0,bad,rows[0]['id']],5)
# Reconstructed valid CRC WAL frame with forged compact metadata or
# remove+new shape must fail closed even when the active digest is exact.
for name,dst in [('bad-value',{bytes.fromhex(rows[0]['key']):bytes(28)}),('unknown-key',{bytes([9])+bytes(32):bytes(28)})]:
 q=init(name);(q/'header-index.wal').write_bytes(wal({})+frame(0,{},dst));unchanged(q,['lookup',q,gen(1,dst),0,gen(0,{}),rows[0]['id']],4)
q=init('bad-later');x=(q/'header-index.wal');x.write_bytes(wal({})+frame(0,{},images[1])+frame(1,images[1],{bytes.fromhex(rows[1]['key']):bytes.fromhex(rows[1]['value'])}));unchanged(q,['lookup',q,gen(2,{bytes.fromhex(rows[1]['key']):bytes.fromhex(rows[1]['value'])}),0,gen(0,{}),rows[0]['id']],4)
q=init('link');p=q/'header-index.wal';back=W/'backing';p.rename(back);p.symlink_to(back);unchanged(q,['plan',q,gen(0,{}),rows[0]['id'],pre(rows[0])],4)
q=init('hardlink');os.link(q/'header-index.cp',q/'alias');unchanged(q,['plan',q,gen(0,{}),rows[0]['id'],pre(rows[0])],4)
init('wrong',False)
# All native stable append cuts on real thirteenth header index insert.
c=rows[-1];old=images[12];r,dst=expected(12,old,c);base=pairs(prior)[1];assert allwal==base+frame(12,old,dst)
cuts=[];at=len(base)
while at<len(allwal):at+=min(512-at%512,len(allwal)-at);cuts.append(at)
for i,cut in enumerate(cuts):
 q=W/f'compact-header-index-lab-cut-{i}';shutil.copytree(prior,q);gate=q/f'header-index.wal.stop-{cut}';marker=q/'header-index.wal.at-barrier';gate.touch()
 p=subprocess.Popen([B,*map(str,args(q,r,c))],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  until=time.monotonic()+45
  while not marker.exists():
   assert p.poll()is None,(p.returncode,p.communicate());assert time.monotonic()<until;time.sleep(.005)
  assert marker.read_bytes()==b'AFTER_STABLE_SYNC';p.kill();out,err=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not out
 finally:
  if p.poll()is None:p.kill();p.wait()
 gate.unlink();marker.unlink();assert pairs(q)==(cp(0,{}),allwal[:cut]);inc=cut<len(allwal)
 active=r['before']if inc else r['after']
 info=dict(generation=active,walSha=h(allwal[:cut]),validBytes=len(base)if inc else len(allwal),totalBytes=cut,incomplete=inc,revision=12 if inc else 13,currentAdmission=False)
 unchanged(q,['recover-info',q],want=info)
 if inc:
  unchanged(q,['plan',q,active,c['id'],pre(c)],6);unchanged(q,args(q,r,c),6)
  data=json.loads(run(['reconcile',q,active,h(allwal[:cut]),'--archive-compact-only']));assert data['walSha']==h(base) and not data['incomplete']
  quarantine=q/f'quarantine-{h(allwal[:cut])}.wal';assert quarantine.read_bytes()==allwal[:cut]
  read(q,active,12,old,c,12);assert apply(q,12,old,c)==(r,dst);assert quarantine.read_bytes()==allwal[:cut]
 else:unchanged(q,args(q,r,c),5)
 assert pairs(q)==(cp(0,{}),allwal)
 read(q,final,12,old,c,13);read(q,final,13,dst,c,13);kills.append(dict(cut=cut,incomplete=inc))
receipt=dict(archive_compact_only=True,current_admission=False,original_bincode_executed=False,actual_archive_headers=13,native_calls=len(calls),success=sum(code==0 for _,code in calls),expected_refusals=sum(code!=0 for _,code in calls),cold_reads=history,real_sigkills=len(kills),crash_cuts=kills,retained_generations=14,final_wal_sha=h(allwal),original_checkpoint_preserved=True,records=report)
(W/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True,indent=2))
