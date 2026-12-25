#!/usr/bin/env python3
"""Independent archived header/diagnostic retention WAL oracle + Blood tests.
No official orphan-pool TTL or acceptance claims, no public peers."""
from pathlib import Path
import argparse,ast,gzip,hashlib,json,os,shutil,subprocess,tempfile,zlib
HERE=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).digest()
le=lambda n,w=8:int(n).to_bytes(w,'little')
hx=bytes.fromhex
pid=lambda xs:le(len(xs))+b''.join(xs)
literal=lambda b:'hex(b"'+b.hex()+'")'
def vec(xs):return '['+','.join(literal(x)for x in xs)+']'
def fixture(src,host="/tmp/blood-relay-orphan-preview01"):
 p=src/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 raw=p.read_bytes();archive=H(raw);assert archive.hex()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 lines=gzip.decompress(raw).splitlines();assert json.loads(lines[0])['skip_proof_of_work']
 h=[json.loads(z)['header']for z in lines[1:222]]
 def canonical(x):
  lv=x['parentsByLevel'];w=hx(x['blueWork']).lstrip(b'\0')
  return le(x['version'],2)+le(len(lv))+b''.join(le(len(l))+b''.join(hx(y)for y in l)for l in lv)+b''.join(hx(x[k])for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+le(x['timestamp'])+le(x['bits'],4)+le(x['nonce'])+le(x['daaScore'])+le(x['blueScore'])+le(len(w))+w+hx(x['pruningPoint'])
 ids=[hx(x['hash'])for x in h];canonical_rows=list(map(canonical,h));parents=[[hx(y)for y in x['parentsByLevel'][0]]if x['parentsByLevel']else [] for x in h]
 assert all(hashlib.blake2b(x,key=b'BlockHash',digest_size=32).digest()==i for i,x in zip(ids,canonical_rows))
 source=H(b'KBRORAR1'+archive+le(len(ids))+b''.join(i+H(x)for i,x in zip(ids,canonical_rows)))
 # Archive-local synthetic diagnostic generation/catalog/lifecycle labels,
 # not authentic TN10 or a claim of current proof; actual source is fixed.
 gen=H(b'KBROR-ARCHIVE-GEN'+source);cat=H(b'KBROR-ARCHIVE-CAT'+source);life=H(b'KBROR-ARCHIVE-LIFE'+source);local=H(b'KBROR-ARCHIVE-LOCAL'+archive)
 # Cross-scope current negative values are from the known captured generation.
 cg=hx('df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e');cc=hx('a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c')
 cs=hx('19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2');cl=hx('35bb344ff11d80b882f48b6c284f1c566663ab843c9e2acafd6e36882759c495')
 # The archive core only checks a structurally different scope, not a
 # standalone current-ready test; current adapter additionally seals View.
 scope=H(b'KBRORSC1'+bytes([2])+gen+source+cat+life+local)
 def candidate(t,pool):
  q=list(parents[t]);visited=set(q);roots=[];ancestors=[];ip={ids[i]:i for i in pool}
  for x in q:
   if x in ip:
    ancestors.append(x)
    for a in parents[ip[x]]:
     if a not in visited:q.append(a);visited.add(a)
   else:roots.append(x)
  assert roots and len(roots)<=64 and len(ancestors)<=64
  roster=H(b'KBROR-ARCHIVE-ROSTER'+source+ids[t]+le(len(pool))+b''.join(ids[i]+H(canonical_rows[i])for i in pool))
  pin=H(b'KBRORRV1'+scope+ids[t]+roster+pid(roots)+pid(ancestors))
  return dict(target=ids[t],roster=roster,roots=roots,ancestors=ancestors,pin=pin,row=t,pool=list(pool))
 # Four distinct origin receipts, three real block IDs. Refetching A with
 # a different *actual* roster must change the receipt, not change block id.
 a=candidate(206,list(range(198,206)));b=candidate(210,list(range(201,210)));c=candidate(220,list(range(211,220)))
 a2=candidate(206,list(range(199,206)));assert a['target']==a2['target'] and a['pin']!=a2['pin']
 candidates=[a,b,c,a2]
 # Reuse exact previously verified independent physical journal codec.
 old=src/'blood-port/next-tn10-ibd-batch-staging/verify_archive.py';oldraw=old.read_bytes()
 assert H(oldraw).hex()=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f'
 names={'h','le','crc','row','snapshot','wal_header','frame'};nodes=[x for x in ast.parse(oldraw).body if isinstance(x,ast.FunctionDef)and x.name in names]
 oracle={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),'journal oracle','exec'),oracle)
 active=[];seen=[];exp=0;now=1000;chain=H(b'KBRORIN1'+scope+le(now));steps=[]
 def marker():
  d=b'KBRORST1'+bytes([2])+gen+source+cat+life+local+scope+chain+le(now)+le(exp)+pid(seen)+le(len(active))
  for r,s,u in active:d+=r['target']+r['roster']+r['pin']+le(s)+le(u)+pid(r['roots'])+pid(r['ancestors'])
  return [(b'\x1c\x01',d)]
 rr=marker();base=oracle['snapshot'](rr,0);wal=oracle['wal_header'](base,0)
 def update(which,at,rs=None):
  nonlocal active,seen,exp,now,chain,rr,wal
  old=rr;now=at
  if which==1:
   chain=H(b'KBRORCH1'+chain+b'\1'+le(now)+le(len(rs))+b''.join(x['pin']for x in rs))
   for x in rs:active.append((x,now,now+120000));seen.append(x['pin'])
  else:
   gone=[x['pin']for x,s,u in active if u<=now]
   assert gone;active=[(x,s,u)for x,s,u in active if u>now];exp+=len(gone)
   chain=H(b'KBRORCH1'+chain+b'\2'+le(now)+pid(gone))
  rr=marker();wal+=oracle['frame'](old,rr,len(steps))
  im=oracle['snapshot'](rr,len(steps)+1)
  steps.append(dict(wal=H(wal),image=H(im),size=len(wal),active=[x['target']for x,_,_ in active],seen=len(seen),expired=exp,time=now))
 update(1,1100,[a,b]);update(1,120000,[c]);update(2,121100);update(1,121101,[a2]);update(2,240000);update(2,241101)
 assert not active and len(seen)==exp==4
 fx='''namespace kaspa.tn10_relay_durable
fn hex(r:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..r.len()/2{let a=r[i*2];let b=r[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}
'''
 def scope_fn(name,mode,g,s,c,l,lo):return 'fn '+name+'()->Scope{let .Ok(x)=make_scope('+str(mode)+','+','.join(literal(z)for z in [g,s,c,l,lo])+') else{assert false;return Scope{mode:0,generation:[],source:[],catalogue:[],lifecycle:[],local:[],pin:[]}};move x}\n'
 fx+=scope_fn('archive_scope',2,gen,source,cat,life,local)+scope_fn('other_scope',1,cg,cs,cc,cl,local)
 for n,x in [('archive_pin',archive),('expected_scope',scope),('base_pin',H(base)),('wal_pin',H(wal)),('image_pin',steps[-1]['image'])]:fx+='fn '+n+'()->Vec<u8>{'+literal(x)+'}\n'
 for j,x in enumerate(candidates):
  fx+='fn review'+str(j)+'()->Review{let .Ok(x)=make_review(archive_scope(),'+literal(x['target'])+','+literal(x['roster'])+','+vec(x['roots'])+','+vec(x['ancestors'])+') else{assert false;return Review{scope:[],target:[],roster:[],roots:[],ancestors:[],pin:[]}};assert x.pin=='+literal(x['pin'])+';move x}\n'
 fx+='fn expected_wals()->Vec<Vec<u8>>{'+vec([x['wal']for x in steps])+'}\n'
 fx+='fn expected_images()->Vec<Vec<u8>>{'+vec([x['image']for x in steps])+'}\n'
 fx+='fn expected_sizes()->Vec<u64>{['+','.join(str(x['size'])for x in steps)+']}\n'
 fx+='''
fn expected(p:Plan,n:u64,active:[Vec<u8>],seen:u64,expired:u64,now:u64){
 let r=report(p);assert r.scope==expected_scope()&&r.revision==n&&r.active_ids==active&&r.seen==seen&&r.expired==expired&&r.clock_ms==now
 assert r.base_pin==base_pin()&&r.wal_pin==expected_wals()[n-1]&&r.image_pin==expected_images()[n-1]&&wal(p).len()==expected_sizes()[n-1]
 assert r.diagnostic_only&&!r.actual_pool_written&&!r.roots_request_allowed&&!r.consensus_retry_allowed&&!r.current_admission_allowed&&!r.synced
}
fn plan()->Option<Plan>{
 let s=archive_scope();let a=review0();let b=review1();let c=review2();let d=review3()
 let .Ok(p)=start(s,1000) else{assert false;return .None}
 let old=image(p);let w=wal(p)
 assert stage(mut p,other_scope(),[a.clone()],1100) is .Err(.Scope)
 assert stage(mut p,s,[a.clone(),a.clone()],1100) is .Err(.Duplicate)
 assert stage(mut p,s,[a.clone()],999) is .Err(.Clock)
 assert expire(mut p,s,1100) is .Err(.Empty)
 assert image(p)==old&&wal(p)==w
 assert stage(mut p,s,[a.clone(),b.clone()],1100) is .Ok
 expected(p,1,[a.target.clone(),b.target.clone()],2,0,1100)
 let w=wal(p);assert stage(mut p,s,[b.clone()],1200) is .Err(.Duplicate)&&wal(p)==w
 assert stage(mut p,s,[c.clone()],121100) is .Err(.Expired)&&wal(p)==w
 assert stage(mut p,s,[c.clone()],120000) is .Ok
 expected(p,2,[a.target.clone(),b.target.clone(),c.target.clone()],3,0,120000)
 assert expire(mut p,s,121099) is .Err(.Empty)
 assert expire(mut p,s,121100) is .Ok
 expected(p,3,[c.target.clone()],3,2,121100)
 let w=wal(p);assert stage(mut p,s,[a.clone()],121101) is .Err(.Duplicate)&&wal(p)==w
 assert stage(mut p,s,[d.clone()],121101) is .Ok
 expected(p,4,[c.target.clone(),d.target.clone()],4,2,121101)
 assert expire(mut p,other_scope(),240000) is .Err(.Scope)
 assert expire(mut p,s,240000) is .Ok
 expected(p,5,[d.target.clone()],4,3,240000)
 assert expire(mut p,s,241101) is .Ok;expected(p,6,[],4,4,241101)
 assert authorize_current(p) is .Err(.CurrentAuthority);.Some(move p)
}
test "pure historical exact bounded orphan retention and immutable journal projection" {
 let .Some(p)=plan() else{assert false;return};assert sha(base(p))==base_pin()&&sha(wal(p))==wal_pin()&&sha(image(p))==image_pin()
 assert make_review(archive_scope(),review0().target,review0().roster,[],[]) is .Err(.NoRoots)
 assert make_review(archive_scope(),review0().target,review0().roster,[review0().target],[]) is .Err(.Duplicate)
 assert start(archive_scope(),std.u64.MAX) is .Err(.Clock)
 assert paths("/var/lib/kaspa").is_none()&&paths("/tmp/blood-relay-orphan-../bad").is_none()
}
test "native disposable append prefix torn corrupt alternate and cold restart" {
 provide {std.sys.Host}{
  let .Some(p)=paths("%%ROOT%%") else{assert false;return}
  let .Some(wanted)=plan() else{assert false;return};let .Ok(store)=start_disk(p,wanted) else{assert false;return}
  assert start_disk(p,wanted) is .Err(.Existing)
  assert recover(p,wanted) is .Err(.Incomplete)
  for i in 0..6{
   assert append_next(mut store) is .Ok
   let .Ok(r)=kaspa.journal.recover(p.checkpoint,p.wal) else{assert false;return}
   assert !r.incomplete_tail&&r.frames==i+1&&sha(kaspa.persist.encode(r.snapshot))==expected_images()[i]
   if i<5{assert recover(p,wanted) is .Err(.Incomplete)}
  }
  let .Ok(done)=recover(p,wanted) else{assert false;return}
  assert done.revision==6&&done.wal_pin==wal_pin()&&!done.current_admission_allowed&&!done.actual_pool_written
  let oldbase=std.sys.Fs.read(p.checkpoint)?;let oldwal=std.sys.Fs.read(p.wal)?
  assert oldbase==base(wanted)&&oldwal==wal(wanted)
  let .Ok(foreign)=start(other_scope(),1000) else{assert false;return}
  assert reopen_prefix(p,foreign,0) is .Err(.Corrupt)
  std.sys.Fs.write_durable(p.wal,oldwal[0..oldwal.len()-1],std.os.SyncMode.Stable)?
  assert recover(p,wanted) is .Err(.Incomplete)&&std.sys.Fs.read(p.wal)?==oldwal[0..oldwal.len()-1]
  let corrupt=oldwal.clone();corrupt[expected_sizes()[0]+10]=corrupt[expected_sizes()[0]+10]^1
  std.sys.Fs.write_durable(p.wal,corrupt,std.os.SyncMode.Stable)?
  assert recover(p,wanted) is .Err(.Corrupt)&&std.sys.Fs.read(p.wal)?==corrupt
  std.sys.Fs.write_durable(p.wal,oldwal,std.os.SyncMode.Stable)?
  let cp0=oldbase.clone();cp0[30]=cp0[30]^1;std.sys.Fs.write_durable(p.checkpoint,cp0,std.os.SyncMode.Stable)?
  assert recover(p,wanted) is .Err(.Corrupt)&&std.sys.Fs.read(p.checkpoint)?==cp0
  std.sys.Fs.write_durable(p.checkpoint,oldbase,std.os.SyncMode.Stable)?
  let .Ok(reopened)=recover(p,wanted) else{assert false;return}
  assert reopened.image_pin==image_pin()&&std.sys.Fs.read(p.checkpoint)?==oldbase&&std.sys.Fs.read(p.wal)?==oldwal
  assert append_next(mut store) is .Err(.Bounds)
 }
}
'''
 meta=dict(archiveSha=archive.hex(),source=source.hex(),scope=scope.hex(),archivedHeaders=len(ids),scopeLabel='Go custom pruning archive skip-PoW; exact archival source hash only',candidates=[{k:(v.hex()if isinstance(v,bytes)else [x.hex()for x in v]if isinstance(v,list)and v and isinstance(v[0],bytes)else v)for k,v in x.items()}for x in candidates],basePin=H(base).hex(),walPin=H(wal).hex(),imagePin=steps[-1]['image'].hex(),baseBytes=len(base),walBytes=len(wal),steps=[{k:(v.hex()if isinstance(v,bytes)else [x.hex()for x in v]if isinstance(v,list)and v and isinstance(v[0],bytes)else v)for k,v in x.items()}for x in steps],currentAuthority=False)
 return fx.replace('%%ROOT%%',str(host)),meta
