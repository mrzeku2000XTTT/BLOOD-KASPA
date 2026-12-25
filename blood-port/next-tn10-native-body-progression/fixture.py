"""Reconstruct exact protobuf body fixture from the *already persisted*
capture24 target header and canonical isolated body (original public projection).
No absent material invented, no actual peer packet or transaction signing.
"""
from pathlib import Path
import ast,hashlib,importlib.util,json,runpy,shutil,struct,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={'tn10-transaction-evidence/generate_vectors.py':'1c60d0e3953e71a5e533a7f80547695b930b662fcf9b932a5d4de6f26ee53158',
 'peer-block-body-transport/verify_block.py':'51e9bfa55ac37dc5f194f0b1ba1001366e4c3cfdbd534316b54414e50223ab3a',
 'peer-header-transport/verify_headers.py':'8ed9a967957bf7700147c4219f845f12ff23664ebbcd4547b530ae8d8af851dc',
 'block-body-validation/generate.py':'d94eb460790fb99d6c5b78bb0a158f273d04c62b00e7ebcb86492593b42974ea'}
def pack(headers,frames):
 return b'KBNBOD01'+struct.pack('<H',len(headers))+b''.join(struct.pack('<I',len(h))+h for h in headers)+struct.pack('<H',len(frames))+b''.join(struct.pack('<BI',d,len(w))+w for d,w in frames)
def generate(src,store,protoc):
 for n,x in PINS.items():assert sha((src/'blood-port'/n).read_bytes())==x,n
 m=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 t=m['target_id'];look=m['reference_pin'];roster=store/'split/consumer/expanded24.roster';body=store/'split/consumer/body23.bin'
 raw=roster.read_bytes();bb=body.read_bytes();assert sha(raw)==m['files'][roster.name]['sha256']and sha(bb)==m['files'][body.name]['sha256']
 off=10;canonical=None
 for _ in range(int.from_bytes(raw[8:10],'little')):
  source=raw[off:off+32].hex();clock,n=struct.unpack_from('<QH',raw,off+32);off+=42
  for _ in range(n):
   h=raw[off:off+32].hex();sz=struct.unpack_from('<I',raw,off+32)[0];off+=36
   if source==look and h==t:assert canonical is None;canonical=raw[off:off+sz]
   off+=sz
 assert off==len(raw)and canonical is not None and hashlib.blake2b(canonical,digest_size=32,key=b'BlockHash').hexdigest()==t
 assert bb[:8]==b'KBNBODY1';n=int.from_bytes(bb[8:10],'little');pos=10;txs=[]
 for _ in range(n):
  ln=struct.unpack_from('<I',bb,pos)[0];pos+=4;txs.append(bb[pos:pos+ln]);pos+=ln
 assert pos==len(bb)and n==1
 # Use the same pinned pure independent canonical oracle modules already
 # used to reconstruct the original capture24 source. No external pull.
 bp=src/'blood-port';br=runpy.run_path(str(bp/'block-body-validation/generate.py'),run_name='body_oracle')
 bc=runpy.run_path(str(bp/'peer-block-body-transport/verify_block.py'),run_name='body_codec')
 spec=importlib.util.spec_from_file_location('header_oracle',bp/'peer-header-transport/verify_headers.py');hc=importlib.util.module_from_spec(spec);spec.loader.exec_module(hc)
 nodes=ast.parse((bp/'tn10-transaction-evidence/generate_vectors.py').read_text()).body
 fn=next(v for v in nodes if isinstance(v,ast.FunctionDef)and v.name=='parse');scope={'full':br['full']};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(bp/'tn10-transaction-evidence/generate_vectors.py'),'exec'),scope)
 schema=src/'protocol/p2p/proto'
 def pb(kind,text):return subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.'+kind,'messages.proto'if kind=='KaspadMessage'else'p2p.proto'],input=text.encode())
 hh=hc.parse_preimage(canonical);assert hc.make_preimage(hh)==canonical and hc.digest(canonical).hex()==t
 header=pb('BlockHeader',hc.header_text(hh))
 def rpc_tx(tx):
  outs=[]
  for x in tx['outputs']:
   b=bytes.fromhex(x['scriptPublicKey']);outs.append(dict(amount=x['value'],scriptPublicKey=dict(version=int.from_bytes(b[:2],'little'),scriptPublicKey=b[2:].hex()),covenant=None))
  return dict(version=tx['version'],inputs=tx['inputs'],outputs=outs,lockTime=tx['lockTime'],subnetworkId=tx['subnetworkId'],gas=tx['gas'],payload=tx['payload'])
 texts=[];tx_ids=[];full=[]
 for x in txs:
  tx=scope['parse'](x);q=rpc_tx(tx);assert bc['pre'](q,0,tx['storageMass'])==x
  texts.append('transactions {'+bc['transaction_text'](q,tx['storageMass'])+'}')
  tx_ids.append(br['txid'](tx).hex());full.append(hashlib.blake2b(x,key=b'TransactionHash',digest_size=32).hexdigest())
 root=bc['merkle']([bytes.fromhex(x)for x in full]).hex();assert root==hh['merkle'].hex()
 digest=sha(b'BTN10BODY1'+bytes.fromhex(t)+len(txs).to_bytes(8,'little')+b''.join(len(z).to_bytes(8,'little')+z for z in txs))
 assert digest=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473'
 request=pb('KaspadMessage','requestBlockBodies {'+hc.hash_text('hashes',bytes.fromhex(t))+'} request_id:81')
 response=pb('KaspadMessage','blockBody {'+' '.join(texts)+'} response_id:81')
 frames=[(0,request),(1,response)];fixture=pack([header],frames)
 info={'scope':'Real exact target canonical header and isolated body23.bin re-encoded with pinned independent schema; not an observed peer response','id':t,'source':look,'root':root,'txIds':tx_ids,'fullHashes':full,'digest':digest,'txCount':n,'route':81,'headerSha':sha(header),'requestSha':sha(request),'responseSha':sha(response),'fixturePin':sha(fixture),'canonicalHeaderSha':sha(canonical),'canonicalBodyPin':sha(bb)}
 return fixture,info,[header],frames
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('store',type=Path);p.add_argument('output',type=Path);p.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'));a=p.parse_args();a.output.mkdir()
 b,i,_,_=generate(a.source,a.store,a.protoc);(a.output/'body23-replay.bin').write_bytes(b);(a.output/'manifest.json').write_text(json.dumps(i,indent=2)+'\n');print(json.dumps(i,indent=2))
