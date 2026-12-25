#!/usr/bin/env python3
"""Reuse the exact previous source-only workspace staging, not a copied
consensus implementation or executable. Imports original proof fixtures
only into a disposable test workspace."""
from pathlib import Path
import hashlib,os,shlex,subprocess,re,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent;A=P/'archive-continuous-pruning-advance'
script=(A/'run_tests.sh').read_text();sha=hashlib.sha256(script.encode()).hexdigest()
assert sha=="6d8bf7db62c61f1a12a5da01f0d8f0f1525fecaadb29f69aba124e6374dcedfb", "previous staging runner changed"
assert hashlib.sha256((A/"stage_fixtures.py").read_bytes()).hexdigest()=="630c978e779d7e7c013bd846959f5e81fe7992b883052a20cd064766f835ebde", "previous fixture staging changed"
# Reuse the prior independent runner's exact source-only setup before its
# cleanup/test commands. All old source modules and fixtures are unchanged.
marker='cleanup(){ rm -rf "$scratch"; }; trap cleanup EXIT'
assert script.count(marker)==1
prefix=script.split(marker)[0]
prefix,n=re.subn(r'^here=.*$', 'here='+shlex.quote(str(A)),prefix,count=1,flags=re.M);assert n==1
v=subprocess.run(['bash','-c',prefix],env=dict(os.environ,ENGINE='native'),text=True,capture_output=True,check=True)
print(v.stdout,end='');print(v.stderr,end='',file=sys.stderr)
line=next(x for x in v.stdout.splitlines()if x.startswith('Continuous pruning advance source-only test workspace: '))
ws=Path(line.split(': ',1)[1]);assert ws.is_dir()
# These are public immutable test fixture helpers in this isolated workspace,
# not a method to generate authority or a production API.
for n in ('oracle_tests.blood','native_tests.blood'):(ws/'continuous'/n).unlink(missing_ok=True)
s=ws/'continuous/fixture_support_tests.blood';text=s.read_text().replace('fn fixture()->','pub fn fixture()->',1);s.unlink()
(ws/'continuous/fixture_support.blood').write_text(text)
t=ws/'template';t.mkdir();
for n in ('package.blood','template.blood','tests.blood'):
 if (H/n).is_file():shutil.copyfile(H/n,t/n)
f=ws/'workspace.blood';text=f.read_text();assert text.count('"continuous"]')==1;f.write_text(text.replace('"continuous"]','"continuous","template"]'))
print('Template review source-only test workspace: '+str(ws))
