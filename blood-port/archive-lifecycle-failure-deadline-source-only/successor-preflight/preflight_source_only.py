"""Validate BK005 exact source and evidence pins; no compiler, sockets or child process.

The independent patch replay is performed in memory. No output source tree is
built, no fixture driver is imported/executed, no previous binary is used.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
BASE_HEAD = '15b0559d9adaf61dab7cd998f84fc6442b7655fa'
MAIN = 'd6e6547431d3c49d009d0f05ce8fae71d0d38229'
RUST = '2607c4629fe3eddad4e957247c6955358fc96e04'
PROVIDER_REL = 'smt-live-client/peer_service.blood'
BASE_PROVIDER = '6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac'
FIXTURE_PROVIDER = 'aa2239997bf6f037f20f30e13009f85683f9b67ebe7a5785b1b29d956d370acc'
ROLE_PINS = {
    'component': (15,'3d62f36e6d09fa6b03828362d06c87d71b443c45efc2206ac99352e45ece99b4'),
    'peer': (386,'010d2d8a4024e84cd163e8efadf40492bd72c1637a44739f1c1b9311c416eb7a'),
    'receiver': (390,'a71c55899ca9a70201edd87263b1f809f3a26b6380cc10ba020ae2eb55c9b578'),
    'qa': (392,'bf3d993ab2201b76a63c34fcad1153d346cb4891e2e4384351dd5fc321963407'),
}
H2_PREFIX = 'healthy/review-ready-v2/'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    assert path.is_file() and not path.is_symlink(), path
    return path.read_bytes()


def pinned(root, relative, sha):
    rel = Path(relative)
    assert not rel.is_absolute() and '..' not in rel.parts and rel.parts
    here = root
    for part in rel.parts:
        here = here / part
        assert not here.is_symlink(), here
    data = read(here)
    assert digest(data) == sha, relative
    return data


def files(root):
    assert root.is_dir() and not root.is_symlink()
    ret = {}
    for f in root.rglob('*'):
        assert not f.is_symlink(), f
        if f.is_file():
            ret[f.relative_to(root).as_posix()] = digest(read(f))
        else:
            assert f.is_dir(), f
    return ret


def replay_patch(base, patch):
    """Apply exact two-file headers and context-checked unified diff, no fuzz."""
    old = base.splitlines(keepends=True)
    d = patch.splitlines(keepends=True)
    assert d[:2] == [b'--- a/'+PROVIDER_REL.encode()+b'\n',b'+++ b/'+PROVIDER_REL.encode()+b'\n']
    output = []
    position = 0
    i = 2
    hunks = 0
    while i < len(d):
        m = re.fullmatch(rb'@@ -(\d+),(\d+) \+(\d+),(\d+) @@\n',d[i])
        assert m, d[i]
        start, oldcount, newstart, newcount = map(int,m.groups())
        start -= 1
        assert start >= position
        output += old[position:start]
        assert len(output)==newstart-1
        position = start
        removed = added = 0
        i += 1
        while i < len(d) and not d[i].startswith(b'@@ '):
            code, line = d[i][:1], d[i][1:]
            assert code in (b' ',b'-',b'+')
            if code in (b' ',b'-'):
                assert old[position] == line, (hunks,position)
                position += 1
                removed += 1
            if code in (b' ',b'+'):
                output.append(line)
                added += 1
            i += 1
        assert (removed,added)==(oldcount,newcount)
        hunks+=1
    assert hunks==2
    return b''.join(output+old[position:])


def git_blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-provenance-root',type=Path,required=True,help='exact separately materialized local prior PR143 provenance (not distributed in this packet)')
    p.add_argument('--reconnect-source-root',type=Path,required=True,help='exact original ungated source stage, no executable')
    p.add_argument('--reconnect-ledger',type=Path,required=True,help='exact published #138 receiver source ledger')
    p.add_argument('--candidate-peer-stage',type=Path,required=False,help='optional independent source-only fixture stage to compare; never built')
    a=p.parse_args()
    root=HERE.parent
    baseline=a.baseline_provenance_root.resolve(strict=True)
    contract=json.loads(read(HERE/'SUCCESSOR-SOURCE-MANIFEST.json'))
    assert contract['dependency_head']==BASE_HEAD and contract['current_main']==MAIN and contract['upstream_rust']==RUST
    assert contract['actual_builds']==0 and contract['actual_socket_cases']==0
    # The local prior stage contains the private historical fixture bytes. This
    # helper reads SHA only; neither fixture inputs nor preview stage are copied.
    prov=pinned(baseline,'LOCAL-BASE-PROVENANCE.json','481d2d1c52457e4ee1217b863f938fe294074793947f74e3f57deef611181d31')
    prov=json.loads(prov)
    assert prov['pr143_head']==BASE_HEAD and prov['rust_reference']==RUST
    maps={}
    for role,(n,sha) in ROLE_PINS.items():
        ledger=json.loads(pinned(baseline,f'{role}-baseline.json',sha))
        assert len(ledger)==n and files(baseline/'source'/role)==ledger
        maps[role]=ledger
    for name,rec in prov['fixture_inputs'].items():
        rel='plans/'+name if name=='local-prefix.bin' else 'inputs/'+name
        data=pinned(baseline,rel,rec['sha256'])
        assert len(data)==rec['bytes']
    assert len(prov['fixture_inputs'])==11
    rec_data=read(a.reconnect_ledger)
    assert digest(rec_data)=='0cd1cc34317693f2ba8fd87dd51c4558b9299ba87397259ce7a1df24f5ab3a2b' and git_blob(rec_data)=='cb0fec028b60b00e78bc11fffccdd56fd2681222'
    reconnect=json.loads(rec_data)
    assert len(reconnect)==390 and files(a.reconnect_source_root)==reconnect
    assert {k for k in reconnect if reconnect[k]!=maps['receiver'][k]}=={'dynamic-receiver/entry.blood'}
    for relative, row in contract['review_files'].items():
        data=pinned(root,relative,row['sha256'])
        assert len(data)==row['bytes'] and git_blob(data)==row['git_blob'], relative
        if relative.endswith('.py'):
            ast.parse(data, filename=Path(relative).name)
    assert len(maps['peer'])==386 and maps['peer'][PROVIDER_REL]==BASE_PROVIDER
    base=read(baseline/'source/peer'/PROVIDER_REL)
    patch=pinned(root,H2_PREFIX+'TEST-ONLY-h2-setup-fixture.patch','6105d1ed038c81f95cf1c569668e323f1b7276411fe1cfef8c17e2a0f3720eb3')
    candidate=replay_patch(base,patch)
    assert digest(candidate)==FIXTURE_PROVIDER
    candidate_ledger=json.loads(pinned(root,H2_PREFIX+'TEST-ONLY-PEER-CANDIDATE-SHA256.json','53c28d66ef7c67f90da61bf333150b0e5efd90d31d22a33da4c0319b135615fe'))
    assert dict(maps['peer'],**{PROVIDER_REL:FIXTURE_PROVIDER})==candidate_ledger
    other_stage = a.candidate_peer_stage.resolve(strict=True) if a.candidate_peer_stage else None
    if other_stage is not None:
        assert files(other_stage)==candidate_ledger
        assert read(other_stage/PROVIDER_REL)==candidate
    h2=json.loads(pinned(root,H2_PREFIX+'EXPECTED-SETUP-FIXTURE.json','9330cd7329e251b267baa6a72460678f81a6a127eb0e07a460f97c361df7827e'))
    marker='BK005 TEST-ONLY TYPED H2 SETUP INJECTED acceptIndex=1 actualOsFailure=false actualPrepareSocketCalled=false ownedFdConsumed=true'
    assert h2['expected_provider_stderr_exact_lines']==[marker,'archive peer reader h2 setup refused']
    assert [c['accept_index'] for c in h2['cases']]==list(range(13))
    expected=h2['expected_totals'];assert expected['physical_accepts']==13 and expected['full_healthy_application_frames']==292 and expected['proof_state_files_unchanged']==43
    assert h2['actual_compiler_calls']==0 and h2['actual_socket_cases']==0 and not h2['actual_os_failure']
    drvpath='fault-fixture/driver-draft/'
    driver=json.loads(read(root/drvpath/'DRIVER-EXPECTED-CONTRACT.json'))
    assert driver['dependency_head']==BASE_HEAD and driver['review_base_main']==MAIN and driver['status']=='SOURCE_ONLY_UNEXECUTED'
    assert driver['actual_native_results'] is None and driver['future_actual_build_receipt'] is None and driver['actual_compiler_calls']==0 and driver['actual_socket_cases']==0
    assert driver['expected_provider_stderr_lines']==h2['expected_provider_stderr_exact_lines']
    assert driver['expected_totals']['physical_accepts']==13 and driver['expected_totals']['full_healthy_archive_frames']==292 and driver['expected_totals']['unchanged_disk_files']==43 and driver['expected_totals']['exact_disk_rechecks']==15
    qa=json.loads(pinned(root,'independent-qa/STATIC-FINAL-ACCEPTANCE-v3.json','8adec0fbf3b4cafc162f5ba4c6912f43dc8925e51e0fde8247a5d9dc2a7489b7'))
    assert qa['driver_sha256']==digest(read(root/drvpath/'verify_h2_setup_cases_draft.py')) and qa['driver_expected_contract_sha256']==digest(read(root/drvpath/'DRIVER-EXPECTED-CONTRACT.json')) and qa['driver_integration_readme_sha256']==digest(read(root/drvpath/'README.md'))
    assert qa['actual_new_cases']==qa['actual_new_builds']==qa['actual_new_compiler_calls']==0 and qa['expected_exact_disk_rechecks']==15 and qa['current_main']==MAIN
    assert [c['provider_index'] for c in driver['expected_accepts']]==list(range(13))
    role_ledger={k:v['source_ledger_sha256'] for k,v in driver['future_build_roles'].items()}
    assert role_ledger=={'fixture_provider':'53c28d66ef7c67f90da61bf333150b0e5efd90d31d22a33da4c0319b135615fe','held_requester':ROLE_PINS['receiver'][1],'negative':ROLE_PINS['qa'][1],'producer':ROLE_PINS['peer'][1],'reconnect_requester':digest(rec_data)}
    drv=ast.parse(read(root/drvpath/'verify_h2_setup_cases_draft.py'))
    guards=[v for v in ast.walk(drv) if isinstance(v,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_EXECUTION_ALLOWED' for t in v.targets)]
    assert len(guards)==1 and isinstance(guards[0].value,ast.Constant) and guards[0].value.value is False
    assert sum(isinstance(v,ast.If) and isinstance(v.test,ast.UnaryOp) and isinstance(v.test.op,ast.Not) and isinstance(v.test.operand,ast.Name) and v.test.operand.id=='_EXECUTION_ALLOWED' for v in ast.walk(drv))>=2
    assert marker.encode() in candidate and marker.encode() not in base
    # Numeric model is not compiled, linked into the provider, or evaluated.
    model=pinned(root,'deadline/deadline_numeric_model_tests.blood','638d50de85ec4ec61e90b355faf719a5083a28c070d80247f7fbe9b4da1970a6')
    static=json.loads(pinned(root,'deadline/STATIC-SOURCE-CHECK.json','54b3ff750a1753a7223b30c9a946667ec33a4a964afd2ef183924680b539e2b5'))
    assert len(re.findall(rb'^test "BK005 MODEL ',model,re.M))==static['proposed_pure_test_groups']==5
    assert len(re.findall(rb'^\s+assert ',model,re.M))==static['proposed_assertions']==41
    assert not static['compiler_run'] and not static['native_build'] and not static['pure_test_execution'] and not static['actual_global_elapsed_crossing']
    assert static['provider_sha256']==BASE_PROVIDER and static['main']==MAIN
    for role, ledger in maps.items():
        assert files(baseline/'source'/role)==ledger
    assert files(a.reconnect_source_root)==reconnect
    result={'scope':'SOURCE_ONLY_HASH_AND_IN_MEMORY_EXACT_PATCH_REPLAY',
      'dependency_head':BASE_HEAD,'current_main':MAIN,'upstream_rust':RUST,
      'baseline_counts':{r:len(m) for r,m in maps.items()},'fixture_input_count':11,'ungated_original_reconnect_source_count':len(reconnect),
      'review_files_verified':len(contract['review_files']),'one_h2_fixture_only_delta':PROVIDER_REL,
      'fixture_provider_sha256':digest(candidate),'fixture_provider_git_blob':git_blob(candidate),
      'fixture_source_matches_other_staged_replay':True if other_stage else None,'old_baselines_unchanged':True,'five_future_role_ledger_bindings_match':True,'draft_h2_execution_disabled_ast_only':True,
      'proposed_model_groups':5,'proposed_model_assertions':41,'pure_model_executed':False,
      'actual_builds':0,'actual_qa_compile_or_lint':False,'actual_socket_cases':0,
      'actual_os_setup_failure':False,'actual_global_elapsed_crossing':False,
      'hard_wall_termination_proven':False,'no_retained_binary_substitution':True,
      'actual_current_authority':False,'public_peer_access':False}
    print(json.dumps(result,sort_keys=True,indent=2))

if __name__=='__main__':main()
