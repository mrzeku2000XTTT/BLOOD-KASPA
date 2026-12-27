#!/usr/bin/env python3
"""Static source/pin checks only. No compiler, network or execution of Blood."""
import hashlib,json,pathlib,re,sys,subprocess
P=pathlib.Path(sys.argv[1]);R=pathlib.Path(sys.argv[2]);A=pathlib.Path(sys.argv[3])
H=lambda b:hashlib.sha256(b).hexdigest()
here=pathlib.Path(__file__).resolve().parent
bp={
 'peer-pruning-wire-sync/core/wire.blood':'59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc',
 'peer-ibd-session/session/session.blood':'2644220e96497a42639d895051bbe432cb6f268d105154fae12a2265b83bdce9',
 'peer-header-transport/transport/wire.blood':'5cdfdff84c0e4b2c7a7e863ce6206f905cbfcc5a233be2a0520549b13e0aaf2c',
 'peer-message-stream/stream/envelope.blood':'dcaf7c0e90fcf3a394c07b6272ee5c2fcf97d2930124b47ee176413db139dbc9',
 'peer-header-transport/deps/header-parser/header.blood':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5',
 'pow-validation/header.blood':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5',
 'pow-validation/pow.blood':'ff96f5828e13cad3cb30b1cea2885b77dd4cfdee5545bdb64e713637539a4ed1',
 'pow-validation/target.blood':'ce91d6971e207b63b5f5c91feda9f7270a96c8748bbd291ebbdc5a66b0c0205d'}
rp={
 'consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e',
 'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
 'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs':'7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767',
 'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
 'protocol/flows/src/ibd/proof.rs':'a814063d2b6ae03797d202363d8759f0094c57f60c26481fab545be71b557303',
 'protocol/flows/src/v10/request_headers.rs':'f4273f53bdbcfebaf4a7650f0159c29595600d3241d14d5bee092595197cb8a9',
 'protocol/flows/src/v10/request_ibd_chain_block_locator.rs':'fa353c8fe5a83353fdf09d2487405f6504de614b9ba0bb6c3a509e8ba3cac77b',
 'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
 'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
 'consensus/src/processes/pruning_proof/validate.rs':'b63bb0528b6288a02bb45a51d6153bca76abcb511ffce157c749882d7578ca3f'}
for root,d in [(P,bp),(R,rp)]:
    for f,expected in d.items():assert H((root/f).read_bytes())==expected,f
assert 'BLOCK_VERSION: u16 = 2' in (R/'consensus/core/src/constants.rs').read_text()
assert 'expected_relay_block_version = self.ctx.config.block_version()' in (R/'protocol/flows/src/ibd/flow.rs').read_text()
assert 'self.check_header_version(header)?;' in (R/'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs').read_text()
assert subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
assert H((A/'REQUEST-CONTRACT.json').read_bytes())=='573200d5ca0dbed8d3f9d8dcd1e44b63ba81b780f53021c99344c7b3e7c7900b'
for f in ['pow.blood','target.blood']:
    assert (here/f).read_bytes()==(P/'pow-validation'/f).read_bytes()
core=(P/'peer-pruning-wire-sync/core/wire.blood').read_text()
piece=core.split('// Snapshot stream of actual protobuf UTXO rows.')[0].replace('namespace kaspa.pruningwire','namespace kaspa.captureproof',1)
for name in ['MAX_UTXO_ROWS','MAX_UTXO_CHUNKS','SMT_CHUNK','SMT_WINDOW','SMT_PROOF_INTERVAL','MAX_SMT_ROWS','MAX_SMT_CHUNKS']:
    piece,n=re.subn(r'^pub const '+name+r':u64=\d+\n','',piece,flags=re.M);assert n==1
