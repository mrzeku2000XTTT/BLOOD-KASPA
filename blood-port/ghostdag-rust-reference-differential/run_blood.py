#!/usr/bin/env python3
from pathlib import Path
import runpy,tempfile,os,sys,subprocess,shutil,hashlib
H=Path(__file__).resolve().parent;P=H.parent;DEP=P/'archive-contextual-depth-pruning';RED=P/'ghostdag-red-virtual-filter'
engine=sys.argv[1] if len(sys.argv)>1 else 'vm';assert engine in ('vm','native')
B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
h=lambda b:hashlib.sha256(b).hexdigest()
assert h((DEP/'depth.blood').read_bytes())=='5efa4079a03711a7f6f1fd13f7c58041f86ca497542a2e160a73d36afae2b4de'
# Exact frozen red engine dependency; source ledger verifies all prior files.
for line in (RED/'SOURCE-SHA256.txt').read_text().splitlines():
 pin,p=line.split('  ');assert h((RED/p).read_bytes())==pin,p
subprocess.run([sys.executable,str(H/'generate_blood.py'),'--check'],check=True)
with tempfile.TemporaryDirectory(prefix='blood-rust-cap-',dir=os.environ.get('TMPDIR'))as temp:
 root=Path(temp)
 runpy.run_path(str(DEP/'stage.py'),run_name='prior_depth_stage')['stage'](root,native=False)
 g=root/'adapter'
 for name in ('controls.blood','native.blood','expected.blood'):(g/name).unlink()
 shutil.copyfile(RED/'filter.blood',g/'filter.blood')
 # Original test key builders only, exactly extracted.
 s=(RED/'controls.blood').read_text();assert s.count('test "complete graph and missing relation refusals"')==1
 (g/'test_keys.blood').write_text(s[:s.index('test "complete graph and missing relation refusals"')])
 for name in ('bounded_virtual.blood','controls.blood','small_tests.blood'):shutil.copyfile(H/name,g/name)
 if engine=='native':shutil.copyfile(H/'large_tests.blood',g/'large_tests.blood')
 for cmd in [('check','adapter'),('lint','adapter'),('test','adapter','--engine',engine,'--timeout','1200')]:subprocess.run([B,*cmd],cwd=root,check=True)
