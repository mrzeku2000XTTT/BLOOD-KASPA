#!/usr/bin/env python3
"""Exact in-memory source map; no stage unless explicitly requested."""
import argparse,hashlib,json,pathlib,re,sys
H=lambda b:hashlib.sha256(b).hexdigest()
HERE=pathlib.Path(__file__).resolve().parent
PRIOR_MANIFEST='b0de26b7fadbfe017ec7f13d2abfa362a01592af3e52812fa7bce00318ec7ec1'
PRIOR_SCOPE='93636cffaf02f32b9032827267b23d12af9fb7d5b91fef6b575dfb217c460d17'
DEPENDENCIES={
 'peer-message-stream/stream':['package.blood','envelope.blood','stream.blood'],
 'peer-message-stream/deps/grpc-record':['package.blood','record.blood'],
 'peer-message-stream/deps/peer-handshake':['package.blood','exchange.blood','policy.blood','wire.blood'],
 'peer-message-stream/deps/p2p-codec':['package.blood','keepalive.blood'],
 'peer-header-transport/transport':['package.blood','wire.blood','public_fixture.blood'],
 'peer-header-transport/deps/header-parser':['package.blood','header.blood','hash.blood','parse.blood']}
UNCOPIED=['peer-message-stream/stream/stream_tests.blood','peer-header-transport/transport/wire_tests.blood']
BASE_GUARD=['package.blood','preflight.blood','proof_slice.blood','locator_slice.blood','pow.blood','target.blood','fixture_headers.blood','guard_tests.blood']
EXTRA=['extra_guard_tests.blood','extra_proof_tests.blood','proof_fixture_data.blood']
MOVE_BASE=b'namespace kaspa.captureguard\n'
PRIVACY_BASE=b'namespace guardprivacy\npub fn probe()->u8{kaspa.captureguard.main()}\n'
PRIVACY_DESCRIPTOR=b'Package{name:"guardprivacy",src:".",caps:[],deps:[Dep{name:"kaspa_tn10_pure_capture_guard_proposal",source:.Path{path:"../capture-guard"}}]}\n'
MEMBERS=['capture-guard',*DEPENDENCIES,'guardprivacy']
WORKSPACE=('Workspace {members: ['+','.join(json.dumps(m) for m in MEMBERS)+'],toolchain:"0.0.22"}\n').encode()
PATCHES=[
('.InitialLocator | .FinalLocator=>raw_message(53,0,[]),','.InitialLocator=>raw_message(53,0,[]),\n        .FinalLocator=>{if kaspa.captureproof.completed_counts(g.proof).is_none(){return .None};raw_message(53,0,[])},'),
('if rows.len()!=b.count || rows.len()==0 || rows.len()>CHUNK_HEADERS ||\n        rows.len()>MAX_RANGE_HEADERS-g.range_headers.len(){return .Some(.Bounds)}','if g.range_headers.len()>MAX_RANGE_HEADERS || g.range_canonical>MAX_RANGE_CANONICAL{return .Some(.Bounds)}\n    if rows.len()!=b.count || rows.len()==0 || rows.len()>CHUNK_HEADERS ||\n        rows.len()>MAX_RANGE_HEADERS-g.range_headers.len(){return .Some(.Bounds)}'),
('}else{\n            if l[l.len()-1]!=g.locator[g.locator.len()-1]','}else{\n            if kaspa.captureproof.completed_counts(g.proof).is_none(){return no_event(mut g,.Proof)}\n            if l[l.len()-1]!=g.locator[g.locator.len()-1]'),
('if g.stage!=.FinalLocatorSend || g.pending.is_some(){return no_event(mut g,.Order)}\n    g.stage=.ReadyCloseWithoutFinal;','if g.stage!=.FinalLocatorSend || g.pending.is_some(){return no_event(mut g,.Order)}\n    if kaspa.captureproof.completed_counts(g.proof).is_none(){return no_event(mut g,.Proof)}\n    g.stage=.ReadyCloseWithoutFinal;'),
('if g.stage==.ReadyCloseWithFinal{g.stage=.CompleteWithFinal}\n    else if g.stage==.ReadyCloseWithoutFinal{g.stage=.CompleteWithoutFinal}','if g.stage==.ReadyCloseWithFinal || g.stage==.ReadyCloseWithoutFinal{\n        if kaspa.captureproof.completed_counts(g.proof).is_none(){return no_event(mut g,.Proof)}\n    }\n    if g.stage==.ReadyCloseWithFinal{g.stage=.CompleteWithFinal}\n    else if g.stage==.ReadyCloseWithoutFinal{g.stage=.CompleteWithoutFinal}')]
def source_map(port,prior):
    manifest=(prior/'PACKAGE-SHA256.txt').read_bytes();assert H(manifest)==PRIOR_MANIFEST
    for line in manifest.decode().splitlines():
        pin,name=line.split('  ',1);assert '/' not in name and H((prior/name).read_bytes())==pin,name
    assert H((prior/'SCOPE-CHECK.json').read_bytes())==PRIOR_SCOPE
    scope=json.loads((prior/'SCOPE-CHECK.json').read_text())
    for f,v in scope['blood_source_pins'].items():assert H((port/f).read_bytes())==v,f
    for d,v in scope['capability_free_intended_dependency_descriptors'].items():
        assert H((port/d/'package.blood').read_bytes())==v,d
    guard=(prior/'guard.blood').read_text()
    for a,b in PATCHES:
        assert guard.count(a)==1,a;guard=guard.replace(a,b,1)
    assert (HERE/'guard_overlay.blood').read_text()==guard
    fixture=(prior/'fixture_headers.blood').read_text()
    part=fixture[fixture.index('priv fn fixture_header_250('):fixture.index('priv fn fixture_header_249(')]
    assert (HERE/'proof_fixture_data.blood').read_text()==('// Exact existing public reencoding, renamed private helper for structural bounds tests.\nnamespace kaspa.captureproof\n'+part.replace('fixture_header_250','proof_fixture_header_250',1))
    files={};origins={}
    def add(dest,bytes_,origin):
        assert dest not in files and not pathlib.PurePosixPath(dest).is_absolute() and '..' not in pathlib.PurePosixPath(dest).parts
        files[dest]=bytes_;origins[dest]=origin
    for f in BASE_GUARD:add('capture-guard/'+f,(prior/f).read_bytes(),'prior_guard/'+f)
    add('capture-guard/guard.blood',(HERE/'guard_overlay.blood').read_bytes(),'runner_overlay/guard_overlay.blood')
    for f in EXTRA:add('capture-guard/'+f,(HERE/f).read_bytes(),'runner_overlay/'+f)
    add('capture-guard/move_probe.blood',MOVE_BASE,'generated_empty_private_probe_baseline')
    for d,names in DEPENDENCIES.items():
        for n in names:add(d+'/'+n,(port/d/n).read_bytes(),'existing_blood_port/'+d+'/'+n)
    add('guardprivacy/package.blood',PRIVACY_DESCRIPTOR,'generated_privacy_probe_descriptor')
    add('guardprivacy/probe.blood',PRIVACY_BASE,'generated_privacy_positive_baseline')
    add('workspace.blood',WORKSPACE,'generated_workspace_descriptor')
    tests=[]
    for path,x in sorted(files.items()):
        if path.startswith('capture-guard/'):
            tests.extend(re.findall(r'^test\s+"([^"]+)"',x.decode(),re.M))
        assert path.endswith('.blood')
        if path.endswith('package.blood'):assert re.search(rb'caps\s*:\s*\[\s*\]',x)
    assert len(tests)==26 and len(set(tests))==26
    rows=[{'path':p,'sha256':H(x),'bytes':len(x),'source':origins[p]}for p,x in sorted(files.items())]
    ledger=''.join(f"{r['sha256']}  {r['path']}\n" for r in rows)
    plan={'scope':'in-memory exact tiny source closure; no stage allocated, no compiler/runtime',
          'prior_manifest_sha256':PRIOR_MANIFEST,'prior_static_scope_sha256':PRIOR_SCOPE,
          'source_files':len(rows),'source_bytes':sum(r['bytes']for r in rows),'stage_ledger_sha256':H(ledger.encode()),
          'files':rows,'omitted_existing_dependency_unit_tests':UNCOPIED,'workspace_members':MEMBERS,
          'fresh_guard_test_names':tests,'test_count_unrun':len(tests),
          'blood_compile':False,'network':False,'authority':False}
    return files,plan
