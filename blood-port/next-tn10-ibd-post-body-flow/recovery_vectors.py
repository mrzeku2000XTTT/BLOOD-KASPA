#!/usr/bin/env python3
"""After executor reset, reconstruct test inputs from genuine pinned archives.
Original production flow is byte-identical; this is a new recovery suite.
"""
import argparse, ast, hashlib, json, pathlib, re, shutil, subprocess, tempfile
D=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--port-root',type=pathlib.Path,required=True);p.add_argument('--upstream',type=pathlib.Path,required=True);p.add_argument('--verify',action='store_true');a=p.parse_args()
P=a.port_root;sha=lambda b:hashlib.sha256(b).hexdigest()
PIN='2607c4629fe3eddad4e957247c6955358fc96e04'
pins={};v={};raw_source={}
def package(name,ledger):
 d=P/name;assert sha((d/'SHA256SUMS').read_bytes())==ledger
 for line in (d/'SHA256SUMS').read_text().splitlines():
  dig,fn=line.split('  ');assert sha((d/fn).read_bytes())==dig
 manifest=json.loads((d/'VECTORS.json').read_text());out={}
 for l in (d/'vectors.blood').read_text().splitlines():
  m=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',l)
  if m:
   raw=bytes(ast.literal_eval(m.group(2)));assert sha(raw)==manifest['vectors'][m.group(1)]['sha256'];out[m.group(1)]=raw
 assert len(out)==len(manifest['vectors']);pins[name+'/SHA256SUMS']=ledger
 return out
h=package('next-tn10-ibd-header-progression','e8ed03b3575d933bb79feda386484eba3bbe875c2692d1dbc7b6883f18c94212')
b=package('next-tn10-ibd-body-progression','009b39bcb4955dbaf731c283059fa1bc52ea685e90b007ae20cb49997d6cfab0')
for k in ['genesis','a','b','c','header_a','header_b','header_c','genesis_header','body_a81','body_b81','body_c81','req_single_a','req_single_b','req_single_c','req_ab81','req_batch81','genesis_body_request','actual_body','genesis_full_request','actual_full','req_full_a83','full_a83','req_trusted0','body_a0','body_b0']:
 v[k]=b[k]
for k in ['req_genesis','actual_done','ack']:v[k]=h[k]
wire=P/'peer-pruning-wire-sync/VERIFICATION.json';doc=json.loads(wire.read_text());pins['peer-pruning-wire-sync/VERIFICATION.json']=sha(wire.read_bytes())
def frame(c,k):
 f=next(x for x in c['actual_frames'] if x['field']==k);raw=bytes.fromhex(f['wire_hex']);assert sha(raw)==f['wire_sha256'];return raw
c=next(x for x in doc['cases']if x['protocol']==11 and x['mode']=='normal')
v['utxo_empty']=frame(c,25);v['utxo_done']=frame(c,34)
c=next(x for x in doc['cases']if x['protocol']==11 and x['mode']=='smt-genesis')
v['smt_refusal']=frame(c,22)
f=json.loads((P/'peer-pruning-wire-sync/FIXTURES.json').read_text())
v['genesis_commitment']=bytes.fromhex(f['commitment'])
assert v['genesis']==bytes.fromhex(f['genesis'])
def source(path):
 raw=subprocess.check_output(['git','-C',str(a.upstream),'show',PIN+':'+path]);raw_source[path]=sha(raw);return raw
flow=source('protocol/flows/src/ibd/flow.rs').decode()
def ordered(s,*words):
 last=0
 for w in words:
  n=s.find(w,last);assert n>=0,w;last=n+len(w)
