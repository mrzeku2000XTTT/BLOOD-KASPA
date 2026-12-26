#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'gc-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"gc_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]}]}\n')
probes=[
 ('sealed deletion plan','namespace rogue.gc\npub fn forge(p:kaspa.archive_dynamic.GcPlan)->str{p.dir.clone()}','sealed_field_read'),
 ('same namespace sealed deletion plan','namespace kaspa.archive_dynamic\npub fn forge(p:GcPlan)->str{p.dir.clone()}','sealed_field_read'),
 ('private generic path guard','namespace rogue.gc\npub fn forge()->bool needs {std.sys.Fs}{kaspa.archive_dynamic.gc_dir("/") is .Ok}','unbound_name'),
 ('private deletion target helper','namespace rogue.gc\npub fn forge()->bool needs {std.sys.Fs}{kaspa.archive_dynamic.gc_regular("/x",[]) is .Ok}','unbound_name'),
 ('same namespace raw helper','namespace kaspa.archive_dynamic\npub fn forge()->bool needs {std.sys.Fs}{gc_regular("/x",[]) is .Ok}','unbound_name'),
 ('candidate publication API absent','namespace rogue.gc\npub fn forge(l:kaspa.archive_dynamic.Local)->bool needs {std.sys.Fs}{kaspa.archive_dynamic.candidate_initialize("x",l) is .Ok}','unbound_name'),
 ('current authority impossible','namespace rogue.gc\npub fn forge()->kaspa.archive_dynamic.CandidateCurrent{kaspa.archive_dynamic.CandidateCurrent{impossible:[]}}','privacy_violation')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
