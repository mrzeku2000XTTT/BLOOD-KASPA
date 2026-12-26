#!/usr/bin/env python3
from pathlib import Path
import argparse,shutil,subprocess,json
a=argparse.ArgumentParser()
for n in ('stage','blood','work','receipt'):a.add_argument('--'+n,type=Path,required=True)
o=a.parse_args();r=o.work;r.mkdir();shutil.copytree(o.stage,r/'cli');(r/'probe').mkdir()
(r/'workspace.blood').write_text('Workspace{members:["cli","probe"],toolchain:"0.0.22"}\n')
(r/'probe/package.blood').write_text('Package{name:"release_health_probe",src:".",caps:[.Fs,.Process,.Stdio,.Env],deps:[Dep{name:"kaspa_unified_native_readiness_status",caps:[.Fs,.Process,.Stdio,.Env]}]}\n')
out=[]
for name,code in [('private_release_projection','pub fn fake()->bool{kaspa.unified_readiness.release_projection(0,0,0,0).is_some()}'),('private_release_status_type','pub fn fake()->kaspa.unified_readiness.ReleaseHealth{kaspa.unified_readiness.ReleaseHealth{}}')]:
 (r/'probe/probe.blood').write_text('namespace external.release_probe\n'+code+'\n')
 q=subprocess.run([str(o.blood),'--db',str(r/'db'),'check','probe'],cwd=r,capture_output=True,text=True,timeout=120);s=(q.stdout+q.stderr).replace(str(r),'<scratch>')
 assert q.returncode!=0 and any(x in s for x in ('unbound_name','privacy_violation','private')),(name,s)
 out.append(dict(probe=name,rc=q.returncode,denial=s.strip()));print(name,'refused',flush=True)
o.receipt.write_text(json.dumps(out,indent=2)+'\n')
