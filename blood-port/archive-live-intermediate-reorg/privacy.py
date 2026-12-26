#!/usr/bin/env python3
"""Outside package cannot mint milestone plan/current or expose archived Proof."""
import os,subprocess,sys
from pathlib import Path
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve()
w=root/'workspace.blood';old=w.read_text();rogue=root/'reorg-rogue';rogue.mkdir()
(rogue/'package.blood').write_text('Package{name:"reorg_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_archive_ibd_proof_backed_replay"},Dep{name:"kaspa_utxo_state"}]}\n')
probes=[
 ('milestone constructor','pub fn fake()->kaspa.archive_shards.VirtualMilestones{kaspa.archive_shards.VirtualMilestones{witnesses:[],plans:[],checkpoint_pins:[],paths:[],receipt:[]}}','privacy_violation'),
 ('new current token','pub fn fake()->kaspa.archive_shards.VirtualMilestoneCurrent{kaspa.archive_shards.VirtualMilestoneCurrent{impossible:[]}}','privacy_violation'),
 ('sealed actual proof','pub fn fake(c:kaspa.archive_complete.Complete)->kaspa.archive_ibd_gate.Proof{c.body.clone()}','sealed_field_read: body'),
 ('private general witness mint','pub fn fake(id:Vec<u8>,root:Vec<u8>,seq:Vec<u8>,rows:[kaspa.utxostate.Record])->Result<kaspa.archive_shards.Witness,kaspa.archive_shards.Error>{kaspa.archive_shards.seal(4,256,id,root,seq,rows)}','unbound_name: kaspa.archive_shards.seal'),
]
try:
 w.write_text(old.replace('"smt-wire"]','"smt-wire","reorg-rogue"]'));assert old!=w.read_text()
 for kind,code,msg in probes:
  (rogue/'probe.blood').write_text('namespace reorg.external\n'+code+'\n')
  z=subprocess.run([exe,'--db',str(db),'check','reorg-rogue'],cwd=root,env=os.environ.copy(),capture_output=True,text=True)
  out=z.stdout+z.stderr;print(kind,out,flush=True);assert z.returncode!=0 and msg in out,(kind,out)
finally:
 w.write_text(old)
 for p in rogue.iterdir():p.unlink()
 rogue.rmdir()
print('verified',len(probes),'external privacy refusals')
