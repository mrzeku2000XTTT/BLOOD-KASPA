#!/usr/bin/env python3
"""Prove public adapter type wiring, deny cross-package private/raw authority."""
from pathlib import Path
import argparse,json,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);a=p.parse_args()
root=a.stage.resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue-reader';r.mkdir()
(r/'package.blood').write_text('Package{name:"chain_reader_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_continuous_pruning_full"},Dep{name:"kaspa_archive_selected_oracle"}]}\n')
m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
def check(src):
 (r/'probe.blood').write_text(src+'\n');q=subprocess.run([str(a.blood.resolve()),'check',r.name],cwd=root,capture_output=True,text=True,timeout=180);return q.returncode,q.stdout+q.stderr
try:
 # Actual public consumer must supply existing sealed proof-derived witness;
 # the adapter exposes read-only values and mode, not the internal reader.
 src='''namespace external.chain
pub fn inspect(dir:str,w:kaspa.archive_indexed_disk.ChainWitness,pin:[u8])->Result<kaspa.archive_indexed_disk.ChainReadPage,kaspa.archive_indexed_disk.Error> needs {std.sys.Fs}{
 let x=kaspa.archive_indexed_disk.open_chain_reader(dir,w,pin,kaspa.archive_indexed_disk.ChainReadMode.ActiveArchive)?
 let _=kaspa.archive_indexed_disk.chain_reader_status(x,pin)?
 let y=kaspa.archive_indexed_disk.chain_reader_by_height(x,pin,0)?
 if y is .Some(id){let _=kaspa.archive_indexed_disk.chain_reader_by_id(x,pin,id)?}
 kaspa.archive_indexed_disk.chain_reader_page(x,pin,0,128)
}'''
 rc,s=check(src);assert rc==0,s;print('external typed consumer API check pass',flush=True)
 rc,s=check((Path(__file__).resolve().parent/'typed_join.blood.source').read_text());assert rc==0,s;print('external actual Proof consumer helper check pass (no full replay run)',flush=True)
 probes=[('sealed reader literal','namespace rogue.chain\npub fn forge(x:kaspa.archive_indexed_disk.ChainReader)->kaspa.archive_indexed_disk.ChainReader{kaspa.archive_indexed_disk.ChainReader{physical:x.physical,status:x.status}}','privacy_violation'),
 ('sealed physical field','namespace rogue.chain\npub fn forge(x:kaspa.archive_indexed_disk.ChainReader)->bool{x.physical==x.physical}','sealed_field_read'),
 ('qualified private raw physical constructor','namespace rogue.chain\npub fn forge(m:kaspa.archive_indexed_disk.ChainMarker)->bool{kaspa.archive_indexed_disk.reader_physical("x",m,[],kaspa.archive_indexed_disk.ChainReadMode.HistoricalArchive) is .Ok}','unbound_name'),
 ('same namespace private raw physical constructor','namespace kaspa.archive_indexed_disk\npub fn forge(m:ChainMarker)->bool{reader_physical("x",m,[],ChainReadMode.HistoricalArchive) is .Ok}','unbound_name'),
 ('same namespace sealed reader field','namespace kaspa.archive_indexed_disk\npub fn forge(x:ChainReader)->bool{x.physical==x.physical}','sealed_field_read')]
 for label,src,want in probes:
  rc,s=check(src);assert rc and want in s,(label,s);print('external denial',label,want,flush=True)
finally:w.write_text(old);shutil.rmtree(r)
