#!/usr/bin/env python3
"""External callers cannot forge a complete state or bypass private join."""
from pathlib import Path
import os,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve()
w=root/'workspace.blood';old=w.read_text();rogue=root/'virtual-rogue';rogue.mkdir()
(rogue/'package.blood').write_text('Package{name:"virtual_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_history_bridge"},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
probes=[
 ('sealed history','pub fn fake(c:kaspa.archive_complete.Complete)->kaspa.archive_history.History{c.history.clone()}','sealed_field_read: history'),
 ('private virtual join','pub fn fake(c:kaspa.archive_complete.Complete,r:kaspa.scalable_proof.RangeDepthReview)->Result<str,kaspa.archive_complete.Error>{kaspa.archive_complete.archive_virtual_join(c,r)}','unbound_name: kaspa.archive_complete.archive_virtual_join'),
 ('complete constructor','pub fn fake(r:kaspa.archive_shards.IbdRange,h:kaspa.archive_history.History,t:kaspa.archive_complete.Report)->kaspa.archive_complete.Complete{kaspa.archive_complete.Complete{range:r,history:h,report:t}}','privacy_violation'),
 ('depth current constructor','pub fn fake()->kaspa.scalable_proof.CurrentDepthAuthority{kaspa.scalable_proof.CurrentDepthAuthority{impossible:[]}}','privacy_violation'),
]
try:
 w.write_text(old.replace('"smt-wire"]','"smt-wire","virtual-rogue"]'))
 assert old!=w.read_text()
 for kind,fn,msg in probes:
  (rogue/'probe.blood').write_text('namespace virtual.external\n'+fn+'\n')
  z=subprocess.run([exe,'--db',str(db),'check','virtual-rogue'],cwd=root,env=os.environ.copy(),capture_output=True,text=True)
  out=z.stdout+z.stderr
  print(kind,out,flush=True);assert z.returncode!=0 and msg in out,(kind,out)
finally:
 w.write_text(old)
 for p in rogue.iterdir():p.unlink()
 rogue.rmdir()
print('verified',len(probes),'external privacy refusals')
