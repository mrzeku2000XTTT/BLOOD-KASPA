#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'virtual-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"virtual_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]}]}\n')
probes=[
 ('sealed store proof','namespace rogue.virtual\npub fn forge(s:kaspa.dynamic_store.VirtualStore)->kaspa.archive_dynamic.ColdEvidence{s.evidence.clone()}','sealed_field_read'),
 ('same namespace sealed joint plan','namespace kaspa.dynamic_store\npub fn forge(s:VirtualStore)->ColdJointMilestones{s.plan.clone()}','sealed_field_read'),
 ('private pending reader binder','namespace kaspa.dynamic_store\npub fn forge()->bool{cold_open_bound("x",[],[],[]) is .Ok}','unbound_name'),
 ('private staged publication helper','namespace rogue.virtual\npub fn forge(s:kaspa.dynamic_store.VirtualStore)->bool needs {std.sys.Fs}{kaspa.dynamic_store.vc_stage_full(s,0,[]) is .Ok}','unbound_name'),
 ('private physical pointer','namespace kaspa.dynamic_store\npub fn forge()->bool needs {std.sys.Fs}{vc_pointer("x") is .Ok}','unbound_name'),
 ('candidate prefix not scoped store','namespace rogue.virtual\npub fn forge(c:kaspa.archive_dynamic.CandidatePrefix)->kaspa.dynamic_store.VirtualStore{c.clone()}','type_mismatch'),
 ('public report not authority','namespace rogue.virtual\npub fn forge(c:kaspa.dynamic_store.VcStatus)->kaspa.dynamic_store.VirtualStore{c.clone()}','type_mismatch'),
 ('legacy joint writer absent','namespace rogue.virtual\npub fn forge(j:kaspa.dynamic_store.ColdJointMilestones)->bool needs {std.sys.Fs}{kaspa.dynamic_store.joint_commit("x",j,1) is .Ok}','unbound_name')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
