#!/usr/bin/env python3
"""External seal checks for actual proof-bound offline query views."""
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'offline-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"offline_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_archive_smt_complete"}]}\n')
probes=[('sealed outer reader','namespace rogue.reader\npub fn forge(v:kaspa.archive_complete.OfflineJointReader)->kaspa.archive_shards.JointOfflineReader{v.reader.clone()}','sealed_field_read'),('sealed inner reader','namespace rogue.reader\npub fn forge(v:kaspa.archive_shards.JointOfflineReader)->kaspa.archive_shards.JointArchiveView{v.view.clone()}','sealed_field_read'),('sealed inner reader constructor','namespace rogue.reader\npub fn forge(v:kaspa.archive_shards.JointOfflineReader)->kaspa.archive_shards.JointOfflineReader{kaspa.archive_shards.JointOfflineReader{prefix:"x",active:[],view:v.view,status:v.status}}','privacy_violation'),('private offline SMT replay helper','namespace rogue.reader\npub fn forge()->bool{kaspa.archive_complete.replay_smt_capture([],[],[],[],[]) is .Ok}','unbound_name'),('same namespace private replay helper','namespace kaspa.archive_complete\npub fn forge()->bool{replay_smt_capture([],[],[],[],[]) is .Ok}','unbound_name'),('same namespace sealed inner view','namespace kaspa.archive_shards\npub fn forge(v:JointOfflineReader)->JointArchiveView{v.view.clone()}','sealed_field_read')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
