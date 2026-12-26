#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=Path);p.add_argument('--db',required=True,type=Path);p.add_argument('--blood',required=True,type=Path);o=p.parse_args();w=o.workspace;rogue=w/'probe';rogue.mkdir(exist_ok=True);manifest=w/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"p602-join"','"p602-join","probe"'))
(rogue/'package.blood').write_text('Package{name:"kaspa_p602_durable_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_archive_p602_ordinary"},Dep{name:"kaspa_utxo_state"}]}\n')
probes=[('range','pub fn fake()->kaspa.archive_shards.P602Range{kaspa.archive_shards.P602Range{}}','privacy_violation'),('current','pub fn fake()->kaspa.archive_shards.P602Current{kaspa.archive_shards.P602Current{impossible:[]}}','privacy_violation'),('rows','pub fn fake(p:kaspa.archive_p602_ordinary.StateProof)->Vec<kaspa.utxostate.Record>{p.high_rows.clone()}','sealed_field_read'),('seal','pub fn fake(r:Vec<kaspa.utxostate.Record>)->Result<kaspa.archive_shards.Witness,kaspa.archive_shards.Error>{kaspa.archive_shards.seal(5,602,[],[],[],r)}','unbound_name')]
try:
 for name,code,reason in probes:
  (rogue/'probe.blood').write_text('namespace external.forgery\n'+code+'\n');r=subprocess.run([str(o.blood),'--db',str(o.db),'check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr;assert r.returncode!=0 and reason in out,(name,out);print('external privacy refused',name,out.splitlines()[0],flush=True)
finally:manifest.write_text(old)
