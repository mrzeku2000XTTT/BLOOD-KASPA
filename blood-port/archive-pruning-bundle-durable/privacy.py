#!/usr/bin/env python3
"""External compiler-denial probes; no authority forged or executed."""
from pathlib import Path
import argparse,json,shutil,subprocess
def main():
    p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);a=p.parse_args()
    d=a.stage.resolve();w=d/'workspace.blood';old=w.read_text();r=d/'rogue-bundle-durable';r.mkdir()
    (r/'package.blood').write_text('Package{name:"rogue_bundle_durable",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_bundle_durable",caps:[.Fs]}]}\n')
    m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
    tests=[
      ('private Anchor issuer','pub fn forge(a:kaspa.archive_bundle_durable.Anchor)->kaspa.archive_bundle_durable.Anchor{kaspa.archive_bundle_durable.Anchor{binding:a.binding,prepared:a.prepared}}','privacy_violation'),
      ('sealed active flag','pub fn forge(v:kaspa.archive_bundle_durable.View)->bool{v.active}','sealed_field_read'),
      ('sealed Plan bytes','pub fn forge(v:kaspa.archive_bundle_durable.Plan)->Vec<u8>{v.bytes.clone()}','sealed_field_read'),
      ('private activate function','pub fn forge(a:kaspa.archive_bundle_durable.Anchor,p:kaspa.archive_bundle_durable.Plan)->Result<kaspa.archive_bundle_durable.View,kaspa.archive_bundle_durable.Error> needs {std.sys.Fs}{kaspa.archive_bundle_durable.activate("private",p,a)}','unbound_name'),
      ('private stage_plan function','pub fn forge(p:kaspa.archive_bundle_durable.Plan)->Result<(),kaspa.archive_bundle_durable.Error> needs {std.sys.Fs}{kaspa.archive_bundle_durable.stage_plan("private",p)}','unbound_name')]
    try:
        for name,src,want in tests:
            (r/'probe.blood').write_text('namespace rogue.bundle\n'+src+'\n')
            x=subprocess.run([str(a.blood.resolve()),'check',r.name],cwd=d,capture_output=True,text=True,timeout=240)
            t=x.stdout+x.stderr
            assert x.returncode and want in t,(name,t)
            print('external denial:',name,want,flush=True)
    finally:w.write_text(old);shutil.rmtree(r)
if __name__=='__main__':main()
