"""BK006 exact read-only source/hash/AST preflight. Never invokes Blood/runner.
No model evaluation, compiler, toolchain executable, socket/OS or clock test.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import zipfile

HERE=Path(__file__).resolve().parent
PRIOR='e3a81fdc9756d629ba0a93268de85302fe7bdc2d'
MAIN='fb8ce7d40367391934c8b81b61880b3acd3ef39d'
PREFIX='blood-port/archive-lifecycle-failure-deadline-source-only/'
MODEL=PREFIX+'deadline/deadline_numeric_model_tests.blood'
MODEL_SHA='638d50de85ec4ec61e90b355faf719a5083a28c070d80247f7fbe9b4da1970a6'
MODEL_BLOB='0843f4618b6b6386a060906c6823f29b6a1e6a4a'
STAGE_MANIFEST_SHA='4e9763a02d5252152a06f4bb371ce964ccfa6a8972e654b24962c8a74ce4b995'
TOOL_RECEIPT_SHA='a3159313678823cf6648abbbb671627c131832e0462b9b7c6c66435f98be6685'
GUARD_SHA='1622408a8653b19a9f7c0da4cecf837e43398ca673d3d300482d128e329d48cb'
PLAN_SHA='968de68f5123503a3cc6537ee51999b0f13a958a5681b7c0a0c328cc63ca9bf4'
STUB_SHA='949c02ce052f594d66a22c047170fc4324144bbd75afc1d88a70ad04caa0620e'
ZIP_HASHES=['60049b724409ade704823dfe1a9671c5385c6ab69fe4e4c2c542b18b5e39325e','5366a1e2f225ae6e8e892f6fda9606c62b26bc866f6b91dc019ab9c66b0a9c7b','091110e1f1431d0d9f9b4efb26ac7b626598c36dd7573b02d41fecfed9a083b0']
MANIFEST_HASHES=['95c954e68c3c9fde41e7c70acc538c830b4c155eb5beb1862de1e568574c50c4','1cdc3983d34777979a8b43c0cbc9e23cc5d69f5555eff901777de1d6b99f849a','37c0eb5e42bb7784b239deaedb7b4887add2de25de44ba1dea8cd176703a9cec']

def sha(b):return hashlib.sha256(b).hexdigest()
def row(b):return {'bytes':len(b),'sha256':sha(b),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}

def read(root,name):
    p=root;parts=Path(name)
    assert parts.parts and not parts.is_absolute() and '..' not in parts.parts
    for part in parts.parts:p=p/part;assert not p.is_symlink(),p
    assert p.is_file(),p
    return p.read_bytes()

def exact_text(name,expected):
    b=read(HERE,name);assert sha(b)==expected,name;return b

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prior-source-root',type=Path,nargs=3,required=True,help='original27, inner16, outer17 repo/package roots')
    p.add_argument('--prior-source-manifest',type=Path,nargs=3,required=True,help='exact three frozen external manifest maps')
    p.add_argument('--prior-source-zip',type=Path,nargs=3,required=True,help='exact three frozen source-only ZIPs, never executed')
    a=p.parse_args()
    cfg=json.loads(read(HERE,'BK006-INPUT-MANIFEST.json'))
    assert cfg['prior_pr150_head']==PRIOR and cfg['current_main']==MAIN
    assert cfg['source_only'] and cfg['compile_lint_test_invocations']==0 and cfg['runtime_or_clock_or_socket_executions']==0
    complete={};sources={}
    for root,m,z,expected_m,expected_z in zip(a.prior_source_root,a.prior_source_manifest,a.prior_source_zip,MANIFEST_HASHES,ZIP_HASHES):
        map_bytes=m.read_bytes();assert sha(map_bytes)==expected_m
        files=json.loads(map_bytes)['files'];assert not (set(files)&set(complete));complete.update(files)
        assert sha(z.read_bytes())==expected_z
        for n,r in files.items():
            b=read(root,n);assert row(b)==r;sources[n]=b
        with zipfile.ZipFile(z,'r') as zz:
            assert len(zz.namelist())==len(files) and set(zz.namelist())==set(files) and all(zz.read(n)==sources[n] for n in files)
    assert len(complete)==60 and complete==cfg['frozen60_file_map']
    remote=json.loads(read(HERE,'provenance/REMOTE-FROZEN-60-PINS.json'))
    assert remote['prior_pr150_head']==PRIOR and remote['current_main']==MAIN and remote['all_60_remote_git_blobs_match']
    assert {x['path']:x['actual_git_blob'] for x in remote['prior_remote_git_blobs']}=={n:r['git_blob'] for n,r in complete.items()}
    for n,r in cfg['review_files'].items():
        b=read(HERE,n);assert row(b)==r and b'\x00' not in b;b.decode('utf-8')
        if n.endswith('.py'):ast.parse(b,filename=Path(n).name)
    stage_raw=exact_text('STAGE-MANIFEST.json',STAGE_MANIFEST_SHA);stage=json.loads(stage_raw)
    assert stage['prior_frozen_pr150_head']==PRIOR and stage['main']==MAIN and stage['capabilities']==[] and stage['explicit_dependencies']==[]
    assert stage['toolchain']=='0.0.22' and stage['workspace_member']=='deadline-model' and stage['tests_executed']==0 and stage['compiler_or_toolchain_invocations']==0
    stage_files={x['path']:x for x in stage['staged_files']};assert len(stage_files)==3
    workspace=HERE/'workspace';actual=set()
    for f in workspace.rglob('*'):
        assert not f.is_symlink()
        if f.is_file():actual.add(f.relative_to(workspace).as_posix())
        else:assert f.is_dir()
    assert actual==set(stage_files)=={'workspace.blood','deadline-model/package.blood','deadline-model/deadline_numeric_model_tests.blood'}
    for name,pin in stage_files.items():assert row(read(workspace,name))=={k:pin[k] for k in ('bytes','sha256','git_blob')}
    model=read(workspace,'deadline-model/deadline_numeric_model_tests.blood');assert model==sources[MODEL] and sha(model)==MODEL_SHA and row(model)['git_blob']==MODEL_BLOB and len(model)==5020
    assert read(workspace,'workspace.blood')==b'Workspace { members: ["deadline-model"], toolchain: "0.0.22" }\n'
    package=read(workspace,'deadline-model/package.blood');assert b'caps: []' in package and b'dependencies' not in package and b'name: "kaspa_archive_bk005_deadline_model"' in package
    uncommented=re.sub(rb'//[^\n]*',b'',model)
    assert not re.search(rb'\b(?:needs|Clock|Net|Fs|Process|IO|FFI|Socket|read|write)\b',uncommented)
    assert set(re.findall(rb'\bstd\.[a-zA-Z_]+\.[a-zA-Z_]+',uncommented))=={b'std.num.min'}
    tests=re.findall(rb'test "([^\n"]+)" \{([^}]*?)\}',model,re.S)
    named=[{'name':n.decode(),'proposed_assertions':len(re.findall(rb'^\s+assert ',b,re.M))} for n,b in tests]
    assert named==stage['test_groups'] and [x['proposed_assertions'] for x in named]==[6,6,15,9,5] and sum(x['proposed_assertions'] for x in named)==41
    network=exact_text('PROPOSED-ONE-SHOT-PLAN-v2.md',PLAN_SHA);guard=exact_text('harness-guard/QUALIFIED-ONE-SHOT-GUARD-v2.md',GUARD_SHA)
    for v in ('--format json test deadline-model --engine vm --timeout 60','--format json test deadline-model --engine native --release --timeout 60','check deadline-model --all-errors --no-color','lint deadline-model --no-color'):
        assert v.encode() in network and v.encode() in guard,v
    stub=ast.parse(exact_text('harness-guard/disabled_launcher.py',STUB_SHA))
    approved=[n for n in stub.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='APPROVED' for t in n.targets)]
    assert len(approved)==1 and isinstance(approved[0].value,ast.Constant) and approved[0].value.value is False
    assert not any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(stub))
    fn=next(n for n in stub.body if isinstance(n,ast.FunctionDef) and n.name=='main');assert len(fn.body)==1 and isinstance(fn.body[0],ast.Raise)
    assert all(isinstance(n.func,ast.Name) and n.func.id in ('RuntimeError','SystemExit') for n in ast.walk(stub) if isinstance(n,ast.Call))
    tools=json.loads(exact_text('provenance/STATIC-TOOLCHAIN-CAPACITY-RECEIPT.json',TOOL_RECEIPT_SHA));assert tools['actual_compiler_calls']==tools['actual_test_cases']==tools['actual_native_builds']==tools['actual_socket_cases']==0 and not tools['actual_current_toolchain_invocation']
    assert len(tools['archive_members_67_exact_local_and_previous_pin'])==67 and tools['std_resource_file_count']==241 and tools['unpacked_distribution_exact_no_extra_regular_files']
    assert tools['actual_future_loaded_library_closure'] is None and tools['actual_future_target_cpu_or_codegen_link_argv'] is None and tools['actual_future_isolation_resource_cap_enforced'] is None
    assert tools['current_capacity']['cgroup_values_unavailable_do_not_imply_no_limit']
    qa=json.loads(read(HERE,cfg['independent_qa_path']));assert qa['actual_tests_executed']==0 and qa['actual_assertions_executed']==0 and qa['actual_engine_results'] is None
    assert len(qa['manual_derived_expected_groups'])==5 and sum(len(g['assertions']) for g in qa['manual_derived_expected_groups'])==41 and all(a['actual_test_result'] is None for g in qa['manual_derived_expected_groups'] for a in g['assertions'])
    assert cfg['hash_semantic_lane_final_receipt_available'] is False and cfg['hash_lane_preliminary_not_credited'] is True
    for root,m in zip(a.prior_source_root,a.prior_source_manifest):
        for n in json.loads(m.read_text())['files']:assert read(root,n)==sources[n]
    assert all(row(read(workspace,n))=={k:r[k] for k in ('bytes','sha256','git_blob')} for n,r in stage_files.items())
    print(json.dumps({'status':'SOURCE_ONLY_HASH_AST_STATIC_SOURCE_COUNTS_NOT_EXECUTED','prior_pr150_head':PRIOR,'current_main':MAIN,'old60_local_remote_zip_and_manifest_exact':True,'prior_sources_unchanged':True,'stage_file_count':3,'stage_exact_and_immutable':True,'original_model_git_blob':MODEL_BLOB,'original_model_sha256':MODEL_SHA,'package_caps':[],'explicit_dependencies':[],'named_source_groups':named,'source_assertions_count':41,'actual_tests_executed':0,'actual_assertions_executed':0,'actual_compiler_or_toolchain_invocations':0,'actual_native_builds':0,'actual_vm_or_native_results':None,'actual_socket_or_clock_observations':0,'exact_V2_command_text_alignment_no_execution':True,'disabled_stub_ast_parse_only':True,'toolchain_receipt_rehashed_not_executed':True,'future_resource_isolation_enforceability_verified':False,'hash_lane_preliminary_not_credited':True,'review_files_verified':len(cfg['review_files']),'current_authority':False},sort_keys=True,indent=2))

if __name__=='__main__':main()
