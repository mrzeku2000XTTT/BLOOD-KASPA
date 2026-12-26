#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'body-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"body_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]}]}\n')
probes=[
 ('sealed source provenance','namespace rogue.body\npub fn forge(s:kaspa.archive_dynamic.BodySource)->kaspa.archive_dynamic.ColdEvidence{s.evidence.clone()}','sealed_field_read'),
 ('same namespace sealed source','namespace kaspa.archive_dynamic\npub fn forge(s:BodySource)->ColdEvidence{s.evidence.clone()}','sealed_field_read'),
 ('sealed index plan','namespace rogue.body\npub fn forge(p:kaspa.dynamic_store.BodyIndexPlan)->Vec<u8>{p.index.clone()}','sealed_field_read'),
 ('sealed index view','namespace kaspa.dynamic_store\npub fn forge(v:BodyIndexView)->BodyIndexPlan{v.plan.clone()}','sealed_field_read'),
 ('private raw body collection','namespace rogue.body\npub fn forge(e:kaspa.archive_dynamic.ColdEvidence)->bool needs {std.sys.Fs}{kaspa.archive_dynamic.br_collect(e,[],[]) is .Ok}','unbound_name'),
 ('private index raw parser','namespace kaspa.dynamic_store\npub fn forge()->bool{bi_decode([]).is_some()}','unbound_name'),
 ('candidate prefix not archival source','namespace rogue.body\npub fn forge(c:kaspa.archive_dynamic.CandidatePrefix)->kaspa.archive_dynamic.BodySource{c.clone()}','type_mismatch'),
 ('no active joint commit','namespace rogue.body\npub fn forge(j:kaspa.dynamic_store.ColdJointMilestones)->bool needs {std.sys.Fs}{kaspa.dynamic_store.joint_commit("x",j,1) is .Ok}','unbound_name')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
