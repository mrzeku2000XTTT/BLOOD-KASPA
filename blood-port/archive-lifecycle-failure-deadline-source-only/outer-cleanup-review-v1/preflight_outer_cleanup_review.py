"""BK005 outer correction: file hashes, AST parse and in-memory text replay only.

No import or execution of original/overlay/driver, no subprocess invokes,
no OS process creation/cleanup, no compile/socket, no accepted-output writes.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
PRIOR = '17688705ff67c0b51ae77c16fc2b51c3d22251c7'
MAIN = '641fa30e5e6724e716503c0cb024d86acb820d20'
OLD_27_MANIFEST = '95c954e68c3c9fde41e7c70acc538c830b4c155eb5beb1862de1e568574c50c4'
INNER_16_MANIFEST = '1cdc3983d34777979a8b43c0cbc9e23cc5d69f5555eff901777de1d6b99f849a'
OLD_27_ZIP = '60049b724409ade704823dfe1a9671c5385c6ab69fe4e4c2c542b18b5e39325e'
INNER_16_ZIP = '5366a1e2f225ae6e8e892f6fda9606c62b26bc866f6b91dc019ab9c66b0a9c7b'
OLD_OUTER_PATH = 'blood-port/archive-live-on-demand-peer/verify_live.py'
OLD_OUTER_SHA = '4cb121ef160b0d049230d1623ae4f6a0d7823ea996abfdc542d09e24fd243489'
OLD_OUTER_BLOB = '553ae093e412231ce71a292681ebf63b1f79e2d1'
PREFIX = 'blood-port/archive-lifecycle-failure-deadline-source-only/'


def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def row(data):return {'bytes':len(data),'sha256':sha(data),'git_blob':blob(data)}


def read(root,relative):
    rel=Path(relative)
    assert rel.parts and not rel.is_absolute() and '..' not in rel.parts
    p=root
    for n in rel.parts:
        p=p/n;assert not p.is_symlink(),p
    assert p.is_file(),p
    return p.read_bytes()


def replay(old,patch):
    src=old.splitlines(keepends=True);d=patch.splitlines(keepends=True)
    assert d[0].startswith(b'--- ') and d[1].startswith(b'+++ ')
    cursor=0;out=[];idx=2;hunks=0
    while idx<len(d):
        m=re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n',d[idx])
        assert m,d[idx]
        a,b,c,e=(int(v or b'1') for v in m.groups())
        # Unified diffs may represent an insertion as an old zero-count hunk.
        begin=a-1 if b else a
        assert begin>=cursor
        out.extend(src[cursor:begin]);cursor=begin
        assert len(out)==(c-1 if e else c)
        old_n=new_n=0;idx+=1
        while idx<len(d) and not d[idx].startswith(b'@@ '):
            tag,line=d[idx][:1],d[idx][1:];assert tag in (b' ',b'-',b'+')
            if tag in (b' ',b'-'):
                assert src[cursor]==line,(hunks,cursor);cursor+=1;old_n+=1
            if tag in (b' ',b'+'):
                out.append(line);new_n+=1
            idx+=1
        assert (old_n,new_n)==(b,e);hunks+=1
    assert hunks>0
    return b''.join(out+src[cursor:]),hunks


def maybe_zip(path,expected_hash,expected,content):
    if path is None:return None
    raw=path.read_bytes();assert sha(raw)==expected_hash
    with zipfile.ZipFile(path,'r') as zz:
        assert len(zz.namelist())==len(expected) and set(zz.namelist())==set(expected)
        assert all(zz.read(n)==content[n] for n in expected)
    return True


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original-27-root',type=Path,required=True,help='exact frozen repo/package root with original 27 source files')
    p.add_argument('--inner-16-root',type=Path,required=True,help='exact frozen repo/package root with corrected inner 16 source files')
    p.add_argument('--original-27-manifest',type=Path,required=False,help='optional exact original external package manifest')
    p.add_argument('--inner-16-manifest',type=Path,required=False,help='optional exact inner external package manifest')
    p.add_argument('--original-27-zip',type=Path,required=False)
    p.add_argument('--inner-16-zip',type=Path,required=False)
    p.add_argument('--frozen-harness-source-root',type=Path,required=True,help='exact frozen repo source for three historical harness source TEXT pins; never imported')
    a=p.parse_args()
    roots=(a.original_27_root.resolve(strict=True),a.inner_16_root.resolve(strict=True))
    cfg=json.loads(read(HERE,'OUTER-CORRECTION-INPUT-MANIFEST.json'))
    assert cfg['prior_pr150_head']==PRIOR and cfg['current_main']==MAIN
    assert cfg['source_only'] and not cfg['actual_outer_or_inner_driver_executed'] and not cfg['build_or_socket_executed']
    maps=(cfg['frozen_original_27_files'],cfg['frozen_inner_16_files'])
    assert len(maps[0])==27 and len(maps[1])==16 and len(set(maps[0])|set(maps[1]))==43
    manifest_inputs=((a.original_27_manifest,OLD_27_MANIFEST),(a.inner_16_manifest,INNER_16_MANIFEST))
    for (path,expected),files in zip(manifest_inputs,maps):
        if path is not None:
            b=path.read_bytes();assert sha(b)==expected and json.loads(b)['files']==files
    saved={}
    for root,files in zip(roots,maps):
        for n,r in files.items():
            b=read(root,n);assert row(b)==r,n;saved[n]=b
    zip_status=[maybe_zip(a.original_27_zip,OLD_27_ZIP,maps[0],saved),maybe_zip(a.inner_16_zip,INNER_16_ZIP,maps[1],saved)]
    source_root=a.frozen_harness_source_root.resolve(strict=True)
    pins=json.loads(read(HERE,'FROZEN-OUTER-SOURCE-PINS.json'));assert pins['prior_head']==PRIOR and len(pins['source_pins'])==3
    original_sources={}
    for n,want in pins['source_pins'].items():
        b=read(source_root,n);assert row(b)=={k:want[k] for k in ('bytes','sha256','git_blob')};original_sources[n]=b
    original=original_sources[OLD_OUTER_PATH];assert row(original)=={'bytes':10616,'sha256':OLD_OUTER_SHA,'git_blob':OLD_OUTER_BLOB}
    ast.parse(original,filename='frozen_original_outer.py')
    for name,r in cfg['review_files'].items():
        b=read(HERE,name);assert row(b)==r and b'\x00' not in b
        b.decode('utf-8')
        if name.endswith('.py'):ast.parse(b,filename=Path(name).name)
    # Exact corrected outer source/patch mode is selected only by the
    # independent reviewed manifest, not by an executable runtime entry.
    new=read(HERE,cfg['outer_corrected_source_path'])
    assert sha(new)==cfg['outer_corrected_source_sha256']
    patch=read(HERE,cfg['outer_patch_path']) if cfg.get('outer_patch_path') else None
    hunks=None
    if patch is not None:
        candidate,hunks=replay(original,patch)
        assert candidate==new
    # Parse syntax only, never import the outer candidate or inner source.
    tree=ast.parse(new,filename='outer_source_review_only.py')
    flags=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_OUTER_EXECUTION_ALLOWED' for t in n.targets)]
    assert len(flags)==1 and isinstance(flags[0].value,ast.Constant) and flags[0].value.value is False
    bindings={'INNER_DRIVER_SHA':PREFIX+'cleanup-review-v4/verify_h2_setup_cases_cleanup_review_v2.py','INNER_CONTRACT_SHA':PREFIX+'fault-fixture/driver-draft/DRIVER-EXPECTED-CONTRACT.json','INNER_HELPER_SHA':PREFIX+'fault-fixture/driver-draft/h2_local_probes.py'}
    for name,ref in bindings.items():
        match=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
        assert len(match)==1 and isinstance(match[0].value,ast.Constant) and match[0].value.value==sha(saved[ref])
    def fn(name):return next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    def non_doc(body):
        return body[1:] if body and isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and isinstance(body[0].value.value,str) else body
    for name in ('main','reviewed_inner','publish_complete_local_pair'):
        first=non_doc(fn(name).body)[0]
        assert isinstance(first,ast.If)
        assert any(isinstance(n,ast.Name) and n.id=='_OUTER_EXECUTION_ALLOWED' for n in ast.walk(first.test))
        assert any(isinstance(n,ast.Raise) for n in first.body)
    def direct_call(node,name):return isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id==name
    body=fn('main').body
    complete=[i for i,n in enumerate(body) if direct_call(n,'publish_complete_local_pair')]
    finalizers=[i for i,n in enumerate(body) if isinstance(n,ast.Try) and n.finalbody]
    assert len(complete)==1 and len(finalizers)==1 and complete[0]>finalizers[0]
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='publish_complete_local_pair' for n in ast.walk(body[finalizers[0]]))
    outer_launches=[n for n in ast.walk(fn('main')) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen']
    assert len(outer_launches)==2
    # No top-level executable dependency load; the disabled main and reviewed
    # helpers are not invoked by the parse itself.
    for n in tree.body:
        if not isinstance(n,(ast.FunctionDef,ast.Import,ast.ImportFrom)):
            assert not any(isinstance(q,ast.Call) and isinstance(q.func,ast.Attribute) and q.func.attr in ('run_path','exec_module','Popen') for q in ast.walk(n))
    remote=json.loads(read(HERE,'REMOTE-FROZEN-43-PINS.json'))
    assert remote['prior_head']==PRIOR and remote['current_main']==MAIN and remote['all_43_remote_git_blobs_match']
    assert {x['path']:x['actual_git_blob'] for x in remote['prior_remote_git_blobs']}=={n:r['git_blob'] for group in maps for n,r in group.items()}
    for root,files in zip(roots,maps):
        assert all(read(root,n)==saved[n] for n in files)
    assert all(read(source_root,n)==b for n,b in original_sources.items())
    print(json.dumps({'status':'SOURCE_ONLY_HASH_AST_TEXT_REPLAY_NOT_EXECUTED','prior_head':PRIOR,'current_main':MAIN,'prior_43_source_and_remote_pins_exact':True,'prior_original27_zip_exact':zip_status[0],'prior_inner16_zip_exact':zip_status[1], 'both_original_external_manifests_checked':all(path is not None for path,_ in manifest_inputs),'old_outer_source_sha256':OLD_OUTER_SHA,'exact_historical_source_dependency_pins':len(original_sources),'old_outer_source_git_blob':OLD_OUTER_BLOB,'new_outer_source_sha256':sha(new),'new_outer_source_git_blob':blob(new),'exact_patch_replay_hunks':hunks,'review_asset_count_verified':len(cfg['review_files']),'source_text_ast_parse_only':True,'three_outer_disabled_entry_guards_static':True,'old_inner_driver_contract_helper_pinned_in_new_source':True,'accepted_pair_call_after_finalizer_only_static':True,'outer_Popen_sites_in_source':len(outer_launches),'old_sources_untouched':True,'outer_or_inner_imported_or_executed':False,'actual_runtime_cleanup_tested':False,'actual_accepted_capture_or_receipt_writes':False,'compiler_invoked':False,'native_builds':0,'socket_cases':0,'public_peer_access':False,'current_authority':False},sort_keys=True,indent=2))

if __name__=='__main__':main()