def run(a):
 with tempfile.TemporaryDirectory(prefix='tn10-relay-durable-build-')as tmp,tempfile.TemporaryDirectory(prefix='blood-relay-orphan-',dir='/tmp')as host:
  d=Path(tmp);names=['utxo-persistence','storage-journal','durable']
  for n in names[:2]:
   p=d/n;p.mkdir()
   for f in (a.source/'blood-port'/n).glob('*.blood'):
    if not any(q in f.name for q in ('test','fixture','vector','oracle')):shutil.copyfile(f,p/f.name)
  p=d/'durable';p.mkdir();shutil.copyfile(HERE/'staging.blood',p/'staging.blood');shutil.copyfile(HERE/'package-core.blood.txt',p/'package.blood')
  fx,m=fixture(a.source,host);(p/'tests.blood').write_text(fx);(d/'workspace.blood').write_text('Workspace{members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp,ORPHAN_DIAG_ROOT=host)
  logs=[]
  for args in [('check',),('lint','durable'),('test','durable','--engine','vm','-k','pure','--timeout','120'),('test','durable','--engine','native','--timeout','120')]:
   q=subprocess.run([a.blood,*args],cwd=d,env=env,capture_output=True,text=True,timeout=240);logs.append(dict(command=args,returncode=q.returncode,stdout=q.stdout,stderr=q.stderr))
   print(q.stdout+q.stderr,flush=True);assert q.returncode==0
  m.update(logs=logs,stagingSha=H((HERE/'staging.blood').read_bytes()).hex(),fixtureSha=H(fx.encode()).hex(),activePathsDisposable=True,scope='Archived genuine custom-source diagnostic staging only, separate current-source binding adapter must be checked in native workspace')
  a.receipt.write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('receipt',type=Path);p.add_argument('--blood',default='blood');run(p.parse_args())
