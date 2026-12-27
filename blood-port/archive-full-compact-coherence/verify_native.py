#!/usr/bin/env python3
"""Full archive+compact lookup over prior exact native owner; genuine restart cuts."""
from pathlib import Path
import hashlib,binascii,json,subprocess,time,signal,os,sys,shutil
E,B,C,H,ARCH,REF,OLD,W=(Path(x).resolve()for x in sys.argv[1:9]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
h=lambda x:hashlib.sha256(x).hexdigest();le=lambda x,n:int(x).to_bytes(n,'little');crc=lambda x:le(binascii.crc32(x),4)
rows=json.loads((C/'REFERENCE-RECEIPT.json').read_text())['records'];ofs=json.loads((H/'OFFSET-RECEIPT.json').read_text());actual={r['row']:r for r in ofs['records']};source=ARCH.read_bytes();assert h(source)==ofs['sourceSha']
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
def oracle(order):
 images=[{}];w=wal({})
 for n,c in enumerate(order):
  _,m=expected(n,images[-1],c);w+=frame(n,images[-1],m);images.append(m)
 return images,w
def first_receipt(images,rev,c):
 pins=[gen(n,m)for n,m in enumerate(images)];key=bytes.fromhex(c['key']);v=bytes.fromhex(c['value']);first=next(i for i,m in enumerate(images) if key in m)
 assert first<=rev and all(m.get(key)==v for m in images[first:])
 pin=h(b'KBHCFL01'+key+hashlib.sha256(v).digest()+le(rev,8)+le(first,8)+le(len(pins),8)+bytes.fromhex(''.join(pins)))
 f=actual[c['row']];raw=source[f['preimageOffset']:f['preimageOffset']+f['preimageBytes']]
 assert h(raw)==f['preimageSha'] and hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).hexdigest()==c['id']
 return dict(active=pins[-1],generation=pins[rev],revision=rev,frames=len(images)-1,firstRevision=first,firstGeneration=pins[first],predecessor=pins[first-1],lineage=pins,lineagePin=pin,id=c['id'],compactKey=c['key'],compactValue=c['value'],archiveSha=ofs['sourceSha'],archiveRow=c['row'],frameOffset=f['frameOffset'],preimageSha=f['preimageSha'],canonicalPreimage=raw.hex(),header=f['header'],readOnly=True,archiveCompactOnly=True,currentAdmission=False)
calls=[];oks=[];kills=[]
def run(args,code=0):
 p=subprocess.run([E,*map(str,args)],capture_output=True,timeout=60);assert p.returncode==code,(args,p.returncode,p.stderr[:200],p.stdout[:400]);calls.append((args[0],code));return p.stdout
def files(d):return {p.name:'link:'+os.readlink(p)if p.is_symlink()else h(p.read_bytes())for p in d.iterdir()if p.is_file()or p.is_symlink()}
def pairs(d):return (d/'header-index.cp').read_bytes(),(d/'header-index.wal').read_bytes()
def unchanged(d,a,code=0,want=None):
 before=files(d);r=run(a,code);assert files(d)==before
 if want is not None:assert json.loads(r)==want,(a,json.loads(r),want)
 return r
def query(d,imgs,rev,c,code=0,arch=ARCH):
 g=gen(len(imgs)-1,imgs[-1]);want=gen(rev,imgs[rev]);a=['full-lookup',d,g,rev,want,c['id'],arch]
 expected=first_receipt(imgs,rev,c)if not code else None;r=unchanged(d,a,code,expected)
 if not code:oks.append(dict(row=c['row'],revision=rev,frames=len(imgs)-1,first=expected['firstRevision'],lineage=expected['lineagePin'],response_sha=h(r)))
def pre(c):return REF/f'row-{c["row"]}.pre'
def args(d,r,c):return ['apply',d,r['before'],r['after'],r['plan'],c['id'],pre(c),'--archive-compact-only']
def insert(d,n,m,c):
 r,dst=expected(n,m,c);before=pairs(d)
 unchanged(d,['plan',d,r['before'],c['id'],pre(c)],want=r);assert json.loads(run(args(d,r,c)))==r
 assert pairs(d)==(before[0],before[1]+frame(n,m,dst));return dst
def clone(src,name):d=W/('compact-header-index-lab-'+name);shutil.copytree(src,d);return d
old=OLD/'compact-header-index-lab-complete';prior=OLD/'compact-header-index-lab-prior';oldpin=files(old);priorpin=files(prior)
imgs,full=oracle(rows);assert pairs(old)==(cp(0,{}),full);assert pairs(prior)==(cp(0,{}),oracle(rows[:-1])[1]);final=gen(13,imgs[-1])
# Every imported archived header is returned at its first presence and
# active generation; source alone cannot make it present one step early.
for i,c in enumerate(rows):
 query(old,imgs,i+1,c);query(old,imgs,13,c);query(old,imgs,i,c,9)
# Deliberately check a previous native process crash/recovery result.
for i in range(4):
 q=OLD/f'compact-header-index-lab-cut-{i}';before=files(q);assert pairs(q)==(cp(0,{}),full)
 query(q,imgs,13,rows[-1]);query(q,imgs,12,rows[-1],9);assert files(q)==before
