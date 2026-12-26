from pathlib import Path
import subprocess
def check(root,B):
 d=root/'chain-rogue';d.mkdir()
 w=root/'workspace.blood';w.write_text(w.read_text().replace('],toolchain:',',"chain-rogue"],toolchain:'))
 (d/'package.blood').write_text('Package{name:"chain_rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]}]}\n')
 probes=[
 ('witness','namespace outsider\npub fn forge(x:kaspa.archive_indexed_disk.FullWitness)->kaspa.archive_indexed_disk.ChainWitness{kaspa.archive_indexed_disk.ChainWitness{state:x.clone(),chain:[],groups:[],path_hash:[]}}','privacy_violation'),
 ('activation helper','namespace outsider\npub fn forge(p:kaspa.archive_indexed_disk.ChainPlan)->Result<kaspa.archive_indexed_disk.ChainActive,kaspa.archive_indexed_disk.Error> needs {std.sys.Fs}{kaspa.archive_indexed_disk.chain_activate("",p)}','unbound_name'),
 ('plan fields','namespace outsider\npub fn forge(p:kaspa.archive_indexed_disk.ChainPlan)->Vec<u8>{p.bytes.clone()}','sealed_field_read'),
 ('same namespace fields','namespace kaspa.archive_indexed_disk\npub fn forge(p:ChainActive)->Vec<u8>{p.bytes.clone()}','sealed_field_read')]
 for name,s,want in probes:
  (d/'probe.blood').write_text(s)
  p=subprocess.run([B,'check','chain-rogue'],cwd=root,capture_output=True,text=True)
  o=p.stdout+p.stderr
  assert p.returncode and want in o,(name,o)
  print(name+': '+want+' correctly refused')
