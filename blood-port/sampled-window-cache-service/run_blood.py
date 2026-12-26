#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,os,shutil,subprocess,tempfile,json
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
deps={'target':('difficulty/target.blood','kaspa_compact_target',[]),'work':('block-work/work.blood','kaspa_block_work',[]),'dag':('ghostdag-bounded-archive/coloring.blood','kaspa_ghostdag_bounded_archive',[]),'window':('archive-context-windows/windows.blood','kaspa_archive_context_windows',['kaspa_compact_target','kaspa_block_work','kaspa_ghostdag_bounded_archive'])}
def stage(root,mode,fixture):
 pins=json.loads((H/'PRIOR-PINS.json').read_text())
 for f,p in pins.items():assert sha((P/f).read_bytes())==p,f
 for name,(f,package,d)in deps.items():
  p=root/name;p.mkdir();shutil.copyfile(P/f,p/Path(f).name);(p/'package.blood').write_text('Package{name:"'+package+'",src:".",caps:[],deps:['+','.join('Dep{name:"'+n+'"}'for n in d)+']}\n')
 p=root/'service';p.mkdir();shutil.copyfile(P/'varying-window-hashrate/window.blood',p/'heap.blood')
 for f in ['service.blood','controls.blood']+(['native_tests.blood']if mode=='native'else[]):shutil.copyfile(H/f,p/f)
 (p/'package.blood').write_text('Package{name:"kaspa_sampled_window_cache_service",src:".",caps:'+('[.Fs]'if mode=='native'else'[]')+',deps:[Dep{name:"kaspa_archive_context_windows"}]}\n')
 (root/'workspace.blood').write_text('Workspace{members:["target","work","dag","window","service"],toolchain:"0.0.22"}\n')
 if mode=='native':
  b=fixture.read_bytes();assert sha(b)==json.loads((H/'FIXTURES.json').read_text())['fixture_sha256'];(root/'fixture.bin').write_bytes(b)
def main():
 a=argparse.ArgumentParser();a.add_argument('--engine',choices=['vm','native','privacy'],required=True);a.add_argument('--fixture',type=Path);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 with tempfile.TemporaryDirectory(prefix='blood-sampled-cache-',dir=os.environ.get('TMPDIR'))as t:
  root=Path(t);stage(root,x.engine,x.fixture)
  for cmd in [('check','service'),('lint','service')]:subprocess.run([B,*cmd],cwd=root,check=True)
  if x.engine!='privacy':subprocess.run([B,'test','service','--engine',x.engine,'--timeout','300'],cwd=root,check=True)
  else:
   p=root/'rogue';p.mkdir();q=root/'workspace.blood';q.write_text(q.read_text().replace('"service"','"service","rogue"'))
   (p/'package.blood').write_text('Package{name:"rogue",src:".",caps:[],deps:[Dep{name:"kaspa_sampled_window_cache_service"}]}\n')
   for code in ['pub fn fake(mut b:kaspa.varying_window.Book){b.daa=[]}','pub fn fake(r:kaspa.varying_window.CacheReport)->kaspa.varying_window.CachedTrace{kaspa.varying_window.CachedTrace{report:r.clone()}}','pub fn fake(mut t:kaspa.varying_window.CachedTrace){t.report.current_authority=true}']:
    (p/'rogue.blood').write_text('namespace external.rogue\n'+code+'\n');r=subprocess.run([B,'check','rogue'],cwd=root,capture_output=True,text=True)
    assert r.returncode!=0 and any(q in r.stdout+r.stderr for q in ['privacy_violation','sealed_','unbound_name']),r.stdout+r.stderr;print('external cache source/trace bypass denied')
if __name__=='__main__':main()
