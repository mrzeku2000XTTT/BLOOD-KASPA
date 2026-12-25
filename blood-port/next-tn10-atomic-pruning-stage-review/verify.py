#!/usr/bin/env python3
"""Independent exact original proof + trusted + UTXO + combined WAL oracle."""
import argparse,contextlib,hashlib,io,json,os,re,runpy,shutil,subprocess,sys,tempfile,zlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(b):return hashlib.sha256(b).digest()
def le(n,w=8):return int(n).to_bytes(w,'little')
def crc(b):return le(zlib.crc32(b),4)
def pin(p,h):
 b=p.read_bytes();assert sha(b).hex()==h,p;return b
def rows(rs):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in rs)
def image(rs,rev):
 b=b'KBP10DB!'+b'\1'+le(rev)+le(len(rs),4)+rows(sorted(rs));return b+crc(b)
def wal_header(cp):
 b=b'KBPWAL01'+le(0)+crc(cp[:-4]);return b+crc(b)
def frame(b,after,rev,remove,add):
 payload=le(rev)+le(rev+1)+crc(b[:-4])+crc(after[:-4])+le(len(remove),2)+le(len(add),2)+le(len(after),4)+rows(remove)+rows(add)+after
 z=b'FRM1'+le(len(payload),4);z+=crc(z)+payload;z+=crc(z)
 return bytes(y for x in z for y in (160|(x>>4),160|(x&15)))
def fields(b):
 p=0
 def var():
  nonlocal p
  v=0
  for i in range(10):
   c=b[p];p+=1;v|=(c&127)<<(7*i)
   if c<128:return v
  raise ValueError
 while p<len(b):
  k=var();assert k%8==2
  n=var();assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
