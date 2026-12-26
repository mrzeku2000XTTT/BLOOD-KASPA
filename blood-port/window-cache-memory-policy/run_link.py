#!/usr/bin/env python3
from pathlib import Path
import argparse,os,subprocess,tempfile,shutil,runpy,json,hashlib
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--fixture',type=Path,required=True);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 for f,p in json.loads((H/'PRIOR-PINS.json').read_text()).items():assert sha((P/f).read_bytes())==p,f
 with tempfile.TemporaryDirectory(prefix='blood-window-policy-link-',dir=os.environ.get('TMPDIR'))as tmp:
  r=Path(tmp);q=runpy.run_path(str(P/'sampled-window-cache-service/run_blood.py'),run_name='prior');q['stage'](r,'native',x.fixture);s=r/'service'
  helper=(s/'native_tests.blood').read_text().split('test "actual original',1)[0];(s/'native_tests.blood').write_text(helper)
  (s/'controls.blood').unlink();shutil.copyfile(H/'window_link.blood',s/'window_link.blood');shutil.copyfile(H/'link_test.blood',s/'link_test.blood')
  p=r/'policy';p.mkdir();shutil.copyfile(H/'policy.blood',p/'policy.blood');(p/'package.blood').write_text('Package{name:"kaspa_window_cache_memory_policy",src:".",caps:[]}\n')
  f=s/'package.blood';f.write_text(f.read_text().replace('deps:[','deps:[Dep{name:"kaspa_window_cache_memory_policy"},'))
  f=r/'workspace.blood';f.write_text(f.read_text().replace('"service"','"service","policy"'))
  for cmd in [('check','service'),('lint','service'),('test','service','--engine','native','--timeout','300')]:subprocess.run([B,*cmd],cwd=r,check=True)
if __name__=='__main__':main()
