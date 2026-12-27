#!/usr/bin/env python3
"""Read-only check of pinned original and existing Blood source hooks and planned wire allowlist. No sockets, compile or DB."""
from pathlib import Path
import argparse,re,json,hashlib,subprocess
P=Path(__file__).resolve().parent;H=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('rust');p.add_argument('port');a=p.parse_args();R=Path(a.rust);B=Path(a.port)
assert H((P/'SOURCE-PINS.json').read_bytes())=='b51799e23c7359f3b84aa881044c372916f381e19542719ed4accf3a628e8ebe'
assert H((P/'REQUEST-CONTRACT.json').read_bytes())=='573200d5ca0dbed8d3f9d8dcd1e44b63ba81b780f53021c99344c7b3e7c7900b'
q=json.loads((P/'SOURCE-PINS.json').read_text());c=json.loads((P/'REQUEST-CONTRACT.json').read_text())
assert subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()==q['original_commit']
rs={n:(R/n).read_text()for n in q['original_source']};bs={n:(B/n).read_text()for n in q['existing_blood_port_source']}
for n,w in q['original_source'].items():assert H((R/n).read_bytes())==w,n
for n,w in q['existing_blood_port_source'].items():assert H((B/n).read_bytes())==w,n
proto=rs['protocol/p2p/proto/messages.proto'];fields={int(m.group(2)):m.group(1) for m in re.finditer(r'^\s*(\w+Message)\s+\w+\s*=\s*(\d+);',proto,re.M)}
expected={1:'AddressesMessage',2:'BlockMessage',3:'TransactionMessage',6:'RequestAddressesMessage',10:'RequestRelayBlocksMessage',12:'RequestTransactionsMessage',14:'InvRelayBlockMessage',15:'InvTransactionsMessage',16:'PingMessage',17:'PongMessage',19:'VerackMessage',20:'VersionMessage',22:'RejectMessage',26:'RequestIBDBlocksMessage',33:'RequestNextPruningPointUtxoSetChunkMessage',40:'RequestPruningPointAndItsAnticoneMessage',41:'BlockHeadersMessage',42:'RequestNextHeadersMessage',43:'DoneHeadersMessage',44:'RequestPruningPointUTXOSetMessage',45:'RequestHeadersMessage',46:'RequestBlockLocatorMessage',48:'RequestPruningPointProofMessage',50:'ReadyMessage',53:'RequestIBDChainBlockLocatorMessage',54:'IbdChainBlockLocatorMessage',55:'RequestAntipastMessage',56:'RequestNextPruningPointAndItsAnticoneBlocksMessage',58:'RequestBlockBodiesMessage',59:'RequestPruningPointSmtStateMessage',63:'RequestNextPruningPointSmtChunkMessage',64:'PruningPointProofChunkMessage',65:'PruningPointProofChunksEndMessage'}
assert all(fields[k]==v for k,v in expected.items())
assert set(map(int,c['outbound_application_allowlist']))=={20,19,50,16,17,1,53,45,42,48} and not set(map(int,c['outbound_application_allowlist']))&set(c['never_send'])
# Exact source hooks, old limitations and original separation of wire, validation and apply.
markers={
 ('rs','consensus/src/processes/sync/mod.rs'):['pub fn create_virtual_selected_chain_block_locator(', 'let low = low.unwrap_or_else(|| self.pruning_point_store.read().pruning_point().unwrap())','let high = high.unwrap_or_else(|| sc_read.get_tip().unwrap().1)','let mut step = 1','current_index -= step','step *= 2','locator.push(low)'],
 ('rs','protocol/flows/src/ibd/negotiate.rs'):['get_syncer_chain_block_locator(None, None, DEFAULT_TIMEOUT)','let mut syncer_pruning_point = *locator_hashes.last().unwrap()','let mut syncer_virtual_selected_parent = locator_hashes[0]','consensus.async_get_block_status(syncer_chain_hash)'],
 ('rs','protocol/flows/src/v10/request_headers.rs'):['const MAX_BLOCKS: usize = 1 << 10','async_is_chain_ancestor_of(low, high)','Payload::BlockHeaders','Payload::RequestNextHeaders','Payload::DoneHeaders'],
 ('rs','protocol/flows/src/ibd/proof.rs'):['MAX_PRUNING_POINT_PROOF_SIZE: usize = 1024 * 1024 * 1024','Duration::from_secs(900)','let mut timeout = Duration::from_secs(600)','timeout = DEFAULT_TIMEOUT','proof.reverse()'],
 ('rs','protocol/p2p/src/common.rs'):['DEFAULT_TIMEOUT: Duration = Duration::from_secs(120)'],
 ('rs','protocol/flows/src/v10/request_pp_proof.rs'):['Payload::RequestPruningPointProof','PruningProofRequiresV11','proof.iter().enumerate().rev()','Payload::PruningPointProofChunksEnd'],
 ('rs','protocol/flows/src/ibd/flow.rs'):['expected_relay_block_version = self.ctx.config.block_version()','Payload::RequestPruningPointProof','PruningProofMetadata::new(relay_block.header.blue_work)','c.validate_pruning_proof(&proof, &proof_metadata)','proof[0].last()'],
 ('rs','consensus/src/processes/pruning_proof/validate.rs'):['proof.len() != ppm.max_block_level as usize + 1','create_temp_db!','db.write(batch)','proof[0].last()','pub fn validate_pruning_point_proof(','validate_header_scores(header)?','self.get_pruning_point_proof()','self.headers_selected_tip_store.read().get().unwrap().blue_work','proof_metadata.relay_block_blue_work'],
 ('rs','consensus/src/consensus/mod.rs'):['fn validate_pruning_proof(','self.services.pruning_proof_manager.validate_pruning_point_proof','fn apply_pruning_proof(','fn import_pruning_points(','fn append_imported_pruning_point_utxos('],
 ('rs','consensus/core/src/network.rs'):['Some(10) => 16211'],
 ('rs','consensus/core/src/pruning.rs'):['pub fn new(relay_block_blue_work','The claimed work of the initial relay block'],
 ('bs','peer-rust-reference-loopback/app/client.blood'):['/protowire.P2P/MessageStream','disable_relay_tx:true','address:.None','grpc.ChannelConfig.cleartext("127.0.0.1",port)','grpc.Channel.send(mut ch,tx,[10,0])'],
 ('bs','peer-pruning-wire-sync/app/client.blood'):['let g=genesis_hash()','hashes.len()==1 && hashes[0]==g','begin_headers(mut ibd,true,g,now())','start_proof(p,71,g,now())','max_recv_message_bytes:2097152','with_default_timeout_ms(60000)','start_utxo(g,commit,now())'],
 ('bs','peer-pruning-wire-sync/core/wire.blood'):['LEVELS:u64=251','WAIT:u64=120000','MAX_PROOF_WIRE:u64=67108864','MAX_PROOF_REFS:u64=65536','MAX_PROOF_UNIQUE:u64=4096','MAX_HEADER_BYTES:u64=262144','MAX_PROOF_CHUNKS:u64=8192','s.headers[i].hash!=s.point','pub fn proof_import_allowed(r:ProofReview)->bool{false}'],
 ('bs','peer-ibd-session/session/session.blood'):['pub fn decode_locator','MAX_LOCATOR:u64=64','Status vector is a caller\'s offline local consensus lookup','pub fn begin_headers','ordinary_sync_allowed:bool','pub fn receive_headers','HeaderGate'],
 ('bs','tn10-unified-live-genesis-proof/app/capture_live.blood'):['pub fn collect_genesis_wire','normal.len()!=258','run_pruning(port,11,"trusted-genesis")','run_pruning(port,11,"smt-genesis")','run_pruning(port,10,"v10-proof")']}
