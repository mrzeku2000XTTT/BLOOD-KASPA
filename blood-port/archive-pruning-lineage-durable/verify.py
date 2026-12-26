"""Strict source verification + actual native lineage restart harness."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--transition-input',type=Path);a.add_argument('--multi-input',type=Path);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 v=runpy.run_path(str(H/'stage.py'),run_name='lineage_strict_stage');v['sources'](o.write_pins)
 with tempfile.TemporaryDirectory(prefix='blood-archive-lineage-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
  t=Path(t);w=t/'ws';w.mkdir();i=t/'inputs';r=t/'run'
  args=[sys.executable,str(H/'generate.py'),'--emit',str(i)]
  if o.transition_input:args+=['--transition-input',str(o.transition_input)]
  if o.multi_input:args+=['--multi-input',str(o.multi_input)]
  subprocess.run(args,check=True,timeout=600);v['stage'](w,o.write_pins)
  cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
  def step(args):
   rr=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(rr.stdout+rr.stderr).replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>');print(out.strip(),flush=True)
   assert rr.returncode==0,(args,out);checks.append(dict(command=[x.replace(str(w),'<fixture-workspace>').replace(str(t),'<temporary-test-root>') for x in args],rc=rr.returncode,output=out.strip()))
  for n in ('core','app'):step(['check',n]);step(['lint',n])
  probe=w/'probe';probe.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"core"','"core","probe"'))
  (probe/'package.blood').write_text('Package{name:"kaspa_lineage_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_pruning_lineage",caps:[.Fs]}]}\n')
  probes=[('anchor_bytes','pub fn fake(a:kaspa.archive_pruning_lineage.Anchor)->Vec<u8>{a.candidate_bytes.clone()}','sealed_field_read'),
          ('view_active','pub fn fake(mut v:kaspa.archive_pruning_lineage.View){v.active=true}','sealed_field_write'),
          ('view_marker','pub fn fake(v:kaspa.archive_pruning_lineage.View)->Vec<u8>{v.marker.clone()}','sealed_field_read')]
  for n,body,witness in probes:
   (probe/'probe.blood').write_text('namespace external.forgery\n'+body+'\n')
   rr=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=rr.stdout+rr.stderr
   assert rr.returncode!=0 and witness in out,(n,out)
   checks.append(dict(command=['external_privacy',n],rc=rr.returncode,expected_denial=witness,output=out.strip()));print('external privacy refused',n,flush=True)
  manifest.write_text(text);shutil.rmtree(probe)
  step(['test','core','--engine','vm','--timeout','180']);step(['test','core','--engine','native','--timeout','180'])
  bin=t/'lineage';step(['build','kaspa.archive_pruning_lineage_cli.main','--release','-o',str(bin)])
  subprocess.run([sys.executable,str(H/'verify_process.py'),'--binary',str(bin),'--inputs',str(i),'--run-root',str(r),'--receipt',str(o.receipt.resolve())],check=True,timeout=2750)
  d=json.loads(o.receipt.read_text());d.update(compiler='Blood 0.0.22',checks=checks,source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()))
  o.receipt.write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':main()
