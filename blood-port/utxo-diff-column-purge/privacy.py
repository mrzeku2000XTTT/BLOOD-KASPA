#!/usr/bin/env python3
from pathlib import Path
import sys,subprocess
B,S,D=(Path(x).resolve()for x in sys.argv[1:])
p=S/'workspace.blood';old=p.read_text();q=S/'external-column';q.mkdir(exist_ok=True)
(q/'package.blood').write_text('Package{name:"range_external",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_diff_journal",caps:[.Fs,.Env,.Stdio]}]}\n')
p.write_text(old.replace('],toolchain:',',"external-column"],toolchain:'))
def check(src,why=None):
 (q/'probe.blood').write_text(src+'\n')
 r=subprocess.run([B,'--db',D,'check',q.name],cwd=S,capture_output=True,text=True,timeout=60)
 t=r.stdout+r.stderr;assert (r.returncode==0 if why is None else r.returncode!=0 and why in t),t
try:
 check('''namespace client.column
pub fn plan(dir:str,pin:[u8])->Result<kaspa.diff_journal.ColumnReport,kaspa.diff_journal.Error> needs {std.sys.Fs}{kaspa.diff_journal.column_plan_disk(dir,pin)}''')
 check('''namespace client.column
pub fn forge(p:kaspa.diff_journal.ColumnPlan)->kaspa.diff_journal.ColumnReport{p.report}''','sealed_field_read')
 check('''namespace kaspa.diff_journal
pub fn forge(p:ColumnPlan)->ColumnReport{p.report}''','sealed_field_read')
 print('1 positive external typed API; 2 private field compiler denials')
finally:p.write_text(old)