for (typ,n),ms in markers.items():
 s=(rs if typ=='rs'else bs)[n]
 assert all(m in s for m in ms),(n,[m for m in ms if m not in s])
assert c['limits']['total_wall_seconds']==900 and c['limits']['proof_first_chunk_seconds_at_most']==600 and c['limits']['proof_after_first_inactivity_seconds_at_most']==120
assert c['limits']['max_application_message_bytes_for_future_tested_capture_adapter']==20971520>c['limits']['previously_executed_client_max_message_bytes']==2097152
assert c['limits']['entire_transport_bytes_including_h2_and_grpc_overhead_sent_and_received']==c['limits']['entire_application_wire_bytes_including_requests_and_replies']==67108864 and c['limits']['max_proof_unique' if 'max_proof_unique' in c['limits'] else 'max_proof_distinct_headers']==4096
assert all(not q[k]for k in ('network_connected','new_compile','actual_status','actual_write','current_admission'))
print(json.dumps({'scope':'Source-only request policy and original-hook check; no connection, compile, captured data, verifier execution or status','original_source_files':len(rs),'existing_blood_source_files':len(bs),'exact_proto_tags_checked':len(expected),'exact_source_markers_checked':sum(map(len,markers.values())),'outbound_allowlist':sorted(map(int,c['outbound_application_allowlist'])),'plan_only':True,'network_connected':False,'compiled_capture_adapter':False,'original_verifier_run':False,'actual_status':False,'actual_write':False,'current_admission':False},indent=2,sort_keys=True))
