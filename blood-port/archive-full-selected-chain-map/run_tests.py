#!/usr/bin/env python3
"""Exact prior staging and new typed map tests. Never touches live storage."""
from pathlib import Path
import os,subprocess,sys,hashlib,shutil,tempfile
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-full-type-state'
engine=sys.argv[1] if len(sys.argv)>1 else 'vm'
assert engine in ('vm','native','check','privacy')
B=os.environ.get('BLOOD','blood')
os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
sha=lambda b:hashlib.sha256(b).hexdigest()
script=(OLD/'run_tests.sh').read_text()
# Reuse immutable upstream staging logic, not its heavy tests.
assert sha(script.encode())=='0b1ac767fa6ecef5acd00aa9b0c123d2a750928d74c515aa1989dd1d44c06a80'
prefix=script[:script.index('export BLOOD_OFFLINE=')]
prefix=prefix[prefix.index('mkdir -p "$scratch/"'):].replace('echo "Full original archive type-state source-only test workspace: $scratch"','')
with tempfile.TemporaryDirectory(prefix='blood-chain-map-',dir=os.environ.get('TMPDIR')) as temp:
 d=Path(temp)
 env=os.environ|{'ENGINE':'privacy','here':str(OLD),'scratch':str(d)}
 subprocess.run(['bash','-euo','pipefail','-c',prefix],env=env,check=True)
 subprocess.run([sys.executable,str(H/'stage.py'),str(d)],check=True)
 shutil.copyfile(H/'controls_tests.blood',d/'archive-full-disk'/'chain_controls_tests.blood')
 def run(*args):subprocess.run([B,*args],cwd=d,env=os.environ,check=True)
 if engine=='privacy':
  # Same fully staged dependency; different package cannot mint witnesses/plans.
  from importlib.machinery import SourceFileLoader
  SourceFileLoader('chain_privacy',str(H/'privacy_tests.py')).load_module().check(d,B)
 elif engine=='native':
  shutil.copyfile(OLD/'joint-package.blood.entry',d/'joint'/'package.blood')
  shutil.copyfile(H/'native_tests.blood',d/'joint'/'native_tests.blood')
  oracle=P/'archive-full-selected-chain-regression-oracle'/'expected.blood'
  assert sha(oracle.read_bytes())=='ba950068a55375d43d6ad6ee358a468f9dd83fbd6cb093dc7d40d482961e1329'
  shutil.copyfile(oracle,d/'joint'/'chain_expected.blood')
  w=d/'workspace.blood';w.write_text(w.read_text().replace('],toolchain:',',"joint"],toolchain:'))
  # Exact original fixture transformed to compact bytes for the test
  # only, reducing literal compilation without bypassing full replay.
  shutil.copyfile(H/'fixture.blood',d/'joint'/'fixture.blood')
  subprocess.run([sys.executable,str(H/'generate_corpus.py'),'--emit',str(d/'original-source.bin')],check=True)
  run('check','joint');run('lint','joint');run('lint','archive-full-disk')
  run('test','archive-full-disk','--engine','native','--timeout','1200')
  run('test','joint','--engine','native','--timeout','1800')
 else:
  run('check','archive-full-disk');run('lint','archive-full-disk')
  if engine=='vm':run('test','archive-full-disk','--engine','vm','--timeout','1200')
