#!/usr/bin/env python3
"""Independent real archived tx identity, ordered response digest and physical
journal oracle. No live peer, signatures created, mempool admission or state."""
from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,os,re,shutil,subprocess,tempfile,zlib
HERE=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).digest()
le=lambda x,w=8:int(x).to_bytes(w,'little')
hx=bytes.fromhex
pid=lambda a:le(len(a))+b''.join(a)
blob=lambda a:le(len(a))+a
lit=lambda b:'hex(b"'+b.hex()+'")'
def vec(a):return '['+','.join(lit(x)for x in a)+']'
def fixture(src,acq,body_oracle,host):
 meta_bytes=(acq/'VECTORS.json').read_bytes();raw=(acq/'vectors.blood').read_bytes()
 assert H(meta_bytes).hex()=='4ed976cea234270c146c344f0e2eab72382b313028e16a731fa4332b6184dce3'
 assert H(raw).hex()=='f1422aaac1f1613a88763de428343498d4f2dd386ff0fd6757a791395ae4434a'
 m=json.loads(meta_bytes);v={}
 for k,x in re.findall(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[[^\]]*\])\s*\}',raw.decode()):
  b=bytes(ast.literal_eval(x));assert H(b).hex()==m['vectors'][k]['sha256'];v[k]=b
 bp=src/'blood-port';archive=(bp/'tn10-transaction-evidence/public-body-source.json').read_bytes()
 assert H(archive).hex()==m['archive_body_sha256']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
 for n,pin in m['source_sha256'].items():assert H((src/n).read_bytes()).hex()==pin
 assert H(body_oracle.read_bytes()).hex()=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 os.environ['BLOOD_RESTORED_PORT_ROOT']=str(bp)
 spec=importlib.util.spec_from_file_location('independent_tx_identity',body_oracle);o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o)
 canonical={x['row']:x for x in json.loads(archive)['exact_bodies']}
 tx={}
 for k,a in m['transactions'].items():
  b=canonical[a['row']];j=a['ordinal'];data=hx(b['preimages'][j]);parsed=o.parse_tx(data)
  assert data==v['canonical_'+k] and o.txid(parsed)==v[k]==hx(a['id'])==hx(b['transaction_ids'][j])
  assert hashlib.blake2b(data,key=b'TransactionHash',digest_size=32).digest()==v['full_'+k]==hx(a['full_hash'])==hx(b['full_hashes'][j])
  tx[k]=(v[k],v['full_'+k],H(data))
 assert set(tx)=={'a','b','c'} and len({x[0]for x in tx.values()})==3 and v['m'] not in [x[0]for x in tx.values()]
 source=H(b'KBTXRARC'+H(archive)+b''.join(x[0]+x[1]+x[2]for x in tx.values()))
 g=H(b'KBTXR-ARCHIVE-GEN'+source);cat=H(b'KBTXR-ARCHIVE-CAT'+source);life=H(b'KBTXR-ARCHIVE-LIFE'+source);local=H(b'KBTXR-ARCHIVE-LOCAL'+H(archive))
 owner=99;protocol=11
 scope=H(b'KBTXRSC1'+bytes([2])+le(owner)+le(protocol,4)+g+source+cat+life+local)
 cg=hx('df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e');cc=hx('a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c');cs=hx('19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2');cl=hx('35bb344ff11d80b882f48b6c284f1c566663ab843c9e2acafd6e36882759c495')
 def out_bytes(x):
  return bytes([x['kind']])+x['id']+x['wire']+le(x['at'])+(b'\1'+x['full'] if x['full'] is not None else b'\0')+(b'\1'+x['canonical'] if x['canonical'] is not None else b'\0')
 def e(start,found):
  ids=[v[k]for k in ('a','b','c','m')];rows=[];records=[(1,start,v['inv_main']),(0,start+2,v['req_main'])]
  for i,k in enumerate(('a','b','c','m')):
   yes=k in found;wire=v[('tx_'if yes else 'nf_')+k];at=start+3+i
   full,can=tx[k][1:]if yes else (None,None)
   rows.append(dict(kind=1 if yes else 2,id=v[k],wire=H(wire),at=at,full=full,canonical=can));records.append((1,at,wire))
  end=start+7
  data=b'KBTXRTR1'+scope+le(start)+le(end)+le(5)+le(4)+le(len(found))+le(4-len(found))+le(3000)+b'\0'+le(0)+le(1)+pid(ids)+le(len(records))
  for inc,at,raw in records:data+=bytes([inc])+le(at)+blob(raw)
  transcript=H(data);pin=H(b'KBTXREV1'+scope+transcript+le(start)+le(end)+le(len(rows))+b''.join(map(out_bytes,rows)))
  return dict(start=start,end=end,transcript=transcript,pin=pin,rows=rows)
 a=e(10,{'a','c'});b=e(20,{'b'});c=e(120020,{'a','c'})
 assert len({a['pin'],b['pin'],c['pin']})==3
 # Exact physical storage framing already checked against its native codec.
 old=bp/'next-tn10-ibd-batch-staging/verify_archive.py';src_old=old.read_bytes()
 assert H(src_old).hex()=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f'
 names={'h','le','crc','row','snapshot','wal_header','frame'};nodes=[x for x in ast.parse(src_old).body if isinstance(x,ast.FunctionDef)and x.name in names]
 codec={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),'journal oracle','exec'),codec)
 active=[];seen=[];expired=0;now=0;chain=H(b'KBTXRIN1'+scope+le(now));steps=[]
 def marker():
  d=b'KBTXRST1'+bytes([2])+le(owner)+le(protocol,4)+g+source+cat+life+local+scope+chain+le(now)+le(expired)+pid(seen)+le(len(active))
  for x,f,u in active:d+=x['pin']+x['transcript']+le(x['start'])+le(x['end'])+le(f)+le(u)+le(len(x['rows']))+b''.join(map(out_bytes,x['rows']))
  return [(b'\x1c\x01',d)]
 old=marker();base=codec['snapshot'](old,0);wal=codec['wal_header'](base,0)
 def update(kind,at,rows=None):
  nonlocal active,seen,expired,now,chain,old,wal
  now=at
  if kind==1:
   chain=H(b'KBTXRCH1'+chain+b'\1'+le(now)+le(len(rows))+b''.join(x['pin']for x in rows))
   for x in rows:seen.append(x['pin']);active.append((x,now,now+120000))
  else:
   gone=[x['pin']for x,f,u in active if u<=now];assert gone
   active=[(x,f,u)for x,f,u in active if u>now];expired+=len(gone);chain=H(b'KBTXRCH1'+chain+b'\2'+le(now)+pid(gone))
  rr=marker();wal+=codec['frame'](old,rr,len(steps));old=rr;im=codec['snapshot'](rr,len(steps)+1)
  steps.append(dict(wal=H(wal),image=H(im),size=len(wal),active=[x['pin']for x,_,_ in active],seen=len(seen),expired=expired,time=now))
 update(1,18,[a]);update(1,28,[b]);update(2,120018);update(1,120027,[c]);update(2,120028);update(2,240027)
 assert len(active)==0 and len(seen)==expired==3
 fx='''namespace kaspa.tn10_tx_relay_durable
fn hex(r:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..r.len()/2{let a=r[i*2];let b=r[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}
'''
 def scope_fn(n,mode,g,s,c,l,o):return 'fn '+n+'()->Scope{let .Ok(x)=make_scope('+str(mode)+',99,11,'+','.join(lit(z)for z in [g,s,c,l,o])+') else{assert false;return Scope{mode:0,owner:0,protocol:0,generation:[],source:[],catalog:[],lifecycle:[],local:[],pin:[]}};move x}\n'
 fx+=scope_fn('archive_scope',2,g,source,cat,life,local)+scope_fn('other_scope',1,cg,cs,cc,cl,local)
 for n,x in [('scope_pin',scope),('base_pin',H(base)),('wal_pin',H(wal)),('image_pin',steps[-1]['image']),('tx_a',v['a']),('tx_b',v['b']),('tx_c',v['c']),('tx_m',v['m']),('full_a',tx['a'][1]),('full_b',tx['b'][1]),('full_c',tx['c'][1]),('canonical_a',tx['a'][2]),('canonical_b',tx['b'][2]),('canonical_c',tx['c'][2])]:fx+='fn '+n+'()->Vec<u8>{'+lit(x)+'}\n'
 def opt(b):return '.None'if b is None else '.Some('+lit(b)+')'
 def row(x):return 'Outcome{kind:'+('.Found'if x['kind']==1 else '.ReportedNotFound')+',id:'+lit(x['id'])+',full:'+opt(x['full'])+',canonical:'+opt(x['canonical'])+',wire:'+lit(x['wire'])+',at:'+str(x['at'])+'}'
 for i,x in enumerate((a,b,c)):
  fx+='fn e'+str(i)+'()->Evidence{let .Ok(e)=evidence(archive_scope(),'+lit(x['transcript'])+','+str(x['start'])+','+str(x['end'])+', ['+','.join(map(row,x['rows']))+']) else{assert false;return Evidence{scope:[],transcript:[],start:0,end:0,outcomes:[],pin:[]}};assert e.pin=='+lit(x['pin'])+';move e}\n'
 fx+='fn wals()->Vec<Vec<u8>>{'+vec([x['wal']for x in steps])+'}\nfn images()->Vec<Vec<u8>>{'+vec([x['image']for x in steps])+'}\nfn sizes()->Vec<u64>{['+','.join(str(x['size'])for x in steps)+']}\n'
 fx+='''
fn expected(p:Plan,n:u64,active:[Vec<u8>],seen:u64,expired:u64,now:u64){
 let r=report(p);assert r.scope==scope_pin()&&r.revision==n&&r.active_batch_pins==active&&r.seen_batches==seen&&r.expired_batches==expired&&r.clock_ms==now
 assert r.base_pin==base_pin()&&r.wal_pin==wals()[n-1]&&r.image_pin==images()[n-1]&&wal(p).len()==sizes()[n-1]
 assert r.diagnostic_only&&!r.local_tx_status_authenticated&&!r.actual_mempool_written&&!r.mempool_admission_allowed&&!r.broadcast_allowed&&!r.synced
 for q in r.ordered_reports{assert !q.local_status_authenticated}
}
fn make_plan()->Option<Plan>{
 let s=archive_scope();let a=e0();let b=e1();let c=e2()
 let .Ok(p)=begin(s,0) else{assert false;return .None}
 let old=wal(p)
 assert stage(mut p,other_scope(),[a.clone()],18) is .Err(.Stale)
 assert stage(mut p,s,[a.clone()],16) is .Err(.Clock)
 assert stage(mut p,s,[a.clone(),a.clone()],18) is .Err(.Duplicate)
 assert wal(p)==old
 assert stage(mut p,s,[a.clone()],18) is .Ok
 expected(p,1,[a.pin.clone()],1,0,18)
 let w=wal(p);assert stage(mut p,s,[a.clone()],19) is .Err(.Duplicate)&&wal(p)==w
 assert stage(mut p,s,[b.clone()],28) is .Ok;expected(p,2,[a.pin.clone(),b.pin.clone()],2,0,28)
 let r=observations(p,tx_a());assert r.len()==2&&r[0].kind==.Found&&r[0].full_hash==.Some(full_a())&&r[0].canonical_pin==.Some(canonical_a())&&r[1].kind==.ReportedNotFound&&r[1].full_hash.is_none()&&r[1].canonical_pin.is_none()
 let z=observations(p,tx_b());assert z.len()==2&&z[0].kind==.ReportedNotFound&&z[1].kind==.Found&&z[1].full_hash==.Some(full_b())&&z[1].canonical_pin==.Some(canonical_b())
 let x=observations(p,tx_c());assert x.len()==2&&x[0].full_hash==.Some(full_c())&&x[0].canonical_pin==.Some(canonical_c())&&x[1].kind==.ReportedNotFound
 let m=observations(p,tx_m());assert m.len()==2&&m[0].kind==.ReportedNotFound&&m[1].kind==.ReportedNotFound
 let w=wal(p);assert expire(mut p,s,120017) is .Err(.Empty)&&wal(p)==w
 assert stage(mut p,s,[c.clone()],120027) is .Err(.Expired)&&wal(p)==w
 assert expire(mut p,s,120018) is .Ok;expected(p,3,[b.pin.clone()],2,1,120018)
 assert stage(mut p,s,[a.clone()],120019) is .Err(.Clock)
 assert stage(mut p,s,[c.clone()],120027) is .Ok;expected(p,4,[b.pin.clone(),c.pin.clone()],3,1,120027)
 assert expire(mut p,other_scope(),120028) is .Err(.Stale)
 assert expire(mut p,s,120028) is .Ok;expected(p,5,[c.pin.clone()],3,2,120028)
 assert expire(mut p,s,240027) is .Ok;expected(p,6,[],3,3,240027)
 assert authorize_current(p) is .Err(.CurrentAuthority);.Some(move p)
}
test "pure exact ordered contradictory archived transaction reports and local retention" {
 let .Some(p)=make_plan() else{assert false;return}
 assert sha(base(p))==base_pin()&&sha(wal(p))==wal_pin()&&sha(image(p))==image_pin()
 let s=archive_scope();let e=e0();let f=e1()
 assert evidence(s,e.transcript,0,1,e.outcomes) is .Err(.Order)
 assert evidence(s,e.transcript,e.start,e.end,[e.outcomes[0].clone(),e.outcomes[0].clone()]) is .Err(.Identity)
 let q=e.outcomes[1].clone();q.full=.Some(full_a());assert evidence(s,e.transcript,e.start,e.end,[q]) is .Err(.Identity)
 let .Ok(batch)=begin(s,0) else{assert false;return}
 assert stage(mut batch,s,[e.clone(),f.clone()],28) is .Ok
 assert report(batch).ordered_reports.len()==8&&report(batch).revision==1&&!report(batch).mempool_admission_allowed
 assert paths("/var/lib/kaspa").is_none()
}
test "native actual disposable complete-batch WAL prefix torn corrupt wrong-generation cold recovery" {
 provide {std.sys.Host}{
  let .Some(p)=paths("%%ROOT%%") else{assert false;return}
  let .Some(wanted)=make_plan() else{assert false;return}
  let .Ok(d)=start_disk(p,wanted) else{assert false;return}
  assert start_disk(p,wanted) is .Err(.Existing)&&recover(p,wanted) is .Err(.Incomplete)
  for i in 0..6{
   assert append_next(mut d) is .Ok
   let .Ok(z)=kaspa.journal.recover(p.checkpoint,p.wal) else{assert false;return}
   assert !z.incomplete_tail&&z.frames==i+1&&sha(kaspa.persist.encode(z.snapshot))==images()[i]
   if i<5{assert recover(p,wanted) is .Err(.Incomplete)}
  }
  let .Ok(r)=recover(p,wanted) else{assert false;return};assert r.revision==6&&r.image_pin==image_pin()&&r.ordered_reports.len()==0&&!r.actual_mempool_written
  let before=std.sys.Fs.read(p.checkpoint)?;let w=std.sys.Fs.read(p.wal)?;assert before==base(wanted)&&w==wal(wanted)
  let .Ok(foreign)=begin(other_scope(),0) else{assert false;return};assert reopen_prefix(p,foreign,0) is .Err(.Corrupt)
  std.sys.Fs.write_durable(p.wal,w[0..w.len()-1],std.os.SyncMode.Stable)?
  assert recover(p,wanted) is .Err(.Incomplete)&&std.sys.Fs.read(p.wal)?==w[0..w.len()-1]
  let bad=w.clone();bad[sizes()[0]+10]=bad[sizes()[0]+10]^1;std.sys.Fs.write_durable(p.wal,bad,std.os.SyncMode.Stable)?
  assert recover(p,wanted) is .Err(.Corrupt)&&std.sys.Fs.read(p.wal)?==bad
  std.sys.Fs.write_durable(p.wal,w,std.os.SyncMode.Stable)?
  let q=before.clone();q[30]=q[30]^1;std.sys.Fs.write_durable(p.checkpoint,q,std.os.SyncMode.Stable)?
  assert recover(p,wanted) is .Err(.Corrupt)&&std.sys.Fs.read(p.checkpoint)?==q
  std.sys.Fs.write_durable(p.checkpoint,before,std.os.SyncMode.Stable)?
  let .Ok(z)=recover(p,wanted) else{assert false;return}
  assert z.wal_pin==wal_pin()&&std.sys.Fs.read(p.wal)?==w&&std.sys.Fs.read(p.checkpoint)?==before
  assert append_next(mut d) is .Err(.Bounds)
 }
}
'''
 def j(x):
  if isinstance(x,bytes):return x.hex()
  if isinstance(x,dict):return {k:j(v) for k,v in x.items()}
  if isinstance(x,(list,tuple)):return [j(v)for v in x]
  return x
 result=j(dict(scopePin=scope,sourcePin=source,archiveSha=H(archive),txIdentity=tx,completeBatches=[a,b,c],basePin=H(base),walPin=H(wal),imagePin=steps[-1]['image'],baseBytes=len(base),walBytes=len(wal),steps=steps,scope='Exact previously archived two ordinary v0 and one v1 coinbase byte witnesses, constructed NotFound reports, stage/recovery artifact only; no actual observed peer traffic or current mempool status'))
 return fx.replace('%%ROOT%%',str(host)),result
