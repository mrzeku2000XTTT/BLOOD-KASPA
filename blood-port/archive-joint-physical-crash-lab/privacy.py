#!/usr/bin/env python3
"""No cross-package raw publisher, including same namespace."""
from pathlib import Path
import argparse,json,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--blood',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);a=p.parse_args()
root=a.stage.resolve();w=root/'workspace.blood';old=w.read_text();r=root/'rogue-physical';r.mkdir()
(r/'package.blood').write_text('Package{name:"raw_joint_rogue",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs,.Env,.Stdio]}]}\n')
m=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0]);m.append(r.name);w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
probes=[('qualified private stable pointer helper','namespace rogue.raw\npub fn forge()->Result<(),kaspa.archive_indexed_disk.Error> needs {std.sys.Fs}{kaspa.archive_indexed_disk.chain_publish_pointer("x",[])}'),('same namespace private stable pointer helper','namespace kaspa.archive_indexed_disk\npub fn forge()->Result<(),Error> needs {std.sys.Fs}{chain_publish_pointer("x",[])}'),('qualified private raw lab writer','namespace rogue.raw\npub fn forge()->bool needs {std.sys.Fs}{kaspa.archive_indexed_disk.lab_publish("x","y",0) is .Ok}'),('same namespace private raw lab writer','namespace kaspa.archive_indexed_disk\npub fn forge()->bool needs {std.sys.Fs}{lab_publish("x","y",0) is .Ok}')]
try:
 for label,source in probes:
    (r/'probe.blood').write_text(source+'\n');q=subprocess.run([str(a.blood.resolve()),'check',r.name],cwd=root,capture_output=True,text=True,timeout=180);s=q.stdout+q.stderr
    assert q.returncode and 'unbound_name' in s,(label,s)
    print('external denial',label,'unbound_name',flush=True)
finally:w.write_text(old);shutil.rmtree(r)
