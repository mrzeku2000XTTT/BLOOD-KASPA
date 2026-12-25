#!/usr/bin/env python3
"""Independent exact expected diagnostic owner/token release journal;
actual Blood acquisition Registry and archived wire exercised in VM/native."""
import argparse,ast,hashlib,json,os,re,shutil,subprocess,tempfile,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
H=lambda x:hashlib.sha256(x).digest()
hx=bytes.fromhex
le=lambda n,w=8:int(n).to_bytes(w,'little')
pid=lambda xs:le(len(xs))+b''.join(xs)
opt=lambda x:b'\0'if x is None else b'\1'+x
lit=lambda x:'hx(b"'+x.hex()+'")'
vec=lambda xs:'['+','.join(map(lit,xs))+']'
def fixture(src,life,host):
 bp=src/'blood-port';raw=(life/'vectors.blood').read_bytes();meta=(life/'VECTORS.json').read_bytes()
 assert H(raw).hex()=='b4fac91c4dd0177b70f9e95ff7440b6a653ce0fe5393df4b403ab6bba853fbfa'
 assert H(meta).hex()=='f489d132b6d296a2c6e481fcbd5d87a2257c653ef1cd7a18175cd21f8ffcd3d2'
 m=json.loads(meta);v={}
 for k,b in re.findall(r'priv fn v_(\w+)\(\)->Vec<u8>\{(\[[^\]]*\])\}',raw.decode()):
  x=bytes(ast.literal_eval(b));assert H(x).hex()==m['vectors'][k]['sha256'];v[k]=x
 p=(bp/'tn10-node-startup/oracle.json').read_bytes();q=(bp/'tn10-local-predecessor-authority/source-receipt.json').read_bytes()
 assert H(p).hex()=='b2fe8837d37bf1ca1b6ac6dacf0b4ba185d4322ea2cfd3012b6c4c22c9f986ca'
 assert H(q).hex()=='55acf3997eb18fbc48c9e9a72b45b686de4c97ae25505f9daac3462fb6934cbe'
 gen=json.loads(q);genesis=hx(gen['genesis']);cap=hx(gen['capture_pin']);empty=hx(gen['empty_utxo_root']);im=hx(json.loads(p)['genesis_image_sha256'])
 assert v['cap_pin']==cap
 local=H(b'KBTXJLC1'+genesis+cap+im+empty+genesis+b'\0'+le(0))
 source=H(b'KBTXJ-ARCHIVE-SOURCE'+H(meta)+H(raw));g=H(b'KBTXJ-ARCHIVE-GEN'+source);cat=H(b'KBTXJ-ARCHIVE-CAT'+source);life_pin=H(b'KBTXJ-ARCHIVE-LIFE'+source)
 scope=H(b'KBTXJSC1'+bytes([2])+le(11,4)+g+source+cat+life_pin+local)
 # Independently model exact reference lease/owner ordering from frozen
 # fixture; actual implementation below runs upstream-derived opaque APIs.
 active=[];jobs=[];events=[];clock=0;chain=H(b'KBTXJIN1'+scope+le(clock));steps=[];counter=0
 def summary(j):
  return [len(active),len(jobs),j['owner'],j['token'],j['phase'],len(j['ids']),j['next'],j['tx'],j['nf'],j['released'],j['retained']]
 def sb(s):return b''.join(le(x)for x in s[:4])+bytes([s[4]])+b''.join(le(x)for x in s[5:])
 def state():
  return b'KBTXJRS1'+le(len(active))+b''.join(x['id']+le(x['owner'])+le(x['token'])+le(x['stamp'])for x in active)+le(len(jobs))+b''.join(le(j['owner'])+le(j['token'])+pid(j['ids'])+sb(summary(j))for j in jobs)
 def eb(e):
  return b'KBTXJEV1'+bytes([e['kind']])+le(e['owner'])+le(e['token'])+le(e['now'])+e['packet']+opt(e['id'])+opt(e['full'])+opt(e['canonical'])+sb(e['summary'])+e['before']+e['after']+opt(None)
 def marker():
  st=state();e=eb(events[-1])if events else b''
  return [(b'\x1c\x01',b'KBTXJST1'+bytes([2])+le(11,4)+g+source+cat+life_pin+local+scope+chain+le(clock)+le(len(events))+le(len(st))+st+le(len(e))+e)]
 oldsrc=(bp/'next-tn10-ibd-batch-staging/verify_archive.py').read_bytes();assert H(oldsrc).hex()=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f'
 names={'h','le','crc','row','snapshot','wal_header','frame'};ns=[x for x in ast.parse(oldsrc).body if isinstance(x,ast.FunctionDef)and x.name in names];codec={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=ns,type_ignores=[]),'journal oracle','exec'),codec)
 old=marker();base=codec['snapshot'](old,0);wal=codec['wal_header'](base,0)
 def push(kind,j,now,packet,before,id=None,full=None,canonical=None):
  nonlocal clock,chain,old,wal
  e=dict(kind=kind,owner=j['owner'],token=j['token'],now=now,packet=packet,id=id,full=full,canonical=canonical,summary=summary(j),before=before,after=H(state()))
  e['pin']=H(eb(e));events.append(e);clock=now;chain=H(b'KBTXJCH1'+chain+e['pin'])
  rr=marker();wal+=codec['frame'](old,rr,len(steps));old=rr;im=codec['snapshot'](rr,len(steps)+1)
  steps.append(dict(wal=H(wal),image=H(im),size=len(wal),active=[dict(x)for x in active],jobs=len(jobs),event=e))
 def claim(owner,letters,im,pm,rm):
  nonlocal counter
  before=H(state());counter+=1;ii=[v[x]for x in letters];j=dict(owner=owner,token=counter,phase=1,ids=ii,next=0,tx=0,nf=0,released=0,retained=0,win=im,raw=[(1,im,v['inv_'+letters]),(0,rm,v['req_'+letters])]);jobs.append(j)
  for id in ii:
   r=dict(id=id,owner=owner,token=counter,stamp=pm)
   for k,x in enumerate(active):
    if x['id']==id:active[k]=r;break
   else:active.append(r)
  c=H(b'KBTXJCL1'+le(im)+le(pm)+le(rm)+H(v['inv_'+letters])+H(v['req_'+letters])+b'\1\0'+le(0)+le(0)*4)
  push(1,j,rm,c,before);return j
 def release(j,id):
  for k,x in enumerate(active):
   if x['id']==id:
    if x['owner']==j['owner']and x['token']==j['token']:active.pop(k);j['released']+=1
    else:j['retained']+=1
    break
 def term(j,now,kind,phase,wire=None,id=None):
  before=H(state())
  for x in j['ids'][j['next']:]:release(j,x)
  jobs.remove(j);j['phase']=phase;push(kind,j,now,H(wire)if wire is not None else H(b'KBTXJTERM'),before,id)
 def response(j,k,found,now):
  before=H(state());wire=v[('tx_'if found else 'nf_')+k];id=v[k];assert j['ids'][j['next']]==id
  release(j,id);j['next']+=1;j['tx'if found else 'nf']+=1;j['phase']=2 if j['next']==len(j['ids'])else 1;j['raw'].append((1,now,wire))
  push(2 if found else 3,j,now,H(wire),before,id,v['full_'+k]if found else None,H(v['canonical_'+k])if found else None)
 def finish(j,now):
  before=H(state());jobs.remove(j);j['phase']=3;w=b'KBTXJFIN1'+le(j['win'])+le(now)+le(len(j['raw']))
  for inc,at,raw in j['raw']:w+=bytes([inc])+le(at)+le(len(raw))+raw
  push(7,j,now,H(w),before)
 # Old owner disconnect preserves successor, each exact found/NotFound
 # releases one matching lease, explicit expiry, terminal stale failure.
 a=claim(1,'ab',10,11,12);b=claim(2,'a',1012,1012,1012);term(a,1013,4,4)
 response(b,'a',False,1014);finish(b,1015)
 a=claim(3,'ab',2000,2001,2002);response(a,'a',True,2003);response(a,'b',False,2004);finish(a,2005)
 a=claim(4,'b',2010,2011,2012);term(a,122012,5,5)
 a=claim(5,'ab',123000,123001,123002);b=claim(6,'a',124002,124002,124002);term(a,124003,6,6,v['tx_a'],v['a']);term(b,124004,4,4)
 assert len(steps)==15 and not active and not jobs
 fx=raw.decode().replace('namespace kaspa.txrequestlife','namespace kaspa.tn10_tx_request_durable',1)+'''
fn hx(r:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..r.len()/2{let a=r[i*2];let b=r[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}
fn auth()->Option<kaspa.tn10_local_authority.LocalAuthority>{
 let .Ok(a)=kaspa.tn10_local_authority.open_local(kaspa.checkpoint.Capture{locator:v_cap_locator(),done:v_cap_done(),block:v_cap_block(),body:v_cap_body()},v_cap_pin()) else{return .None};.Some(move a)
}
fn pol()->kaspa.txrelaycapture.Policy{kaspa.txrelaycapture.Policy{reported_nearly_synced:true,reported_throttle:false,reported_tps:0}}
fn filters()->kaspa.txrelaycapture.Filters{kaspa.txrelaycapture.Filters{ready:[],orphan:[],accepted:[],in_flight:[]}}
'''
 fx+='fn archive_scope()->Option<Scope>{let .Ok(x)=make_scope(2,11,'+','.join(map(lit,[g,source,cat,life_pin,local]))+') else{return .None};.Some(move x)}\n'
 for n,vv in [('scope_pin',scope),('local_expected',local),('base_pin',H(base)),('wal_pin',H(wal)),('image_pin',steps[-1]['image'])]:fx+='fn '+n+'()->Vec<u8>{'+lit(vv)+'}\n'
 fx+='fn frames()->Vec<Vec<u8>>{'+vec([s['wal']for s in steps])+'}\nfn images()->Vec<Vec<u8>>{'+vec([s['image']for s in steps])+'}\nfn epins()->Vec<Vec<u8>>{'+vec([s['event']['pin']for s in steps])+'}\nfn sizes()->Vec<u64>{['+','.join(str(s['size'])for s in steps)+']}\n'
 fx+='fn actives()->Vec<u64>{['+','.join(str(len(s['active']))for s in steps)+']}\nfn jobs_count()->Vec<u64>{['+','.join(str(s['jobs'])for s in steps)+']}\n'
 fx+='''
fn expected(p:Plan,n:u64){
 let q=report(p);assert q.scope==scope_pin()&&q.revision==n&&q.active_rows.len()==actives()[n-1]&&q.live_jobs==jobs_count()[n-1]&&q.base_pin==base_pin()&&q.wal_pin==frames()[n-1]&&q.image_pin==images()[n-1]&&wal(p).len()==sizes()[n-1]&&q.events[n-1].pin==epins()[n-1]
 assert q.diagnostic_only&&!q.actual_requests_allowed&&!q.actual_mempool_authenticated&&!q.current_admission_allowed&&!q.synced
}
fn make_plan()->Option<Plan>{
 let .Some(a)=auth() else{assert false;return .None}
 assert local_pin(kaspa.tn10_local_authority.local_summary(a))==.Ok(local_expected())
 let .Some(s)=archive_scope() else{assert false;return .None}
 let .Ok(p)=begin(s,a,0) else{assert false;return .None}
 assert claim(mut p,a,1,v_inv_ab(),pol(),filters(),v_req_ab(),10,11,12)==.Ok(1);expected(p,1)
 let w=wal(p);assert claim(mut p,a,2,v_inv_a(),pol(),filters(),v_req_a(),1011,1011,1011) is .Err(.Owner)&&wal(p)==w
 assert claim(mut p,a,2,v_inv_a(),pol(),filters(),v_req_a(),1012,1012,1012)==.Ok(2);expected(p,2)
 assert terminate(mut p,a,1,1,1013,false) is .Ok;expected(p,3)
 let q=report(p);assert q.active_rows.len()==1&&q.active_rows[0].owner==2&&q.events[2].summary.retained_successor==1&&q.events[2].summary.released==1
 assert response(mut p,a,2,2,v_nf_a(),1014)==.Ok(.ReportedNotFound);expected(p,4)
 let .Ok(x)=prepare_finish(p,a,2,2,1015) else{assert false;return .None};assert complete(mut p,x,.None) is .Ok;expected(p,5)
 assert claim(mut p,a,3,v_inv_ab(),pol(),filters(),v_req_ab(),2000,2001,2002)==.Ok(3);expected(p,6)
 assert response(mut p,a,3,3,v_tx_a(),2003)==.Ok(.Found);expected(p,7)
 let q=report(p).events[6];assert q.txid==.Some(v_a())&&q.full_hash==.Some(v_full_a())&&q.canonical_pin==.Some(sha(v_canonical_a()))
 let w=wal(p);assert terminate(mut p,a,3,2,2004,false) is .Err(.Owner)&&wal(p)==w
 assert response(mut p,a,3,3,v_nf_b(),2004)==.Ok(.ReportedNotFound);expected(p,8)
 let .Ok(x)=prepare_finish(p,a,3,3,2005) else{assert false;return .None};assert complete(mut p,x,.None) is .Ok;expected(p,9)
 assert claim(mut p,a,4,v_inv_b(),pol(),filters(),v_req_b(),2010,2011,2012)==.Ok(4);expected(p,10)
 let w=wal(p);assert terminate(mut p,a,4,4,122011,true) is .Err(.Order)&&wal(p)==w
 assert terminate(mut p,a,4,4,122012,true) is .Ok;expected(p,11)
 assert claim(mut p,a,5,v_inv_ab(),pol(),filters(),v_req_ab(),123000,123001,123002)==.Ok(5);expected(p,12)
 assert claim(mut p,a,6,v_inv_a(),pol(),filters(),v_req_a(),124002,124002,124002)==.Ok(6);expected(p,13)
 assert response(mut p,a,5,5,v_tx_a(),124003)==.Ok(.Failed);expected(p,14)
 let q=report(p);assert q.active_rows.len()==1&&q.active_rows[0].owner==6&&q.events[13].summary.retained_successor==1&&q.events[13].summary.released==1&&q.events[13].full_hash.is_none()
 assert terminate(mut p,a,6,6,124004,false) is .Ok;expected(p,15)
 assert authorize_current(p) is .Err(.CurrentAuthority);.Some(move p)
}
test "pure short actual owner token and first exact diagnostic frame" {
 let .Some(a)=auth() else{assert false;return};let .Some(s)=archive_scope() else{assert false;return}
 let .Ok(p)=begin(s,a,0) else{assert false;return}
 assert claim(mut p,a,1,v_inv_ab(),pol(),filters(),v_req_ab(),10,11,12)==.Ok(1);expected(p,1)
 let w=wal(p);assert claim(mut p,a,2,v_inv_a(),pol(),filters(),v_req_a(),1011,1011,1011) is .Err(.Owner)&&wal(p)==w
}
test "complete actual opaque owner token lifecycle and independently exact diagnostic journal" {
 let .Some(p)=make_plan() else{assert false;return}
 assert sha(base(p))==base_pin()&&sha(wal(p))==wal_pin()&&sha(image(p))==image_pin()&&report(p).live_jobs==0
}
test "native actual diagnostic journal each prefix cold complete torn corruption and changed scope refusal" {
 provide {std.sys.Host}{
  let .Some(p)=paths("%%ROOT%%") else{assert false;return}
  let .Some(wanted)=make_plan() else{assert false;return}
  let .Ok(d)=start_disk(p,wanted) else{assert false;return}
  assert start_disk(p,wanted) is .Err(.Existing)&&recover(p,wanted) is .Err(.Incomplete)
  for i in 0..15{
   assert append_next(mut d) is .Ok
   let .Ok(z)=kaspa.journal.recover(p.checkpoint,p.wal) else{assert false;return};assert z.frames==i+1&&!z.incomplete_tail&&sha(kaspa.persist.encode(z.snapshot))==images()[i]
   if i<14{assert recover(p,wanted) is .Err(.Incomplete)}
  }
  let .Ok(r)=recover(p,wanted) else{assert false;return};assert r.revision==15&&r.image_pin==image_pin()&&!r.actual_requests_allowed
  let before=std.sys.Fs.read(p.checkpoint)?;let w=std.sys.Fs.read(p.wal)?;assert before==base(wanted)&&w==wal(wanted)
  let .Some(a)=auth() else{assert false;return};let .Some(s)=archive_scope() else{assert false;return}
  let .Ok(x)=make_scope(2,11,sha(b"other generation"),s.source,s.catalog,s.lifecycle,s.local) else{assert false;return}
  let .Ok(q)=begin(x,a,0) else{assert false;return};assert reopen_prefix(p,q,0) is .Err(.Corrupt)
  std.sys.Fs.write_durable(p.wal,w[0..w.len()-1],std.os.SyncMode.Stable)?;assert recover(p,wanted) is .Err(.Incomplete)&&std.sys.Fs.read(p.wal)?==w[0..w.len()-1]
  let bad=w.clone();bad[sizes()[2]+10]=bad[sizes()[2]+10]^1;std.sys.Fs.write_durable(p.wal,bad,std.os.SyncMode.Stable)?;assert recover(p,wanted) is .Err(.Corrupt)&&std.sys.Fs.read(p.wal)?==bad
  std.sys.Fs.write_durable(p.wal,w,std.os.SyncMode.Stable)?
  let c=before.clone();c[30]=c[30]^1;std.sys.Fs.write_durable(p.checkpoint,c,std.os.SyncMode.Stable)?;assert recover(p,wanted) is .Err(.Corrupt)&&std.sys.Fs.read(p.checkpoint)?==c
  std.sys.Fs.write_durable(p.checkpoint,before,std.os.SyncMode.Stable)?
  let .Ok(z)=recover(p,wanted) else{assert false;return};assert z.image_pin==image_pin()&&std.sys.Fs.read(p.wal)?==w&&std.sys.Fs.read(p.checkpoint)?==before
 }
}
'''
 def j(x):
  if isinstance(x,bytes):return x.hex()
  if isinstance(x,dict):return {k:j(v)for k,v in x.items()}
  if isinstance(x,list):return [j(v)for v in x]
  return x
 out=j(dict(scopePin=scope,sourcePin=source,localPin=local,basePin=H(base),walPin=H(wal),imagePin=steps[-1]['image'],baseBytes=len(base),walBytes=len(wal),steps=steps,scope='Actual opaque signed archived-byte diagnostic request lifecycle from verified configured-genesis local witness, synthetic archive scope labels only, no actual requests or current mempool'))
 return fx.replace('%%ROOT%%',str(host)),out
