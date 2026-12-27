"""Fixture generator: exact original public archive, pinned independent order
receipt, and previously independent typed v1 body oracle. No generated Blood
output enters expected values. No network or credentials."""
from pathlib import Path
import argparse,gzip,hashlib,json
H=Path(__file__).resolve().parent
def pin(p,expected=None):
 b=p.read_bytes();v=hashlib.sha256(b).hexdigest()
 if expected:assert v==expected,(p.name,v)
 return b
def le(v,n=8):return int(v).to_bytes(n,'little')
def var(v):return le(len(v))+v
def canon(tx,full):
 v=tx['version'];out=le(v,2)+le(len(tx['inputs']))
 for i in tx['inputs']:
  o=i['previousOutpoint'];out+=bytes.fromhex(o['transactionId'])+le(o['index'],4)+var(bytes.fromhex(i['signatureScript']) if full else b'')
  if full and v==0:out+=le(i['sigOpCount'],1)
  out+=le(i['sequence'])
  if full and v==1:out+=le(i['computeBudget'],2)
 out+=le(len(tx['outputs']))
 for o in tx['outputs']:
  spk=bytes.fromhex(o['scriptPublicKey']);out+=le(o['value'])+spk[:2]+var(spk[2:])
  if v==1:
   c=o.get('covenant');out+=b'\x00' if c is None else b'\x01'+le(c['authorizingInput'],2)+bytes.fromhex(c['covenantId'])
 payload=bytes.fromhex(tx['payload'])
 out+=le(tx['lockTime'])+bytes.fromhex(tx['subnetworkId'])+le(tx['gas'])+var(payload if full or v==0 else b'')
 if full and (v==1 or tx['storageMass']!=0):out+=le(tx['storageMass'])
 return out
def hdr(h):
 levels=h['parentsByLevel'];work=bytes.fromhex(h['blueWork']).lstrip(b'\x00')
 return le(h['version'],2)+le(len(levels))+b''.join(le(len(x))+b''.join(bytes.fromhex(n) for n in x) for x in levels)+b''.join(bytes.fromhex(h[k]) for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+var(work)+bytes.fromhex(h['pruningPoint'])
def hashd(x,k):return hashlib.blake2b(x,key=k,digest_size=32).digest()
def merkle(leaves):
 if not leaves:return bytes(32)
 while len(leaves)>1:leaves=[hashd(leaves[i]+(leaves[i+1] if i+1<len(leaves) else bytes(32)),b'MerkleBranchHash') for i in range(0,len(leaves),2)]
 return leaves[0]
def Hx(b):return 'hex_bytes("'+b.hex()+'")'
def fixture(h,txs,order,b3):
 pre=hdr(h);ident=hashd(pre,b'BlockHash');assert ident.hex()==h['hash']
 raw=[canon(t,True) for t in txs];assert merkle([hashd(q,b'TransactionHash') for q in raw]).hex()==h['hashMerkleRoot']
 t0=txs[0];miner=bytes.fromhex(t0['payload']);work=bytes.fromhex(h['blueWork']).lstrip(b'\x00')
 def txid(t):
  rest=canon(t,False)
  if t['version']==0:return hashd(rest,b'TransactionID')
  return b3(b3(bytes.fromhex(t['payload']),b'PayloadDigest')+b3(rest,b'TransactionRest'),b'TransactionV1Id')
 lane_ids=[bytes.fromhex(t['subnetworkId']) for t in txs];txids=[txid(t) for t in txs]
 payload_leaf=b3(ident+var(work)+b3(miner,b'PayloadDigest'),b'SeqCommitMinerPayloadLeaf')
 return ('JoinFixture{header:'+Hx(pre)+',id:'+Hx(ident)+',body:['+','.join(Hx(t) for t in raw)+'],seq:'+Hx(bytes.fromhex(h['acceptedIdMerkleRoot']))+',timestamp:'+str(h['timestamp'])+',order:'+str(order)+',expected_payload:'+Hx(payload_leaf)+',txids:['+','.join(Hx(t) for t in txids)+'],lanes:['+','.join(Hx(x) for x in lane_ids)+'],versions:'+str([t['version'] for t in txs])+'}',len(raw))
def run(root,rust):
 arc=rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 pin(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 order=json.loads(pin(root/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'));order={v['row']:v for v in order['frames']}
 o=json.loads(pin(root/'header-bound-lane-context/oracle.json','e36c630efb33e80aa69ee867237a839eeb577a1f63990e3313c23ac9fe658564'))
 prior=root/'transaction-codec/fixtures/blake3_fixture.py';env={};exec(compile(pin(prior,"5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6").decode(),str(prior),'exec'),env);b3=env['keyed']
 with gzip.open(arc,'rt') as f:
  config=json.loads(next(f));blocks=[json.loads(next(f)) for _ in range(213)]
 assert config['skip_proof_of_work'] and config['blockrate']['finality_depth']==200
 fixtures=[]
 for row in range(12):
  b=blocks[row];h=b['header']
  if row:
   c=order[row];assert c['id']==h['hash'] and c['declared_sequence_root']==h['acceptedIdMerkleRoot']
   oo=c['window']['ordered_mergeset'];assert oo[0]==c['window']['selected'] and all(x<row for x in oo)
  else:oo=[]
  fixtures.append(fixture(h,b['transactions'],oo,b3)[0])
 late=blocks[212];fixtures.append(fixture(late['header'],late['transactions'],[],b3)[0])
 # Independent synthetic v1 body. Header bytes and actual body root pinned by
 # prior source receipt; use a separately reconstructed typed ID.
 v1=next(c for c in o['cases'] if c['name']=='budget1_own_source')
 txs=v1['txs'];raw=bytes.fromhex(v1['header']);ident=bytes.fromhex(v1['header_id']);assert hashd(raw,b'BlockHash')==ident
 # Header synthetic constants are independently pinned to same received preimages.
 h=dict(hash=v1['header_id'],version=2,parentsByLevel=[['42'*32]],hashMerkleRoot=v1['root'],acceptedIdMerkleRoot=v1['declared_seq'],utxoCommitment=v1['declared_utxo'],timestamp=999_900_000_000,bits=0,nonce=0,daaScore=v1['daa'],blueScore=v1['daa'],blueWork='01',pruningPoint='00'*32)
 new,_=fixture(h,txs,[],b3);fixtures.append(new)
 data='namespace kaspa.header_bound_lane\nstruct JoinFixture{header:Vec<u8>,id:Vec<u8>,body:Vec<Vec<u8>>,seq:Vec<u8>,timestamp:u64,order:Vec<u64>,expected_payload:Vec<u8>,txids:Vec<Vec<u8>>,lanes:Vec<Vec<u8>>,versions:Vec<u16>}\nfn join_fixture(i:u64)->Option<JoinFixture>{match i{\n'+''.join(str(i)+'=>.Some('+f+'),\n' for i,f in enumerate(fixtures))+'_=>.None\n}}\n'
 return data
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,default=H.parent);p.add_argument('--rust',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args();s=run(a.blood_port,a.rust)
 t=H/'join_vectors.blood'
 if a.check:assert t.read_text()==s
 else:t.write_text(s)
 print('14 exact source projections; archive rows 0..11 and 212, plus one independent synthetic covenant-bearing v1 case')
