#!/usr/bin/env python3
import sys,pathlib,subprocess,json,shutil
P=pathlib.Path
stage,db,exe,out=map(lambda s:P(s).resolve(),sys.argv[1:]);p=stage/'crossprivacy';p.mkdir();w=stage/'workspace.blood';old=w.read_text();anchor='],toolchain:';assert old.count(anchor)==1
(p/'package.blood').write_text('Package{name:"crossprivacy",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_archive_complete",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_compact_header_index",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_utxo_persistence",caps:[.Fs]},Dep{name:"kaspa_compact_fixture_persistence",caps:[.Fs]}]}\n')
w.write_text(old.replace(anchor,',"crossprivacy"'+anchor))
cases=[
 ('preview-literal','pub fn f(r:kaspa.archive_complete.Header211RecordReport)->kaspa.archive_complete.Header211RecordPreview{kaspa.archive_complete.Header211RecordPreview{report:r.clone()}}','privacy_violation'),
 ('snapshot-literal','pub fn f(r:kaspa.compact_header_index.ParentScopeRead)->kaspa.compact_header_index.CoherentCandidateSnapshot{kaspa.compact_header_index.CoherentCandidateSnapshot{report:r.clone()}}','privacy_violation'),
 ('cross-literal','pub fn f(a:kaspa.archive_complete.JoinedHeader211,b:kaspa.archive_complete.Header211RecordPreview,c:kaspa.compact_header_index.CoherentCandidateSnapshot,r:kaspa.archive_complete.Header211CrossOwnerReport)->kaspa.archive_complete.Header211CrossOwnerObservation{kaspa.archive_complete.Header211CrossOwnerObservation{semantic:a.clone(),record:b.clone(),physical:c.clone(),report:r.clone()}}','privacy_violation'),
 ('preview-private','pub fn f(r:kaspa.archive_complete.Header211RecordPreview)->kaspa.archive_complete.Header211RecordReport{r.report.clone()}','sealed_field_read'),
 ('snapshot-private','pub fn f(r:kaspa.compact_header_index.CoherentCandidateSnapshot)->kaspa.compact_header_index.ParentScopeRead{r.report.clone()}','sealed_field_read'),
 ('cross-private','pub fn f(r:kaspa.archive_complete.Header211CrossOwnerObservation)->kaspa.compact_header_index.CoherentCandidateSnapshot{r.physical.clone()}','sealed_field_read'),
 ('preview-report-not-handle','pub fn f(r:kaspa.archive_complete.Header211RecordReport)->kaspa.archive_complete.Header211RecordReport{kaspa.archive_complete.header211_record_report(r)}','type_mismatch'),
 ('physical-report-not-handle','pub fn f(r:kaspa.compact_header_index.ParentScopeRead)->kaspa.compact_header_index.ParentScopeRead{kaspa.compact_header_index.candidate_snapshot_report(r)}','type_mismatch'),
 ('cross-report-not-handle','pub fn f(r:kaspa.archive_complete.Header211CrossOwnerReport)->kaspa.archive_complete.Header211CrossOwnerReport{kaspa.archive_complete.header211_cross_owner_report(r)}','type_mismatch'),
 ('join-report-not-pow-gate','pub fn f(r:kaspa.archive_complete.CombinedHeader211Report)->Result<kaspa.archive_complete.Header211StrictStop,kaspa.archive_complete.Error>{kaspa.archive_complete.header211_strict_fixed_pow(r)}','type_mismatch'),
 ('utxo-snapshot-not-compact','pub fn f(r:kaspa.persist.Snapshot)->kaspa.compact_fixture_persist.Snapshot{r.clone()}','type_mismatch'),
 ('compact-snapshot-not-utxo','pub fn f(r:kaspa.compact_fixture_persist.Snapshot)->kaspa.persist.Snapshot{r.clone()}','type_mismatch'),
 ('public-accessors','pub fn a(r:kaspa.archive_complete.Header211RecordPreview)->kaspa.archive_complete.Header211RecordReport{kaspa.archive_complete.header211_record_report(r)}\npub fn b(r:kaspa.compact_header_index.CoherentCandidateSnapshot)->kaspa.compact_header_index.ParentScopeRead{kaspa.compact_header_index.candidate_snapshot_report(r)}\npub fn c(r:kaspa.archive_complete.Header211CrossOwnerObservation)->kaspa.archive_complete.Header211CrossOwnerReport{kaspa.archive_complete.header211_cross_owner_report(r)}\npub fn d(r:kaspa.archive_complete.JoinedHeader211)->Result<kaspa.archive_complete.Header211StrictStop,kaspa.archive_complete.Error>{kaspa.archive_complete.header211_strict_fixed_pow(r)}',None)]
checks=[]
try:
 for label,fn,reason in cases:
  if shutil.disk_usage(stage).free<1.15*1024**3:raise RuntimeError('shared free space threshold')
  (p/'probe.blood').write_text('namespace row211.crossprivacy\n'+fn+'\n');z=subprocess.run([str(exe),'--db',str(db),'check','crossprivacy'],cwd=stage,capture_output=True,text=True,timeout=120);msg=z.stdout+z.stderr
  print(label,z.returncode,msg[:500],flush=True)
  assert (z.returncode==0 if reason is None else z.returncode!=0 and reason in msg),(label,msg)
  checks.append({'case':label,'exit':z.returncode,'reason':reason})
finally:w.write_text(old)
out.write_text(json.dumps(checks,indent=2)+'\n')
