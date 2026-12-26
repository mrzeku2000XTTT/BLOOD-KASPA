#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'vgc-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"vgc_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]}]}\n')
probes=[
 ('sealed reclaim plan items','namespace rogue.gc\npub fn forge(p:kaspa.dynamic_store.VgcPlan)->u64{p.items.len()}','sealed_field_read'),
 ('same namespace sealed reclaim authority','namespace kaspa.dynamic_store\npub fn forge(p:VgcPlan)->Vec<u8>{p.authorization.clone()}','sealed_field_read'),
 ('private path/regular verifier','namespace rogue.gc\npub fn forge()->bool needs {std.sys.Fs}{kaspa.dynamic_store.vgc_regular("x",1,[]) is .Ok}','unbound_name'),
 ('private ledger issuer same namespace','namespace kaspa.dynamic_store\npub fn forge()->u64{vgc_specs().len()}','unbound_name'),
 ('private unlink guard','namespace rogue.gc\npub fn forge(p:kaspa.dynamic_store.VgcPlan)->bool needs {std.sys.Fs}{kaspa.dynamic_store.vgc_guard(p) is .Ok}','unbound_name'),
 ('public report not reclaim plan','namespace rogue.gc\npub fn forge(r:kaspa.dynamic_store.VgcReport)->kaspa.dynamic_store.VgcPlan{r.clone()}','type_mismatch'),
 ('candidate prefix not virtual authority','namespace rogue.gc\npub fn forge(c:kaspa.archive_dynamic.CandidatePrefix)->kaspa.dynamic_store.VirtualStore{c.clone()}','type_mismatch'),
 ('old active joint writer absent','namespace rogue.gc\npub fn forge(j:kaspa.dynamic_store.ColdJointMilestones)->bool needs {std.sys.Fs}{kaspa.dynamic_store.joint_commit("x",j,1) is .Ok}','unbound_name')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
