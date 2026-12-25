from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]);d=root/'rogue';d.mkdir();w=root/'workspace.blood';w.write_text(w.read_text().replace('],toolchain:',',"rogue"],toolchain:'))
(d/'package.blood').write_text('Package{name:"rogue_archive_pruning_wire_utxo",src:".",caps:[],deps:[Dep{name:"kaspa_archive_pruning_wire_utxo_state"}]}\n')
for k,s in [('snapshot','namespace unrelated.consumer\npub fn forge(r:kaspa.archive_pruning_wire_utxo.Report)->kaspa.archive_pruning_wire_utxo.SnapshotReview{kaspa.archive_pruning_wire_utxo.SnapshotReview{report:r.clone()}}'),('live','namespace kaspa.archive_pruning_wire_utxo\npub fn forge()->NetworkAdoption{NetworkAdoption{pin:[]}}')]:
 (d/'bad.blood').write_text(s);p=subprocess.run(['blood','check','rogue'],cwd=root,capture_output=True,text=True);out=p.stdout+p.stderr
 assert p.returncode and 'privacy_violation: priv struct literal' in out,(k,out)
 print(k+': private struct literal refused')
