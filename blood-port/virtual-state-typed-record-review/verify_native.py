#!/usr/bin/env python3
"""Native read-only complete typed row review on actual prior singleton store bytes."""
from pathlib import Path
import sys,json,hashlib,binascii,subprocess,os
E,SEED,P,REF,W=(Path(x).resolve()for x in sys.argv[1:6]);W.mkdir(mode=0o700)
assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
h=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w:int(n).to_bytes(w,'little');hv=lambda n:(bytes([n])*32).hex()
crc=lambda b:le(binascii.crc32(b),4)
cases=json.loads(REF.read_text())['cases'];diff=json.loads((P/'utxo-diff-value/oracle.json').read_text())['cases'];assert len(cases)==5
def fields(c):
 non=c['nondefault'];legacy=c['legacy'];d=diff[0 if legacy else 1]
 n=le(0x12345678,8)+bytes(368)+le(3,8)if non else le(1,384)
 den=le(0xabcdef,8)+bytes(368)+le(4,8)if non else le(1,384)
 work=le(0x0102030405060708,8)+le(0xf0e0d0c0b0a09080,8)+le(17,8)if non else bytes(24)
 cov=0 if legacy else sum(x.get('covenant')is not None for x in d['add']+d['remove'])
 return dict(layout='legacy'if legacy else'current',parents=[hv(0x99),hv(0x7c)]if non else[hv(0x77)],blueScore=123 if non else 0,blueWorkLE=work.hex(),selectedParent=hv(0x22)if non else hv(0),blues=2 if non else 0,reds=1 if non else 0,anticone=2 if non else 0,daa=1234 if non else 999,bits=0x1e00ffff if non else 0x1f00ffff,median=1710000000 if non else 1700000000,numeratorSha=h(n),denominatorSha=h(den),diffOffset=c['diff_offset'],diffBytes=c['diff_bytes'],adds=len(d['add']),removes=len(d['remove']),covenants=cov,seqOffset=c['seq_offset'],seqBytes=c['seq_bytes'],digestCount=c['digest_count'],seqCommit=c['seq_commit'],rewards=2 if non else 0,nonDaa=2 if non else 0)
calls=[];receipt=[]
def run(args,code=0,exe=E):
 q=subprocess.run([exe,*map(str,args)],capture_output=True,timeout=30)
 assert q.returncode==code,(args,q.returncode,q.stderr[:300],q.stdout[:500]);calls.append((str(args[0]),code));return q.stdout
for c in cases:
 r=bytes.fromhex(c['raw']);p=bytes.fromhex(c['projected']);a=W/(c['name']+'.row');a.write_bytes(r)
 key='1c'if c['legacy']else'1c01'
 expected=dict(rawSha=h(r),projectedKey='1c01',projectedSha=h(p),projectedBytes=len(p),fields=fields(c),readOnly=True,currentAdmission=False)
 native=run(['inspect',key,a]);assert json.loads(native)==expected,(c['name'],json.loads(native),expected)
 assert a.read_bytes()==r;receipt.append(dict(case=c['name'],raw_sha=h(r),projected_sha=h(p),response_sha=h(native)))
 # Native bounded input shape and no read-through symlink.
 broken=W/(c['name']+'.short');broken.write_bytes(r[:-1]);run(['inspect',key,broken],5)
 extra=W/(c['name']+'.trailing');extra.write_bytes(r+b'\0');run(['inspect',key,extra],5)
cur=cases[3];raw=bytes.fromhex(cur['raw']);at=cur['seq_offset'];multi=W/'current-multi'
multi.write_bytes(raw[:at]+le(2,8)+raw[at+8:at+40]+bytes([2])*32+raw[at+40:]);run(['inspect','1c01',multi],5)
duplicate=W/'dup-anticone';b=bytearray(raw);b[290:322]=b[256:288];duplicate.write_bytes(b);run(['inspect','1c01',duplicate],5)
link=W/'link';link.symlink_to(W/(cur['name']+'.row'));run(['inspect','1c01',link],4)
run(['inspect','1c02',W/(cur['name']+'.row')],2)
def cp(m):
 b=b'KBSGLDB1'+b'\x01'+le(0,8)+le(len(m),4)+b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(m.items()))
 return b+crc(b)
