#!/usr/bin/env python3
"""Reproducible confined original reference and Blood differential, no network or data writes."""
from pathlib import Path
import argparse,hashlib,json,runpy,subprocess,os,shutil,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.dont_write_bytecode=True
ISO=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']
def verify(blood,rustc,receipt,write):
 checks=[]
 with tempfile.TemporaryDirectory(prefix='smt-build-diff-',dir=os.environ.get('TMPDIR'))as tmp:
  t=Path(tmp);ref=t/'ref';data=t/'input';w=t/'ws';w.mkdir();core=w/'core';core.mkdir()
  st=runpy.run_path(str(H/'stage_reference.py'),run_name='source_stage')['stage'](ref)
  env=dict(os.environ,RUSTC_BOOTSTRAP='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
  def run(cmd,cwd,iso=False,expect=0):
   p=subprocess.run((ISO if iso else [])+list(map(str,cmd)),cwd=cwd,capture_output=True,timeout=900,env=env)
   assert (p.returncode==0)==(expect==0),(cmd,p.stdout,p.stderr);return p
  p=run([rustc,'--edition=2024','-C','opt-level=1','-C','debuginfo=0','reference.rs','-o','reference'],ref,True)
  fixture=runpy.run_path(str(H/'fixture.py'),run_name='source_fixture');fixture['prepare'](data)
  q=run([ref/'reference',data/'input.txt'],ref,True);r=run([ref/'reference',data/'input.txt'],ref,True);assert q.stdout==r.stdout
  (ref/'out.txt').write_bytes(q.stdout);f=fixture['compare'](data,ref/'out.txt',False)
  st.update(reference_sha256=sha(ref/'out.txt'),input_sha256=sha(data/'input.txt'),compiler=run([rustc,'--version'],ref).stdout.decode().strip(),compiled_original_twice=True,isolated=True,scope='Exact original tree and SmtProcessor/SmtBuild; dependency BLAKE3 adapter independently matches original vectors; in-memory canonical SmtStore and exact-format row recorder; no RocksDB, cache/version history, physical writes or current authority.')
  rr=H/'RUST-REFERENCE.json';s=json.dumps(st,sort_keys=True,indent=2)+'\n'
  if write:rr.write_text(s)
  else:assert rr.read_text()==s
  runpy.run_path(str(H/'generate_vectors.py'),run_name='source_vectors')['generate'](False)
  files=[R/k for k in st['original']]+[R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',P/'archive-processed-virtual-commit/FIXTURES.json',P/'archive-processed-virtual-commit/VERIFICATION.json',P/'virtual-atomic-chain-commit-differential/FIXTURES.json',P/'block-body-validation/generate.py',P/'cli-replay/replay_go_bodies.py',P/'transaction-codec/fixtures/blake3_fixture.py']+[x for x in H.iterdir()if x.suffix in('.py','.blood','.rs')]+[H/'FIXTURES.json',rr]
  ledger=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));sp=H/'SOURCE-SHA256.txt'
  if write:sp.write_text(ledger)
  else:assert sp.read_text()==ledger
  for n in ('package.blood','batch.blood','vectors.blood','limits.blood'):shutil.copyfile(H/n,core/n)
  (core/'package.blood').write_text((core/'package.blood').read_text().replace(',toolchain:"0.0.22"',''))
  (w/'workspace.blood').write_text('Workspace{members:["core"],toolchain:"0.0.22"}\n')
  staged=''.join(f'{sha(x)}  {x.relative_to(w)}\n'for x in sorted(w.rglob('*'))if x.is_file());sl=H/'STAGED-SHA256.txt'
  if write:sl.write_text(staged)
  else:assert sl.read_text()==staged
  cmd=[blood,'--db',t/'db']
  def step(args,iso=False):
   z=run(cmd+[args[0],'core',*args[1:]],w,iso);txt=(z.stdout+z.stderr).decode().replace(str(t),'<temporary-test-root>');assert str(R)not in txt;print(txt.strip(),flush=True);checks.append(dict(command=[args[0],'core',*args[1:]],rc=z.returncode,output=txt.strip(),private_net_pid=iso));return txt
  step(['check']);assert '0 lint findings'in step(['lint'])
  # The opaque Tree and Build prevent a different package forging the
  # established canonical node map or arbitrary batch as a verified Build.
  probe=w/'probe';probe.mkdir();(probe/'package.blood').write_text('Package{name:"external_smt_probe",src:".",caps:[],deps:[Dep{name:"kaspa_smt_incremental_batch"}]}\n');m=w/'workspace.blood';orig=m.read_text();m.write_text(orig.replace('"core"','"core","probe"'))
  for name,body in [('tree_root_write','pub fn fake(mut t:kaspa.smt_incremental.Tree){t.root=[]}'),('batch_rows_write','pub fn fake(mut t:kaspa.smt_incremental.Build){t.rows=[]}'),('tree_nodes_read','pub fn fake(t:kaspa.smt_incremental.Tree)->Vec<kaspa.smt_incremental.BranchChange>{t.nodes.clone()}')]:
   (probe/'probe.blood').write_text('namespace external.smt_probe\n'+body+'\n');z=run(cmd+['check','probe'],w,expect=1);txt=(z.stdout+z.stderr).decode().replace(str(t),'<temporary-test-root>');assert ('sealed_field_write'if name.endswith('write')else 'sealed_field_read')in txt;assert str(R)not in txt;checks.append(dict(command=['external_privacy',name],rc=z.returncode,output=txt.strip()));print('privacy denial',name,flush=True)
  m.write_text(orig);shutil.rmtree(probe)
  for name,n in [('single_',14),('archive_655_657_660',1),('synthetic_leaf_parent_guard',1),('bounded malformed',1),('actual archive derived lane transition',2)]:
   result=step(['test','--engine','vm','-k',name,'--timeout','180'],True);assert f'passed={n} failed=0 skipped=0 refused=0'in result
  result=step(['test','--engine','native','--release','--show-output','--timeout','180'],True);assert 'passed=21 failed=0 skipped=0 refused=0'in result
  good=[s for c in f['cases']for s in c['steps']if not s['reject_inconsistent']];bad=[s for c in f['cases']for s in c['steps']if s['reject_inconsistent']]
  z=dict(scope='Blood actual incremental SLO branch/node construction and immutable KV batch physical format; original source-fixed historical two-step lane transition, synthetic promotion/expiry/resplit and extreme depth controls. No DB/status/current action.',source_sha256=sha(sp),staged_sha256=sha(sl),fixture_sha256=sha(H/'FIXTURES.json'),rust_reference_sha256=sha(rr),original_output_sha256=st['reference_sha256'],original_compared_steps=len(good)+len(bad),accepted_reference_steps=len(good),accepted_reference_rows=sum(s['rows']for s in good),rejected_reference_steps=len(bad),rejected_reference_rows=sum(s['rows']for s in bad),genuine_archival_steps=2,actual_archive_batch_rows=sum(s['rows']for s in f['cases'][0]['steps']),actual_archive_proof=f['proof'],vm_tests=19,vm_aggregate_budget_note='Two aggregate synthetic replays exceed default VM execution 64 MiB allocation cap; same 14 original steps covered individually starting with reconstructed preceding canonical states, aggregate run native.',native_tests=21,private_net_pid=True,privacy_denials=3,current_authority=False,actual_database_write=False,physical_smt_branch_batch_constructed=True,checks=checks)
  receipt.write_text(json.dumps(z,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--blood',required=True,type=Path);a.add_argument('--rustc',required=True,type=Path);a.add_argument('--receipt',required=True,type=Path);a.add_argument('--write-pins',action='store_true');v=a.parse_args();verify(v.blood.resolve(),v.rustc.resolve(),v.receipt,v.write_pins)
