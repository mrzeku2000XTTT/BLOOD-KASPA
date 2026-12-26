#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys
B=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"diff_batch_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_utxo_diff_versioned_batch",caps:[]}]}\n')
probes=[
 ('opaque Image cannot be forged','namespace rogue.batch\npub fn fake()->kaspa.diff_versioned_batch.Image{kaspa.diff_versioned_batch.Image{revision:0,content:[],generation:[],rows:[]}}','privacy_violation'),
 ('opaque Plan same namespace cannot be forged','namespace kaspa.diff_versioned_batch\npub fn fake(r:Report)->Plan{Plan{report:r.clone()}}','privacy_violation'),
 ('private arbitrary operation simulation','namespace kaspa.diff_versioned_batch\npub fn fake(o:Op)->bool{apply_op([],o) is .Ok}','unbound_name'),
 ('private generation pin issuer helper','namespace rogue.batch\npub fn fake()->Vec<u8>{kaspa.diff_versioned_batch.generation(0,[])}','unbound_name')]
try:
 w.write_text('Workspace{members:["entry","value","keys","batch","rogue"],toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n')
  z=subprocess.run([B,'--db',str(db),'check','rogue'],cwd=root,capture_output=True,text=True,timeout=120);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