def verify_plan(port,prior):
    files,plan=source_map(port,prior)
    assert json.loads((HERE/'STAGE-PLAN.json').read_text())==plan
    return files,plan
def stage_verify(stage,plan):
    f={p.relative_to(stage).as_posix():H(p.read_bytes())for p in stage.rglob('*')if p.is_file() and not p.is_symlink()}
    assert not any(p.is_symlink() for p in stage.rglob('*'))
    assert f=={r['path']:r['sha256']for r in plan['files']},'stage differs from exact frozen ledger'
def materialize(files,plan,stage):
    assert not stage.exists(), 'fresh stage required; never modify existing stage'
    stage.mkdir(mode=0o700,parents=False)
    for p,x in sorted(files.items()):
        dest=stage/p;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb')as f:f.write(x)
    stage_verify(stage,plan)
if __name__=='__main__':
    q=argparse.ArgumentParser();q.add_argument('port',type=pathlib.Path);q.add_argument('prior',type=pathlib.Path)
    g=q.add_mutually_exclusive_group();g.add_argument('--make-plan',action='store_true');g.add_argument('--materialize',type=pathlib.Path);g.add_argument('--verify-stage',type=pathlib.Path)
    a=q.parse_args()
    if a.make_plan:
        _,plan=source_map(a.port,a.prior)
    else:
        files,plan=verify_plan(a.port,a.prior)
        if a.materialize:materialize(files,plan,a.materialize)
        if a.verify_stage:stage_verify(a.verify_stage,plan)
    print(json.dumps(plan,indent=2,sort_keys=True))
