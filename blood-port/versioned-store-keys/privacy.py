#!/usr/bin/env python3
"""External package cannot forge bounded opaque key/layout objects."""
from pathlib import Path
import subprocess,sys
B=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"versioned_keys_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_versioned_store_keys",caps:[]}]}\n')
probes=[
 ('opaque prefix metadata','namespace rogue.keys\npub fn fake()->kaspa.versioned_keys.DbKey{kaspa.versioned_keys.DbKey{raw:[],path_len:999}}','privacy_violation'),
 ('opaque layout same namespace','namespace kaspa.versioned_keys\npub fn fake()->Layout{Layout{prefix:[],width:0,suffix:.None}}','privacy_violation'),
 ('private physical row classifier same namespace','namespace kaspa.versioned_keys\npub fn fake(a:Layout)->bool{physical_matches(a,[],[]) is .Ok}','unbound_name'),
 ('private key raw field','namespace rogue.keys\npub fn fake(a:kaspa.versioned_keys.DbKey)->Vec<u8>{a.raw.clone()}','sealed_field_read')]
try:
 w.write_text('Workspace{members:["pkg","rogue"],toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n')
  z=subprocess.run([B,'--db',str(db),'check','rogue'],cwd=root,capture_output=True,text=True,timeout=120);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s)
  print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
