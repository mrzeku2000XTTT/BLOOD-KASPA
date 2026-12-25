from pathlib import Path
import argparse, hashlib, json, subprocess, tempfile
import body_oracle as b
D=Path(__file__).resolve().parent; P=b.P
sha=lambda b:hashlib.sha256(b).hexdigest()
h=b.h
def main(ref,protoc,write):
 src={k:subprocess.check_output(['git','-C',str(ref),'show',f'{b.G}:{k}'])for k in b.PIN}
 assert {k:sha(x)for k,x in src.items()}==b.PIN
 flow=src['protocol/flows/src/ibd/flow.rs'].decode()
 order=['sync_missing_block_bodies(&session, negotiation_output.syncer_virtual_selected_parent)','sync_missing_block_bodies(&session, relay_block.hash())','revalidate_orphans','join_all(virtual_processing_tasks)','queued_hashes.into_iter().zip(results)']
 assert sorted(flow.index(x)for x in order)==[flow.index(x)for x in order]
 heads,bodies,meta=b.sources();V={};info={}
 chosen={'low':28,'sink':29,'relay':31,'outside':36,'samep':48,'sameq':49}
 ht={};bt={}
 for name,j in chosen.items():
  row=heads[j];body=bodies[j];x=row['header'];canonical=h.canonical(x)[0]
  assert row['id']==body['id'] and b.b2(canonical,b'BlockHash').hex()==row['id']
  pre=list(map(bytes.fromhex,body['preimages']));txs=[b.parse_tx(i)for i in pre]
  full=[b.b2(i,b'TransactionHash')for i in pre];ids=[b.txid(t)for t in txs]
  assert [i.hex()for i in full]==body['full_hashes'] and [i.hex()for i in ids]==body['transaction_ids']
  root=b.merkle(full);assert root.hex()==x['hashMerkleRoot']
  V[name]=bytes.fromhex(row['id']);V['root_'+name]=root
  ht[name]=h.headertext(x);bt[name]=' '.join('transactions { '+b.txtext(t)+' }'for t in txs)
  info[name]={'row':j,'id':row['id'],'root':root.hex(),'ids':[i.hex()for i in ids],'full_hashes':[i.hex()for i in full]}
 assert heads[29]['header']['parents'][0]['parentHashes']==heads[31]['header']['parents'][0]['parentHashes']==[heads[28]['id']]
 assert V['samep']!=V['sameq'] and V['root_samep']==V['root_sameq']
 V['genesis']=bytes.fromhex('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370')
 V['source']=bytes.fromhex(meta['sha256'])
 cap=(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json').read_bytes()
 rej=(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json').read_bytes()
 assert sha(cap)=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e' and sha(rej)=='9316054909d53ad05b179c2fdf372a46c4d9b43e70114e3c11931d5ab54d1cd1'
 import re
 txt=(P/'peer-header-transport/transport/public_fixture.blood').read_bytes()
 assert sha(txt)=='cf5dccd9694eccacaad6f2d40cfa026f01328fad91bb6f1cf9c0083a6fa060a7'
 m=re.search(r'fn genesis_preimage\(\)->Vec<u8> \{ (\[[0-9, ]+\]) \}',txt.decode());assert m
 canon=bytes(json.loads(m[1]));assert b.b2(canon,b'BlockHash')==V['genesis']
 assert canon[:10]==bytes(10)
 V['genesis_commitment']=canon[74:106]
 actual=json.loads(cap);assert actual['configured_genesis']==V['genesis'].hex() and actual['utxo_rows']==0
 for name,field in [('actual_empty_utxo',25),('actual_utxo_done',34)]:
  row,=[x for x in actual['frames']if x['field']==field];raw=bytes.fromhex(row['wire_hex']);assert sha(raw)==row['wire_sha256'];V[name]=raw
 row,=next(x['actual_frames']for x in json.loads(rej)['cases']if x['mode']=='smt-genesis')
 assert row['field']==22;V['actual_smt_refusal']=bytes.fromhex(row['wire_hex']);assert sha(V['actual_smt_refusal'])==row['wire_sha256']
 sync=(P/'peer-sync-checkpoint/fixtures/genesis-capture.json').read_bytes()
 assert sha(sync)=='6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70'
 row,=[x for x in json.loads(sync)['frames']if x['field']==43];V['actual_genesis_done']=bytes.fromhex(row['wire_hex'])
 assert V['actual_genesis_done'].hex()=='da0200'
 with tempfile.TemporaryDirectory()as tmp:
  t=Path(tmp)
  for k,v in src.items():
   if k.endswith('.proto'):(t/Path(k).name).write_bytes(v)
  def enc(kind,body,schema='p2p.proto'):
   return subprocess.check_output([protoc,'-I'+str(t),'--encode=protowire.'+kind,schema],input=body.encode())
  def env(n,body='',req=0,resp=0):return enc('KaspadMessage',f'{n} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else ''),'messages.proto')
  V['req_smt_genesis']=env('requestPruningPointSmtState',h.htext('pruningPointHash',V['genesis']))
  V['req_utxo_genesis']=env('requestPruningPointUTXOSet',h.htext('pruningPointHash',V['genesis']))
  V['req_genesis_headers']=env('requestHeaders',h.htext('lowHash',V['genesis'])+h.htext('highHash',V['genesis']))
  def req(lo,hi,route=79):return env('requestHeaders',h.htext('lowHash',V[lo])+h.htext('highHash',V[hi]),req=route)
  def bodies_req(keys,r):return env('requestBlockBodies',' '.join(h.htext('hashes',V[k])for k in keys),req=r)
  for n in chosen:V['header_'+n]=enc('BlockHeader',ht[n])
  V['header_request']=req('low','sink')
  V['header_request_equal']=req('sink','sink')
  V['sink_chunk']=env('blockHeaders','blockHeaders { '+ht['sink']+' }',resp=79)
  V['done79']=env('DoneHeaders',resp=79)
  V['ack']=env('requestNextHeaders')
  V['anti_request']=env('requestAntipast',h.htext('blockHash',V['sink'])+h.htext('contextHash',V['relay']),req=80)
  V['anti_chunk']=env('blockHeaders','blockHeaders { '+ht['relay']+' }',resp=80)
  V['done80']=env('DoneHeaders',resp=80)
  for k,r in [('sink',91),('relay',92),('outside',92),('samep',91),('sameq',91),('sameq',92),('sink',0),('relay',0)]:
   V[f'req_{k}{r}']=bodies_req([k],r);V[f'body_{k}{r}']=env('blockBody',bt[k],resp=r)
  V['req_sink_relay91']=bodies_req(['sink','relay'],91);V['body_relay91']=env('blockBody',bt['relay'],resp=91)
  V['req_full_sink']=env('requestIBDBlocks',h.htext('hashes',V['sink']),req=91)
  V['full_sink91']=env('ibdBlock','header { '+ht['sink']+' } '+bt['sink'],resp=91)
 origin={'scope':'Six actual historical public rows, reconstructed exact wire only; known-genesis exact prior capture; no current-state authority','upstream':b.G,'source_sha256':b.PIN,'header_archive_sha256':h.ARCHIVE,'body_archive_sha256':meta['sha256'],'actual_proof_sha256':sha(cap),'actual_refusal_sha256':sha(rej),'upstream_postbody_order':order,'rows':info,'vectors':{k:{'sha256':sha(v),'bytes':len(v)}for k,v in V.items()}}
 text='// Independently checked canonical historical bodies and exact official protobuf.\nnamespace kaspa.postbody_regression\n'+''.join(f'priv fn v_{k}()->Vec<u8>{{{list(v)}}}\n'for k,v in V.items())
 for n,s in [('fixture.blood',text),('fixture-receipt.json',json.dumps(origin,indent=2)+'\n')]:
  if write:(D/n).write_text(s)
  else:assert (D/n).read_text()==s,n
 print('Verified',len(info),'genuine historical header/body roots,',len(V),'vectors, plus exact archived genesis snapshot data.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('--protoc',required=True);p.add_argument('--write',action='store_true');a=p.parse_args();main(a.reference,a.protoc,a.write)
