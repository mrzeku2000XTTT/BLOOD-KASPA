#!/usr/bin/env python3
"""External package cannot read or forge opaque archive-only reader/range."""
from pathlib import Path
import json,subprocess,sys
exe=str(Path(sys.argv[1]).resolve());root=Path(sys.argv[2]).resolve();db=Path(sys.argv[3]).resolve();w=root/'workspace.blood';old=w.read_text();r=root/'p602-reader-rogue';r.mkdir()
(r/'package.blood').write_text('Package{name:"p602_reader_rogue",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_p602_complete"},Dep{name:"kaspa_archive_p602_ordinary"},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]}]}\n')
probes=[
 ('sealed replay evidence','namespace rogue.reader\npub fn forge(v:kaspa.archive_p602_complete.OfflineP602)->kaspa.archive_p602_ordinary.StateProof{v.proof.clone()}','sealed_field_read'),
 ('sealed replay evidence constructor','namespace rogue.reader\npub fn forge(p:kaspa.archive_p602_ordinary.StateProof)->kaspa.archive_p602_complete.OfflineP602{kaspa.archive_p602_complete.OfflineP602{proof:p.clone(),capture:[]}}','privacy_violation'),
 ('sealed physical reader','namespace rogue.reader\npub fn forge(v:kaspa.archive_shards.P602Reader)->kaspa.archive_shards.Active{v.requested.clone()}','sealed_field_read'),
 ('same namespace sealed reader','namespace kaspa.archive_shards\npub fn forge(v:P602Reader)->Active{v.requested.clone()}','sealed_field_read'),
 ('private physical page helper','namespace rogue.reader\npub fn forge(v:kaspa.archive_shards.P602Reader)->bool needs {std.sys.Fs}{kaspa.archive_shards.p602_read_slot(v,0) is .Ok}','unbound_name'),
 ('same namespace private physical helper','namespace kaspa.archive_shards\npub fn forge(v:P602Reader)->bool needs {std.sys.Fs}{p602_read_slot(v,0) is .Ok}','unbound_name'),
 ('current authority constructor','namespace rogue.reader\npub fn forge()->kaspa.archive_shards.P602Current{kaspa.archive_shards.P602Current{impossible:[]}}','privacy_violation')]
try:
 m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace{members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 for label,src,want in probes:
  (r/'probe.blood').write_text(src+'\n');z=subprocess.run([exe,'--db',str(db),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
  assert z.returncode and want in s,(label,s);print('verified external denial',label,want,flush=True)
finally:w.write_text(old);(r/'probe.blood').unlink();(r/'package.blood').unlink();r.rmdir()
