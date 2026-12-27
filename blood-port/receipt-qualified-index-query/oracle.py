"""Independent exact archived read expectations, built from original pinned
source receipts and Rust original JSON (not Blood outputs)."""
import gzip,hashlib,json,struct,base64
from pathlib import Path
def h(b):return hashlib.sha256(b).digest()
def pin(p,sha):
 b=p.read_bytes();assert h(b).hex()==sha,p;return b
def le(n,w):return int(n).to_bytes(w,'little')
def hx(s):return bytes.fromhex(s)
def canonical(t):
 ver=t['version'];out=le(ver,2)+le(len(t['inputs']),8)
 for i in t['inputs']:
  p=i['previousOutpoint'];s=hx(i['signatureScript']);out+=hx(p['transactionId'])+le(p['index'],4)+le(len(s),8)+s
  if ver==0:out+=le(i['sigOpCount'],1)
  out+=le(i['sequence'],8)
  if ver==1:out+=le(i['computeBudget'],2)
 out+=le(len(t['outputs']),8)
 for o in t['outputs']:
  key=hx(o['scriptPublicKey']);assert o['covenant'] is None
  out+=le(o['value'],8)+key[:2][::-1]+le(len(key)-2,8)+key[2:]
  if ver==1:out+=b'\0'
 payload=hx(t['payload']);out+=le(t['lockTime'],8)+hx(t['subnetworkId'])+le(t['gas'],8)+le(len(payload),8)+payload
 if ver==1 or t['storageMass']:out+=le(t['storageMass'],8)
 return out
def build(root,rust,prior):
 cx=json.loads(pin(root/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'))
 rows=cx['source_rows'][:222];frames=cx['frames'][:222]
 tx=json.loads(pin(root/'historical-transaction-replay-extended/source-receipt.json','b1c75eaf914e8d3078ea53e3a6b0380086064689cf6168fcf32e21831d90601a'))['Custom450']
 cp=root/'historical-transaction-replay-later/checkpoints'
 manifest=json.loads(pin(cp/'manifest.json','d935c4e765ad1dd86350e85bf6a528df0a77c78788f5fa44145de1669f073451'))['files']['source-receipt.json']
 packed=b''.join(base64.b64decode(pin(cp/c['file'],c['sha256']).replace(b'\n',b''),validate=True) for c in manifest['chunks'])
 assert h(packed).hex()==manifest['compressed_sha256'];later=json.loads(gzip.decompress(packed))['Custom450']
 states={220:tx['steps']['220']['rows'],221:tx['steps']['221']['rows'],222:later['steps']['222']['rows']}
 original=gzip.decompress(pin(rust/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'))
 ids={frames[i-1]['id']:i for i in (220,221,222)}
 orig={ids[b['header']['hash']]:b for l in original.splitlines()[1:] if (b:=json.loads(l))['header']['hash'] in ids}
 assert len(orig)==3
 base=json.loads(pin(prior/'oracle.json','953117d85cdbd031c49ebf82ad3bf052be188de83decae9db3774685eae594ea'))
 cat=hx(base['catalogue_digest'])
 gen=hx(rows[0]['header_preimage'])[18:50];source=h(b'KBASRC02'+b''.join(hx(s['id'])+le(len(hx(s['header_preimage'])),4)+hx(s['header_preimage'])+le(len(hx(s['body_wire'])),4)+hx(s['body_wire']) for s in rows))
 def chain(r):
  out=[]
  while r:out.append(r);r=frames[r-1]['window']['selected']
  rr=[0]+out[::-1];return rr,[gen.hex() if i==0 else frames[i-1]['id'] for i in rr]
 def block(i):
  o=orig[i];hd=o['header'];f=frames[i-1];s=rows[i-1]
  assert hd['hash']==f['id']==s['id']
  txids=[f['current_coinbase_id']]+f['ordinary_ids'];fulls=[f['current_coinbase_full']]+f['ordinary_fulls']
  ts=[]
  for t,tid,full in zip(o['transactions'],txids,fulls,strict=True):
   ts.append(dict(id=tid,fullHash=full,canonical=canonical(t).hex(),version=t['version'],inputs=len(t['inputs']),outputs=len(t['outputs']),subnet=t['subnetworkId'],gas=t['gas'],lockTime=t['lockTime'],storageMass=t['storageMass'],payload=t['payload']))
  return dict(row=i,selectedParentRow=f['window']['selected'],hash=hd['hash'],merkle=hd['hashMerkleRoot'],root=hd['utxoCommitment'],sequence=hd['acceptedIdMerkleRoot'],
     headerDigest=h(hx(s['header_preimage'])).hex(),bodyDigest=h(hx(s['body_wire'])).hex(),headerVersion=hd['version'],
     levelCounts=list(map(len,hd['parentsByLevel'])),parents=''.join(x for lvl in hd['parentsByLevel'] for x in lvl),timestamp=hd['timestamp'],bits=hd['bits'],nonce=hd['nonce'],
     daaScore=hd['daaScore'],blueScore=hd['blueScore'],blueWork=hd['blueWork'],pruningPoint=hd['pruningPoint'],headerPreimage=s['header_preimage'],bodyWire=s['body_wire'],transactions=ts)
 def state(i,j):
  f=frames[i-1];p,hs=chain(i);path=h(b'KBAPATH1'+le(len(p),4)+b''.join(map(hx,hs)))
  assert path.hex()==base['path_digests'][j]
  snap=hx(base['images'][j]);r=hx(f['declared_utxo_root']);seq=hx(f['declared_sequence_root']);bid=hx(f['id']);n=len(states[i])
  digest=h(b'KBAREAD1'+cat+source+le(j,8)+le(i,4)+bid+r+seq+path+le(n,2)+snap)
  identity=dict(readIdentity=digest.hex(),catalogue=cat.hex(),source=source.hex(),snapshot=snap.hex(),revision=j,row=i,blockId=bid.hex(),root=r.hex(),sequence=seq.hex(),
    path=path.hex(),utxos=n,archivalOnly=True,skipPow=True,currentAdmissionAllowed=False,currentSpendabilityKnown=False)
  entries=[{k:v for k,v in t.items() if k!='creator'}|{'covenantId':None} for t in states[i]]
  return dict(view=identity,selectedRows=p,selectedHashes=hs,entries=entries)
 return dict(generations=[state(i,j) for j,i in enumerate((220,222,221))],blocks={str(i):block(i) for i in (220,221,222)},genesis=gen.hex())