def run(a):
 with tempfile.TemporaryDirectory(prefix='tx-request-durable-build-')as tmp,tempfile.TemporaryDirectory(prefix='blood-tx-request-',dir='/tmp')as host:
  d=Path(tmp);env=dict(os.environ,BLOOD_RESTORED_PORT_ROOT=str(a.source/'blood-port'),PYTHONDONTWRITEBYTECODE='1',BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  subprocess.run(['python3',str(a.lifecycle/'stage.py'),str(d)],env=env,check=True,timeout=120)
  stage=(d/'REQUEST-LIFE-STAGE.json').read_bytes();assert H(stage).hex()=='be83c753f3b039a164adb9036cb1b97896b56c88300d5085a852a75e9495cd5e'
  for n in ('tests.blood','vectors.blood'):(d/'lifecycle'/n).unlink()
  for n in ('utxo-persistence','storage-journal'):
   p=d/n;p.mkdir()
   for f in (a.source/'blood-port'/n).glob('*.blood'):
    if not any(x in f.name for x in ('test','fixture','vector','oracle')):shutil.copyfile(f,p/f.name)
  p=d/'request-durable';p.mkdir();shutil.copyfile(HERE/'staging.blood',p/'staging.blood');shutil.copyfile(HERE/'package-core.blood.txt',p/'package.blood')
  fx,m=fixture(a.source,a.lifecycle,host);(p/'tests.blood').write_text(fx)
  w=d/'workspace.blood';memb=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());names=json.loads(memb[1])+['utxo-persistence','storage-journal','request-durable'];w.write_text('Workspace{members:'+json.dumps(sorted(names))+',toolchain:"0.0.22"}\n')
  results=[]
  for args in [('check','request-durable'),('lint','request-durable'),('test','request-durable','--engine','vm','-k','pure','--timeout','180'),('test','request-durable','--engine','native','--timeout','180')]:
   q=subprocess.run([a.blood,*args],cwd=d,env=env,capture_output=True,text=True,timeout=300);results.append(dict(command=args,returncode=q.returncode,stdout=q.stdout,stderr=q.stderr));print(q.stdout+q.stderr,flush=True);assert q.returncode==0
  m.update(logs=results,stagingSha=H((HERE/'staging.blood').read_bytes()).hex(),fixtureSha=H(fx.encode()).hex(),actualCurrentAuthority=False,activePathsDisposable=True)
  a.receipt.write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','lifecycle','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--blood',default='blood');run(p.parse_args())
