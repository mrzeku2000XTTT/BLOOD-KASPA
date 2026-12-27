#!/usr/bin/env python3
"""Independent response/cursor oracle and genuine cold native query lab. No peer or database writer."""
import base64,gzip,hashlib,json,os,subprocess,sys,shutil,concurrent.futures
from pathlib import Path
E,P,A,PRIOR,W=(Path(x).resolve()for x in sys.argv[1:6])
h=lambda b:hashlib.sha256(b).hexdigest()
le=lambda v,w:int(v).to_bytes(w,'little')
assert [v.split(':')[0].strip()for v in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
W.mkdir(mode=0o700)
raw=gzip.decompress(base64.b64decode((P/'archive-full-selected-chain-regression-oracle/source-receipt.json.gz.b64').read_bytes()))
assert h(raw)=='5018cd4c961b50fe454d7de1415db6b5d3c814a9b1661b6eb6a15c3836983870'
o=json.loads(raw);checks=o['checkpoints'];paths={int(k):v['selected_ids']for k,v in o['selectchains'].items()}
disk=json.loads((P/'archive-joint-physical-crash-lab/oracle.json').read_text())
expectedfiles=dict(disk['objects']);expectedfiles['active.manifest']=checks[-1]['joint_generation']
def files(d):return {p.name.removeprefix('arch-'):h(p.read_bytes())for p in d.glob('arch-*') if p.is_file()}
assert files(PRIOR)==expectedfiles
assert h(A.read_bytes())=='f7c5bebea0f82986bab2c0e58d370504abcb11e490e93aeed5bd263d25973b73'
def private_copy(label,step=None,damage=False):
 d=W/label;d.mkdir(mode=0o700)
 for p in PRIOR.glob('arch-*'):assert p.is_file()and not p.is_symlink();shutil.copyfile(p,d/p.name)
 if step is not None:
  # An authorized private archived view of a genuinely committed earlier
  # generation, not a new commit/authority and never mutating prior store.
  old=checks[step]['joint_generation'];shutil.copyfile(d/f'arch-chain-manifest-{old}',d/'arch-active.manifest')
 if damage:
  p=d/f"arch-chain-manifest-{checks[2]['joint_generation']}";b=bytearray(p.read_bytes());b[0]^=1;p.write_bytes(b)
 for p in d.iterdir():p.chmod(0o444)
 d.chmod(0o555);return d
def token(a,b,direction,limit,off):
 v= b'KBCDEL01'+le(a['row'],8)+le(b['row'],8)+bytes.fromhex(a['joint_generation'])+bytes.fromhex(b['joint_generation'])+bytes([direction=='R'])+le(limit,2)+le(off,8)
 return (v+hashlib.sha256(v).digest()).hex()
def line(a,b,direction='A',limit=7,c='-'):
 return f"archive-delta {a['row']} {a['joint_generation']} {b['row']} {b['joint_generation']} {direction} {limit} {c}"
def error(i,e):return dict(request=i,error=e,archiveOnly=True,currentAdmission=False)
def page(i,a,b,direction,limit,off):
 old,new=paths[a['row']],paths[b['row']];n=0
 while n<min(len(old),len(new))and old[n]==new[n]:n+=1
 assert n>0
 arr=list(enumerate(old[n:],n))[::-1] if direction=='R' else list(enumerate(new[n:],n))
 stop=min(off+limit,len(arr))
 return dict(request=i,fromRow=a['row'],toRow=b['row'],fromGeneration=a['joint_generation'],toGeneration=b['joint_generation'],commonHeight=n-1,commonId=old[n-1],removedCount=len(old)-n,addedCount=len(new)-n,direction='removed'if direction=='R'else'added',offset=off,limit=limit,entries=[dict(height=h,id=v)for h,v in arr[off:stop]],nextCursor=token(a,b,direction,limit,stop)if stop<len(arr)else None,archiveOnly=True,currentAdmission=False),len(arr)
def suite():
 q=[];expected=[]
 def positive(a,b,direction,limit,off=0):
  i=len(q);q.append(line(a,b,direction,limit,token(a,b,direction,limit,off)if off else '-'));response,total=page(i,a,b,direction,limit,off);expected.append(response);return response,total
 def neg(s,e):i=len(q);q.append(s);expected.append(error(i,e))
 return q,expected,positive,neg
finaldir=private_copy('final')
q,expected,yes,no=suite()
# All six actual committed old generations against latest active. Use
# independently calculated cursor tokens for every following page and
# assert actual generated tokens match them exactly.
for a in checks:
 for dr in ['R','A']:
  response,total=yes(a,checks[-1],dr,8)
  for off in range(8,total,8):yes(a,checks[-1],dr,8,off)
# An explicitly requested terminal offset is permitted and empty.
_,total=page(0,checks[0],checks[-1],'A',8,0)
yes(checks[0],checks[-1],'A',8,total)
no(line(checks[0],checks[5],'A',8,token(checks[0],checks[5],'A',8,5001)),'Bounds')
t=token(checks[0],checks[5],'A',8,8)
no(line(checks[4],checks[5],'A',8,t),'InvalidRequest') # exact repeated tip, different from-generation
no(line(checks[0],checks[5],'R',8,t),'InvalidRequest')
no(line(checks[0],checks[5],'A',9,t),'InvalidRequest')
no(line(checks[0],checks[5],'A',8,t[:-1]+('0'if t[-1]!='0'else'1')),'InvalidRequest')
no(line(checks[0],checks[5],'A',8,t[:-2]),'InvalidRequest')
no('current','InvalidRequest')
no(line(checks[0],checks[5]).replace('692 ','0692 ',1),'InvalidRequest')
no(line(checks[0],checks[5]).replace(' A 7 ',' A 129 '),'InvalidRequest')
wrong=dict(checks[0]);wrong['row']=691;no(line(wrong,checks[5]),'Identity')
wrong=dict(checks[5]);wrong['joint_generation']=checks[3]['joint_generation'];no(line(checks[0],wrong),'Stale')
assert len(q)<=64,len(q)
fjob=(finaldir,q,expected)
sib=private_copy('equal-root-sibling',1);q,expected,yes,no=suite()
yes(checks[0],checks[1],'R',1);yes(checks[0],checks[1],'A',1);yes(checks[1],checks[1],'A',1)
no(line(checks[3],checks[1]),'Identity') # later immutable same archival ID is not ancestor of active 1
no(line(checks[0],checks[3]),'Stale') # equal tip/root is not exact active generation
sjob=(sib,q,expected)
bad=private_copy('corrupt-lineage',damage=True);q,expected,yes,no=suite()
no(line(checks[0],checks[5]),'Corrupt') # damaged intermediate rev2, neither endpoint
yes(checks[4],checks[5],'A',128)
bjob=(bad,q,expected)
def query(job):
 d,q,expected=job;f=W/(d.name+'.queries');f.write_text('\n'.join(q)+'\n')
 before=files(d);pin=h(f.read_bytes())
 p=subprocess.run([E,A,d/'arch',f],capture_output=True,timeout=900)
 assert p.returncode==0,(d.name,p.returncode,p.stderr[:800],p.stdout[:800])
 got=[json.loads(x)for x in p.stdout.splitlines()]
 assert got==expected,(d.name,len(got),len(expected),next(((x,y)for x,y in zip(got,expected)if x!=y),None),p.stderr)
 assert files(d)==before and h(f.read_bytes())==pin
 assert len(list(d.iterdir()))==252 and all(x.name.startswith('arch-') and x.is_file() and not x.is_symlink() for x in d.iterdir())
 print(d.name,len(got),'independent exact native JSON replies; disk untouched',flush=True)
 return dict(suite=d.name,source_rows=5000,request_sha256=pin,response_sha256=h(p.stdout),responses=len(got),success=sum('entries'in x for x in got),refusals=sum('error'in x for x in got),returned_entries=sum(len(x.get('entries',[]))for x in got),physical_files=len(before),unchanged=True)
# Independent cold native processes against private read-only clones.
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 reports=list(ex.map(query,[fjob,sjob,bjob]))
assert files(PRIOR)==expectedfiles
assert h(A.read_bytes())=='f7c5bebea0f82986bab2c0e58d370504abcb11e490e93aeed5bd263d25973b73'
pre=[]
def quick(label,source,path,code,extra=()):
 q=subprocess.run([E,source,finaldir/'arch',path,*extra],capture_output=True,timeout=8)
 assert q.returncode==code and not q.stdout,(label,q.returncode,q.stdout,q.stderr);pre.append(label)
good=W/'quick-valid';good.write_text(line(checks[0],checks[5])+'\n')
badsrc=W/'wrong-source';badsrc.write_bytes(b'wrong archive');quick('wrong source',badsrc,good,3)
badreq=W/'oversize';badreq.write_bytes(b'0'*((512+1)*64+1));quick('oversize batch',A,badreq,2)
qs=W/'symlink-queries';qs.symlink_to(good);quick('nofollow request',A,qs,2)
ss=W/'symlink-source';ss.symlink_to(A);quick('nofollow source',ss,good,3)
badreq=W/'no final newline';badreq.write_text(line(checks[0],checks[5]));quick('no final LF',A,badreq,2)
quick('extra CLI argument',A,good,2,['extra'])
big=W/'too many retention rows';big.write_text(''.join(line(dict(checks[0],row=400+i),checks[5])+'\n'for i in range(11)));quick('checkpoint retention bound',A,big,2)
status=dict(official_source_archive_sha256=o['source_sha256'],base_main='e92799b88f240d2413a6d310ac3ae37d7d09b0a5',native_cold_proof_processes=3,live_network=False,archive_only=True,current_admission=False,prior_actual_files_unchanged=len(expectedfiles),cli_preflight_refusals=pre,suites=reports)
(W/'verification.json').write_text(json.dumps(status,sort_keys=True,indent=2)+'\n')
print(json.dumps(status,sort_keys=True,indent=2))
