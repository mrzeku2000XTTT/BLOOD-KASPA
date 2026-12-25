"""Separate package cannot fabricate continuous archive snapshot/network authority."""
from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]);rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';s=w.read_text();w.write_text(s.replace('"continuous"]','"continuous","rogue"]'))
(rogue/'package.blood').write_text('Package{name:"rogue_continuous",src:".",caps:[],deps:[Dep{name:"kaspa_archive_continuous_pruning_scalable"},Dep{name:"kaspa_archive_ordinary_replay_later"}]}\n')
attacks=[('proof','namespace unrelated.consumer\npub fn forge(p:kaspa.archive_ordinary_later.Proof,c:kaspa.scalable_context.Archive)->kaspa.archive_scalable.Proof{kaspa.archive_scalable.Proof{source:[],prior:p.clone(),context:c.clone(),frames:[],bounds:[],retained:[],peak_states:0,peak_branches:0}}\n'),('snapshot','namespace unrelated.consumer\npub fn forge()->kaspa.archive_scalable.Snapshot{kaspa.archive_scalable.Snapshot{source:[],point:402,id:[],root:[],seq:[],rows:[],digest:[],segment:[],history:[]}}\n'),('same_namespace_network','namespace kaspa.archive_scalable\npub fn forge()->NetworkAdoption{NetworkAdoption{source:[]}}\n')]
for name,src in attacks:
 (rogue/'forge.blood').write_text(src);p=subprocess.run(['blood','check'],cwd=root,capture_output=True,text=True);out=p.stdout+p.stderr
 assert p.returncode and 'privacy_violation: priv struct literal' in out,(name,out)
 print(name+': private struct literal correctly refused')
