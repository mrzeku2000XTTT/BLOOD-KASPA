#!/usr/bin/env python3
"""Use exact previous independent pair fixture; only new host disk boundaries."""
import argparse,hashlib,json,os,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def pin(p,h):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h,p;return b
def fixtures(source,upstream,root):
 prior=runpy.run_path(str(P/'next-tn10-atomic-pruning-stage-review/verify.py'))
 # Reuse independent actual archive rederivation and exact 3-WAL oracle.
 # Only source fixture functions and existing prior helper constructors;
 # no repeated earlier integration tests / no fabricated proof.
 fx=prior['fixture'](source,upstream).split('test "pure exact original historical proof',1)[0]
 fx=fx.replace('namespace kaspa.tn10_atomic_pruning','namespace kaspa.tn10_atomic_recovery',1)
 fx=fx.replace('fn spec()->PairSpec{PairSpec{','fn spec()->kaspa.tn10_atomic_pruning.PairSpec{kaspa.tn10_atomic_pruning.PairSpec{',1)
 fx+='\nfn hex(v:[u8])->Vec<u8>{let o:Vec<u8>=[];for i in 0..v.len()/2{let a=v[i*2];let b=v[i*2+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}\n'
 fx+=f'fn isolated_root()->str{{"{root}"}}\n'
 fx+='''
test "pure disposable paths reject arbitrary or traversal targets"{
 assert paths(isolated_root()).is_some()
 assert paths("/tmp/blood-archive-pair-12345678/../state").is_none()
 assert paths("/tmp/actual-node").is_none()
 assert paths("/workspace/scratch/blood-archive-pair-12345678").is_none()
 assert paths("/tmp/blood-archive-pair-12345678/subdir").is_none()
}
test "native actual archived pair durable write, WAL before checkpoint, restart and torn/foreign state refusal" {
 provide {std.sys.Host}{
  let .Some(p)=paths(isolated_root()) else{assert false;return}
  let .Ok(c)=kaspa.tn10_atomic_pruning.open_archival(archive_wire(),archive_pin()) else{assert false;return}
  let s=spec();let hm=history_manifest();let um=snapshot_manifest()
  let .Some(h)=make_history(hm) else{assert false;return}
  let .Some(u)=make_snapshot(um) else{assert false;return}
  let .Ok(j)=kaspa.tn10_atomic_pruning.prepare(c,s,expected_pair(),hm,h,um,u) else{assert false;return}
  let .Ok(pending)=begin(p,c,s,expected_pair(),h,u,j) else{assert false;return}
  assert begin(p,c,s,expected_pair(),h,u,j) is .Err(.Existing)
  let oldbase=std.sys.Fs.read(p.checkpoint)?;let initial=std.sys.Fs.read(p.wal)?
  assert oldbase==kaspa.tn10_atomic_pruning.base(j)&&initial.len()==24
  // Expected immutable witness already exists; actual active commit
  // still absent. An interrupted setup cannot produce a recovered pair.
  assert reopen(p,c,s,expected_pair(),hm,um,chunks()) is .Err(.Incomplete)
  assert std.sys.Fs.read(p.checkpoint)?==oldbase&&std.sys.Fs.read(p.wal)?==initial
  let .Ok(receipt)=commit(pending) else{assert false;return}
  assert receipt.checkpoint_revision==0&&receipt.frames==1&&receipt.diagnostic_only&&!receipt.current_adoption_allowed
  let fullwal=std.sys.Fs.read(p.wal)?
  assert fullwal==kaspa.tn10_atomic_pruning.wal(j)&&sha(fullwal)==outer_wal_pin()
  assert std.sys.Fs.read(p.checkpoint)?==oldbase
  // New source-bound object, no Pending/LocalPair supplied to reopen.
  let .Ok(fresh)=kaspa.tn10_atomic_pruning.open_archival(archive_wire(),archive_pin()) else{assert false;return}
  let .Ok(recovered)=reopen(p,fresh,s,expected_pair(),hm,um,chunks()) else{assert false;return}
  let r=report(recovered)
  assert r.checkpoint_revision==0&&r.frames==1&&r.pair.combined_image_pin==outer_image_pin()&&!adoption_allowed(recovered)
  let foreign=s.clone();foreign.generation[0]=foreign.generation[0]^1
  assert reopen(p,fresh,foreign,expected_pair(),hm,um,chunks()) is .Err(.Generation)
  // Real file cut of final physical journal byte; no silent repair.
  let cut=cp(fullwal[0..fullwal.len()-1]);std.sys.Fs.write_durable(p.wal,cut,std.os.SyncMode.Stable)?
  assert reopen(p,fresh,s,expected_pair(),hm,um,chunks()) is .Err(.Incomplete)
  assert std.sys.Fs.read(p.wal)?==cut&&std.sys.Fs.read(p.checkpoint)?==oldbase
  std.sys.Fs.write_durable(p.wal,fullwal,std.os.SyncMode.Stable)?
  // Valid-shaped independently sealed child from a different generation.
  let changed=hm.clone();changed.generation=hex(b"6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25")
  let .Some(other)=make_history(changed) else{assert false;return}
  let hb=std.sys.Fs.read(p.hbase)?;let hw=std.sys.Fs.read(p.hwal)?
  let fb=kaspa.tn10_trusted_journal.base(other);let fw=kaspa.tn10_trusted_journal.wal(other)
  std.sys.Fs.write_durable(p.hbase,fb,std.os.SyncMode.Stable)?;std.sys.Fs.write_durable(p.hwal,fw,std.os.SyncMode.Stable)?
  assert kaspa.journal.recover(p.hbase,p.hwal) is .Ok
  assert reopen(p,fresh,s,expected_pair(),hm,um,chunks()) is .Err(.Pair)
  assert std.sys.Fs.read(p.hbase)?==fb&&std.sys.Fs.read(p.hwal)?==fw
  std.sys.Fs.write_durable(p.hbase,hb,std.os.SyncMode.Stable)?;std.sys.Fs.write_durable(p.hwal,hw,std.os.SyncMode.Stable)?
  let uw=std.sys.Fs.read(p.uwal)?;let bad=uw.clone();bad[bad.len()-1]=bad[bad.len()-1]^1
  std.sys.Fs.write_durable(p.uwal,bad,std.os.SyncMode.Stable)?
  assert reopen(p,fresh,s,expected_pair(),hm,um,chunks()) is .Err(.Pair)&&std.sys.Fs.read(p.uwal)?==bad
  std.sys.Fs.write_durable(p.uwal,uw,std.os.SyncMode.Stable)?
  // Simulate interruption between checkpoint publish and WAL rotate.
  // Existing Store commit produces exact new checkpoint, old full WAL
  // untouched. Existing disk recover must validate matching after-image.
  let .Some(before)=mark(oldbase) else{assert false;return}
  let .Some(after)=mark(kaspa.tn10_atomic_pruning.image(j)) else{assert false;return}
  assert kaspa.persist.commit(p.checkpoint,0,kaspa.persist.Batch{remove:[before],add:[after]}) is .Ok
  assert std.sys.Fs.read(p.wal)?==fullwal
  let .Ok(pre_rotate)=disk_boundary(p,oldbase,fullwal) else{assert false;return}
  assert pre_rotate.0==1&&pre_rotate.1==1&&sha(pre_rotate.2)==outer_image_pin()
  // Actual existing checkpoint/rotation operation; recover from immutable
  // exact witness with active rotated journal, but not witness alone.
  assert kaspa.journal.checkpoint(p.checkpoint,p.wal,1) is .Ok
  let .Ok(rotated)=reopen(p,fresh,s,expected_pair(),hm,um,chunks()) else{assert false;return}
  let rr=report(rotated)
  assert rr.checkpoint_revision==1&&rr.frames==0&&rr.pair.combined_image_pin==outer_image_pin()&&!rr.current_adoption_allowed
 }
}
fn simulated_marker(done:bool)->kaspa.persist.Row{
 let s=spec();let b=cp(b"KBAPJR01");b.push_bytes(expected_pair());b.push_bytes(s.generation);b.push(if done{1}else{0})
 for x in [s.history_base.clone(),s.history_wal.clone(),s.history_image.clone(),s.utxo_base.clone(),s.utxo_wal.clone(),s.utxo_image.clone(),s.utxo_artifact.clone()]{b.push_bytes(x)}
 row(b)
}
// Same upstream project's previous std.sim CutSweepTarget pattern, with
// exact real pair marker bytes. No heavyweight duplicate fixture build at
// each fault edge: the independently pinned helper encodes outer marker.
priv layer PairAppendCrash: std.sim.CutSweepTarget needs {std.sys.Fs}{
 fn setup() fails {std.sys.IoError}{
  if !(kaspa.journal.create_pair("/cp","/wal",[simulated_marker(false)]) is .Ok){fail std.sys.io(std.sys.IoKind.Invalid,"setup")}
 }
 fn run() fails {std.sys.IoError}{
  if !(kaspa.journal.append_commit("/cp","/wal",0,kaspa.persist.Batch{remove:[simulated_marker(false)],add:[simulated_marker(true)]}) is .Ok){
   fail std.sys.io(std.sys.IoKind.Other{code:91},"cut")
  }
 }
 fn verify()->bool fails {std.sys.IoError}{
  let .Ok(r)=kaspa.journal.recover("/cp","/wal") else{return false}
  let rev=kaspa.persist.revision(r.snapshot);let im=kaspa.persist.encode(r.snapshot)
  if rev==0{return sha(im)==outer_base_pin()}
  rev==1&&!r.incomplete_tail&&sha(im)==outer_image_pin()
 }
}
test "simulated exact combined outer marker WAL append crash sweep" {
 provide {std.sim.SimDisk,std.sys.SimFs,PairAppendCrash}{
  let s=std.sim.sim_fs_cut_sweep()?
  dbg(s.edges());dbg(s.checks())
  assert s.baseline()&&s.edges()>0&&s.passed()
 }
}
'''
 return fx