c=rows[0];bad='00'*32
unchanged(old,['full-lookup',old,bad,0,gen(0,{}),c['id'],ARCH],5)
unchanged(old,['full-lookup',old,final,14,final,c['id'],ARCH],8)
unchanged(old,['full-lookup',old,final,1,bad,c['id'],ARCH],5)
unchanged(old,['full-lookup',old,final,13,final,'ff'*32,ARCH],9)
# Native nofollow and whole-source pin; same size altered source, shorter
# and oversized source; alias/hardlink and path not absolute.
wrong=W/'wrong-source';a=bytearray(source);a[-1]^=1;wrong.write_bytes(a);query(old,imgs,13,c,5,wrong)
short=W/'short-source';short.write_bytes(source[:-1]);query(old,imgs,13,c,5,short)
extra=W/'extra-source';extra.write_bytes(source+b'\0');query(old,imgs,13,c,4,extra)
link=W/'source-link';link.symlink_to(ARCH);query(old,imgs,13,c,4,link)
# Hardlink an own private copy only; never touch shared reference inode.
alias=W/'source-private';alias.write_bytes(source);hard=W/'source-hardlink';os.link(alias,hard);query(old,imgs,13,c,4,hard)
missing=W/'missing-source';query(old,imgs,13,c,4,missing)
# Corrupt complete WAL, valid-CRC row value mismatch in earlier frame,
# stale history path despite a caller-provided exact generation pin.
q=clone(old,'corrupt-last');p=q/'header-index.wal';a=bytearray(p.read_bytes());a[-1]^=1;p.write_bytes(a);query(q,imgs,13,c,4)
for name in ('bad-value','unknown-key','bad-later'):
 q=OLD/f'compact-header-index-lab-{name}';unchanged(q,['full-lookup',q,final,0,gen(0,{}),c['id'],ARCH],4)
# Actual order of local import, not archive chronology, determines
# first-presence. Keep a different true native history in isolated lab.
order=[rows[-1],rows[0],rows[7],rows[2]];new=W/'compact-header-index-lab-reorder';new.mkdir();run(['init',new,gen(0,{}),'--archive-compact-only']);reordered=[{}]
for i,c in enumerate(order):reordered.append(insert(new,i,reordered[-1],c))
expected_images,reorder_wal=oracle(order);assert expected_images==reordered and pairs(new)==(cp(0,{}),reorder_wal)
for i,c in enumerate(order):
 query(new,reordered,i+1,c);query(new,reordered,len(order),c);query(new,reordered,i,c,9)
query(new,reordered,len(order),rows[1],9)
# New true stable-cut process interruption at every cut of final header,
# then the same new native executable reopens and verifies full coherence.
c=rows[-1];r,dst=expected(12,imgs[12],c);base=pairs(prior)[1];cuts=[];at=len(base)
while at<len(full):at+=min(512-at%512,len(full)-at);cuts.append(at)
for i,cut in enumerate(cuts):
 q=clone(prior,f'new-cut-{i}');gate=q/f'header-index.wal.stop-{cut}';marker=q/'header-index.wal.at-barrier';gate.touch()
 p=subprocess.Popen([B,*map(str,args(q,r,c))],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  until=time.monotonic()+45
  while not marker.exists():
   assert p.poll()is None,(p.returncode,p.communicate());assert time.monotonic()<until;time.sleep(.005)
  assert marker.read_bytes()==b'AFTER_STABLE_SYNC';p.kill();out,err=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not out
 finally:
  if p.poll()is None:p.kill();p.wait()
 gate.unlink();marker.unlink();assert pairs(q)==(cp(0,{}),full[:cut]);inc=cut<len(full)
 active=r['before']if inc else r['after']
 if inc:
  # A full source lookup is refused even for an earlier admitted header
  # while journal's newest generation is uncertain.
  query(q,imgs[:-1],12,rows[0],6);query(q,imgs[:-1],12,c,6)
  data=json.loads(run(['reconcile',q,active,h(full[:cut]),'--archive-compact-only']));assert data['walSha']==h(base) and not data['incomplete']
  quarantine=q/f'quarantine-{h(full[:cut])}.wal';assert quarantine.read_bytes()==full[:cut]
  query(q,imgs[:-1],12,c,9);query(q,imgs[:-1],12,rows[0])
  assert insert(q,12,imgs[12],c)==dst and quarantine.read_bytes()==full[:cut]
 else:unchanged(q,args(q,r,c),5)
 assert pairs(q)==(cp(0,{}),full)
 query(q,imgs,12,c,9);query(q,imgs,13,c);query(q,imgs,1,rows[0]);kills.append(dict(cut=cut,incomplete=inc))
assert files(old)==oldpin and files(prior)==priorpin and ARCH.read_bytes()==source
receipt=dict(readOnlyFullLookup=True,archiveCompactOnly=True,currentAdmission=False,native_calls=len(calls),success=sum(code==0 for _,code in calls),expected_refusals=sum(code!=0 for _,code in calls),exact_full_coherent_responses=len(oks),real_sigkills=len(kills),crash_cuts=kills,unchanged_previous_actual_stores=True,archive_sha=h(source),reordered_imports=len(order),retained_generations=14,final_wal_sha=h(full),responses=oks)
(W/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True,indent=2))
