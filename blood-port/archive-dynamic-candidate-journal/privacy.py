#!/usr/bin/env python3
from pathlib import Path
import subprocess,sys,json
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'candidate-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"candidate_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_dynamic_receiver",caps:[.Fs,.Env,.Stdio]}]}\n')
probes=[
 ('sealed candidate prefix','namespace rogue.candidate\npub fn forge(s:kaspa.archive_dynamic.CandidatePrefix)->kaspa.archive_dynamic.Local{s.local.clone()}','sealed_field_read'),
 ('same namespace candidate fields','namespace kaspa.archive_dynamic\npub fn forge(s:CandidatePrefix)->Local{s.local.clone()}','sealed_field_read'),
 ('sealed staged plan','namespace rogue.candidate\npub fn forge(s:kaspa.archive_dynamic.CandidatePlan)->Vec<u8>{s.bytes.clone()}','sealed_field_read'),
 ('sealed physical view','namespace rogue.candidate\npub fn forge(s:kaspa.archive_dynamic.CandidateView)->kaspa.archive_dynamic.CandidatePrefix{s.state.clone()}','sealed_field_read'),
 ('private disk issuer','namespace rogue.candidate\npub fn forge(l:kaspa.archive_dynamic.Local)->bool needs {std.sys.Fs}{kaspa.archive_dynamic.c_load("x",l,[]) is .Ok}','unbound_name'),
 ('same namespace private disk issuer','namespace kaspa.archive_dynamic\npub fn forge(l:Local)->bool needs {std.sys.Fs}{c_load("x",l,[]) is .Ok}','unbound_name'),
 ('live Acquired is not candidate prefix','namespace rogue.candidate\npub fn forge(s:kaspa.archive_dynamic.CandidatePrefix)->kaspa.archive_dynamic.Acquired{s.clone()}','type_mismatch'),
 ('forbidden current issuer','namespace rogue.candidate\npub fn forge()->kaspa.archive_dynamic.CandidateCurrent{kaspa.archive_dynamic.CandidateCurrent{impossible:[]}}','privacy_violation')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
