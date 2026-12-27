#!/usr/bin/env python3
import argparse,pathlib,subprocess,hashlib,json,time
P=pathlib.Path;sha=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('binary',type=P);p.add_argument('inputs',type=P);p.add_argument('whole',type=P);p.add_argument('proof',type=P);p.add_argument('fixture',type=P);p.add_argument('archive',type=P);p.add_argument('prior_native',type=P);p.add_argument('bad_fixture',type=P);p.add_argument('out',type=P);a=p.parse_args()
assert {l.split(':')[0].strip()for l in P('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
files=[a.inputs/f for f in ['archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin']]+[a.whole]
def tree(d):return {str(f.relative_to(d)):sha(f.read_bytes())for f in sorted(d.rglob('*'))if f.is_file() and not f.is_symlink()}
prior=json.loads(a.prior_native.read_text());input_pins=[sha(f.read_bytes())for f in files];assert input_pins==prior['input_sha256']
proof_before=tree(a.proof.parent);assert len(proof_before)==43
fixture_before=tree(a.fixture);assert fixture_before=={'header-index.cp':'aacd941676910a2d90b98f2b9220bba0a377762f33060cb11ee83b05e77aa702','header-index.wal':'c8460b1b9590236fb73b003065185b3607f5544d5b35d5e31ec5f267103f6ace'}
archive_pin=sha(a.archive.read_bytes());assert archive_pin=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
bad_before=tree(a.bad_fixture);assert bad_before and bad_before!=fixture_before
base=[*files,a.proof];cross=base+['--archived-cross211-readonly',a.fixture,a.archive]
strict=base+['--strict-row211-pow'];runs=[]
def unchanged():
 assert proof_before==tree(a.proof.parent) and fixture_before==tree(a.fixture) and bad_before==tree(a.bad_fixture) and input_pins==[sha(f.read_bytes())for f in files] and sha(a.archive.read_bytes())==archive_pin

def run(tag,argv,rc):
 t=time.monotonic();z=subprocess.run([str(a.binary.resolve()),*map(str,argv)],capture_output=True,text=True,timeout=300);elapsed=round(time.monotonic()-t,3)
 print(tag,z.returncode,'expected',rc,elapsed,z.stderr[-1200:],flush=True);assert z.returncode==rc,(tag,z.returncode,rc,z.stderr[-3000:]);unchanged();runs.append({'case':tag,'exit':rc,'elapsed_seconds':elapsed});return z.stderr.splitlines()

def legacy(lines):assert json.loads(next(v[7:]for v in lines if v.startswith('legacy ')))==prior['legacy_depth']
for tag,argv,rc in [('unapproved_scope',base+['--current-node-import'],3),('surplus_arg',cross+['x'],3),('strict_forbids_physical_args',strict+[a.fixture],3),('wrong_whole',base[:5]+[files[1]]+strict[6:],5),('wrong_meta',base[:3]+[files[1]]+strict[4:],6),('missing_proof',base[:6]+[str(a.proof)+'-absent','--strict-row211-pow'],9),('wrong_local',base[:4]+[files[1]]+strict[5:],10)]:run(tag,argv,rc)
s=run('strict_fixed_pow_no_physical_locator',strict,0);legacy(s);assert 'strict InvalidPoW no_physical_locator no_status no_write no_authority'in s
pins={'2':'668edeeff1a26506d5a5c8a1c7b765c0abb4cf870d2806d0bc1101c61ee43bad','19':'260c549a6de5f9da291b96d038a907b184d28b9eaf308816231bb54ae9b9bfd7'}
for label in ['cross_read_first','cross_read_independent_repeat']:
 lines=run(label,cross,0);legacy(lines)
 for rev,pin in pins.items():assert f'cross rev {rev} {pin} typed_groups19 all_ten_missing no_current_authority'in lines,lines
 assert 'cross refusals rev1 stale_historical stale_active absent_rev20 invalid_archive'in lines
 assert 'strict InvalidPoW archive_observation_separate no_status no_write no_authority'in lines
run('existing_corrupt_or_alternate_physical_fixture',base+['--archived-cross211-readonly',a.bad_fixture,a.archive],16)
run('missing_physical_source',base+['--archived-cross211-readonly',a.fixture,str(a.archive)+'-absent'],16)
unchanged()
receipt={'binary_sha256':sha(a.binary.read_bytes()),'native_runs':runs,'separate_process_successes':3,'positive_cross_reads':4,'native_record_preview_executed':True,'native_cross_owner_executed':True,'strict_fixed_pow_actual_failed_before_physical_lookup':True,'whole_ordinary_dispatcher_executed':False,'original_serializer_verified':False,'semantic_assertion_groups_per_success':79,'cross_typed_assertion_groups_per_read':19,'in_process_cross_expected_refusals_per_run':5,'physical_fixture_pins':fixture_before,'physical_bad_fixture_files_unchanged':len(bad_before),'proof_state_files_unchanged':len(proof_before),'six_input_pins_unchanged':input_pins,'physical_archive_sha':archive_pin,'expected_actual_cross_pins':pins,'legacy_depth_unchanged':True,'current_admission':False,'actual_status':False,'actual_write':False,'physical_commit_available':False,'common_consensus_generation':False,'scope':'Prior recorded archive; two independently frozen owners, read-only. No public peer / ordinary status / physical original serializer or commit.'}
a.out.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print('PASS',len(runs),'native calls,',len(proof_before),'proof/state files and original physical bytes unchanged')
