#!/usr/bin/env python3
"""Independent two-owner archived retry physical checkpoint oracle, actual
prior opaque Plan constructors via test-only archive namespace adapters."""
from pathlib import Path
import argparse,ast,hashlib,json,os,re,shutil,subprocess,tempfile,zlib
HERE=Path(__file__).resolve().parent
H=lambda x:hashlib.sha256(x).digest()
hx=bytes.fromhex
le=lambda n,w=8:int(n).to_bytes(w,'little')
pid=lambda xs:le(len(xs))+b''.join(xs)
blob=lambda x:le(len(x))+x
opt=lambda x:b'\0'if x is None else b'\1'+x
lit=lambda x:'hx(b"'+x.hex()+'")'
def fixture(src,acq,host):
 bp=src/'blood-port';raw=(acq/'vectors.blood').read_bytes();meta=(acq/'VECTORS.json').read_bytes()
 assert H(raw).hex()=='347dc20d72acb409f699b70eaea1852bc75f9ce006092cc6495c302eb63ce892'
 assert H(meta).hex()=='04d41b5d5e6d0924f80666b63ae628a96e96720c5edd34486bb8db801ff10e2a';v={};m=json.loads(meta)
 for k,b in re.findall(r'priv fn v_(\w+)\(\)->Vec<u8>\{(\[[^\]]*\])\}',raw.decode()):
  x=bytes(ast.literal_eval(b));assert H(x).hex()==m['vectors'][k]['sha256'];v[k]=x
 for n,pin in m['source_sha256'].items():assert H((src/n).read_bytes()).hex()==pin
 p=(bp/'tn10-node-startup/oracle.json').read_bytes();q=(bp/'tn10-local-predecessor-authority/source-receipt.json').read_bytes()
 assert H(p).hex()=='b2fe8837d37bf1ca1b6ac6dacf0b4ba185d4322ea2cfd3012b6c4c22c9f986ca';assert H(q).hex()=='55acf3997eb18fbc48c9e9a72b45b686de4c97ae25505f9daac3462fb6934cbe'
 gen=json.loads(q);genesis=hx(gen['genesis']);cap=hx(gen['capture_pin']);empty=hx(gen['empty_utxo_root']);im=hx(json.loads(p)['genesis_image_sha256']);assert v['cap_pin']==cap
 def local(tag):return H(tag+genesis+cap+im+empty+genesis+b'\0'+le(0))
 source=H(b'KBTXP-ARCHIVE-SOURCE'+H(meta)+H(raw));g=H(b'KBTXP-ARCHIVE-GEN'+source);cat=H(b'KBTXP-ARCHIVE-CAT'+source);lp=H(b'KBTXP-ARCHIVE-LIFE'+source)
 proto=11;scope=H(b'KBTXPSC1'+b'\2'+le(proto,4)+g+source+cat+lp+local(b'KBTXPLC1'))
 life_scope=H(b'KBTXJSC1'+b'\2'+le(proto,4)+g+source+cat+lp+local(b'KBTXJLC1'))
 def ret_scope(owner):return H(b'KBTXRSC1'+b'\2'+le(owner)+le(proto,4)+g+source+cat+lp+local(b'KBTXRLC1'))
 oldsrc=(bp/'next-tn10-ibd-batch-staging/verify_archive.py').read_bytes();assert H(oldsrc).hex()=='669cccc0ae0082ccb9e06bd77cf3fd42e3143c1f8a1435d31d757bd354fa5c7f'
 names={'h','le','crc','row','snapshot','wal_header','frame'};nodes=[x for x in ast.parse(oldsrc).body if isinstance(x,ast.FunctionDef)and x.name in names];C={'hashlib':hashlib,'zlib':zlib};exec(compile(ast.Module(body=nodes,type_ignores=[]),'journal oracle','exec'),C)
 # True original archival tx ID/full hash/canonical digest from pinned
 # acquisition vectors, not proof of actual peer responses or absence.
 for k in ('a','b'):
  assert hashlib.blake2b(v['canonical_'+k],key=b'TransactionHash',digest_size=32).digest()==v['full_'+k]
 def exchange(owner,token,start,found):
  rec=[(1,start,v['inv_ab']),(0,start+2,v['req_ab'])];rows=[]
  for i,k in enumerate(('a','b')):
   yes=k in found;w=v[('tx_'if yes else 'nf_')+k];at=start+3+i;rec.append((1,at,w))
   rows.append(bytes([1 if yes else 2])+v[k]+H(w)+le(at)+opt(v['full_'+k]if yes else None)+opt(H(v['canonical_'+k])if yes else None))
  end=start+5;sc=ret_scope(owner);rs=b'KBTXRTR1'+sc+le(start)+le(end)+le(2)+le(2)+le(len(found))+le(2-len(found))+le(3000)+b'\0'+le(0)+le(0)+pid([v['a'],v['b']])+le(len(rec))
  for inc,at,w in rec:rs+=bytes([inc])+le(at)+blob(w)
  tr=H(rs);e=H(b'KBTXREV1'+sc+tr+le(start)+le(end)+le(2)+b''.join(rows));rchain=H(b'KBTXRIN1'+sc+le(0))
  def rmarker(chain,clock,stage):
   d=b'KBTXRST1'+b'\2'+le(owner)+le(proto,4)+g+source+cat+lp+local(b'KBTXRLC1')+sc+chain+le(clock)+le(0)
   d+=pid([e]if stage else [])+le(1 if stage else 0)
   if stage:d+=e+tr+le(start)+le(end)+le(end)+le(end+120000)+le(2)+b''.join(rows)
   return [(b'\x1c\x01',d)]
  before=rmarker(rchain,0,False);base=C['snapshot'](before,0);rchain=H(b'KBTXRCH1'+rchain+b'\1'+le(end)+le(1)+e);after=rmarker(rchain,end,True)
  wal=C['wal_header'](base,0)+C['frame'](before,after,0);image=C['snapshot'](after,1)
  link=H(b'KBTXJLINK'+le(owner)+le(token)+sc+le(1)+H(base)+H(wal)+H(image)+pid([e]))
  packet=H(b'KBTXJFIN1'+le(start)+le(end)+le(len(rec))+b''.join(bytes([inc])+le(t)+blob(w)for inc,t,w in rec))
  own=H(b'KBTXPOW1'+le(owner)+le(token)+le(start)+le(end)+packet+sc+le(1)+H(base)+H(wal)+H(image)+e+link)
  return dict(owner=owner,token=token,start=start,end=end,found=found,records=rec,ret_scope=sc,ret_base=H(base),ret_wal=H(wal),ret_image=H(image),batch=e,link=link,packet=packet,owner_pin=own)
 def life(xs):
  chain=H(b'KBTXJIN1'+life_scope+le(0));rows=[];jobs=[];events=[];clock=0;steps=[]
  def summary(j):return [len(rows),len(jobs),j['owner'],j['token'],j['phase'],2,j['next'],j['tx'],j['nf'],j['released'],0]
  def sb(s):return b''.join(le(x)for x in s[:4])+bytes([s[4]])+b''.join(le(x)for x in s[5:])
  def state():return b'KBTXJRS1'+le(len(rows))+b''.join(x[0]+le(x[1])+le(x[2])+le(x[3])for x in rows)+le(len(jobs))+b''.join(le(j['owner'])+le(j['token'])+pid([v['a'],v['b']])+sb(summary(j))for j in jobs)
  def marker():
   st=state();e=events[-1]if events else b''
   return [(b'\x1c\x01',b'KBTXJST1'+b'\2'+le(proto,4)+g+source+cat+lp+local(b'KBTXJLC1')+life_scope+chain+le(clock)+le(len(events))+blob(st)+blob(e))]
  old=marker();base=C['snapshot'](old,0);wal=C['wal_header'](base,0)
  def push(k,j,at,packet,before,id=None,full=None,canonical=None,link=None):
   nonlocal chain,clock,old,wal
   event=b'KBTXJEV1'+bytes([k])+le(j['owner'])+le(j['token'])+le(at)+packet+opt(id)+opt(full)+opt(canonical)+sb(summary(j))+before+H(state())+opt(link)
   chain=H(b'KBTXJCH1'+chain+H(event));events.append(event);clock=at;rr=marker();wal+=C['frame'](old,rr,len(steps));old=rr;steps.append(H(C['snapshot'](rr,len(steps)+1)))
  for x in xs:
   before=H(state());j=dict(owner=x['owner'],token=x['token'],phase=1,next=0,tx=0,nf=0,released=0);jobs.append(j)
   rows.extend((v[k],j['owner'],j['token'],x['start']+1)for k in ('a','b'))
   packet=H(b'KBTXJCL1'+le(x['start'])+le(x['start']+1)+le(x['start']+2)+H(v['inv_ab'])+H(v['req_ab'])+b'\1\0'+le(0)*5)
   push(1,j,x['start']+2,packet,before)
   for i,k in enumerate(('a','b')):
    before=H(state());rows.pop(0);yes=k in x['found'];j['next']+=1;j['released']+=1;j['tx'if yes else 'nf']+=1;j['phase']=2 if j['next']==2 else 1
    packet=H(v[('tx_'if yes else 'nf_')+k]);push(2 if yes else 3,j,x['start']+3+i,packet,before,v[k],v['full_'+k]if yes else None,H(v['canonical_'+k])if yes else None)
   before=H(state());jobs.remove(j);j['phase']=3;push(7,j,x['end'],x['packet'],before,link=x['link'])
  return dict(scope=life_scope,base=H(base),wal=H(wal),image=steps[-1],frames=len(steps))
 def outer(variant=False):
  f=exchange(1,1,10,set());s=exchange(2,2,100,{'b'}if variant else {'a'});l=life([f,s]);found='b'if variant else 'a'
  miss=b''.join(v[k]+bytes([3 if k==found else 4])+opt(v['full_'+k]if k==found else None)+opt(H(v['canonical_'+k])if k==found else None)for k in ('a','b'))
  payload=b'KBTXPPR1'+scope+l['scope']+l['base']+l['wal']+l['image']+f['owner_pin']+s['owner_pin']+le(2)+miss;pair=H(payload)
  def marker(stage):return [(b'\x1c\x01',b'KBTXPST1'+bytes([stage])+pair+payload)]
  base=C['snapshot'](marker(0),0);wal=C['wal_header'](base,0)+C['frame'](marker(0),marker(1),0);image=C['snapshot'](marker(1),1)
  return dict(first=f,second=s,life=l,pair=pair,base=H(base),wal=H(wal),image=H(image),baseBytes=len(base),walBytes=len(wal))
 normal=outer();alternate=outer(True)
 def j(x):
  if isinstance(x,bytes):return x.hex()
  if isinstance(x,set):return sorted(x)
  if isinstance(x,dict):return {k:j(v)for k,v in x.items()}
  if isinstance(x,(list,tuple)):return [j(v)for v in x]
  return x
 fx=raw.decode().replace('namespace kaspa.txpeerselection','namespace kaspa.tn10_tx_peer_durable',1)+'''
fn hx(b:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..b.len()/2{let a=b[i*2];let c=b[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if c<=57{c-48}else{c-87}))};move o}
fn auth()->Option<kaspa.tn10_local_authority.LocalAuthority>{let .Ok(a)=kaspa.tn10_local_authority.open_local(kaspa.checkpoint.Capture{locator:v_cap_locator(),done:v_cap_done(),block:v_cap_block(),body:v_cap_body()},v_cap_pin()) else{return .None};.Some(move a)}
'''
 for n,x in [('g',g),('src',source),('cat',cat),('life_pin',lp),('scope_pin',scope),('life_scope',life_scope),('ret1_scope',normal['first']['ret_scope']),('ret2_scope',normal['second']['ret_scope']),('pair_pin',normal['pair']),('base_pin',normal['base']),('wal_pin',normal['wal']),('image_pin',normal['image']),('alt_pin',alternate['pair']),('life_wal',normal['life']['wal']),('first_wal',normal['first']['ret_wal']),('second_wal',normal['second']['ret_wal']),('first_owner_pin',normal['first']['owner_pin']),('second_owner_pin',normal['second']['owner_pin'])]:fx+='fn '+n+'()->Vec<u8>{'+lit(x)+'}\n'
 fx+='''
fn archive(a:kaspa.tn10_local_authority.LocalAuthority)->Option<Scope>{
 let .Ok(s)=make_scope(2,11,g(),src(),cat(),life_pin(),kaspa.tn10_local_authority.local_summary(a)) else{return .None};.Some(move s)
}
fn fixture(a:kaspa.tn10_local_authority.LocalAuthority,alternate:bool)->Option<kaspa.tn10_tx_request_durable.ArchivePair>{
 kaspa.tn10_tx_request_durable.archive_pair(a,g(),src(),cat(),life_pin(),v_inv_ab(),v_req_ab(),v_tx_a(),v_tx_b(),v_nf_a(),v_nf_b(),alternate)
}
fn make_pair(a:kaspa.tn10_local_authority.LocalAuthority,alternate:bool)->Option<Pair>{
 let .Some(x)=fixture(a,alternate) else{return .None};let .Some(s)=archive(a) else{return .None}
 let .Ok(q)=kaspa.txpeerselection.review_pair(a,x.first,x.second) else{return .None}
 let .Ok(p)=prepare(s,a,q,x.life,x.first_retention,x.second_retention) else{return .None};.Some(move p)
}
test "pure short archive scope computes exact prior Plan scope pins only" {
 let .Some(a)=auth() else{assert false;return};let .Some(s)=archive(a) else{assert false;return}
 assert s.pin==scope_pin()&&old_scope(s,.None)==.Ok(life_scope())&&old_scope(s,.Some(1u64))==.Ok(ret1_scope())&&old_scope(s,.Some(2u64))==.Ok(ret2_scope())
}
test "native exact paired actual prior lifecycle and retention Plans and owner selection" {
 let .Some(a)=auth() else{assert false;return};let .Some(x)=fixture(a,false) else{assert false;return};let .Some(s)=archive(a) else{assert false;return}
 let .Ok(q)=kaspa.txpeerselection.review_pair(a,x.first,x.second) else{assert false;return}
 let .Ok(p)=prepare(s,a,q,x.life,x.first_retention,x.second_retention) else{assert false;return};let r=report(p)
 assert r.pair_pin==pair_pin()&&r.base_pin==base_pin()&&r.wal_pin==wal_pin()&&r.image_pin==image_pin()
 assert r.life_wal==life_wal()&&r.first.retention_wal==first_wal()&&r.second.retention_wal==second_wal()&&r.first.pin==first_owner_pin()&&r.second.pin==second_owner_pin()
 assert r.first.owner==1&&r.first.token==1&&r.second.owner==2&&r.second.token==2
 assert r.missing.len()==2&&r.missing[0].id==v_a()&&r.missing[0].state==.ReturnedBySecond&&r.missing[0].second_full_hash==.Some(v_full_a())&&r.missing[0].second_canonical_pin==.Some(sha(v_canonical_a()))
 assert r.missing[1].id==v_b()&&r.missing[1].state==.NotFoundBySecond&&r.missing[1].second_full_hash.is_none()
 assert r.diagnostic_only&&r.same_diagnostic_lifecycle_linked&&!r.same_live_registry_authenticated&&!r.actual_peer_identity_authenticated&&!r.mempool_absence_authenticated&&!r.next_request_allowed&&!r.current_admission_allowed&&!r.synced
 assert authorize_current(p) is .Err(.CurrentAuthority)
 assert prepare(s,a,q,x.life,x.second_retention,x.first_retention) is .Err(.Scope)
 let .Some(other)=fixture(a,true) else{assert false;return}
 assert prepare(s,a,q,other.life,x.first_retention,x.second_retention) is .Err
 assert prepare(s,a,q,x.life,x.first_retention,other.second_retention) is .Err
 let .Ok(z)=kaspa.txpeerselection.review_pair(a,other.first,other.second) else{assert false;return}
 let .Ok(p2)=prepare(s,a,z,other.life,other.first_retention,other.second_retention) else{assert false;return}
 assert report(p2).pair_pin==alt_pin()&&report(p2).pair_pin!=r.pair_pin
}
test "native single atomic outer checkpoint exact cold recovery torn foreign swapped pair refusal" {
 provide {std.sys.Host}{
  let .Some(a)=auth() else{assert false;return};let .Some(p)=make_pair(a,false) else{assert false;return}
  let .Some(root)=paths("%%ROOT%%") else{assert false;return}
  let .Ok(d)=begin_disk(root,p) else{assert false;return}
  assert recover(root,p) is .Err(.Incomplete)&&begin_disk(root,p) is .Err(.Existing)
  let .Ok(r)=commit_disk(d) else{assert false;return};assert r.image_pin==image_pin()&&r.wal_pin==wal_pin()&&r.life_wal==life_wal()
  let .Ok(z)=recover(root,p) else{assert false;return};assert z.pair_pin==pair_pin()&&!z.current_admission_allowed
  let b=std.sys.Fs.read(root.checkpoint)?;let w=std.sys.Fs.read(root.wal)?;assert sha(b)==base_pin()&&sha(w)==wal_pin()
  let .Some(alt)=make_pair(a,true) else{assert false;return}
  assert report(alt).pair_pin==alt_pin()&&recover(root,alt) is .Err(.Corrupt)
  std.sys.Fs.write_durable(root.wal,w[0..w.len()-1],std.os.SyncMode.Stable)?
  assert recover(root,p) is .Err(.Incomplete)&&std.sys.Fs.read(root.wal)?==w[0..w.len()-1]
  let bad=w.clone();bad[35]=bad[35]^1;std.sys.Fs.write_durable(root.wal,bad,std.os.SyncMode.Stable)?
  assert recover(root,p) is .Err(.Corrupt)&&std.sys.Fs.read(root.wal)?==bad
  std.sys.Fs.write_durable(root.wal,w,std.os.SyncMode.Stable)?
  let .Ok(last)=recover(root,p) else{assert false;return};assert last.image_pin==image_pin()&&std.sys.Fs.read(root.checkpoint)?==b&&std.sys.Fs.read(root.wal)?==w
 }
}
'''
 return fx.replace('%%ROOT%%',str(host)),j(dict(scopePin=scope,sourcePin=source,normal=normal,alternate=alternate,scope='Two genuinely archived signed-byte observations, explicit reported NotFound, exact private prior diagnostic lifecycle/retention and outer checkpoint; source labels archive-only, no actual current authority'))
