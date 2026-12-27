#!/usr/bin/env python3
"""FUTURE isolated native verifier of supplied historical layout mode. NOT RUN in source-only proposal.
Reads existing actual proof/compact owner. Writes only deliberately wrong fixture controls + receipt in NEW scratch.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess
p=argparse.ArgumentParser()
for k in ('binary','inputs','whole','proof','physical','archive','layout_fixture','prior_semantic','prior_cross','bad_physical','scratch'):p.add_argument(k,type=Path)
a=p.parse_args();H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
assert {l.split(':')[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
files=[a.inputs/f for f in ['archive.bin','plan.bin','headers.bin','metadata.bin','local-complement.bin']]+[a.whole]
old=json.loads(a.prior_semantic.read_text());crossold=json.loads(a.prior_cross.read_text());fixtureplan=json.loads((H/'FIXTURE-PLAN.json').read_text())
assert sha(a.prior_cross.read_bytes())=='e5c04e432ddf1aecd132746726fe154c9ad4a7ae3705d4a0f0234537c29751fd'
assert sha(a.prior_semantic.read_bytes())=='2a6e687dc4c1955f791269b3e6ec1a0303a257c373cf77dd85c38af0e831de9f'
assert [sha(f.read_bytes())for f in files]==old['input_sha256']
assert a.layout_fixture.is_file()and not a.layout_fixture.is_symlink()
raw=a.layout_fixture.read_bytes();assert len(raw)==fixtureplan['bytes']==72828 and sha(raw)==fixtureplan['fixture_sha']=='598c3c998e838412b3055c5a4fb419f670dd09c4f3946bd6e84a6f5b5e76cf17'
def tree(d):
 out={};assert not d.is_symlink()
 for f in sorted(d.rglob('*')):
  assert not f.is_symlink(),f
  if f.is_file():out[str(f.relative_to(d))]=sha(f.read_bytes())
 return out
proof_before=tree(a.proof.parent);assert len(proof_before)==43
owner_before=tree(a.physical);assert owner_before==crossold['physical_fixture_pins']
bad_before=tree(a.bad_physical);assert bad_before and bad_before!=owner_before
archive_sha=sha(a.archive.read_bytes());assert archive_sha==crossold['physical_archive_sha']
# Future test writes only a fresh scratch directory distinct from any
# evidence or actual store. Do not place it inside/overlap those inputs.
q=a.scratch.resolve();assert not q.exists()
for d in [a.proof.parent,a.physical,a.bad_physical,a.inputs,a.archive.parent,a.layout_fixture.parent,a.whole.parent]:
 t=d.resolve();assert not q.is_relative_to(t) and not t.is_relative_to(q)
q.mkdir(mode=0o700)
wrong=bytearray(raw);wrong[-1]^=1
for name,b in [('fixture-wrong.bin',wrong),('fixture-short.bin',raw[:-1]),('fixture-long.bin',raw+b'\0')]:
 (q/name).write_bytes(b)
link=q/'fixture-link.bin';link.symlink_to(a.layout_fixture.resolve())
base=[*files,a.proof];strict=base+['--strict-row211-pow'];oldcross=base+['--archived-cross211-readonly',a.physical,a.archive];newcross=base+['--archived-cross211-layout-readonly',a.physical,a.archive,a.layout_fixture]
records=[]
def unchanged():
 assert tree(a.proof.parent)==proof_before and tree(a.physical)==owner_before and tree(a.bad_physical)==bad_before
 assert old['input_sha256']==[sha(f.read_bytes())for f in files]and sha(a.archive.read_bytes())==archive_sha and sha(a.layout_fixture.read_bytes())==fixtureplan['fixture_sha']
def run(tag,args,code):
 z=subprocess.run([str(a.binary.resolve()),*map(str,args)],capture_output=True,text=True,timeout=600)
 unchanged();assert z.returncode==code,(tag,z.returncode,code,z.stderr[-1500:]);records.append(dict(case=tag,exit=code));return z.stderr.splitlines()
def legacy(lines):assert json.loads(next(l[7:]for l in lines if l.startswith('legacy ')))==old['legacy_depth']
# Current mode must not exist. Strict mode forbids physical or fixture paths
# before opening any actual proof; old and new mode have exact argument arity.
run('unsupported_current_mode',base+['--current-node-import'],3)
run('strict_rejects_locator',strict+[a.physical],3)
run('old_rejects_layout_fixture',oldcross+[a.layout_fixture],3)
run('new_missing_fixture',newcross[:-1],3)
run('new_extra_argument',newcross+['extra'],3)
run('new_wrong_whole',base[:5]+[files[1]]+newcross[6:],5)
run('new_wrong_metadata',base[:3]+[files[1]]+newcross[4:],6)
run('new_missing_proof',base[:6]+[q/'missing-proof']+newcross[7:],9)
run('new_wrong_local_input',base[:4]+[files[1]]+newcross[5:],10)
s=run('strict_existing_invalid_pow_no_locator',strict,0);legacy(s);assert 'strict InvalidPoW no_physical_locator no_status no_write no_authority'in s
s=run('old_cross_read_unchanged',oldcross,0);legacy(s);assert not any(i.startswith('layout rev ')for i in s)
for rev,pin in crossold['expected_actual_cross_pins'].items():assert f'cross rev {rev} {pin} typed_groups19 all_ten_missing no_current_authority'in s
for name in ('fixture-wrong.bin','fixture-short.bin','fixture-long.bin','fixture-link.bin','no-file'):
 # Fixture checks after known fixed-target failure; no bad bytes allowed
 # to proceed into even the archive observation.
 run(name,newcross[:-1]+[q/name],24)
run('existing_bad_physical_refuses',base+['--archived-cross211-layout-readonly',a.bad_physical,a.archive,a.layout_fixture],16)
for label in ('new_read_first','new_read_repeat'):
 s=run(label,newcross,0);legacy(s)
 for rev,pin in crossold['expected_actual_cross_pins'].items():assert f'cross rev {rev} {pin} typed_groups19 all_ten_missing no_current_authority'in s
 for rev,pin in fixtureplan['expected_layout_read_pins'].items():assert f'layout rev {rev} {pin} 105_cases 1780_prefix_refusals historical_supplied_only no_physical_full no_status no_write'in s
 assert 'cross refusals rev1 stale_historical stale_active absent_rev20 invalid_archive'in s
 assert 'strict InvalidPoW archive_observation_separate no_status no_write no_authority'in s
unchanged()
(q/'receipt.json').write_text(json.dumps(dict(scope='actual supplied archive layout witness read; 03/04 modeled only and no physical full row authority',binary_sha=sha(a.binary.read_bytes()),fixture_sha=fixtureplan['fixture_sha'],prior_input_files_unchanged=True,proof_state_files_unchanged=len(proof_before),physical_owner_unchanged=True,old_legacy_unchanged=True,actual_native_runs=records,new_read_processes=2,new_layout_reads=4,cases_per_read=105,prefix_refusals_per_read=1780,fixture_only=True,modeled_03_04_only=True,common_consensus_generation=False,actual_status=False,actual_write=False,current_admission=False),sort_keys=True,indent=2)+'\n')
