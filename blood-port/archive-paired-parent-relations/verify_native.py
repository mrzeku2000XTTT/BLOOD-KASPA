#!/usr/bin/env python3
from pathlib import Path
import hashlib,binascii,json,subprocess,signal,time,os,shutil,sys
E,B,H,C,F,ARCH,OLD,PARTIAL,W=(Path(x).resolve()for x in sys.argv[1:10]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
h=lambda x:hashlib.sha256(x).hexdigest();le=lambda x,n:int(x).to_bytes(n,'little');crc=lambda x:le(binascii.crc32(x),4)
rows=json.loads((C/'REFERENCE-RECEIPT.json').read_text())['records'];cr={x['id']:x for x in rows};relations=json.loads((H/'REFERENCE-RECEIPT.json').read_text())['records'];valid=[x for x in relations if x['complete']]
source=ARCH.read_bytes();assert h(source)=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
fulls={x['row']:x for x in json.loads((F/'OFFSET-RECEIPT.json').read_text())['records']}
def rawrows(m):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
def batchrows(m):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in m.items())
def cp(n,m):
 b=b'KBHCDAT1'+b'\1'+le(n,8)+le(len(m),4)+rawrows(m);return b+crc(b)
def gen(n,m):return h(b'KBHCGEN1'+cp(n,m))
def wal(m):
 b=b'KBPWAL01'+le(0,8)+crc(cp(0,m)[:-4]);return b+crc(b)
def frame(n,m,dst):
 rm={k:v for k,v in m.items()if dst.get(k)!=v};ad={k:v for k,v in dst.items()if m.get(k)!=v};image=cp(n+1,dst)
 body=le(n,8)+le(n+1,8)+crc(cp(n,m)[:-4])+crc(image[:-4])+le(len(rm),2)+le(len(ad),2)+le(len(image),4)+batchrows(rm)+batchrows(ad)+image
 header=b'FRM1'+le(len(body),4);raw=header+crc(header)+body;raw+=crc(raw)
 return bytes(y for x in raw for y in [0xa0|(x>>4),0xa0|(x&15)])
def compact_images(order):
 imgs=[{}];w=wal({})
 for n,c in enumerate(order):
  m=imgs[-1].copy();m[bytes.fromhex(c['key'])]=bytes.fromhex(c['value']);w+=frame(n,imgs[-1],m);imgs.append(m)
 return imgs,w
def expected(n,m,c):
 a=bytes.fromhex(c['ordinary_key']);b=bytes.fromhex(c['reachability_key']);v=bytes.fromhex(c['source_derived_value']);assert a not in m and b not in m
 dst=dict(m);dst[a]=v;dst[b]=v;g=gen(n,m);after=gen(n+1,dst);pre=cr[c['id']]['source_sha']
 pin=h(b'KBHCRP01'+bytes.fromhex(g+after)+a+b+hashlib.sha256(v).digest()+bytes.fromhex(pre))
 return dict(before=g,after=after,plan=pin,**{'from':n,'to':n+1},id=c['id'],ordinaryKey=a.hex(),reachabilityKey=b.hex(),parentValue=v.hex(),archiveRelationsOnly=True,currentAdmission=False),dst
def parent_expected(imgs,rev,c):
 a=bytes.fromhex(c['ordinary_key']);b=bytes.fromhex(c['reachability_key']);v=bytes.fromhex(c['source_derived_value']);pins=[gen(i,m)for i,m in enumerate(imgs)]
 first=next(i for i,m in enumerate(imgs)if a in m);assert first<=rev and all(m[a]==m[b]==v for m in imgs[first:])
 assert all(bytes.fromhex('09'+p)in imgs[first-1] for p in [c['id'],*c['parents']])
 def seal(k):return h(b'KBHCFL01'+k+hashlib.sha256(v).digest()+le(rev,8)+le(first,8)+le(len(pins),8)+bytes.fromhex(''.join(pins)))
 return dict(active=pins[-1],generation=pins[rev],revision=rev,frames=len(imgs)-1,firstRevision=first,firstGeneration=pins[first],predecessor=pins[first-1],ordinaryLineage=seal(a),reachabilityLineage=seal(b),id=c['id'],ordinaryKey=a.hex(),reachabilityKey=b.hex(),parentValue=v.hex(),parents=c['parents'],preimageSha=cr[c['id']]['source_sha'],readOnly=True,archiveRelationsOnly=True,currentAdmission=False)
calls=[];oks=[];kills=[]
def run(args,code=0):
 p=subprocess.run([E,*map(str,args)],capture_output=True,timeout=60);assert p.returncode==code,(args,p.returncode,p.stderr[:200],p.stdout[:400]);calls.append((args[0],code));return p.stdout
