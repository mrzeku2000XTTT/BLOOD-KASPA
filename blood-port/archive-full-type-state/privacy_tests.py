from pathlib import Path
import subprocess,sys
H=Path(__file__).resolve().parent;root=Path(sys.argv[1]);d=root/'rogue';d.mkdir()
w=root/'workspace.blood';w.write_text(w.read_text().replace('],toolchain:',',"rogue"],toolchain:'))
(d/'package.blood').write_text('Package{name:"rogue_full_evidence",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_full_type_state",caps:[.Fs]},Dep{name:"kaspa_archive_continuous_pruning_full"},Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]}]}\n')
probes=[
 ('evidence','namespace unrelated.consumer\npub fn forge(r:kaspa.full_archive_evidence.Report)->kaspa.full_archive_evidence.Evidence{kaspa.full_archive_evidence.Evidence{report:r.clone(),wire:[]}}'),
 ('transition','namespace unrelated.consumer\npub fn forge(r:kaspa.full_archive_evidence.TransitionReport)->kaspa.full_archive_evidence.Transition{kaspa.full_archive_evidence.Transition{report:r.clone()}}'),
 ('live','namespace kaspa.full_archive_evidence\npub fn forge()->LiveAuthority{LiveAuthority{pin:[]}}'),
 ('storage_witness',(H.parent/'archive-full-durable-storage/privacy-probe.blood.external').read_text())]
for name,s in probes:
 (d/'forge.blood').write_text(s)
 p=subprocess.run(['blood','check','rogue'],cwd=root,capture_output=True,text=True)
 out=p.stdout+p.stderr
 assert p.returncode and 'privacy_violation: priv struct literal' in out,(name,out)
 print(name+': opaque struct literal correctly refused')
