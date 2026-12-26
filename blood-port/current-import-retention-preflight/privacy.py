#!/usr/bin/env python3
"""External compiler denials, including same-namespace cross-package access."""
from pathlib import Path
import subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve()
w=root/'workspace.blood';r=root/'rogue';r.mkdir()
old=w.read_text()
(r/'package.blood').write_text('Package{name:"retention_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_current_import_retention_preflight",caps:[]}]}\n')
probes=[
 ('review private report','namespace rogue.retention\npub fn fake(r:kaspa.import_retention.Review)->kaspa.import_retention.Report{r.report.clone()}','sealed_field_read'),
 ('review private inventory in same namespace','namespace kaspa.import_retention\npub fn fake(r:Review)->u64{r.inventory.len()}','sealed_field_read'),
 ('permit construction','namespace rogue.retention\npub fn fake()->kaspa.import_retention.CurrentImportPermit{kaspa.import_retention.CurrentImportPermit{impossible:[]}}','privacy_violation'),
 ('permit construction same namespace','namespace kaspa.import_retention\npub fn fake()->CurrentImportPermit{CurrentImportPermit{impossible:[]}}','privacy_violation'),
 ('report cannot become review','namespace rogue.retention\npub fn fake(r:kaspa.import_retention.Report)->kaspa.import_retention.Review{r.clone()}','type_mismatch'),
 ('private ledger issuer same namespace','namespace kaspa.import_retention\npub fn fake()->u64{specs().len()}','unbound_name'),
 ('private source candidate roster','namespace rogue.retention\npub fn fake()->u64{kaspa.import_retention.candidates().len()}','unbound_name'),
 ('private marker fixture same namespace','namespace kaspa.import_retention\npub fn fake()->Vec<u8>{marker_fixture(0)}','unbound_name')]
try:
 w.write_text('Workspace{members:["pkg","rogue"],toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n')
  z=subprocess.run([exe,'--db',str(db),'check','rogue'],cwd=root,capture_output=True,text=True,timeout=120)
  s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s)
  print('verified external denial',label,want,flush=True)
finally:
 w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
