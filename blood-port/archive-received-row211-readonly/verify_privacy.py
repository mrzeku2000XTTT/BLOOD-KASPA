"""Run only in a fresh verification checkout; keep all reviewed owner inputs unchanged."""
import sys,pathlib,subprocess,json
P=pathlib.Path
stage=P(sys.argv[1]).resolve();db=P(sys.argv[2]).resolve();exe=P(sys.argv[3]).resolve();out=P(sys.argv[4]).resolve()
p=stage/'privacy211';p.mkdir(exist_ok=True);w=stage/'workspace.blood';old=w.read_text()
(p/'package.blood').write_text('Package{name:"privacy211",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
s=old.replace(',toolchain:',',toolchain:',1);a=s.index('],toolchain:');w.write_text(s[:a]+',"privacy211"'+s[a:])
cases=[
 ('gd-literal','pub fn f(r:kaspa.scalable_proof.RetainedGdRowReport)->kaspa.scalable_proof.RetainedGdRow211{kaspa.scalable_proof.RetainedGdRow211{report:r.clone()}}','privacy_violation'),
 ('depth-literal','pub fn f(r:kaspa.scalable_proof.RetainedDepthRowReport)->kaspa.scalable_proof.RetainedDepthRow211{kaspa.scalable_proof.RetainedDepthRow211{report:r.clone()}}','privacy_violation'),
 ('joined-literal','pub fn f(a:kaspa.scalable_proof.RetainedGdRow211,b:kaspa.scalable_proof.RetainedDepthRow211,c:kaspa.archive_complete.CombinedHeader211Report)->kaspa.archive_complete.JoinedHeader211{kaspa.archive_complete.JoinedHeader211{gd:a.clone(),depth:b.clone(),report:c.clone()}}','privacy_violation'),
 ('gd-private','pub fn f(r:kaspa.scalable_proof.GdReview)->Option<kaspa.scalable_proof.RetainedGdRow211>{r.row211.clone()}','sealed_field_read'),
 ('complete-private','pub fn f(r:kaspa.archive_complete.Complete)->kaspa.scalable_proof.GdReview{r.gd_review.clone()}','sealed_field_read'),
 ('join-private','pub fn f(r:kaspa.archive_complete.JoinedHeader211)->kaspa.scalable_proof.RetainedGdRow211{r.gd.clone()}','sealed_field_read'),
 ('public-report-not-handle','pub fn f(r:kaspa.scalable_proof.RetainedGdRowReport)->kaspa.scalable_proof.RetainedGdRowReport{kaspa.scalable_proof.gd_row211_report(r)}','type_mismatch'),
 ('public-accessor','pub fn f(r:kaspa.archive_complete.JoinedHeader211)->kaspa.archive_complete.CombinedHeader211Report{kaspa.archive_complete.header211_report(r)}',None)]
checks=[]
try:
 for label,fn,reason in cases:
  (p/'probe.blood').write_text('namespace row211.privacy\n'+fn+'\n');z=subprocess.run([str(exe),'--db',str(db),'check','privacy211'],cwd=stage,capture_output=True,text=True);msg=z.stdout+z.stderr;print(label,z.returncode,msg[:300],flush=True)
  assert (z.returncode==0 if reason is None else z.returncode!=0 and reason in msg),(label,msg);checks.append({'case':label,'exit':z.returncode,'reason':reason})
finally: w.write_text(old)
out.write_text(json.dumps(checks,indent=2)+'\n')