def fixture(source,upstream):
 # Exact independent upstream archive replay oracles of the two prior
 # components, not new source/consensus logic and not Blood output.
 mod=runpy.run_path(str(P/'next-tn10-trusted-history-staging/verify.py'))
 code=mod['fx'](source,upstream)
 trline=next(i for i in code.splitlines() if i.startswith('fn long_frames'))
 trust=[bytes.fromhex(x)for x in re.findall(r'hx\(b"([0-9a-f]+)"\)',trline)]
 assert len(trust)==71
 f=source/'blood-port/archive-pruning-checkpoint-lifecycle/generate.py'
 pin(f,'f4e10a96a58711e468594f1aeefc8b9c2603f8a0f0619ea409cbab0776af688a')
 pin(f.parent/'source-receipt.json','f6a5603c789596a047d47315c019e618f57025691696611f4e2c7ba1a5f8f848')
 argv=sys.argv;sys.argv=[str(f),'--check']
 try:
  with contextlib.redirect_stdout(sys.stderr):a=runpy.run_path(str(f))
 finally:sys.argv=argv
 wire=a['wire'];proof=wire[-32:];assert sha(wire[:-32])==proof and len(wire)==28125
 r=json.loads(pin(source/'blood-port/archive-pruning-startup-plan/source-receipt.json','86f6390bfaeb67b637ef56431debd9233e31ee4ab4386e622f2e12578846a188'))
 assert sha(wire).hex()==r['wire_sha256'] and proof.hex()==r['checkpoint_pin']
 hx=bytes.fromhex
 src,source_roster,window,point,root,seq,genesis=[hx(x)for x in (r['archive_sha256'],r['source'],r['window_pin'],a['h']['hash'],r['root'],r['sequence'],a['h']['pruningPoint'])]
 # Independently verified actual selected row IDs from prior archive
 # checkpoint bytes; the newest trusted stage separately generated them.
 off=8+8+32+32+24+128
 header_size=int.from_bytes(wire[off:off+8],'little');off+=8+header_size+160
 def roster(n):
  nonlocal off
  assert int.from_bytes(wire[off:off+8],'little')==n;off+=8
  rs=[wire[off+40*i+8:off+40*i+40]for i in range(n)];off+=n*40;return rs
 roster(32);roster(20);assert roster(2)==[genesis,point];selected=roster(68)
 assert selected[0]==point and selected[-1]==genesis
 sp=sha(b'KBAPSEL1'+le(68)+b''.join(selected))
 gen=sha(b'KBAPGEN1'+src+source_roster+proof+window+genesis+point+root+seq+sp)
 chunks=[a['pack']('PruningPointUtxoSetChunkMessage','\n'.join(a['pair'](raw)for _,_,raw in a['phy'][i:i+99]))for i in (0,99)]
 assert b''.join(chunks)==a['chunk']
 mirror=a['mirror'];head=a['head'];art=sha(a['artifact']);key=b'\x1c\x01'
 batches=[12]*5+[11]
 hpin=sha(b'KBTHMNF1'+src+gen+genesis+point+root+seq+le(71)+b''.join(sha(x)for x in trust)+le(len(batches))+b''.join(le(n)for n in batches))
 upin=sha(b'KBPSMNF1'+gen+sha(head)+point+root+le(198)+le(2)+b''.join(sha(x)+le(99)for x in chunks))
 def hmark(phase,tr,frames):return b'KBTHJ001'+hpin+bytes([phase])+tr+le(len(frames))+b''.join(le(len(x))+x for x in frames)
 tr=sha(b'KBTHT001'+hpin);old=hmark(0,tr,[]);hb=image([(key,old)],0);hw=wal_header(hb);before=hb;frames=[];phase=0;off=0
 for i,n in enumerate(batches):
  for raw in trust[off:off+n]:
   field=next(fields(raw))[0]
   if field==47:phase=1
   elif field==67:phase=2
   elif field==51 and len(frames)>3:phase=3 # full body exactly frame index3
   elif field==37:phase=4
   tr=sha(b'KBTHTF01'+tr+sha(raw));frames.append(raw)
  off+=n;new=hmark(phase,tr,frames);after=image([(key,new)],i+1)
  hw+=frame(before,after,i,[(key,old)],[(key,new)]);before=after;old=new
 hi=before
 def upmark(n,count):return b'KBPSSTG1'+upin+le(n)+le(count)
 old=upmark(0,0);ub=image([(key,old)],0);uw=wal_header(ub);before=ub;rs=[]
 for i in range(2):
  new=upmark(i+1,99*(i+1));add=mirror[99*i:99*(i+1)];rs+=add
  after=image(rs+[(key,new)],i+1);uw+=frame(before,after,i,[(key,old)],add+[(key,new)]);old=new;before=after
 new=b'KBPSFIN1'+upin+root+art+le(198)
 ui=image(rs+[(key,new)],3);uw+=frame(before,ui,2,[(key,old)],[(key,new)])
 vals=[gen,hpin,upin,sha(hb),sha(hw),sha(hi),sha(ub),sha(uw),sha(ui),art]
 ppin=sha(b'KBAPMAN1'+b''.join(vals))
 def pmark(done):return b'KBAPJR01'+ppin+gen+bytes([done])+b''.join(vals[3:])
 old=pmark(0);new=pmark(1);pb=image([(key,old)],0);pi=image([(key,new)],1);pw=wal_header(pb)+frame(pb,pi,0,[(key,old)],[(key,new)])
 print(json.dumps(dict(generation=gen.hex(),selected=sp.hex(),pair=ppin.hex(),history_manifest=hpin.hex(),utxo_manifest=upin.hex(),
 history_journal=sha(hw).hex(),utxo_journal=sha(uw).hex(),history_image=sha(hi).hex(),utxo_image=sha(ui).hex(),
 combined_base=sha(pb).hex(),combined_wal=sha(pw).hex(),combined_image=sha(pi).hex()),sort_keys=True),flush=True)
 # Compact generated exact fixtures; no private keys or data from external
 # state. Raw originals embedded only in test package.
 lit=lambda b:'hex(b"'+b.hex()+'")'
 ss=['namespace kaspa.tn10_atomic_pruning']
 def fn(name,b):ss.append(f'fn {name}()->Vec<u8>{{{lit(b)}}}')
 for n,v in [('archive_wire',wire),('archive_pin',proof),('generation_pin',gen),('expected_selected',sp),('expected_pair',ppin),('outer_image_pin',sha(pi)),('outer_wal_pin',sha(pw)),('outer_base_pin',sha(pb))]:fn(n,v)
 ss.append('fn history_frames()->Vec<Vec<u8>>{['+','.join(lit(f)for f in trust)+']}')
 ss.append('fn chunks()->Vec<Vec<u8>>{['+','.join(lit(f)for f in chunks)+']}')
 ss.append('fn history_manifest()->kaspa.tn10_trusted_journal.Manifest{kaspa.tn10_trusted_journal.Manifest{'+','.join(n+':'+lit(v)for n,v in zip(['source','generation','genesis','point','root','sequence'],[src,gen,genesis,point,root,seq]))+',frame_pins:['+','.join(lit(sha(f))for f in trust)+'],batches:['+','.join(map(str,batches))+']}}')
 ss.append('fn snapshot_manifest()->kaspa.tn10_pruning_stage.Manifest{kaspa.tn10_pruning_stage.Manifest{'+','.join(n+':'+lit(v)for n,v in zip(['source_generation','header_wire','point','root'],[gen,head,point,root]))+',chunk_pins:['+','.join(lit(sha(f))for f in chunks)+'],chunk_counts:[99,99],rows:198}}')
 ss.append('fn spec()->PairSpec{PairSpec{'+','.join(n+':'+lit(v)for n,v in zip(['generation','history_manifest','utxo_manifest','history_base','history_wal','history_image','utxo_base','utxo_wal','utxo_image','utxo_artifact'],vals))+'}}')
 ss.extend(['''fn make_history(m:kaspa.tn10_trusted_journal.Manifest)->Option<kaspa.tn10_trusted_journal.LocalPlan>{
 let pin=kaspa.tn10_trusted_journal.manifest_pin(m)?
 let .Ok(s)=kaspa.tn10_trusted_journal.begin(m,pin) else{return .None}
 let f=history_frames();let off:u64=0
 for i in 0..m.batches.len(){
  let a:Vec<Vec<u8>>=[];for j in 0..m.batches[i]{a.push(f[off+j].clone())};off+=m.batches[i]
  let .Ok(n)=kaspa.tn10_trusted_journal.append(s,kaspa.tn10_trusted_journal.generation(s),i,a) else{return .None};s=n
 }
 let .Ok(p)=kaspa.tn10_trusted_journal.finish(s,kaspa.tn10_trusted_journal.generation(s)) else{return .None}
 .Some(move p)
}''',
'''fn make_snapshot(m:kaspa.tn10_pruning_stage.Manifest)->Option<kaspa.tn10_pruning_stage.LocalPlan>{
 let pin=kaspa.tn10_pruning_stage.manifest_pin(m)?
 let .Ok(s)=kaspa.tn10_pruning_stage.begin(m,pin) else{return .None}
 let f=chunks()
 let .Ok(a)=kaspa.tn10_pruning_stage.append(s,kaspa.tn10_pruning_stage.generation(s),m.point,0,f[0]) else{return .None}
 let .Ok(b)=kaspa.tn10_pruning_stage.append(a,kaspa.tn10_pruning_stage.generation(a),m.point,1,f[1]) else{return .None}
 let .Ok(p)=kaspa.tn10_pruning_stage.finish(b,kaspa.tn10_pruning_stage.generation(b),m.point,2,[]) else{return .None}
 .Some(move p)
}''',
'''test "pure exact original historical proof and common selected/generation manifests, wrong network-root and stale refusals"{
 let .Ok(c)=open_archival(archive_wire(),archive_pin()) else{assert false;return}
 let p=spec();let h=history_manifest();let u=snapshot_manifest()
 assert generation(c)==generation_pin()&&c.selected_pin==expected_selected()&&pair_pin(p)==.Some(expected_pair())
 assert check_manifests(c,p,h,u)==.Ok(true)
 let t=archive_wire();t[20]=t[20]^1;assert open_archival(t,archive_pin()) is .Err(.Proof)
 assert open_archival(archive_wire(),[0]) is .Err(.Proof)
 let g=h.clone();g.generation[0]=g.generation[0]^1;assert check_manifests(c,p,g,u) is .Err(.Generation)
 let n=h.clone();n.genesis[0]=n.genesis[0]^1;assert check_manifests(c,p,n,u) is .Err(.Identity)
 let q=u.clone();q.root[0]=q.root[0]^1;assert check_manifests(c,p,h,q) is .Err(.Identity)
 let r=u.clone();r.source_generation[0]=r.source_generation[0]^1;assert check_manifests(c,p,h,r) is .Err(.Generation)
}''',
'''test "native combined exact original history plus 198-row UTXO WAL, recompute full restart and reject swapped complete child"{
 let .Ok(c)=open_archival(archive_wire(),archive_pin()) else{assert false;return}
 let p=spec();let h=history_manifest();let u=snapshot_manifest()
 let .Some(hp)=make_history(h) else{assert false;return}
 let .Some(up)=make_snapshot(u) else{assert false;return}
 let .Ok(join)=prepare(c,p,expected_pair(),h,hp,u,up) else{assert false;return}
 let r=report(join);assert r.combined_image_pin==outer_image_pin()&&r.combined_wal_pin==outer_wal_pin()&&sha(base(join))==outer_base_pin()
 assert r.rows==198&&!r.current_adoption_allowed&&!adoption_allowed(join)
 let hb=kaspa.tn10_trusted_journal.base(hp);let hw=kaspa.tn10_trusted_journal.wal(hp)
 let ub=kaspa.tn10_pruning_stage.checkpoint(up);let uw=kaspa.tn10_pruning_stage.journal(up)
 let ob=base(join);let ow=wal(join)
 let .Ok(re)=reopen(c,p,expected_pair(),h,hb,hw,u,chunks(),ub,uw,ob,ow) else{assert false;return}
 assert image(re)==image(join)&&wal(re)==ow&&!adoption_allowed(re)
 assert reopen(c,p,expected_pair(),h,hb,hw,u,chunks(),ub,uw,ob,ow[0..ow.len()-1]) is .Err(.Incomplete)
 assert reopen(c,p,expected_pair(),h,hb,hw[0..hw.len()-1],u,chunks(),ub,uw,ob,ow) is .Err(.Pair)
 assert reopen(c,p,expected_pair(),h,hb,hw,u,chunks(),ub,uw[0..uw.len()-1],ob,ow) is .Err(.Pair)
 let alternate=h.clone();alternate.batches=[11,12,12,12,12,12]
 let .Some(wrong)=make_history(alternate) else{assert false;return}
 assert kaspa.tn10_trusted_journal.report(wrong).frames==71
 assert prepare(c,p,expected_pair(),h,wrong,u,up) is .Err(.History)
}'''])
 return '\n'.join(ss)+'\n'