def run(a):
 with tempfile.TemporaryDirectory(prefix='tx-peer-durable-build-')as tmp,tempfile.TemporaryDirectory(prefix='blood-tx-peer-',dir='/tmp')as host:
  d=Path(tmp);env=dict(os.environ,BLOOD_RESTORED_PORT_ROOT=str(a.source/'blood-port'),PYTHONDONTWRITEBYTECODE='1',BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  subprocess.run(['python3',str(a.acquisition/'stage.py'),str(d)],env=env,check=True,timeout=120)
  stage=(d/'PEER-SELECTION-STAGE.json').read_bytes();assert H(stage).hex()=='cd9428afee7b3cf38d2d09dbf4b65c988dde6f649d2ab66271a12a4096ebcda5'
  for n in ('tests.blood','vectors.blood'):(d/'peerselection'/n).unlink()
  for n in ('utxo-persistence','storage-journal'):
   p=d/n;p.mkdir()
   for f in (a.source/'blood-port'/n).glob('*.blood'):
    if not any(x in f.name for x in ('test','fixture','vector','oracle')):shutil.copyfile(f,p/f.name)
  prior=a.storage/'next-tn10-tx-relay-durable-review';req=a.storage/'next-tn10-tx-request-durable-review'
  for name,root,sh in [('relay-retention',prior,'1a1ad0b1d099892f925a6a999873a4f7fac5f5e9bb3980fb333aab75292077e6'),('request-journal',req,'b687be4ac0b525bc621e6c8dab2fcafea8fd3b4fcd8f39f9c53e470f8afceb29')]:
   p=d/name;p.mkdir();assert H((root/'staging.blood').read_bytes()).hex()==sh;shutil.copyfile(root/'staging.blood',p/'staging.blood')
  # Test-only functions in same private namespaces; reuse the prior exact
  # pure response-rebinding/link helpers, not the production View adapter.
  prev=(prior/'current.blood').read_text();assert H(prev.encode()).hex()=='61abe88b835d493e88e1d348b54cb23e51db79ef0bd75fa8b665864082606726'
  helper='namespace kaspa.tn10_tx_relay_durable\n'+prev[prev.index('priv fn local_pin'):prev.index('priv fn actual_scope')]+prev[prev.index('priv fn remember_response'):prev.index('pub fn current_begin')]+'''
pub fn archive_retention(r:kaspa.txrelaycapture.Review,cat:[u8],now:u64)->Option<Plan>{
 let x=kaspa.txrelaycapture.reviewed_scope(r);let .Ok(l)=local_pin(kaspa.txrelaycapture.reviewed_local(r)) else{return .None}
 let .Ok(s)=make_scope(2,x.owner,x.protocol,x.generation,x.source,cat,x.lifecycle,l) else{return .None};let .Ok(p)=begin(s,0) else{return .None}
 let .Ok(e)=from_review(s,r) else{return .None};if stage(mut p,s,[e],now) is .Err{return .None};.Some(move p)
}
'''
  p=d/'relay-retention';(p/'archive_test_only.blood').write_text(helper);(p/'package.blood').write_text('Package{name:"kaspa_tn10_tx_relay_durable_core",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_storage_journal",caps:[.Fs]},Dep{name:"kaspa_utxo_persistence",caps:[.Fs]},Dep{name:"kaspa_tn10_tx_relay_progression"},Dep{name:"kaspa_tn10_local_predecessor_authority"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_block_body_transport"}]}\n')
  prev=(req/'current.blood').read_text();assert H(prev.encode()).hex()=='3978eacfa8f19ecb6319c39525ee2fc0272643815341e6ccb7fbfa75e0d1fac9'
  helper='namespace kaspa.tn10_tx_request_durable\n'+prev[prev.index('priv fn link'):prev.index('pub fn current_finish')]+'''
pub struct ArchivePair{pub life:Plan,pub first:kaspa.txrequestlife.Completed,pub second:kaspa.txrequestlife.Completed,pub first_retention:kaspa.tn10_tx_relay_durable.Plan,pub second_retention:kaspa.tn10_tx_relay_durable.Plan}
pub fn archive_pair(a:kaspa.tn10_local_authority.LocalAuthority,g:[u8],src:[u8],cat:[u8],life:[u8],inv:[u8],req:[u8],txa:[u8],txb:[u8],nfa:[u8],nfb:[u8],alternate:bool)->Option<ArchivePair>{
 let .Ok(l)=local_pin(kaspa.tn10_local_authority.local_summary(a)) else{return .None};let .Ok(s)=make_scope(2,11,g,src,cat,life,l) else{return .None}
 let .Ok(p)=begin(s,a,0) else{return .None};let pol=kaspa.txrelaycapture.Policy{reported_nearly_synced:true,reported_throttle:false,reported_tps:0};let f=kaspa.txrelaycapture.Filters{ready:[],orphan:[],accepted:[],in_flight:[]}
 if claim(mut p,a,1,inv,pol,f,req,10,11,12)!=.Ok(1){return .None}
 if response(mut p,a,1,1,nfa,13)!=.Ok(.ReportedNotFound)||response(mut p,a,1,1,nfb,14)!=.Ok(.ReportedNotFound){return .None}
 let .Ok(c)=prepare_finish(p,a,1,1,15) else{return .None};let first=c.complete.clone()
 let .Some(r1)=kaspa.tn10_tx_relay_durable.archive_retention(kaspa.txrequestlife.completed_review(first),cat,15) else{return .None}
 let .Ok(l1)=link(1,1,r1) else{return .None};if complete(mut p,c,.Some(l1)) is .Err{return .None}
 if claim(mut p,a,2,inv,pol,f,req,100,101,102)!=.Ok(2){return .None}
 let r=if alternate{nfa}else{txa};let t=if alternate{txb}else{nfb}
 if response(mut p,a,2,2,r,103) is .Err||response(mut p,a,2,2,t,104) is .Err{return .None}
 let .Ok(c)=prepare_finish(p,a,2,2,105) else{return .None};let second=c.complete.clone()
 let .Some(r2)=kaspa.tn10_tx_relay_durable.archive_retention(kaspa.txrequestlife.completed_review(second),cat,105) else{return .None}
 let .Ok(l2)=link(2,2,r2) else{return .None};if complete(mut p,c,.Some(l2)) is .Err{return .None}
 .Some(ArchivePair{life:move p,first:move first,second:move second,first_retention:move r1,second_retention:move r2})
}
'''
  p=d/'request-journal';(p/'archive_test_only.blood').write_text(helper);s=(req/'package-core.blood.txt').read_text().replace('deps:[','deps:[Dep{name:"kaspa_tn10_tx_relay_durable_core",caps:[.Fs]},');(p/'package.blood').write_text(s)
  p=d/'tx-peer-durable';p.mkdir();shutil.copyfile(HERE/'staging.blood',p/'staging.blood');shutil.copyfile(HERE/'package-core.blood.txt',p/'package.blood')
  fx,m=fixture(a.source,a.acquisition,host);(p/'tests.blood').write_text(fx)
  w=d/'workspace.blood';memb=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());names=json.loads(memb[1])+['utxo-persistence','storage-journal','relay-retention','request-journal','tx-peer-durable'];w.write_text('Workspace{members:'+json.dumps(sorted(names))+',toolchain:"0.0.22"}\n')
  results=[]
  for args in [('check','tx-peer-durable'),('lint','tx-peer-durable'),('test','tx-peer-durable','--engine','vm','-k','pure short','--timeout','180'),('test','tx-peer-durable','--engine','native','--timeout','180')]:
   z=subprocess.run([a.blood,*args],cwd=d,env=env,capture_output=True,text=True,timeout=300);results.append(dict(command=args,returncode=z.returncode,stdout=z.stdout,stderr=z.stderr));print(z.stdout+z.stderr,flush=True);assert z.returncode==0
  m.update(logs=results,stagingSha=H((HERE/'staging.blood').read_bytes()).hex(),fixtureSha=H(fx.encode()).hex(),actualCurrentAuthority=False,activePathsDisposable=True)
  a.receipt.write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','acquisition','storage','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--blood',default='blood');run(p.parse_args())
