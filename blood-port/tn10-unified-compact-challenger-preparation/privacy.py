"""External package cannot forge Prepared or replace report."""
from pathlib import Path
import argparse,json,subprocess,sys,shutil
def run():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--workspace',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args();w=o.workspace
 p=w/'untrusted-plan';p.mkdir();manifest=w/'workspace.blood';s=manifest.read_text()
 assert s.count('"pruning-prepare"')==1;manifest.write_text(s.replace('"pruning-prepare"','"pruning-prepare","untrusted-plan"'))
 (p/'package.blood').write_text('Package{name:"untrusted_plan_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_current_pruning_challenger_preparation",caps:[.Fs]}]}\n')
 out=[]
 try:
  for n,src,expect in [
   ('forge_prepared','pub fn fake(r:kaspa.current_challenger_preparation.Report)->kaspa.current_challenger_preparation.Prepared{kaspa.current_challenger_preparation.Prepared{report:r}}','privacy_violation'),
   ('mutate_prepared','pub fn fake(mut p:kaspa.current_challenger_preparation.Prepared,r:kaspa.current_challenger_preparation.Report){p.report=r}','sealed_field_write')]:
   (p/'probe.blood').write_text('namespace external.forgery\n'+src+'\n')
   result=subprocess.run([str(o.blood.resolve(strict=True)),'check','untrusted-plan'],cwd=w,capture_output=True,text=True,timeout=180);text=(result.stdout+result.stderr).replace(str(w),'<fixture-workspace>')
   assert result.returncode!=0 and expect in text,(n,text);out.append(dict(name=n,rc=result.returncode,expected=expect,output=text.strip()));print('external denial',n,flush=True)
 finally:manifest.write_text(s);shutil.rmtree(p)
 o.receipt.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':run()
