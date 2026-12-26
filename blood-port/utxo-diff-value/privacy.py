#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys
B=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"diff_value_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_utxo_diff_value",caps:[]},Dep{name:"kaspa_utxo_value_codec",caps:[]}]}\n')
probes=[
 ('private embedded entry cursor','namespace kaspa.utxo_diff_value\npub fn fake(mut at:u64)->bool{entry([],mut at,.Legacy) is .Ok}','unbound_name'),
 ('private side parser cannot bypass outer framing','namespace rogue.diff\npub fn fake(mut at:u64)->bool{kaspa.utxo_diff_value.parse_side([],mut at,.Legacy) is .Ok}','unbound_name'),
 ('private preexisting entry raw field cursor','namespace kaspa.utxovalue\npub fn fake()->u64{read_le([],0,8)}','unbound_name')]
try:
 w.write_text('Workspace{members:["value","diff","rogue"],toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n')
  z=subprocess.run([B,'--db',str(db),'check','rogue'],cwd=root,capture_output=True,text=True,timeout=120);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
