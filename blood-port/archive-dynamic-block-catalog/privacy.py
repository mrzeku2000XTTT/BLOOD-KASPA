#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'metadata-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"metadata_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]}]}\n')
probes=[
 ('sealed metadata plan','namespace rogue.meta\npub fn forge(p:kaspa.dynamic_store.MetaPlan)->Vec<u8>{p.bytes.clone()}','sealed_field_read'),
 ('same namespace sealed metadata plan','namespace kaspa.dynamic_store\npub fn forge(p:MetaPlan)->Vec<u8>{p.bytes.clone()}','sealed_field_read'),
 ('sealed metadata view','namespace rogue.meta\npub fn forge(v:kaspa.dynamic_store.MetaView)->kaspa.dynamic_store.MetaPlan{v.plan.clone()}','sealed_field_read'),
 ('private arbitrary history builder','namespace rogue.meta\npub fn forge(p:kaspa.dynamic_store.MetaPlan)->bool{kaspa.dynamic_store.meta_build(p.evidence,p.reader,[],true) is .Ok}','unbound_name'),
 ('candidate-only not a cold proof','namespace rogue.meta\npub fn forge(x:kaspa.archive_dynamic.RecordedOnlyMetadata)->kaspa.archive_dynamic.ColdEvidence{x.clone()}','type_mismatch'),
 ('private cache write helper','namespace rogue.meta\npub fn forge()->bool needs {std.sys.Fs}{kaspa.dynamic_store.meta_write("x",[]) is .Ok}','unbound_name'),
 ('same namespace raw cache write helper','namespace kaspa.dynamic_store\npub fn forge()->bool needs {std.sys.Fs}{meta_write("x",[]) is .Ok}','unbound_name'),
 ('actual joint publication absent','namespace rogue.meta\npub fn forge(j:kaspa.dynamic_store.ColdJointMilestones)->bool needs {std.sys.Fs}{kaspa.dynamic_store.joint_commit("x",j,1) is .Ok}','unbound_name'),
 ('current authority impossible','namespace rogue.meta\npub fn forge()->kaspa.dynamic_store.JointCurrent{kaspa.dynamic_store.JointCurrent{impossible:[]}}','privacy_violation')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