def files(d):return {p.name:'link:'+os.readlink(p)if p.is_symlink()else h(p.read_bytes())for p in d.iterdir()if p.is_file()or p.is_symlink()}
def pairs(d):return (d/'header-index.cp').read_bytes(),(d/'header-index.wal').read_bytes()
def unchanged(d,a,code=0,want=None):
 before=files(d);r=run(a,code);assert files(d)==before
 if want is not None:assert json.loads(r)==want,(a,json.loads(r),want)
 return r
def query(d,imgs,rev,c,code=0,archive=ARCH):
 g=gen(len(imgs)-1,imgs[-1]);w=gen(rev,imgs[rev]);want=parent_expected(imgs,rev,c)if not code else None
 r=unchanged(d,['relation-lookup',d,g,rev,w,c['id'],archive],code,want)
 if not code:oks.append(dict(row=c['row'],revision=rev,frame_count=len(imgs)-1,response_sha=h(r)))
def args(d,r,c):return ['relation-apply',d,r['before'],r['after'],r['plan'],c['id'],ARCH,'--archive-parent-pairs-only']
def apply(d,n,m,c):
 r,dst=expected(n,m,c);before=pairs(d);unchanged(d,['relation-plan',d,r['before'],c['id'],ARCH],want=r)
 assert json.loads(run(args(d,r,c)))==r;assert pairs(d)==(before[0],before[1]+frame(n,m,dst));return r,dst
def clone(src,name):d=W/('compact-header-index-lab-'+name);shutil.copytree(src,d);return d
old=OLD/'compact-header-index-lab-complete';oldpin=files(old);partialpin=files(PARTIAL);imgs,base=compact_images(rows);assert pairs(old)==(cp(0,{}),base)
d=clone(old,'relation-sequence');freeze=gen(13,imgs[-1]);bad='00'*32
for c in relations:
 query(d,imgs,13,c,9)
 if not c['complete']:unchanged(d,['relation-plan',d,freeze,c['id'],ARCH],5)
# Known child605/606 parents unavailable in a previously verified
# legitimate differently ordered store: no partial/trusted fallback.
order=[rows[-1],rows[0],rows[7],rows[2]];part_imgs,part_wal=compact_images(order);assert pairs(PARTIAL)==(cp(0,{}),part_wal)
child=next(x for x in valid if x['row']==606);pg=gen(4,part_imgs[-1]);unchanged(PARTIAL,['relation-plan',PARTIAL,pg,child['id'],ARCH],5)
# Native exact five paired records in same existing journal.
rpt=[]
for i,c in enumerate(valid,13):
 m=imgs[-1];r,dst=expected(i,m,c)
 if i==13:
  wrong=args(d,r,c);wrong[3]=bad;unchanged(d,wrong,5)
  wrong=args(d,r,c);wrong[4]=bad;unchanged(d,wrong,5)
  unchanged(d,args(d,r,c)[:-1],2)
  wrong=W/'wrong-source';wrong.write_bytes(source[:-1]);unchanged(d,['relation-plan',d,r['before'],c['id'],wrong],5)
 if i==17:prior=clone(d,'pre-final')
 assert apply(d,i,m,c)==(r,dst);imgs.append(dst)
 unchanged(d,args(d,r,c),5);unchanged(d,['relation-plan',d,r['after'],c['id'],ARCH],5)
 query(d,imgs,i,c,9);query(d,imgs,i+1,c)
 rpt.append(dict(row=c['row'],before=r['before'],after=r['after'],ordinary_key=c['ordinary_key'],reach_key=c['reachability_key'],value=c['source_derived_value'],wal_sha=h(pairs(d)[1])))
final=gen(18,imgs[-1]);allwal=base+b''.join(frame(i,imgs[i],imgs[i+1])for i in range(13,18));assert pairs(d)==(cp(0,{}),allwal)
for i,c in enumerate(valid,14):
 query(d,imgs,18,c);query(d,imgs,i,c);query(d,imgs,i-1,c,9)
 # Original compact/full resolver still works after the extension.
 rr=json.loads(unchanged(d,['full-lookup',d,final,18,final,c['id'],ARCH]))
 assert rr['id']==c['id'] and rr['compactValue']==cr[c['id']]['value'] and rr['frames']==18 and rr['header']==fulls[c['row']]['header'] and rr['currentAdmission']is False
