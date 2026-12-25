#!/usr/bin/env python3
"""Recreated after cloud reset: canonical archived TN10 source to approximate
wire chronology. No current-state authority, no actual peer packets, no keys.
Uses only exact independently checked original public source bytes."""
from pathlib import Path
import argparse, ast, base64, gzip, hashlib, importlib.util, json, runpy, shutil, struct, subprocess
sha=lambda b:hashlib.sha256(b).hexdigest()
hx=bytes.fromhex
PINS={'tn10-transaction-evidence/generate_vectors.py':'1c60d0e3953e71a5e533a7f80547695b930b662fcf9b932a5d4de6f26ee53158',
'peer-block-body-transport/verify_block.py':'51e9bfa55ac37dc5f194f0b1ba1001366e4c3cfdbd534316b54414e50223ab3a',
'peer-header-transport/verify_headers.py':'8ed9a967957bf7700147c4219f845f12ff23664ebbcd4547b530ae8d8af851dc',
'block-body-validation/generate.py':'d94eb460790fb99d6c5b78bb0a158f273d04c62b00e7ebcb86492593b42974ea'}
def record(d,w):return struct.pack('<BI',d,len(w))+w
def header_pack(frames):return b'KBNHDR01'+struct.pack('<H',len(frames))+b''.join(record(d,w)for d,w in frames)
def body_pack(headers,frames):
 return b'KBNBOD01'+struct.pack('<H',len(headers))+b''.join(struct.pack('<I',len(h))+h for h in headers)+struct.pack('<H',len(frames))+b''.join(record(d,w)for d,w in frames)
def extract_original_body(bp):
 root=bp/'tn10-transaction-evidence';m=(root/'checkpoints/manifest.json').read_bytes()
 x=json.loads(m)['files']['public-body-source.json'];assert x['sha256']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
 data=[]
 for c in x['chunks']:
  p=root/'checkpoints'/c['file'];a=p.read_bytes();assert len(a)==c['bytes'] and sha(a)==c['sha256'];data.append(a)
 packed=base64.b64decode(b''.join(data));assert len(packed)==x['compressed_bytes']and sha(packed)==x['compressed_sha256']
 original=gzip.decompress(packed);assert len(original)==x['bytes'] and sha(original)==x['sha256']
 return json.loads(original)