i=piece.index('priv fn less(');j=piece.index('// Exact PruningPointProofChunk');piece=piece[:i]+piece[j:]
assert (here/'proof_slice.blood').read_text().split('// Guard-only pure extensions')[0]==piece
session=(P/'peer-ibd-session/session/session.blood').read_text()
f1=session[session.index('fn cp(data:'):session.index('fn request(field:')]
f2=session[session.index('pub fn decode_locator('):session.index('fn result()')]
assert (here/'locator_slice.blood').read_text()=='// Exact pure locator and hash-pair source slice; no IBD status API.\nnamespace kaspa.captureguard\nconst MAX_LOCATOR:u64=64\n'+f1+f2
# Dependency descriptors, not compiler resolution: all intended direct and
# transitive source-package descriptors are capability-free.
deps=['peer-message-stream/stream','peer-message-stream/deps/grpc-record',
      'peer-message-stream/deps/peer-handshake','peer-message-stream/deps/p2p-codec',
      'peer-header-transport/transport','peer-header-transport/deps/header-parser']
dp={}
for d in deps:
    p=P/d/'package.blood';assert re.search(r'caps\s*:\s*\[\s*\]',p.read_text()),d;dp[d]=H(p.read_bytes())
src={p.name:re.sub(r'//[^\n]*','',p.read_text()) for p in here.glob('*.blood')}
for name,code in src.items():
    assert not re.search(r'\b(needs|provide|std\.sys|\.Net|\.Fs|\.Env|http\.HostLookup|grpc\.Channel)\b',code),name
guard=src['guard.blood']
for m in ['pub fn main()->u8{3}', 'priv struct Guard{','priv struct NextWire{',
          'priv fn start_for_fixture(', 'priv fn issue_next(', 'move t:NextWire',
          'priv fn record_closed_for_fixture(', 'priv fn receive_wire(',
          'priv fn review(', 'actual_predecessor_authority:false',
          'original_validator_run:false','current_adoption:false',
          'ReadyCloseWithFinal','ReadyCloseWithoutFinal','if m.request_id!=0',
          'if m.response_id!=route','kaspa.captureproof.receive_proof','header_chunk_budget(m.payload,true)',
          'kaspa.pow_validation.check_claimed_header','ORIGINAL_TN10_CURRENT_VERSION:u16=2',
          'ENVELOPE_MAX','APP_OPERATION_MAX:u64=67108864','ABSOLUTE_MS:u64=900000',
          'WAIT_MS:u64=120000','PROOF_ROUTE:u32=71']:
    assert m in guard,m
assert len(re.findall(r'\bpub\s+fn\b',guard))==1
assert re.search(r'caps\s*:\s*\[\s*\]',src['package.blood'])
assert 'proof_import_allowed(r:ProofReview)->bool{false}' in src['proof_slice.blood']
assert 'start_utxo(' not in src['proof_slice.blood'] and 'start_smt(' not in src['proof_slice.blood']
for m in ['NESTED_MAX:u64=262144','ENVELOPE_MAX:u64=2097152','CANONICAL_CHUNK_MAX:u64=20971520',
          'expanded>(NESTED_MAX-206-prev*8)/32','r.refs>(NESTED_MAX/32-expanded)/d']:
    assert m in src['preflight.blood']
assert not any(x in guard for x in ['receive_locator(','begin_headers(','proof_import_allowed(','start_utxo(','start_smt('])
out=subprocess.check_output([sys.executable,str(here/'generate_fixture.py'),str(P),'--check'],text=True)
f=json.loads(out);assert not f['blood_tests_run'] and not f['authority'] and len(f['headers'])==3
tests=re.findall(r'^test\s+"([^"]+)"',src['guard_tests.blood'],re.M)
print(json.dumps({'scope':'static source/pin/fixture check only','original_ref':'2607c4629fe3eddad4e957247c6955358fc96e04',
 'blood_source_pins':bp,'original_source_pins':rp,'capability_free_intended_dependency_descriptors':dp,
 'exact_proof_method_slice_and_locator_method_slice':True,'exact_pow_and_target_copy':True,
 'generated_fixture_header_count':3,'fixture_source_receipt_sha256':H((here/'FIXTURE-SOURCE.json').read_bytes()),
 'source_tests':tests,'source_tests_unrun':len(tests),'blood_compile':False,'blood_vm':False,'blood_native':False,
 'network_connected':False,'capture':False,'actual_original_proof_validation':False,'authority':False,'writes':False},indent=2,sort_keys=True))
