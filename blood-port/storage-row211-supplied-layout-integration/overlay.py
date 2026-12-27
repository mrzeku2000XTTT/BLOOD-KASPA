#!/usr/bin/env python3
"""Source-only plan for five additive/replacement verification read files. No stage mutation."""
import argparse,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('prior_stage',type=Path);p.add_argument('prior_stage_manifest',type=Path);p.add_argument('corrected_preview',type=Path);p.add_argument('corrected_strict',type=Path);p.add_argument('depth_model',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(a.prior_stage_manifest.read_bytes())=='9b697dccb95e4d2003bf57322102aa142cdacc89b74fb5e01f85edc3643de3b4'
for l in a.prior_stage_manifest.read_text().splitlines():
 z,n=l.split('  ');assert sha((a.prior_stage/n).read_bytes())==z,n
files={}
for n,path,z in [('full_header_gd_preview.blood',a.corrected_preview,'d420a7f2fe3c765b62fd3f599821d86375621f80932ee2ef5181674b02d653c3'),('strict_full_records.blood',a.corrected_strict,'bc0da4f0e42d75318037c8beee5cc53ac613aa73a7497988fb1d95fc5e019fa2'),('depth_nondaa_preview.blood',a.depth_model,'9837f76c74a4861b3cc7d17a95718290b8eda1dd7f20e51d5feaf09f11512716'),('supplied_layout_read.blood',H/'supplied_layout_read.blood','981a8a6c48ff289b67df6cb441180d4d59f727e39e01eb66d061934ed74fbd38')]:
 b=path.read_bytes();assert sha(b)==z,n;files['complete/'+n]=b.decode()
driver=(a.prior_stage/'complete/cross211_driver.blood').read_text();assert sha(driver.encode())=='a44a836c18e8a15ccb1f035d383cdb3ef24a50424e9f9833d513364c85b891fd'
def once(s,old,new):assert s.count(old)==1,old;return s.replace(old,new)
driver=once(driver,' if mode!="--archived-cross211-readonly"&&mode!="--strict-row211-pow"{return 3}',' if mode!="--archived-cross211-readonly"&&mode!="--strict-row211-pow"&&mode!="--archived-cross211-layout-readonly"{return 3}')
needle=' if mode=="--archived-cross211-readonly"&&(!std.sys.Env.arg(8).is_some()||!std.sys.Env.arg(9).is_some()||std.sys.Env.arg(10).is_some()){return 3}'
driver=once(driver,needle,needle+'\n if mode=="--archived-cross211-layout-readonly"&&(!std.sys.Env.arg(8).is_some()||!std.sys.Env.arg(9).is_some()||!std.sys.Env.arg(10).is_some()||std.sys.Env.arg(11).is_some()){return 3}')
needle=' let .Some(dir)=std.sys.Env.arg(8)else{return 3};let .Some(archive)=std.sys.Env.arg(9)else{return 3}'
driver=once(driver,needle,needle+'''
 // Strict fixed-PoW gate above has already terminated InvalidPoW; the
 // strict mode returned without any physical or fixture path lookup.
 // New mode only: read a single pinned, bounded local supplied fixture.
 let layout_fixture:Option<Vec<u8>>=if mode=="--archived-cross211-layout-readonly"{
  let .Some(path)=std.sys.Env.arg(10)else{return 3}
  let .Some(raw)=get_file(path,72828)else{return 24}
  if raw.len()!=72828||sha(raw)!=layout211_fixture_pin(){return 24}
  .Some(move raw)
 }else{.None}''')
needle='  if header211_cross_owner_recheck(obs) is .Err{return 18}'
driver=once(driver,needle,needle+'''
  if layout_fixture is .Some(data){
   let .Ok(w)=review_header211_layout_witnesses(obs,data)else{return 25}
   let q=header211_layout_witness_report(w)
   let xp=if rev==2{b"72fac9404abe856b2841b3a497c0dcfce71f82575a3b27f95f8ffa26c63e0bc8"}else{b"dc368fb1fb85da27a71825f60db8827e6d71e841f9a22402928b747a3cddbcda"}
   if !eqhex(q.layout_read_pin,xp)||q.cross_observation_pin!=rr.cross_observation_pin||
      q.semantic_join!=z.join_pin||q.semantic_source!=rr.semantic_source||q.physical_source!=rr.physical_source||
      q.semantic_source==q.physical_source||q.candidate!=rr.candidate||q.physical_rev!=rev||q.physical_generation!=rr.physical.generation||
      q.fixture_pin!=layout211_fixture_pin()||q.counts!=[105u64,93,30,40,23,10,20,12,1,11,500,1280]||
      !q.supplied_full_layout_only||!q.modeled_depth_non_daa_only||!q.same_physical_rechecked||
      !q.independent_original_serializer_fixture_only||!q.ordinary_invalid_pow_expected||q.ordinary_processor_executed||
      q.common_consensus_generation||q.actual_physical_full_records||q.physical_commit_available||
      q.actual_status||q.actual_write||q.current_admission||q.missing!=rr.missing||q.missing.len()!=10{return 26}
   if header211_layout_witness_recheck(w) is .Err{return 27}
   std.sys.Stdio.eprintln("layout rev ${rev} ${hex(q.layout_read_pin)} 105_cases 1780_prefix_refusals historical_supplied_only no_physical_full no_status no_write")
  }''')
files['complete/cross211_driver.blood']=driver
# No changes to package manifests, entrypoint/ordinary/evidence/store
# owner or previous frozen stage. Exact prior manifest validates them.
assert 'kaspa.archive_complete.cross211_cli()'in(a.prior_stage/'independent211/main.blood').read_text()
assert 'if mode=="--strict-row211-pow"&&std.sys.Env.arg(8).is_some(){return 3}'in driver
assert driver.index('let .Ok(stop)=header211_strict_fixed_pow(j)')<driver.index('let .Some(path)=std.sys.Env.arg(10)')
assert 'candidate_snapshot_recheck'not in driver
for name,s in files.items():
 if name.endswith('supplied_layout_read.blood'):assert not any(x in s for x in ('write_durable','persist.Row','append_commit','StatusHeaderOnly'))
if a.out:
 a.out.mkdir(mode=0o700);(a.out/'complete').mkdir()
 for n,s in files.items():(a.out/n).write_text(s)
print(json.dumps(dict(prior_manifest=sha(a.prior_stage_manifest.read_bytes()),prior_files=len(a.prior_stage_manifest.read_text().splitlines()),output_files={n:sha(s.encode())for n,s in files.items()},new_compiled=False,vm_tested=False,native_tested=False,actual_state_change=False),sort_keys=True,indent=2))