ordinary=flow.split('IbdType::Sync { highest_known_syncer_chain_hash, is_utxo_stable, is_smt_stable, is_pp_anticone_synced } => {',1)[1].split('IbdType::DownloadHeadersProof => {',1)[0]
ordered(ordinary,'sync_missing_trusted_bodies','sync_new_smt_state','sync_new_utxo_set','sync_headers(')
proof=flow.split('IbdType::DownloadHeadersProof => {',1)[1].split('IbdType::PruningCatchUp { highest_known_syncer_chain_hash } => {',1)[0]
ordered(proof,'PruningProofRequiresV11','new_staging_consensus','ibd_with_headers_proof','staging.commit()','sync_new_smt_state','sync_new_utxo_set')
catch=flow.split('IbdType::PruningCatchUp { highest_known_syncer_chain_hash } => {',1)[1]
ordered(catch,'pruning_point_catchup(','sync_missing_trusted_bodies','sync_new_smt_state','sync_new_utxo_set','sync_missing_block_bodies(&session, negotiation_output.syncer_virtual_selected_parent)','sync_missing_block_bodies(&session, relay_block.hash())','revalidate_orphans','join_all(virtual_processing_tasks)','queued_hashes.into_iter().zip(results)')
ordered(flow.split('async fn pruning_point_catchup(',1)[1],'sync_headers(','async_intrusive_pruning_point_update','async_validate_pruning_points')
ordered(flow.split('async fn ibd_with_headers_proof(',1)[1],'sync_and_validate_pruning_proof','sync_headers(','async_validate_pruning_points','validate_staging_timestamps','async_pruning_point().await != pruning_point')
for path in ['protocol/flows/src/ibd/streams.rs','protocol/flows/src/ibd/negotiate.rs','protocol/flows/src/ibd/proof.rs','protocol/flows/src/ibd/trusted_data.rs','protocol/flows/src/flowcontext/orphans.rs','protocol/p2p/src/common.rs']:source(path)
protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
with tempfile.TemporaryDirectory(prefix='postbody-recovery-proto-') as td:
 t=pathlib.Path(td)
 for name in ['p2p.proto','messages.proto']:(t/name).write_bytes(source('protocol/p2p/proto/'+name))
 def quote(x):return '"'+''.join(f'\\{z:03o}' for z in x)+'"'
 def hf(name,x):return f'{name} {{ bytes:{quote(x)} }}'
 def env(name,txt='',req=0,resp=0):
  s=f'{name} {{ {txt} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')
  return subprocess.check_output([protoc,'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=s.encode())
 def header(k):return subprocess.check_output([protoc,'-I'+str(t),'--decode=protowire.BlockHeader','p2p.proto'],input=v[k]).decode()
 v['req_ac']=env('requestHeaders',hf('lowHash',v['a'])+' '+hf('highHash',v['c']),req=73)
 v['chunk_c']=env('blockHeaders','blockHeaders { '+header('header_c')+' }',resp=73)
 v['done73']=env('DoneHeaders',resp=73)
 v['req_low_bad']=env('requestHeaders',hf('lowHash',v['b'])+' '+hf('highHash',v['c']),req=73)
 v['req_smt_genesis']=env('requestPruningPointSmt',hf('pruningPointHash',v['genesis'])) if False else b'' # obtained from actual Blood start_smt in tests
 v.pop('req_smt_genesis')
text='namespace kaspa.postbody\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(val)}}}' for k,val in v.items())+'\n'
m={'scope':'Fresh recovery suite: genuine previous isolated genesis empty UTXO/SMT refusal/headers, previous verified archived complete bodies with illustrative protobuf record from real header content. No new actual peer exchange, no current auth.','upstream':PIN,'source_sha256':raw_source,'prior_files_sha256':pins,'protoc':subprocess.check_output([protoc,'--version'],text=True).strip(),'vectors':{k:{'bytes':len(val),'sha256':sha(val)} for k,val in v.items()}}
if a.verify:
 assert (D/'vectors.blood').read_text()==text and json.loads((D/'VECTORS.recovery.json').read_text())==m
else:
 (D/'vectors.blood').write_text(text);(D/'VECTORS.recovery.json').write_text(json.dumps(m,indent=2)+'\n')
print('recovered',len(v),'vectors; pinned upstream phases and',len(raw_source),'source files')
