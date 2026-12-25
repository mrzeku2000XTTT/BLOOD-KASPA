"""Check separate consumer cannot construct archived body authority or snapshot/import token."""
from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1]);rogue=root/'rogue';rogue.mkdir();w=root/'workspace.blood';s=w.read_text();w.write_text(s.replace('"review"]','"review","rogue"]'))
(rogue/'package.blood').write_text('Package{name:"untrusted_body_consumer",src:".",caps:[],deps:[Dep{name:"kaspa_archive_pruning_body_authority"},Dep{name:"kaspa_archive_pruning_finality_authority"},Dep{name:"kaspa_genesis_coinbase_archive_extended"},Dep{name:"kaspa_archive_history_bridge"},Dep{name:"kaspa_utxo_commitment"}]}\n')
attacks=[('authority','namespace unrelated.consumer\npub fn forge(h:kaspa.archive_pruning.Authority,p:kaspa.genesis_coinbase_archive.Prefix,b:kaspa.archive_history.History)->kaspa.archive_pruning_body.Authority{kaspa.archive_pruning_body.Authority{headers:h.clone(),prefix:p.clone(),body:b.clone()}}\n'),('snapshot','namespace unrelated.consumer\npub fn forge(c:kaspa.utxocommitment.Committed)->kaspa.archive_pruning_body.Snapshot{kaspa.archive_pruning_body.Snapshot{source:[],point:0,sink:0,id:[],root:[],sequence:[],rows:[],committed:c.clone(),digest:[],checked_segment:[]}}\n'),('same_namespace_network','namespace kaspa.archive_pruning_body\npub fn forge()->NetworkAdoption{NetworkAdoption{source:[]}}\n')]
for name,src in attacks:
 (rogue/'forge.blood').write_text(src);p=subprocess.run(['blood','check'],cwd=root,capture_output=True,text=True);out=p.stdout+p.stderr
 assert p.returncode and 'privacy_violation: priv struct literal' in out,(name,out)
 print(name+': private struct literal correctly refused')
