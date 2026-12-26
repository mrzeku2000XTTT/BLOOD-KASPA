#!/usr/bin/env python3
"""Outside callers cannot forge sealed range/authority or call write-side helper."""
from pathlib import Path
import os,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve()
w=root/'workspace.blood';old=w.read_text();rogue=root/'range-rogue';rogue.mkdir()
(rogue/'package.blood').write_text('Package{name:"range_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_scalable_pruning_proof_context"},Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_bundle_durable",caps:[.Fs]},Dep{name:"kaspa_archive_complete_ibd"}]}\n')
# Exact package name in prior staged manifest will be used below.
probes=[
 ('range literal','pub fn fake(r:kaspa.scalable_proof.RangeDepthReport,h:kaspa.scalable_proof.DepthHistory)->kaspa.scalable_proof.RangeDepthReview{kaspa.scalable_proof.RangeDepthReview{report:r,history:h,order:[]}}','privacy_violation'),
 ('current token','pub fn fake()->kaspa.scalable_proof.CurrentDepthAuthority{kaspa.scalable_proof.CurrentDepthAuthority{impossible:[]}}','privacy_violation'),
 ('sealed range field','pub fn fake(r:kaspa.scalable_proof.RangeDepthReview)->Vec<u64>{r.order.clone()}','sealed_field_read'),
 ('private gate','pub fn fake(c:kaspa.archive_complete.Complete,w:kaspa.archive_complete.Whole,v:kaspa.archive_bundle_durable.View,r:kaspa.archive_complete_ibd.Review,s:[u8])->Result<str,kaspa.archive_complete.Error>{kaspa.archive_complete.depth_live_join(c,w,v,r,s)}','unbound_name: kaspa.archive_complete.depth_live_join'),
]
try:
 w.write_text(old.replace('"live-client"]','"live-client","range-rogue"]'))
 assert old!=w.read_text()
 for kind,fn,msg in probes:
  (rogue/'probe.blood').write_text('namespace range.external\n'+fn+'\n')
  z=subprocess.run([exe,'--db',str(db),'check','range-rogue'],cwd=root,env=os.environ.copy(),capture_output=True,text=True)
  out=z.stdout+z.stderr
  print(kind,out,flush=True);assert z.returncode!=0 and msg in out,(kind,out)
finally:
 w.write_text(old)
 for p in rogue.iterdir():p.unlink()
 rogue.rmdir()
print('verified',len(probes),'external privacy refusals')
