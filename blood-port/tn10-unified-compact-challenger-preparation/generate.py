"""Exact independent prior compact32 context plus canonical plan pin/request.
No current proof is fabricated, no peer operation."""
from pathlib import Path
import hashlib,json,argparse,runpy,re,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest();hx=bytes.fromhex;le=lambda x:int(x).to_bytes(8,'little')
def var(n):
 o=bytearray()
 while n>=128:o.append((n&127)|128);n>>=7
 o.append(n);return bytes(o)
def gen(out=None,write=False):
 a=P/'tn10-unified-compact-pruning-readiness';f=json.load(open(a/'FIXTURES.json'));v=json.load(open(a/'VERIFICATION.json'))
 q=next(x['result'] for x in v['native_process_checks'] if x['case']=='distinct-real-local-genesis')
 old=f['compact_final'];o=f['exact_observed_contract'];g=q['localGenesis'];high=old['high_water']
 assert old['source']==o['pin'] and old['target']==o['relay_id'] and q['localGenesis']['localDefenderAuthenticated'] and high==923
 assert q['missingDirectIds'] and q['missingHigherIds'] and q['missingPointIds'] and not q['observedPointHeaderPresent']
 assert old['visible']==32 and len(o['missing_direct'])==5 and len(o['missing_higher'])==41 and len(o['missing_points'])==1
 # Independent protobuf field map and original control flow order.
 proto=(R/'protocol/p2p/proto/messages.proto').read_text()
 for name,n in [('requestPruningPointProof',48),('pruningPointProofChunk',64),('pruningPointProofChunksEnd',65),
 ('requestPruningPointAndItsAnticone',40),('pruningPoints',47),('trustedDataChunk',66),('trustedDataChunksEnd',67),('blockWithTrustedDataV4',51),('doneBlocksWithTrustedData',37),
 ('requestNextPruningPointAndItsAnticoneBlocks',56),('requestHeaders',45),('blockHeaders',41),('DoneHeaders',43),('requestNextHeaders',42),('requestAntipast',55),
 ('requestPruningPointSmtState',59),('smtMetadata',60),('smtLaneChunk',61),('requestNextPruningPointSmtChunk',63),
 ('requestPruningPointUTXOSet',44),('pruningPointUtxoSetChunk',25),('donePruningPointUtxoSetChunks',34),('unexpectedPruningPoint',27),('requestNextPruningPointUtxoSetChunk',33),('requestBlockBodies',58),('blockBody',57)]:
  assert re.search(r'\b'+name+r'\s*=\s*'+str(n)+r'\s*;',proto),name
 flow=(R/'protocol/flows/src/ibd/flow.rs').read_text();start=flow.index('IbdType::DownloadHeadersProof =>');x=flow[start:start+2300]
 assert x.index('ibd_with_headers_proof')<x.index('staging.commit()')<x.index('sync_new_smt_state')<x.index('sync_new_utxo_set')
 p2p=(R/'protocol/p2p/proto/p2p.proto').read_text();assert re.search(r'message RequestPruningPointProofMessage\s*\{\s*\}',p2p)
 stem=dict(observed_source=o['pin'],observed_rows=o['count'],relay_id=o['relay_id'],claimed_relay_work=o['relay_work_be'],relay_score=o['relay_score'],relay_daa=o['relay_daa'],point_hint=o['declared_pruning'],
 local_genesis=g['point'],local_genesis_source=g['sourcePin'],local_proof_digest=g['proofDigest'],local_root_pin='963eeee62c9863004d3dee469d7c4d00fd69c0a6ed216a835f9d5633b186d44d',prior_high_water=high,
 missing_direct=o['missing_direct'],missing_higher=o['missing_higher'],missing_points=o['missing_points'])
 phases=[
 ['NegotiateV11AndTrigger',None,[],None],['PruningProof',48,[64,65],None],
 ['TrustedPruningHistoryAndAnticone',40,[47,66,67,51,37],56],
 ['StagedHeaderRange',45,[41,43],42],['ConditionalRelayAntipast',55,[41,43],None],['StagingConsensusBoundary',None,[],None],
 ['PruningSmt',59,[60,61],63],['PruningUtxo',44,[25,34,27],33],['MissingBodies',58,[57],None]]
 cases=[]
 for route in (924,925):
  # Empty message (field48 length0), then request ID (field102 varint).
  wire=var(48*8+2)+b'\0'+var(102*8)+var(route)
  raw=b'KBCPRQ01'+b''.join(hx(stem[k]) for k in ['observed_source','relay_id','claimed_relay_work','point_hint','local_genesis','local_genesis_source','local_proof_digest','local_root_pin'])
  raw+=b''.join(le(stem[k]) for k in ['observed_rows','relay_score','relay_daa','prior_high_water'])+le(route)+le(len(wire))+wire
  for k in ('missing_direct','missing_higher','missing_points'):raw+=le(len(stem[k]))+b''.join(hx(q)for q in stem[k])
  raw+=le(len(phases))
  for i,(_,request,responses,ack) in enumerate(phases):
   raw+=le(i)+le(request or 0)+le(len(responses))+b''.join(map(le,responses))+le(ack or 0)+bytes([int(i==1),0])
  cases.append(dict(proposed_route=route,wire_hex=wire.hex(),wire_sha256=sha(wire),plan_pin=sha(raw)))
 r=dict(scope='Exact previous verified physical compact32 candidate-only store and separately authenticated configured genesis local state. Provisional preparation, no transport/adoption or downstream payloads.',roster_sha256=f['roster_sha256'],reference_pin=f['reference_pin'],compact_final=old,compact_files=f['compact_files'],genesis_capture_sha256=f['genesis_capture_sha256'],plan_binding=stem,cases=cases,
 phases=phases)
 d=json.dumps(r,indent=2,sort_keys=True)+'\n';p=H/'FIXTURES.json'
 if write:p.write_text(d)
 else:assert p.read_text()==d
 if out:runpy.run_path(str(a/'generate.py'),run_name='prior_capture')['gen'](out,False)
 print('Independent prepared routes',cases,flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args()
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True)
 gen(o.emit,o.write)
