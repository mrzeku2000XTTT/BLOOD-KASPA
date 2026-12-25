from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]);d=root/'rogue';d.mkdir();w=root/'workspace.blood';w.write_text(w.read_text().replace('],toolchain:',',"rogue"],toolchain:'))
(d/'package.blood').write_text('Package{name:"rogue_archive_pruning_wire_history",src:".",caps:[],deps:[Dep{name:"kaspa_archive_pruning_wire_history"},Dep{name:"kaspa_archive_proof_wire_observers"}]}\n')
for kind,src in [('review','namespace unrelated.consumer\npub fn forge(r:kaspa.archive_pruning_wire_history.Report,w:kaspa.archive_pruningwire.ProofReview)->kaspa.archive_pruning_wire_history.HistoricalReview{kaspa.archive_pruning_wire_history.HistoricalReview{report:r.clone(),wire:w.clone()}}'),('live','namespace kaspa.archive_pruning_wire_history\npub fn forge()->NetworkAdoption{NetworkAdoption{pin:[]}}')]:
 (d/'bad.blood').write_text(src);p=subprocess.run(['blood','check','rogue'],cwd=root,capture_output=True,text=True);out=p.stdout+p.stderr
 assert p.returncode and 'privacy_violation: priv struct literal' in out,(kind,out)
 print(kind+': private struct literal refused')