def run(a):
 with tempfile.TemporaryDirectory(prefix='tx-relay-durable-build-')as tmp,tempfile.TemporaryDirectory(prefix='blood-tx-relay-',dir='/tmp')as host:
  d=Path(tmp);names=['utxo-persistence','storage-journal','tx-durable']
  for n in names[:2]:
   p=d/n;p.mkdir()
   for f in (a.source/'blood-port'/n).glob('*.blood'):
    if not any(q in f.name for q in ('test','fixture','vector','oracle')):shutil.copyfile(f,p/f.name)
  p=d/'tx-durable';p.mkdir();shutil.copyfile(HERE/'staging.blood',p/'staging.blood');shutil.copyfile(HERE/'package-core.blood.txt',p/'package.blood')
  fx,m=fixture(a.source,a.acquisition,a.body_oracle,host);(p/'tests.blood').write_text(fx);(d/'workspace.blood').write_text('Workspace{members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  results=[]
  for args in [('check',),('lint','tx-durable'),('test','tx-durable','--engine','vm','-k','pure','--timeout','120'),('test','tx-durable','--engine','native','--timeout','120')]:
   q=subprocess.run([a.blood,*args],cwd=d,env=env,capture_output=True,text=True,timeout=240);results.append(dict(command=args,returncode=q.returncode,stdout=q.stdout,stderr=q.stderr));print(q.stdout+q.stderr,flush=True);assert q.returncode==0
  m.update(logs=results,stagingSha=H((HERE/'staging.blood').read_bytes()).hex(),fixtureSha=H(fx.encode()).hex(),currentAuthority=False,activePathsDisposable=True)
  a.receipt.write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','acquisition','body_oracle','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--blood',default='blood');run(p.parse_args())
