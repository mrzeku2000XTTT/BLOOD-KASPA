#!/usr/bin/env python3
from pathlib import Path
import argparse,shutil,subprocess,json
D=Path(__file__).resolve().parent
a=argparse.ArgumentParser()
for n in ('blood','work','receipt'):a.add_argument('--'+n,type=Path,required=True)
o=a.parse_args();r=o.work;r.mkdir();(r/'composer').mkdir();(r/'rogue').mkdir()
(r/'workspace.blood').write_text('Workspace{members:["composer","rogue"],toolchain:"0.0.22"}\n')
for n in ('package.blood','status.blood'):shutil.copyfile(D/n,r/'composer'/n)
(r/'rogue/package.blood').write_text('Package{name:"external_readiness_probe",src:".",caps:[.Fs,.Process,.Stdio,.Env],deps:[Dep{name:"kaspa_unified_native_readiness_status",caps:[.Fs,.Process,.Stdio,.Env]}]}\n')
out=[]
for name,src in [('private_status_shape','pub fn fake()->kaspa.unified_readiness.Status{kaspa.unified_readiness.Status{}}'),('private_role_executor','pub fn fake()->bool{kaspa.unified_readiness.readonly_child("x","x",[]).is_some()}'),('private_status_join','pub fn fake()->bool{kaspa.unified_readiness.join_status(0,0,0).is_some()}')]:
 (r/'rogue/check.blood').write_text('namespace external.probe\n'+src+'\n')
 q=subprocess.run([str(o.blood),'--db',str(r/'db'),'check','rogue'],cwd=r,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120);s=q.stdout.replace(str(r),'<scratch>')
 assert q.returncode!=0 and any(k in s for k in ('unbound_name','privacy_violation','private')),(name,s)
 out.append(dict(probe=name,rc=q.returncode,denial=s.strip()));print(name,'refused',flush=True)
o.receipt.write_text(json.dumps(out,indent=2)+'\n')