def wal(image):
 b=b'KBPWAL01'+le(0,8)+crc(image[:-4]);return b+crc(b)
def files(d):return {p.name:'link:'+os.readlink(p)if p.is_symlink()else h(p.read_bytes())for p in d.iterdir() if p.is_file()or p.is_symlink()}
def seed(name,items):
 d=W/('singleton-history-lab-'+name);d.mkdir();m={b'\x16':le(0,8),**items};image=cp(m);pin=h(b'KBSGLGEN'+image)
 path=W/(name+'.snapshot');path.write_bytes(image)
 run(['seed',d,path,pin,'--synthetic-owner'],exe=SEED)
 assert (d/'singleton.cp').read_bytes()==image and (d/'singleton.wal').read_bytes()==wal(image)
 return d,pin
def op(kind,key,sha=None):return dict(kind=kind,key=key,valueSha=sha)
def review(name,m,which,corrupt=False):
 dir,pin=seed(name,m);before=files(dir)
 if which is None:
  origin='none';reads=['1c01','1c'];fail='Missing';raw=None;projection=None;f=None;steps=[]
 else:
  origin='legacy'if which['legacy']else'live';reads=['1c01','1c']if which['legacy']else['1c01']
  if corrupt:fail='Decode';raw=h(m[b'\x1c\x01']);projection=None;f=None;steps=[]
  else:
   fail=None;raw=h(bytes.fromhex(which['raw']));projection=h(bytes.fromhex(which['projected']));f=fields(which)
   steps=([op(0,'1c01',projection),op(1,'1c')]if which['legacy']else[])+[op(2,'',projection)]
 expected=dict(active=pin,generation=pin,revision=0,origin=origin,failure=fail,reads=reads,proposed=steps,rawSha=raw,projectedSha=projection,fields=f,readOnly=True,currentAdmission=False)
 data=run(['typed-owner-review',dir,pin,0,pin]);assert json.loads(data)==expected,(name,json.loads(data),expected)
 run(['typed-owner-review',dir,'00'*32,0,pin],5)
 run(['typed-owner-review',dir,pin,1,pin],8)
 run(['typed-owner-review',dir,pin,0,'00'*32],5)
 run(['apply',dir,pin,pin,pin,'read',0,'--synthetic-owner'],2)
 assert files(dir)==before;receipt.append(dict(owner_case=name,response_sha=h(data),physical_files_unchanged=len(before)))
 return dir,pin
for i in [0,1,2]:
 c=cases[i];review(c['name']+'-owner',{b'\x1c':bytes.fromhex(c['raw'])},c)
review('dual-live-wins',{b'\x1c':bytes.fromhex(cases[0]['raw']),b'\x1c\x01':bytes.fromhex(cur['raw'])},cur)
review('current-empty',{b'\x1c\x01':bytes.fromhex(cases[-1]['raw'])},cases[-1])
review('corrupt-live-no-legacy-fallback',{b'\x1c':bytes.fromhex(cases[0]['raw']),b'\x1c\x01':b'\xcc'},cur,True)
review('missing',{},None)
bad,p=seed('corrupt-wal',{b'\x1c':bytes.fromhex(cases[0]['raw'])});x=bad/'singleton.wal';b=bytearray(x.read_bytes());b[-1]^=1;x.write_bytes(b);before=files(bad);run(['typed-owner-review',bad,p,0,p],4);assert files(bad)==before
result=dict(read_only=True,current_admission=False,real_serde_bincode_executed=False,native_program_calls=len(calls),success=sum(c==0 for _,c in calls),expected_process_refusals=sum(c!=0 for _,c in calls),full_typed_rows=5,actual_owner_reviews=7,all_physical_files_unchanged=True,records=receipt)
(W/'verification.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True,indent=2))
