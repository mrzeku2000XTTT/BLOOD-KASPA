#!/usr/bin/env python3
"""Preserve actual live ordinary IBD session and only finish its genuine
known-genesis no-op when opaque local + live wire authority both bind."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-live-genesis-proof'
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def edit(f,changes):
 s=f.read_text()
 for a,b in changes:
  assert s.count(a)==1,(f,a)
  s=s.replace(a,b)
 f.write_text(s)
def stage(root):
 for line in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=line.split('  ');assert sha(U/n)==d
 u=load('prior_live_proof',U/'stage.py');u.stage(root)
 # Existing live normal() has already verified actual no-descendant Done;
 # retain immutable copy of its actual ordinary Session instead of dropping
 # that state after the four same-reference transport exchanges.
 ref=root/'proof-reference'
 edit(ref/'client.blood',[
 ('priv fn normal(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,mut frames:Vec<Vec<u8>>) needs','priv fn normal(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,mut frames:Vec<Vec<u8>>)->kaspa.ibd.Session needs'),
 ('mark("WRONG POINT UTXO=refused SMT=refused\\n")?\n}', 'mark("WRONG POINT UTXO=refused SMT=refused\\n")?\n    move ibd\n}'),
 ('priv fn exchange_pruning(mut ch:grpc.Channel,p:u32,mode:str,mut frames:Vec<Vec<u8>>) needs','priv fn exchange_pruning(mut ch:grpc.Channel,p:u32,mode:str,mut frames:Vec<Vec<u8>>)->Option<kaspa.ibd.Session> needs'),
 ('if mode=="normal"{\n        normal(mut ch,tx,rx,p,mut frames)?','let ordinary:Option<kaspa.ibd.Session>=.None\n    if mode=="normal"{\n        ordinary=.Some(normal(mut ch,tx,rx,p,mut frames)?)'),
 ('grpc.Channel.release(mut ch,rx)\n}', 'grpc.Channel.release(mut ch,rx)\n    move ordinary\n}'),
 ('priv fn run_pruning(port:u16,p:u32,mode:str)->Option<Vec<Vec<u8>>>','priv fn run_pruning(port:u16,p:u32,mode:str)->Option<Collected>'),
 ('let ok:bool=try{exchange_pruning(mut ch,p,mode,mut frames)?;true}','let ordinary:Option<kaspa.ibd.Session>=.None\n    let ok:bool=try{ordinary=exchange_pruning(mut ch,p,mode,mut frames)?;true}'),
 ('if ok{.Some(move frames)}else{.None}','if ok{.Some(Collected{frames:move frames,ordinary:move ordinary})}else{.None}'),
 ])
 # Replacement only of the earlier collector wrapper. Original same raw
 # transport, capture groups, authority verification and command retained.
 shutil.copyfile(H/'app/ordinary_observation.blood',ref/'capture_live.blood')
 shutil.copyfile(H/'app/shape_tests.blood',ref/'shape_tests.blood')
 f=ref/'package.blood';edit(f,[('deps:[','deps:[Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]},Dep{name:"kaspa_pruning_trusted_history_gate"},',)])
 front=root/'native-node'
 edit(front/'proof_readiness.blood',[
 ('let .Some(c)=kaspa.reference.collect_genesis_wire(port) else{return err("Actual isolated genesis reference wire refused")}','let .Some(observed)=kaspa.reference.collect_genesis_observation(port) else{return err("Actual isolated genesis reference wire refused")}\n let c=kaspa.reference.observed_capture(observed)'),
 ('if kaspa.tn10_native_acquisition.emit_state_readiness(after)!=0{return 1}\n emit(wire_json(after,root))','''let .Ok(v)=kaspa.tn10_node_startup.read_only(kaspa.tn10_native_acquisition.source_paths(x),kaspa.tn10_native_acquisition.source_config(x),kaspa.tn10_native_acquisition.source_sets(x)) else{return err("Local authority unavailable after wire review")}
 if kaspa.tn10_node_startup.startup_digest(v)!=summary(after.native.native.snapshot).lifecycle_digest{return err("Local authority state changed")}
 let .Ok(complete)=kaspa.reference.complete_known_genesis(observed,root,kaspa.tn10_node_startup.local_authority(v),std.sys.Clock.now()/1000000) else{return err("Actual ordinary genesis session completion refused")}
 let g=kaspa.reference.completion_report(complete)
 if g.genesis!=after.local.genesis_id||g.root!=after.local.root||g.capture_pin!=wire_capture_pin()||g.proof_pin!=wire_proof_pin()||!g.reference_evidence_complete||g.current_admission_allowed||g.state_write_allowed||g.current_synced{return err("Actual no-op ordinary completion scope mismatch")}
 if kaspa.tn10_native_acquisition.emit_state_readiness(after)!=0{return 1}
 emit(wire_json(after,root,g))'''),
 ('priv fn wire_json(a:kaspa.tn10_native_acquisition.StateReadiness,root:kaspa.genesis_wire_pruning.Root)->str','priv fn wire_json(a:kaspa.tn10_native_acquisition.StateReadiness,root:kaspa.genesis_wire_pruning.Root,g:kaspa.reference.CompletionReport)->str'),
 ('\\"ordinaryHeaderRangeEndedAtExternalGate\\":true,','\\"ordinaryHeaderRangeEndedAtExternalGate\\":true,\\"ordinaryGenesisEvidenceComplete\\":${jb(g.reference_evidence_complete)},\\"ordinaryCompletionScope\\":\\"known configured reference genesis only\\",\\"ordinaryTransitionCount\\":${g.transitions.len()},\\"ordinaryHeaderRows\\":${g.new_header_count},\\"ordinaryHeaderChunks\\":${g.header_chunks},\\"ordinaryBodyBatches\\":${g.body_batches},\\"ordinaryBodyResponses\\":${g.body_responses},\\"ordinaryMissingBodyCount\\":${g.missing_bodies},\\"ordinaryLocalBodyKnown\\":${jb(g.local_body_already_known)},\\"ordinaryCompletionPin\\":${jhex(g.completion_pin)},'),
 ])
 f=front/'proof_readiness_tests.blood'
 shutil.copyfile(H/'app/tests.blood',front/'ordinary_completion_tests.blood')
 if (H/'STAGED-SHA256.txt').exists():assert u.ledger(root)==(H/'STAGED-SHA256.txt').read_text()
 print('Actual live ordinary IBD Session retained and only scoped no-op genesis completion bound to persisted local authority.',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);stage(a.stage)
