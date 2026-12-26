#!/usr/bin/env python3
"""No raw joint writer, sealed plan/view/current issuer across packages."""
from pathlib import Path
import os,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'joint-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"joint_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_archive_ibd_proof_backed_replay"}]}\n')
probes=[('sealed joint route','namespace rogue.joint\npub fn forge(v:kaspa.archive_shards.JointMilestones)->kaspa.archive_shards.JointMilestones{kaspa.archive_shards.JointMilestones{base:v.base,chains:[],groups:[],joint:[]}}','privacy_violation'),
('sealed joint pointer plan field','namespace rogue.joint\npub fn forge(v:kaspa.archive_shards.JointMilestones)->u64{v.joint.len()}','sealed_field_read'),
('sealed archive view','namespace rogue.joint\npub fn forge(v:kaspa.archive_shards.JointArchiveView)->u64{v.pages.len()}','sealed_field_read'),
('current token private constructor','namespace rogue.joint\npub fn forge()->kaspa.archive_shards.JointCurrent{kaspa.archive_shards.JointCurrent{impossible:[]}}','privacy_violation'),
('qualified raw publication private','namespace rogue.joint\npub fn forge(v:kaspa.archive_shards.JointMilestones)->bool needs {std.sys.Fs}{kaspa.archive_shards.joint_publish("x",v,0,.None) is .Ok}','unbound_name'),
('same namespace publication private','namespace kaspa.archive_shards\npub fn forge(v:JointMilestones)->bool needs {std.sys.Fs}{joint_publish("x",v,0,.None) is .Ok}','unbound_name'),
('same namespace joint route sealed','namespace kaspa.archive_shards\npub fn forge(v:JointMilestones)->u64{v.joint.len()}','sealed_field_read')]
try:
 w.write_text(old.replace('"smt-wire"]','"smt-wire","joint-rogue"]'));assert old!=w.read_text()
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,env=os.environ.copy(),capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external privacy refusal',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
