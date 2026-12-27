#!/usr/bin/env python3
from pathlib import Path
import sys,subprocess
B,S,D=(Path(x).resolve()for x in sys.argv[1:]);p=S/'workspace.blood';old=p.read_text();q=S/'external-index';q.mkdir()
(q/'package.blood').write_text('Package{name:"compact_index_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_compact_header_index",caps:[.Fs,.Env,.Stdio]}]}\n')
p.write_text(old.replace('],toolchain:',',"external-index"],toolchain:'))
def chk(src,good):
 (q/'probe.blood').write_text(src+'\n');r=subprocess.run([B,'--db',D,'check',q.name],cwd=S,capture_output=True,text=True,timeout=60);t=r.stdout+r.stderr
 assert (r.returncode==0)==good,t
 if not good:assert any(k in t.lower()for k in ('private','sealed','unbound_name','unknown','unresolved')),t
try:
 chk('''namespace outside.compact
pub fn read(dir:str,active:[u8],rev:u64,g:[u8],id:[u8])->Result<kaspa.compact_header_index.View,kaspa.compact_header_index.Error> needs {std.sys.Fs}{kaspa.compact_header_index.lookup(dir,active,rev,g,id)}''',True)
 chk('''namespace outside.compact
pub fn forge(x:kaspa.compact_header_index.Plan)->kaspa.compact_header_index.Report{x.report}''',False)
 chk('''namespace kaspa.compact_header_index
pub fn forge(x:Plan)->Report{x.report}''',False)
 print('1 external compact lookup API, 2 sealed plan refusals')
finally:p.write_text(old)
