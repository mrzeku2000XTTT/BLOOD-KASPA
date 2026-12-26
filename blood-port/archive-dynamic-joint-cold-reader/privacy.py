#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'cold-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"cold_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]}]}\n')
probes=[
 ('sealed cold evidence','namespace rogue.cold\npub fn forge(e:kaspa.archive_dynamic.ColdEvidence)->kaspa.archive_dynamic.ColdArchiveProof{e.proof.clone()}','sealed_field_read'),
 ('same namespace sealed cold proof','namespace kaspa.archive_dynamic\npub fn forge(e:ColdArchiveProof)->ColdArchiveReport{e.report.clone()}','sealed_field_read'),
 ('private cold proof issuer','namespace rogue.cold\npub fn forge(l:kaspa.archive_dynamic.Local,a:kaspa.archive_dynamic.CandidatePrefix)->bool{kaspa.archive_dynamic.bind_cold_archive(l,a,[],[]) is .Ok}','unbound_name'),
 ('old live proof issuer absent','namespace rogue.cold\npub fn forge(l:kaspa.archive_dynamic.Local,a:kaspa.archive_dynamic.Acquired)->bool{kaspa.archive_dynamic.bind_archival(l,a,[],[]) is .Ok}','unbound_name'),
 ('cold proof incompatible with actual Acquired','namespace rogue.cold\npub fn forge(p:kaspa.archive_dynamic.ColdArchiveProof)->kaspa.archive_dynamic.Acquired{p.clone()}','type_mismatch'),
 ('candidate writer absent','namespace rogue.cold\npub fn forge(l:kaspa.archive_dynamic.Local)->bool needs {std.sys.Fs}{kaspa.archive_dynamic.candidate_initialize("x",l) is .Ok}','unbound_name'),
 ('joint writer absent','namespace rogue.cold\npub fn forge(j:kaspa.dynamic_store.ColdJointMilestones)->bool needs {std.sys.Fs}{kaspa.dynamic_store.joint_seed("x",j) is .Ok}','unbound_name'),
 ('joint commit absent','namespace kaspa.dynamic_store\npub fn forge(j:ColdJointMilestones)->bool needs {std.sys.Fs}{joint_commit("x",j,1) is .Ok}','unbound_name'),
 ('private physical state reader','namespace rogue.cold\npub fn forge(v:kaspa.dynamic_store.ColdReader)->kaspa.dynamic_store.Active{v.state.clone()}','sealed_field_read'),
 ('current authority impossible','namespace rogue.cold\npub fn forge()->kaspa.dynamic_store.JointCurrent{kaspa.dynamic_store.JointCurrent{impossible:[]}}','privacy_violation')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
