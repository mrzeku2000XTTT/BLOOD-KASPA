"""Validate additive BK005 cleanup-review text and exact original pins only.

No import/run of any draft driver or any fixture, no subprocess/compiler/socket
or process creation/cleanup. The unified patch is replayed in memory as text.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
PREFIX = 'blood-port/archive-lifecycle-failure-deadline-source-only/'
CORRECTION_PREFIX = PREFIX + 'cleanup-review-v4/'
OLD_DRIVER = PREFIX + 'fault-fixture/driver-draft/verify_h2_setup_cases_draft.py'
OLD_CONTRACT = PREFIX + 'fault-fixture/driver-draft/DRIVER-EXPECTED-CONTRACT.json'
OLD_PARENT = '627d6500ad3d651e0ddcd81fb4214ac8a193442d'
MAIN = '12ebaa227fa748b1707a8ee31d8bc90e9ebab33c'
OLD_ZIP = '60049b724409ade704823dfe1a9671c5385c6ab69fe4e4c2c542b18b5e39325e'
OLD_MANIFEST = '95c954e68c3c9fde41e7c70acc538c830b4c155eb5beb1862de1e568574c50c4'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def read_file(root, relative):
    rel = Path(relative)
    assert rel.parts and not rel.is_absolute() and '..' not in rel.parts
    p = root
    for part in rel.parts:
        p = p / part
        assert not p.is_symlink(), p
    assert p.is_file(), p
    return p.read_bytes()


def rec(data):
    return {'bytes':len(data),'sha256':sha(data),'git_blob':git_blob(data)}


def replay(base, patch):
    old = base.splitlines(keepends=True)
    delta = patch.splitlines(keepends=True)
    assert delta[0].startswith(b'--- a/fault-fixture/driver-draft/verify_h2_setup_cases_draft.py')
    assert delta[1].startswith(b'+++ b/')
    output = []
    cursor = 0
    index = 2
    hunks = 0
    while index < len(delta):
        m = re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n',delta[index])
        assert m, delta[index]
        old_start, old_count, new_start, new_count = (int(x or b'1') for x in m.groups())
        old_start -= 1
        assert old_start >= cursor
        output.extend(old[cursor:old_start])
        assert len(output) == new_start - 1
        cursor = old_start
        r = a = 0
        index += 1
        while index < len(delta) and not delta[index].startswith(b'@@ '):
            tag, line = delta[index][:1], delta[index][1:]
            assert tag in (b' ',b'-',b'+')
            if tag in (b' ',b'-'):
                assert old[cursor] == line
                cursor += 1
                r += 1
            if tag in (b' ',b'+'):
                output.append(line)
                a += 1
            index += 1
        assert (r,a) == (old_count,new_count)
        hunks += 1
    assert hunks > 0
    return b''.join(output+old[cursor:]), hunks


def disabled_guard_ast(tree):
    flags = [node for node in ast.walk(tree) if isinstance(node,ast.Assign)
             and any(isinstance(t,ast.Name) and t.id=='_EXECUTION_ALLOWED' for t in node.targets)]
    assert len(flags)==1 and isinstance(flags[0].value,ast.Constant) and flags[0].value.value is False
    count = sum(isinstance(n,ast.If) and isinstance(n.test,ast.UnaryOp)
                and isinstance(n.test.op,ast.Not) and isinstance(n.test.operand,ast.Name)
                and n.test.operand.id=='_EXECUTION_ALLOWED' for n in ast.walk(tree))
    assert count >= 2
    return count


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--frozen-pr150-source-root',type=Path,required=True,help='repo root or immutable local package root with exact 27 original source paths')
    p.add_argument('--prior-source-zip',type=Path,required=False,help='optional original 27-file source-only ZIP, never executed')
    p.add_argument('--prior-package-manifest',type=Path,default=HERE/'FROZEN-27-PACKAGE-MANIFEST.json',help='exact prior external package map, included for reference')
    a=p.parse_args()
    old=a.frozen_pr150_source_root.resolve(strict=True)
    mdata=a.prior_package_manifest.read_bytes()
    assert sha(mdata)==OLD_MANIFEST
    prior=json.loads(mdata)
    assert prior['file_count']==27 and len(prior['files'])==27 and prior['zip']['sha256']==OLD_ZIP
    source={n:read_file(old,n) for n in prior['files']}
    assert all(rec(data)==prior['files'][n] for n,data in source.items())
    if a.prior_source_zip is not None:
        z=a.prior_source_zip.read_bytes(); assert sha(z)==OLD_ZIP and len(z)==90766
        with zipfile.ZipFile(a.prior_source_zip,'r') as zz:
            assert set(zz.namelist())==set(source) and all(zz.read(n)==d for n,d in source.items())
    # Correction is a separately allowlisted source-only folder. The old
    # original files remain authoritative for history and are not rewritten.
    contract=json.loads(read_file(HERE,'CORRECTION-INPUT-MANIFEST.json'))
    assert contract['prior_pr150_head']==OLD_PARENT and contract['current_main']==MAIN
    assert contract['source_only'] and not contract['driver_executed'] and not contract['build_or_socket_executed']
    for n,row in contract['review_files'].items():
        data=read_file(HERE,n)
        assert rec(data)==row and b'\x00' not in data
        data.decode('utf-8')
        if n.endswith('.py'): ast.parse(data, filename=Path(n).name)
    old_driver=source[OLD_DRIVER]
    new_driver=read_file(HERE,contract['new_driver_path'])
    patch=read_file(HERE,contract['driver_patch_path'])
    derived,hunks=replay(old_driver,patch)
    assert derived==new_driver
    old_ast=ast.parse(old_driver)
    new_ast=ast.parse(new_driver)
    old_guards=disabled_guard_ast(old_ast)
    new_guards=disabled_guard_ast(new_ast)
    assert old_guards==new_guards
    def is_inner_run(node):
        return isinstance(node,ast.FunctionDef) and node.name=='_run_owned_cases'
    assert [ast.dump(n) for n in old_ast.body if not is_inner_run(n)]==[ast.dump(n) for n in new_ast.body if not is_inner_run(n)]
    old_run=next(n for n in old_ast.body if is_inner_run(n));new_run=next(n for n in new_ast.body if is_inner_run(n))
    assert [ast.dump(n) for n in old_run.body if isinstance(n,ast.FunctionDef) and n.name!='launch']==[ast.dump(n) for n in new_run.body if isinstance(n,ast.FunctionDef) and n.name!='launch']
    old_try=next(n for n in old_run.body if isinstance(n,ast.Try));new_try=next(n for n in new_run.body if isinstance(n,ast.Try))
    assert [ast.dump(n) for n in old_try.body]==[ast.dump(n) for n in new_try.body]
    old_c=json.loads(source[OLD_CONTRACT]);assert contract['unchanged_contract_path']==OLD_CONTRACT
    new_c_raw=source[OLD_CONTRACT];new_c=json.loads(new_c_raw)
    assert sha(new_c_raw)==contract['unchanged_contract_sha256']
    assert contract['unchanged_helper_path']==PREFIX+'fault-fixture/driver-draft/h2_local_probes.py'
    assert sha(source[contract['unchanged_helper_path']])==contract['unchanged_helper_sha256']
    # Technical protocol/lifecycle expectations remain exact. Any new
    # source-review metadata must not be mistaken for actual results.
    for key in ('expected_accepts','expected_totals','expected_provider_stderr_lines','future_build_roles',
                'provider_fixture_v2_patch_sha256','provider_fixture_v2_source_sha256',
                'provider_expected_setup_contract_sha256','helper_source_sha256'):
        assert old_c[key]==new_c[key], key
    assert new_c['actual_native_results'] is None and new_c['future_actual_build_receipt'] is None
    assert new_c['actual_compiler_calls']==0 and new_c['actual_socket_cases']==0
    assert sha(new_c_raw).encode() in new_driver
    assert contract['expected_new_driver_sha256']==sha(new_driver)
    # Bind the remote read-only Git blob observation to the exact frozen 27.
    remote=json.loads(read_file(HERE,'REMOTE-FROZEN-27-PINS.json'))
    assert remote['prior_head']==OLD_PARENT and remote['current_main']==MAIN
    assert remote['all_27_remote_git_blobs_match'] and len(remote['prior_remote_git_blobs'])==27
    assert {x['path']:x['actual_git_blob'] for x in remote['prior_remote_git_blobs']}=={n:r['git_blob'] for n,r in prior['files'].items()}
    # Verify the original 27 sources again after all review reads.
    assert all(read_file(old,n)==d for n,d in source.items())
    result={'status':'SOURCE_ONLY_HASH_AST_AND_EXACT_TEXT_REPLAY_NOT_EXECUTED',
            'prior_head':OLD_PARENT,'current_main':MAIN,'prior_27_local_remote_blobs_exact':True,
            'prior_zip_bytes_and_sha_exact':True if a.prior_source_zip is not None else None,'old_source_unmodified':True,
            'corrected_review_asset_count_verified':len(contract['review_files']),
            'corrected_source_sha256':sha(new_driver),'corrected_source_git_blob':git_blob(new_driver),
            'unchanged_contract_sha256':sha(new_c_raw),'exact_driver_patch_replay_hunks':hunks,
            'old_disabled_guards':old_guards,'new_disabled_guards':new_guards,
            'unchanged_technical_expected_contract':True,'unchanged_case_body_and_nonlaunch_helpers_ast':True,'independent_static_qa_required':True,
            'driver_imported_or_executed':False,'cleanup_runtime_tested':False,'compiler_invoked':False,
            'native_builds':0,'socket_cases':0,'public_peer_access':False,'current_authority':False}
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=='__main__': main()
