#!/usr/bin/env python3
"""External (including same namespace) compiler-denial probes."""
from pathlib import Path
import argparse,json,shutil,subprocess
def main():
    p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);a=p.parse_args()
    root=a.stage.resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue-reader';r.mkdir()
    (r/'package.blood').write_text('Package{name:"archive_reader_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]},Dep{name:"kaspa_utxo_state"}]}\n')
    m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
    probes=[
      ('sealed complete reader field','namespace rogue.reader\npub fn forge(v:kaspa.archive_complete.ArchiveReader)->kaspa.archive_shards.IbdReader{v.state.clone()}','sealed_field_read'),
      ('sealed physical snapshot field','namespace rogue.reader\npub fn forge(v:kaspa.archive_shards.IbdReader)->kaspa.archive_shards.Active{v.active.clone()}','sealed_field_read'),
      ('private disk value helper','namespace rogue.reader\npub fn forge(v:kaspa.archive_shards.IbdReader)->Result<Option<kaspa.utxostate.Record>,kaspa.archive_shards.Error>{kaspa.archive_shards.reader_value(v,0,[])}','unbound_name'),
      ('same namespace private helper','namespace kaspa.archive_shards\npub fn forge(v:kaspa.archive_shards.IbdReader)->Result<Option<kaspa.utxostate.Record>,kaspa.archive_shards.Error>{reader_value(v,0,[])}','unbound_name')]
    try:
        for label,src,want in probes:
            (r/'probe.blood').write_text(src+'\n')
            z=subprocess.run([str(a.blood.resolve()),'check',r.name],cwd=root,capture_output=True,text=True,timeout=240);s=z.stdout+z.stderr
            assert z.returncode and want in s,(label,s)
            print('external denial',label,want,flush=True)
    finally:w.write_text(old);shutil.rmtree(r)
if __name__=='__main__':main()
