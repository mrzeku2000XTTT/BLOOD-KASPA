#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys
B,S,D=(Path(x).resolve()for x in sys.argv[1:]);p=S/'workspace.blood';old=p.read_text();q=S/'external-history';q.mkdir()
(q/'package.blood').write_text('Package{name:"singleton_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_singleton_history",caps:[.Fs,.Env,.Stdio]}]}\n')
p.write_text(old.replace('],toolchain:',',"external-history"],toolchain:'))
def check(src,reason=None):
 (q/'probe.blood').write_text(src+'\n');r=subprocess.run([B,'--db',D,'check',q.name],cwd=S,capture_output=True,text=True,timeout=60);t=r.stdout+r.stderr
 assert (r.returncode==0 if reason is None else r.returncode!=0 and reason in t),t
try:
 check('''namespace outside.history
pub fn cold(dir:str,active:[u8],rev:u64,historical:[u8])->Result<kaspa.singleton_history.ColdView,kaspa.singleton_history.Error> needs {std.sys.Fs}{kaspa.singleton_history.historical(dir,active,rev,historical)}''')
 check('''namespace outside.history
pub fn forge(p:kaspa.singleton_history.SPlan)->kaspa.singleton_history.Review{p.report}''','sealed_field_read')
 check('''namespace kaspa.singleton_history
pub fn forge(p:SPlan)->Review{p.report}''','sealed_field_read')
 print('1 external typed API positive; 2 privacy denials')
finally:p.write_text(old)
