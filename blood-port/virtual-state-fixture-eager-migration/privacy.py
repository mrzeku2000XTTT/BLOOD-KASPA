#!/usr/bin/env python3
from pathlib import Path
import sys,subprocess
B,S,D=(Path(x).resolve()for x in sys.argv[1:]);p=S/'workspace.blood';old=p.read_text();q=S/'external-fixture';q.mkdir()
(q/'package.blood').write_text('Package{name:"virtual_fixture_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_singleton_history",caps:[.Fs,.Env,.Stdio]}]}\n')
p.write_text(old.replace('],toolchain:',',"external-fixture"],toolchain:'))
def chk(src,good):
 (q/'probe.blood').write_text(src+'\n');r=subprocess.run([B,'--db',D,'check',q.name],cwd=S,capture_output=True,text=True,timeout=60);t=r.stdout+r.stderr
 assert (r.returncode==0)==good,t
 if not good:
  assert 'private' in t.lower() or 'sealed' in t.lower() or 'unresolved' in t.lower() or 'unknown' in t.lower() or 'unbound_name' in t.lower(),t
try:
 chk('''namespace outside.fixture
pub fn review(dir:str,before:[u8])->Result<kaspa.singleton_history.FixtureReview,kaspa.singleton_history.FixtureError> needs {std.sys.Fs}{kaspa.singleton_history.fixture_plan_disk(dir,before)}''',True)
 chk('''namespace outside.fixture
pub fn forge(x:kaspa.singleton_history.FixturePlan)->kaspa.singleton_history.FixtureReview{x.report}''',False)
 chk('''namespace kaspa.singleton_history
pub fn forge(x:FixturePlan)->FixtureReview{x.report}''',False)
 print('1 external fixture plan API positive, 2 private/sealed fixture plan refusals')
finally:p.write_text(old)