unchanged(d,['relation-lookup',d,bad,13,freeze,valid[0]['id'],ARCH],5)
unchanged(d,['relation-lookup',d,final,19,final,valid[0]['id'],ARCH],8)
unchanged(d,['relation-lookup',d,final,18,bad,valid[0]['id'],ARCH],5)
# Valid physical CRC and matching new generation pin cannot authorize
# a one-sided, wrong-value or orphan pair.
c=valid[0];a=bytes.fromhex(c['ordinary_key']);b=bytes.fromhex(c['reachability_key']);v=bytes.fromhex(c['source_derived_value'])
for name,extra in [('half',{a:v}),('mismatch',{a:v,b:bytes([1])+v[1:-1]+bytes([v[-1]^1])}),('wrong-both',{a:v[:-1]+b'\0',b:v[:-1]+b'\0'})]:
 q=clone(old,name);m={**imgs[13],**extra}
 if m.get(a)==v==m.get(b):m[a]=m[b]=v[:-1]+bytes([v[-1]^1])
 (q/'header-index.wal').write_bytes(base+frame(13,imgs[13],m))
 unchanged(q,['relation-lookup',q,gen(14,m),14,gen(14,m),c['id'],ARCH],4)
q=clone(PARTIAL,'orphan');m0=part_imgs[-1];extra={bytes.fromhex(child['ordinary_key']):bytes.fromhex(child['source_derived_value']),bytes.fromhex(child['reachability_key']):bytes.fromhex(child['source_derived_value'])};m1={**m0,**extra}
(q/'header-index.wal').write_bytes(part_wal+frame(4,m0,m1));unchanged(q,['relation-lookup',q,gen(5,m1),5,gen(5,m1),child['id'],ARCH],4)
q=clone(d,'corrupt-late');p=q/'header-index.wal';z=bytearray(p.read_bytes());z[-1]^=1;p.write_bytes(z);unchanged(q,['relation-lookup',q,final,14,gen(14,imgs[14]),valid[0]['id'],ARCH],4)
# All stable-cut native kills while actual final dual relation rows
# are appended to the existing 17-generation history.
c=valid[-1];r,dst=expected(17,imgs[17],c);prev=pairs(prior)[1];cuts=[];off=len(prev)
while off<len(allwal):off+=min(512-off%512,len(allwal)-off);cuts.append(off)
for i,cut in enumerate(cuts):
 q=clone(prior,f'kill-{i}');gate=q/f'header-index.wal.stop-{cut}';marker=q/'header-index.wal.at-barrier';gate.touch()
 p=subprocess.Popen([B,*map(str,args(q,r,c))],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  until=time.monotonic()+45
  while not marker.exists():
   assert p.poll()is None,(p.returncode,p.communicate());assert time.monotonic()<until;time.sleep(.005)
  assert marker.read_bytes()==b'AFTER_STABLE_SYNC';p.kill();out,err=p.communicate(timeout=10);assert p.returncode==-signal.SIGKILL and not out
 finally:
  if p.poll()is None:p.kill();p.wait()
 gate.unlink();marker.unlink();assert pairs(q)==(cp(0,{}),allwal[:cut]);inc=cut<len(allwal)
 if inc:
  query(q,imgs[:-1],14,valid[0],6);unchanged(q,args(q,r,c),6)
  z=json.loads(run(['reconcile',q,r['before'],h(allwal[:cut]),'--archive-compact-only']));assert z['walSha']==h(prev) and not z['incomplete']
  quarantine=q/f'quarantine-{h(allwal[:cut])}.wal';assert quarantine.read_bytes()==allwal[:cut]
  query(q,imgs[:-1],17,c,9);query(q,imgs[:-1],14,valid[0])
  assert apply(q,17,imgs[17],c)==(r,dst);assert quarantine.read_bytes()==allwal[:cut]
 else:unchanged(q,args(q,r,c),5)
 assert pairs(q)==(cp(0,{}),allwal);query(q,imgs,17,c,9);query(q,imgs,18,c);query(q,imgs,14,valid[0]);kills.append(dict(cut=cut,incomplete=inc))
assert files(old)==oldpin and files(PARTIAL)==partialpin and ARCH.read_bytes()==source
receipt=dict(archiveRelationsOnly=True,currentAdmission=False,original_bincode_executed=False,original_paired_relation_rows=10,actual_complete_parent_children=5,retained_generations=19,unchanged_prior_compact_history=True,final_wal_sha=h(allwal),native_calls=len(calls),success=sum(code==0 for _,code in calls),expected_refusals=sum(code!=0 for _,code in calls),exact_parent_queries=len(oks),real_sigkills=len(kills),crash_cuts=kills,records=rpt,responses=oks)
(W/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt,sort_keys=True,indent=2))
