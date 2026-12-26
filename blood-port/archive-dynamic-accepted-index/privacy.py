#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'accepted-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"accepted_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_history_bridge",caps:[]}]}\n')
probes=[
 ('sealed acceptance plan raw groups','namespace rogue.accepted\npub fn forge(p:kaspa.dynamic_store.AcPlan)->Vec<u8>{p.groups.clone()}','sealed_field_read'),
 ('same namespace sealed selected proof','namespace kaspa.dynamic_store\npub fn forge(p:AcPlan)->Vec<u8>{p.selected.clone()}','sealed_field_read'),
 ('sealed acceptance view','namespace rogue.accepted\npub fn forge(v:kaspa.dynamic_store.AcView)->kaspa.dynamic_store.AcPlan{v.plan.clone()}','sealed_field_read'),
 ('private group builder','namespace rogue.accepted\npub fn forge(h:kaspa.archive_history.History)->bool{kaspa.dynamic_store.ac_build_groups(h,[]).is_some()}','unbound_name'),
 ('private group parser same namespace','namespace kaspa.dynamic_store\npub fn forge()->bool{ac_parse_groups([]).is_some()}','unbound_name'),
 ('accepted report not sealed plan','namespace rogue.accepted\npub fn forge(r:kaspa.dynamic_store.AcReport)->kaspa.dynamic_store.AcPlan{r.clone()}','type_mismatch'),
 ('retained History field sealed','namespace kaspa.archive_history\npub fn forge(h:History)->u64{h.accepted.len()}','sealed_field_read'),
 ('no active joint write','namespace rogue.accepted\npub fn forge(j:kaspa.dynamic_store.ColdJointMilestones)->bool needs {std.sys.Fs}{kaspa.dynamic_store.joint_commit("x",j,1) is .Ok}','unbound_name')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
