#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=Path);p.add_argument('--db',required=True,type=Path);p.add_argument('--blood',required=True,type=Path);o=p.parse_args();w=o.workspace;rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';old=manifest.read_text();manifest.write_text(old.replace('"dynamic-receiver"','"dynamic-receiver","probe"'))
caps='[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]';(rogue/'package.blood').write_text('Package{name:"kaspa_dynamic_rpc_probe",src:".",caps:'+caps+',deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:'+caps+'},Dep{name:"kaspa_archive_history_bridge"},Dep{name:"kaspa_archive_ordinary_replay_later"},Dep{name:"kaspa_peer_block_body_transport"}]}\n')
probes=[
 ('forged_lane_history','pub fn fake()->kaspa.archive_history.History{kaspa.archive_history.History{lanes:[]}}'),
 ('forged_sequence_receipts','pub fn fake()->kaspa.archive_ordinary_later.Proof{kaspa.archive_ordinary_later.Proof{receipts:[]}}'),
 ('private_lane_table','pub fn fake()->kaspa.archive_dynamic.LaneTable{kaspa.archive_dynamic.LaneTable{rows:[]}}'),
 ('private_lane_rpc','pub fn fake(v:kaspa.archive_dynamic.QView,r:kaspa.archive_dynamic.QReq,t:kaspa.archive_dynamic.LaneTable)->bool{kaspa.archive_dynamic.lane_rpc(v,r,t).is_ok()}')
]
try:
 for name,code in probes:
  (rogue/'probe.blood').write_text('namespace external.forgery\n'+code+'\n');r=subprocess.run([str(o.blood),'--db',str(o.db),'check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr;assert r.returncode!=0 and ('unbound_name' in out or 'privacy_violation' in out or 'private' in out),(name,out);print('external privacy refused',name,out.splitlines()[0],flush=True)
finally:manifest.write_text(old)