def generate(src,root,protoc):
 bp=src/'blood-port'
 for n,v in PINS.items():assert sha((bp/n).read_bytes())==v,n
 mf=(bp/'tn10-public-capture24-adapter/fixture-manifest.json').read_bytes();m=json.loads(mf)
 roster=root/'split/consumer/expanded24.roster';raw=roster.read_bytes();assert sha(raw)==m['files'][roster.name]['sha256']
 look=m['reference_pin'];assert look=='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
 pos=10;rows=[]
 for _ in range(int.from_bytes(raw[8:10],'little')):
  pin=raw[pos:pos+32].hex();stamp,n=struct.unpack_from('<QH',raw,pos+32);pos+=42
  for _ in range(n):
   h=raw[pos:pos+32];ln=struct.unpack_from('<I',raw,pos+32)[0];pos+=36
   if pin==look:rows.append((h,raw[pos:pos+ln]))
   pos+=ln
 assert pos==len(raw)and len(rows)==24
 br=runpy.run_path(str(bp/'block-body-validation/generate.py'),run_name='body_oracle')
 bc=runpy.run_path(str(bp/'peer-block-body-transport/verify_block.py'),run_name='body_codec')
 spec=importlib.util.spec_from_file_location('header_oracle',bp/'peer-header-transport/verify_headers.py');hc=importlib.util.module_from_spec(spec);spec.loader.exec_module(hc)
 nodes=ast.parse((bp/'tn10-transaction-evidence/generate_vectors.py').read_text()).body
 fn=next(v for v in nodes if isinstance(v,ast.FunctionDef)and v.name=='parse');scope={'full':br['full']};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(bp/'tn10-transaction-evidence/generate_vectors.py'),'exec'),scope)
 schema=bp/'tn10-native-catalog-extension/proto'
 prior=json.loads((bp/'tn10-frontier-relay-intake/source-receipt.json').read_text())['rust_sources']
 for name in ('messages.proto','p2p.proto'):assert sha((schema/name).read_bytes())==prior['protocol/p2p/proto/'+name]
 def pb(kind,t):return subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.'+kind,'messages.proto'if kind=='KaspadMessage'else'p2p.proto'],input=t.encode('ascii'))
 heads={}
 for i in range(11,22):
  h,b=rows[i];x=hc.parse_preimage(b);assert hc.digest(b)==h and hc.make_preimage(x)==b;heads[i]=x
 def hid(i,n):return hc.hash_text(n,rows[i][0])
 def msg(t):return pb('KaspadMessage',t)
 def chunk(idx,route):return msg('blockHeaders {'+' '.join('blockHeaders {'+hc.header_text(heads[i])+'}'for i in idx)+'} response_id:'+str(route))
 def header(i):return pb('BlockHeader',hc.header_text(heads[i]))
 assert rows[11][0].hex()=='6d95717960b92b4ad928c3b5a19212d50f0750c7b663f67489b1d75e45672fd0'
 assert rows[18][0].hex()=='c1e3c35e85f7793fe09f8fd70030269fb59a57244fab159503452570b15f7461'
 assert rows[21][0].hex()=='412496c3d613497efc49a66760e9d8d2be7eb8ab5070ecd3dafdb54796d5c5f8'
 for i in range(12,19):assert heads[i]['levels'][0]==[rows[i-1][0]]
 assert rows[18][0] in heads[21]['levels'][0]
 ack=msg('requestNextHeaders {}')
 hs=header_pack([(0,msg('requestHeaders {'+hid(11,'lowHash')+' '+hid(18,'highHash')+'} request_id:90')),(1,chunk(range(12,16),90)),(0,ack),(1,chunk(range(16,19),90)),(0,ack),(1,msg('DoneHeaders {} response_id:90')),(0,msg('requestAntipast {'+hid(18,'blockHash')+' '+hid(21,'contextHash')+'} request_id:91')),(1,chunk([21],91)),(1,msg('DoneHeaders {} response_id:91'))])
 original=extract_original_body(bp);exact={x['row']:x for x in original['exact_bodies']}
 def rpc(tx):
  out=[]
  for x in tx['outputs']:
   b=hx(x['scriptPublicKey']);out.append(dict(amount=x['value'],scriptPublicKey=dict(version=int.from_bytes(b[:2],'little'),scriptPublicKey=b[2:].hex()),covenant=None))
  return dict(version=tx['version'],inputs=tx['inputs'],outputs=out,lockTime=tx['lockTime'],subnetworkId=tx['subnetworkId'],gas=tx['gas'],payload=tx['payload'])
 def body(i,route):
  e=exact[i];assert e['id']==rows[i][0].hex();txs=list(map(hx,e['preimages']));texts=[];refs=0
  for raw in txs:
   t=scope['parse'](raw);q=rpc(t);assert bc['pre'](q,0,t['storageMass'])==raw;refs+=len(t['inputs']);texts.append('transactions {'+bc['transaction_text'](q,t['storageMass'])+'}')
  assert bc['merkle'](list(map(hx,e['full_hashes'])))==heads[i]['merkle']
  digest=sha(b'BTN10BODY1'+rows[i][0]+len(txs).to_bytes(8,'little')+b''.join(len(x).to_bytes(8,'little')+x for x in txs))
  return msg('blockBody {'+' '.join(texts)+'} response_id:'+str(route)),{'id':e['id'],'digest':digest,'references':refs,'txCount':len(txs)}
 bmeta={};bundles={}
 for label,idx,route in [('sink',[11,17],93),('relay',[21],94)]:
  frames=[(0,msg('requestBlockBodies {'+' '.join(hid(i,'hashes')for i in idx)+'} request_id:'+str(route)))]
  for i in idx:
   b,meta=body(i,route);frames.append((1,b));bmeta[str(i)]=meta
  bundles[label]=body_pack([header(i)for i in idx],frames)
 assert sum(v['references']for v in bmeta.values())==150
 orphan=b'KBPBOR01'+struct.pack('<H',2)+rows[17][0]+bytes([2])+rows[21][0]+bytes([1])
 bundles.update(headers=hs,orphans=orphan)
 meta={'source':look,'rosterPin':sha(raw),'manifestPin':sha(mf),'ids':[rows[i][0].hex()for i in [11,12,13,14,15,16,17,18,21]],'bodies':bmeta,'wire':{k:dict(bytes=len(v),sha256=sha(v))for k,v in bundles.items()},'scope':'Reconstructed archived wire with illustrative explicitly reported orphan outcomes; not live history.'}
 return bundles,meta
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','store','output'):p.add_argument(n,type=Path)
 p.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'))
 a=p.parse_args();b,m=generate(a.source,a.store,a.protoc);a.output.mkdir()
 for k,v in b.items():(a.output/(k+'.bin')).write_bytes(v)
 (a.output/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m,indent=2))
