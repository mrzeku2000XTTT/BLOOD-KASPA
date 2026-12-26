#!/usr/bin/env python3
from pathlib import Path
import argparse,json,os,sys,runpy,subprocess,tempfile,hashlib,shutil
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
C=P/'pruning-utxo-chunk-rust-differential';Q=P/'historical-indexed-state-replay'
OLD={'replay.blood':'ed157c98c19e2439a5c398e77596542dab94c2fc01f1adb23e1b7a572867c587','index.blood':'65448c17fbbc6afd142a00ac60ac8d6c5baf4d5ac527200e08353391962ae203','archive_roster.blood':'cd474775eb7d4a094e023a500f147cddbd664fe13017aab7a7b8f2a5006235a4','package.blood':'e6af5f285215bfee62908c72d9041e91910b72f5ee4e15df67200dbb66a944f1'}
EXTRA={'block-body-validation':['package','body_isolation'],'transaction-validation':['package','validation'],'transaction-context-validation':['package','contextual'],'storage-mass':['package','mass'],'script-crypto':['package','hash_ops','sighash'],'signature-verification':['package','verify'],'script-signature-context':['package','context']}
def stage(root,mode,fixture):
 for k,v in json.loads((H/'BLOOD-SOURCE-PINS.json').read_text()).items():assert sha((P/k).read_bytes())==v,k
 prior=runpy.run_path(str(C/'run_blood.py'),run_name='exact_previous_prefix');m=prior['stage'](root,'vm',fixture)
 for x in ['controls.blood','golden.blood']:(root/'prefix'/x).unlink()
 for k,names in EXTRA.items():
  d=root/k;d.mkdir();m.append(k)
  for n in names:shutil.copyfile(P/k/(n+'.blood'),d/(n+'.blood'))
 old=root/'ibd/deps/block-transport/deps/transaction-codec'
 for n in ['tx.blood','blake2.blood','blake3.blood']:assert (old/n).read_bytes()==(P/'core-workspace/txcodec'/n).read_bytes()
 for q in [old/'package.blood',root/'ibd/deps/block-transport/body/package.blood']:
  q.write_text(q.read_text().replace('blood_kaspa_tx_hash_lab','kaspa_txcodec'))
 for kind,names in {'body':['package','parse']}.items():
  d=root/kind;d.mkdir();m.append(kind)
  for n in names:shutil.copyfile(P/'core-workspace'/kind/(n+'.blood'),d/(n+'.blood'))
 h=root/'history';h.mkdir();m.append('history')
 for k,v in OLD.items():
  p=Q/k;assert sha(p.read_bytes())==v,k;shutil.copyfile(p,h/k)
 p=h/'package.blood';s=p.read_text().replace('caps:[]','caps:[.Fs],test_caps:[.Fs]',1)
 s=s.replace('deps:[','deps:[Dep{name:"kaspa_utxo_prefix",caps:[.Fs]},Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]},Dep{name:"kaspa_pruning_utxo_import",caps:[.Fs]},Dep{name:"kaspa_peer_message_stream"},',1);p.write_text(s)
 for k in ['point.blood','point_adapter.blood','golden.blood','controls.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/k,h/k)
 (root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
 if mode=='native':
  for x in fixture.glob('point*-wire*.bin'):shutil.copyfile(x,root/x.name)
 return m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--engine',choices=['vm','native','privacy'],required=True);a.add_argument('--keep',type=Path);x=a.parse_args()
 subprocess.run([sys.executable,str(H/'adapter.py')],check=True)
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(root):
  m=stage(root,x.engine,x.stage)
  for cmd in [('check','history'),('lint','history')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','history','--engine',x.engine,'--timeout','600'],cwd=root,check=True)
  else:
   q=root/'rogue';q.mkdir();m.append('rogue');(root/'workspace.blood').write_text('Workspace { members: '+json.dumps(m)+', toolchain: "0.0.22" }\n')
   (q/'package.blood').write_text('Package{name:"rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_historical_indexed_state_replay",caps:[.Fs]}]}\n')
   for code in ['pub fn fake(r:kaspa.historical_indexed.PointReport)->kaspa.historical_indexed.PointReview{kaspa.historical_indexed.PointReview{report:r}}','pub fn fake(r:kaspa.historical_indexed.PointReview)->kaspa.historical_indexed.PointReport{r.report.clone()}','pub fn fake()->Option<[u8;32]>{kaspa.historical_indexed.point_expected_hash(.Custom450,206)}']:
    (q/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');z=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True);assert z.returncode!=0 and ('privacy_violation'in z.stdout+z.stderr or 'sealed_'in z.stdout+z.stderr or 'unbound_name'in z.stdout+z.stderr),z.stdout+z.stderr;print('external sealed/auth-helper access refused')
 if x.keep:
  root=x.keep.resolve();root.mkdir();run(root)
 else:
  with tempfile.TemporaryDirectory(prefix='blood-point-tx-',dir=os.environ.get('TMPDIR')) as td:run(Path(td))
