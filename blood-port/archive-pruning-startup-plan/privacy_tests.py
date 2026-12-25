"""Separate consumer cannot fabricate startup plan or network capability."""
from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]);rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';s=w.read_text();w.write_text(s.replace('"startup"]','"startup","rogue"]'))
(rogue/'package.blood').write_text('Package{name:"rogue_pruning_startup",src:".",caps:[],deps:[Dep{name:"kaspa_archive_pruning_startup_plan"},Dep{name:"kaspa_utxo_commitment"}]}\n')
attacks=[('plan','namespace unrelated.consumer\npub fn forge(c:kaspa.utxocommitment.Committed)->kaspa.archive_pruning_startup.Plan{kaspa.archive_pruning_startup.Plan{source:[],point:0,id:[],root:[],seq:[],snapshot_pin:[],local_window_pin:[],point_daa:0,point_pmt:0,point_bits:0,dda:0,pmt:0,history:[],segment:[],rows:[],state:c.clone(),wire:[],pin:[]}}\n'),('network','namespace unrelated.consumer\npub fn forge()->kaspa.archive_pruning_startup.NetworkStartup{kaspa.archive_pruning_startup.NetworkStartup{pin:[]}}\n'),('same_namespace','namespace kaspa.archive_pruning_startup\npub fn forge()->NetworkStartup{NetworkStartup{pin:[]}}\n')]
for name,src in attacks:
 (rogue/'forge.blood').write_text(src);p=subprocess.run(['blood','check'],cwd=root,capture_output=True,text=True);out=p.stdout+p.stderr
 assert p.returncode and 'privacy_violation: priv struct literal' in out,(name,out)
 print(name+': private struct literal correctly denied')
