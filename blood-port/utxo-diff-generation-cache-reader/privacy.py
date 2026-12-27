#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys
B,S,D=(Path(x).resolve()for x in sys.argv[1:]);p=S/'workspace.blood';old=p.read_text();q=S/'external-cache';q.mkdir()
(q/'package.blood').write_text('Package{name:"cache_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_diff_journal",caps:[.Fs,.Env,.Stdio]}]}\n')
p.write_text(old.replace('],toolchain:',',"external-cache"],toolchain:'))
def test(src,reason=None):
 (q/'probe.blood').write_text(src+'\n');r=subprocess.run([B,'--db',D,'check',q.name],cwd=S,capture_output=True,text=True,timeout=60);t=r.stdout+r.stderr
 assert (r.returncode==0 if reason is None else r.returncode!=0 and reason in t),t
try:
 test('''namespace outside.cache
pub fn open(dir:str,pin:[u8])->Result<kaspa.diff_journal.CacheReader,kaspa.diff_journal.CacheError> needs {std.sys.Fs}{kaspa.diff_journal.cache_open(dir,pin,2)}''')
 test('''namespace outside.cache
pub fn forge(r:kaspa.diff_journal.CacheReader)->Vec<u8>{r.generation}''','sealed_field_read')
 test('''namespace kaspa.diff_journal
pub fn forge(r:CacheReader)->Vec<u8>{r.generation}''','sealed_field_read')
 print('1 external typed API compiled; 2 external/private field denials')
finally:p.write_text(old)