def run(a):
 for row in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=row.split('  ');pin(P/n,h)
 with tempfile.TemporaryDirectory(prefix='blood-archive-pair-',dir='/tmp')as isolated,tempfile.TemporaryDirectory(prefix='tn10-durable-recovery-build-')as tmp:
  d=Path(tmp);names=['storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment','storage-journal','pruning-utxo-import','peer-block-body-transport/body',
   'peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle','peer-block-body-transport/deps/peer-header/transport',
   'peer-block-body-transport/deps/peer-header/deps/header-parser','peer-message-stream/deps/grpc-record','pruning-trusted-data-transport']
  for n in names:
   p=d/n;p.mkdir(parents=True)
   for f in (P/n).glob('*.blood'):
    if not any(x in f.name for x in ['test','fixture','vector','oracle']):shutil.copyfile(f,p/f.name)
  for n,prior,src in [('trusted-stage','next-tn10-trusted-history-staging','staging.blood'),
   ('snapshot-stage','next-tn10-pruning-snapshot-staging','staging.blood'),('combined','next-tn10-atomic-pruning-stage-review','atomic.blood')]:
   p=d/n;p.mkdir();names.append(n)
   for f in ('package.blood',src):shutil.copyfile(P/prior/f,p/f)
  p=d/'envelope';p.mkdir();names.append('envelope')
  (p/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
  shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',p/'envelope.blood')
  p=d/'recovery';p.mkdir();names.append('recovery')
  for n in ('package.blood','recovery.blood'):shutil.copyfile(H/n,p/n)
  (p/'tests.blood').write_text(fixtures(a.source,a.upstream,isolated))
  def ws():(d/'workspace.blood').write_text('Workspace{members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  ws();env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def execute(*c):subprocess.run([a.blood,*c],cwd=d,env=env,check=True)
  execute('check');execute('lint','recovery')
  if a.engine in ('vm','both'):
   execute('test','recovery','--engine','vm','-k','pure','--timeout','120')
  if a.engine in ('native','both'):
   execute('test','recovery','--engine','native','--timeout','360')
   files=sorted(Path(isolated).iterdir())
   assert len(files)==8 and all(p.is_file() and not p.is_symlink() for p in files)
   for f in files:print(f.name,len(f.read_bytes()),hashlib.sha256(f.read_bytes()).hexdigest())
  p=d/'rogue';p.mkdir();names.append('rogue')
  (p/'package.blood').write_text('Package{name:"rogue_disk_recovery",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_atomic_pruning_recovery",caps:[.Fs]}]}')
  (p/'probe.blood').write_text('namespace unrelated.consumer\npub fn forge(x:kaspa.tn10_atomic_recovery.Recovered)->kaspa.tn10_atomic_recovery.Recovered{kaspa.tn10_atomic_recovery.Recovered{pair:x.pair,anchor_revision:0,journal_frames:0}}')
  ws();z=subprocess.run([a.blood,'check'],cwd=d,env=env,capture_output=True,text=True);assert z.returncode!=0 and 'privacy_violation:' in z.stdout+z.stderr,z.stdout+z.stderr
  print('external Recovered forge refused')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--upstream',required=True,type=Path);p.add_argument('--engine',choices=['vm','native','both'],default='both');p.add_argument('--blood',default='blood');run(p.parse_args())
