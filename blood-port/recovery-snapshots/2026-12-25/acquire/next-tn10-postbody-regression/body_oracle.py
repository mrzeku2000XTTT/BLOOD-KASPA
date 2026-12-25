# Independently reconstructed by QA agent from previously verified source.
from pathlib import Path
import base64,gzip,hashlib,importlib.util,json,struct,subprocess,os
D=Path(__file__).resolve().parent;P=Path(os.environ['BLOOD_RESTORED_PORT_ROOT']) if 'BLOOD_RESTORED_PORT_ROOT' in os.environ else D.parent
G='2607c4629fe3eddad4e957247c6955358fc96e04'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(name,p,dig):
 assert sha(p.read_bytes())==dig,p
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('header_oracle',P/'next-tn10-ibd-header-regression/generate.py','194d0ab16da1143f80b62a3dd13399e795144e1dc030e5f0be1140ccbd164472')
blake3=load('id_v1_reference',P/'transaction-codec/fixtures/blake3_fixture.py','5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6')
PIN={**{k:v for k,v in h.PIN.items()if k.endswith('.proto')},
 'protocol/flows/src/v10/request_block_bodies.rs':'eb10e118c5e23f82e16ca2c5989c38df3ded021c2a2d935d015684d5c233974b',
 'protocol/flows/src/v10/request_ibd_blocks.rs':'f1cbcf18d0615e592934649241a91f2f15a6e49169800368caaca7a8d72deedf',
 'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
 'consensus/core/src/hashing/tx.rs':'b89996b5393a526dd4e1b8b7aeaee4f4dbad515252d9e12b6e2d288a7d8f6d4d',
 'protocol/p2p/src/convert/tx.rs':'5be9aad0fae8df0702cc72425834ee189c5fadb15a3e460d033bb4e459f4423a'}
q=lambda n,w=8:int(n).to_bytes(w,'little')
v=lambda b:q(len(b))+b
b2=lambda x,tag:hashlib.blake2b(x,key=tag,digest_size=32).digest()
def parse_tx(raw):
 p=0
 def take(n):
  nonlocal p
  assert n<=len(raw)-p
  b=raw[p:p+n];p+=n;return b
 def n(w=8):return int.from_bytes(take(w),'little')
 def var():return take(n())
 version=n(2);assert version in (0,1)
 ins=[]
 for _ in range(n()):
  point=take(32);idx=n(4);script=var()
  if version==0:commit=n(1)
  sequence=n()
  if version==1:commit=n(2)
  ins.append((point,idx,script,sequence,commit))
 outs=[]
 for _ in range(n()):
  amount=n();sv=n(2);script=var()
  if version==1:assert n(1)==0
  outs.append((amount,sv,script))
 lock=n();sub=take(20);gas=n();payload=var()
 mass=n() if version==1 or p<len(raw)else 0
 assert p==len(raw)
 t=(version,ins,outs,lock,sub,gas,payload,mass)
 assert serialize(t,True)==raw
 return t
def serialize(t,include_witness,exclude_payload=False):
 version,ins,outs,lock,sub,gas,payload,mass=t
 parts=[q(version,2),q(len(ins))]
 for prev,idx,script,sequence,commit in ins:
  parts.extend((prev,q(idx,4),v(script if include_witness else b'')))
  if version==0 and include_witness:parts.append(q(commit,1))
  parts.append(q(sequence))
  if version==1 and include_witness:parts.append(q(commit,2))
 parts.append(q(len(outs)))
 for value,sv,script in outs:
  parts.extend((q(value),q(sv,2),v(script)))
  if version==1:parts.append(b'\x00')
 parts.extend((q(lock),sub,q(gas),v(b''if exclude_payload else payload)))
 if include_witness and (version==1 or mass!=0):parts.append(q(mass))
 return b''.join(parts)
def txid(t):
 if t[0]==0:return b2(serialize(t,False),b'TransactionID')
 return blake3.keyed(blake3.keyed(t[6],b'PayloadDigest')+blake3.keyed(serialize(t,False,True),b'TransactionRest'),b'TransactionV1Id')
def txtext(t):
 version,ins,outs,lock,sub,gas,payload,mass=t
 parts=[f'version:{version}',f'lockTime:{lock}',h.htext('subnetworkId',sub),f'gas:{gas}',f'payload:{h.quote(payload)}',f'storage_mass:{mass}']
 for prev,idx,script,seq,commit in ins:
  parts.append('inputs { previousOutpoint { '+h.htext('transactionId',prev)+f' index:{idx} }} signatureScript:{h.quote(script)} sequence:{seq} compute_commit:{commit} }}')
 for value,sv,script in outs:parts.append(f'outputs {{ value:{value} scriptPublicKey {{ version:{sv} script:{h.quote(script)} }} }}')
 return ' '.join(parts)
def merkle(xs):
 xs=list(xs);assert xs
 while len(xs)>1:
  if len(xs)%2:xs.append(bytes(32))
  xs=[b2(xs[i]+xs[i+1],b'MerkleBranchHash')for i in range(0,len(xs),2)]
 return xs[0]
def sources():
 archive=(P/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes();assert sha(archive)==h.ARCHIVE
 headers=json.loads(gzip.decompress(archive))['rows']
 p=P/'tn10-transaction-evidence/checkpoints';mraw=(p/'manifest.json').read_bytes()
 meta=json.loads(mraw)['files']['public-body-source.json'];assert meta['sha256']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
 parts=[]
 for x in meta['chunks']:
  raw=(p/x['file']).read_bytes();assert len(raw)==x['bytes'] and sha(raw)==x['sha256'];parts.append(raw)
 comp=base64.b64decode(b''.join(parts));assert len(comp)==meta['compressed_bytes']and sha(comp)==meta['compressed_sha256']
 raw=gzip.decompress(comp);assert len(raw)==meta['bytes']and sha(raw)==meta['sha256']
 source=json.loads(raw)
 assert source['original_batch_sha256']=='e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e'
 assert len(source['exact_bodies'])==237
 return headers,{x['row']:x for x in source['exact_bodies']},meta
