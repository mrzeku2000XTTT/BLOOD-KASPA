#!/usr/bin/env python3
"""Actual external compiler checks: opaque endpoint pair must not be fabricated."""
from pathlib import Path
import json,sys,subprocess
B,W,D=(Path(x).resolve()for x in sys.argv[1:4])
old=(W/'workspace.blood').read_text()
z=W/'reconcile-external';z.mkdir()
(z/'package.blood').write_text('Package{name:"reconcile_external",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]}]}\n')
p=W/'workspace.blood';p.write_text(old.replace('],toolchain:',',"reconcile-external"],toolchain:'))
def check(src,expected=None):
 (z/'probe.blood').write_text(src+'\n')
 q=subprocess.run([B,'--db',D,'check',z.name],cwd=W,capture_output=True,text=True,timeout=180);result=q.stdout+q.stderr
 assert (q.returncode==0 if expected is None else q.returncode!=0 and expected in result),result
try:
 check('''namespace outside.reconcile
pub fn read(old:kaspa.archive_indexed_disk.ChainReader,new:kaspa.archive_indexed_disk.ChainReader,from:[u8],to:[u8])->Result<kaspa.archive_indexed_disk.ChainDeltaPage,kaspa.archive_indexed_disk.Error> needs {std.sys.Fs}{
 let d=kaspa.archive_indexed_disk.chain_reconcile(old,new,from,to)?
 kaspa.archive_indexed_disk.chain_reconcile_page(d,from,to,true,0,5)
}''')
 for ns,src,want in [
 ('outside.reconcile','pub fn forge(d:kaspa.archive_indexed_disk.ChainDelta)->kaspa.archive_indexed_disk.ChainReader{d.old}','sealed_field_read'),
 ('kaspa.archive_indexed_disk','pub fn forge(d:ChainDelta)->ChainReader{d.active}','sealed_field_read'),
 ('outside.reconcile','pub fn forge(d:kaspa.archive_indexed_disk.ChainDelta)->kaspa.archive_indexed_disk.ChainDelta{kaspa.archive_indexed_disk.ChainDelta{old:d.old,active:d.active,common:d.common}}','privacy_violation')]:
  check('namespace '+ns+'\n'+src,want)
 print('1 positive typed external API, 3 compiler denials')
finally:p.write_text(old)