def run(a):
 for row in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=row.split('  ');pin(P/n,h)
 tests=fixture(a.source,a.upstream)
 with tempfile.TemporaryDirectory(prefix='tn10-atomic-pruning-review-')as tmp:
  d=Path(tmp);names=['storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment','storage-journal','pruning-utxo-import','peer-block-body-transport/body',
   'peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle','peer-block-body-transport/deps/peer-header/transport',
   'peer-block-body-transport/deps/peer-header/deps/header-parser','peer-message-stream/deps/grpc-record','pruning-trusted-data-transport']
  for n in names:
   p=d/n;p.mkdir(parents=True)
   for f in (P/n).glob('*.blood'):
    if not any(x in f.name for x in ['test','fixture','vector','oracle']):shutil.copyfile(f,p/f.name)
  for n,prior in [('trusted-stage','next-tn10-trusted-history-staging'),('snapshot-stage','next-tn10-pruning-snapshot-staging')]:
   p=d/n;p.mkdir();names.append(n)
   for f in ('package.blood','staging.blood'):shutil.copyfile(P/prior/f,p/f)
  p=d/'envelope';p.mkdir();names.append('envelope')
  (p/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
  shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',p/'envelope.blood')
  p=d/'combined';p.mkdir();names.append('combined')
  for n in ('package.blood','atomic.blood'):shutil.copyfile(H/n,p/n)
  (p/'tests.blood').write_text(tests)
  def ws():(d/'workspace.blood').write_text('Workspace {members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  ws()
  env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def exe(*c):subprocess.run([a.blood,*c],cwd=d,env=env,check=True)
  exe('check');exe('lint','combined')
  if a.engine in ('vm','both'):exe('test','combined','--engine','vm','-k','pure','--timeout','240')
  if a.engine in ('native','both'):exe('test','combined','--engine','native','--timeout','360')
  rogue=d/'rogue';rogue.mkdir();names.append('rogue')
  (rogue/'package.blood').write_text('Package{name:"rogue_pair",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_atomic_pruning_stage_review",caps:[.Fs]}]}')
  (rogue/'probe.blood').write_text('namespace unrelated.consumer\npub fn forge(x:kaspa.tn10_atomic_pruning.LocalPair)->kaspa.tn10_atomic_pruning.LocalPair{kaspa.tn10_atomic_pruning.LocalPair{report:x.report,base:[],wal:[],image:[]}}')
  ws();z=subprocess.run([a.blood,'check'],cwd=d,env=env,capture_output=True,text=True)
  assert z.returncode!=0 and 'privacy_violation:' in z.stdout+z.stderr,z.stdout+z.stderr
  print('external LocalPair forgery refused')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--upstream',required=True,type=Path)
 p.add_argument('--blood',default='blood');p.add_argument('--engine',choices=['vm','native','both'],default='both');run(p.parse_args())
