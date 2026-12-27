#!/usr/bin/env python3
from pathlib import Path
import sys,subprocess
B,S,D=(Path(x).resolve()for x in sys.argv[1:]);p=S/'workspace.blood';old=p.read_text();q=S/'external-review';q.mkdir()
(q/'package.blood').write_text('Package{name:"virtual_review_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_singleton_history",caps:[.Fs,.Env,.Stdio]}]}\n')
p.write_text(old.replace('],toolchain:',',"external-review"],toolchain:'))
def chk(src,reason=None):
 (q/'probe.blood').write_text(src+'\n');r=subprocess.run([B,'--db',D,'check',q.name],cwd=S,capture_output=True,text=True,timeout=60);t=r.stdout+r.stderr
 assert (r.returncode==0 if reason is None else r.returncode!=0 and reason in t),t
try:
 chk('''namespace outside.review
pub fn read(dir:str,active:[u8],rev:u64,historical:[u8])->Result<kaspa.singleton_history.TypedOwner,kaspa.singleton_history.Error> needs {std.sys.Fs}{kaspa.singleton_history.typed_owner(dir,active,rev,historical)}''')
 chk('''namespace outside.review
pub fn forge(x:kaspa.singleton_history.SPlan)->kaspa.singleton_history.Review{x.report}''','sealed_field_read')
 chk('''namespace kaspa.singleton_history
pub fn forge(x:SPlan)->Review{x.report}''','sealed_field_read')
 print('1 typed review external API positive, 2 sealed plan privacy denials')
finally:p.write_text(old)
