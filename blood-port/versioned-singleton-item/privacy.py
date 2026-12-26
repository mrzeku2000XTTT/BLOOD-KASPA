#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys
B=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"singleton_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_versioned_singleton_item",caps:[]}]}\n')
probes=[
 ('opaque item layout','namespace rogue.item\npub fn fake()->kaspa.singleton_item.ItemLayout{kaspa.singleton_item.ItemLayout{live:[],legacy:.None}}','privacy_violation'),
 ('opaque original action plan same namespace','namespace kaspa.singleton_item\npub fn fake(r:Report)->Plan{Plan{report:r.clone()}}','privacy_violation'),
 ('private lookup helper','namespace kaspa.singleton_item\npub fn fake(l:ItemLayout,s:Snapshot)->bool{lookup(l,s) is .Ok}','unbound_name'),
 ('test simulation cannot be invoked externally','namespace kaspa.singleton_item\npub fn fake(p:Plan,s:Snapshot)->bool{simulate(p,s,0).outcome=="ok:-"}','unbound_name')]
try:
 w.write_text('Workspace{members:["pkg","rogue"],toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n')
  z=subprocess.run([B,'--db',str(db),'check','rogue'],cwd=root,capture_output=True,text=True,timeout=120);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
