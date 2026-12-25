"""Separate package cannot mint persisted archive view or live startup."""
from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]);rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';s=w.read_text();w.write_text(s.replace('"lifecycle"]','"lifecycle","rogue"]'))
(rogue/'package.blood').write_text('Package{name:"rogue_lifecycle",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_pruning_checkpoint_lifecycle",caps:[.Fs]},Dep{name:"kaspa_utxo_persistence",caps:[.Fs]},Dep{name:"kaspa_archive_pruning_startup_plan"},Dep{name:"kaspa_pruning_utxo_import",caps:[.Fs]}]}\n')
attacks=[('prepared','namespace unrelated.consumer\npub fn forge(p:kaspa.archive_pruning_startup.Plan,v:kaspa.pruningimport.Verified,s:kaspa.persist.Snapshot)->kaspa.archive_pruning_lifecycle.Prepared{kaspa.archive_pruning_lifecycle.Prepared{plan:p.clone(),importer:v.clone(),rows:[],image:s.clone(),marker:[]}}\n'),('archived','namespace unrelated.consumer\npub fn forge(p:kaspa.archive_pruning_lifecycle.Prepared,s:kaspa.persist.Snapshot)->kaspa.archive_pruning_lifecycle.Archived{kaspa.archive_pruning_lifecycle.Archived{prepared:p.clone(),reopened:s.clone()}}\n'),('live_same_namespace','namespace kaspa.archive_pruning_lifecycle\npub fn forge()->LiveStartup{LiveStartup{pin:[]}}\n')]
for name,src in attacks:
 (rogue/'forge.blood').write_text(src);p=subprocess.run(['blood','check'],cwd=root,capture_output=True,text=True);out=p.stdout+p.stderr
 assert p.returncode and 'privacy_violation: priv struct literal' in out,(name,out)
 print(name+': private struct literal correctly refused')
