#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys
B=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"joint_requirement_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_current_joint_commit_requirement",caps:[]},Dep{name:"kaspa_current_import_retention_preflight",caps:[]}]}\n')
probes=[
 ('diagnostic cannot become import permit','namespace rogue.joint\npub fn fake(r:kaspa.current_joint_requirement.Requirement)->kaspa.import_retention.CurrentImportPermit{r.clone()}','type_mismatch'),
 ('prior opaque retention cannot be forged','namespace rogue.joint\npub fn fake(r:kaspa.import_retention.Report)->kaspa.import_retention.Review{kaspa.import_retention.Review{report:r.clone(),inventory:[]}}','privacy_violation'),
 ('same-namespace receipt resolver private','namespace kaspa.current_joint_requirement\npub fn fake()->Vec<u8>{native_receipt()}','unbound_name'),
 ('same-namespace marker fixture private','namespace kaspa.current_joint_requirement\npub fn fake()->Vec<u8>{marker_fixture(1)}','unbound_name'),
 ('no current writer','namespace rogue.joint\npub fn fake(r:kaspa.current_joint_requirement.Requirement)->bool{kaspa.current_joint_requirement.commit_current_joint(r)}','unbound_name')]
try:
 w.write_text('Workspace{members:["retention","coordinator","rogue"],toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n')
  z=subprocess.run([B,'--db',str(db),'check','rogue'],cwd=root,capture_output=True,text=True,timeout=120);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s)
  print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
