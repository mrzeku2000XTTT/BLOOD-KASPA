"""Independent pinned protobuf and complete public archive body reconstruction; no network or signing."""
from pathlib import Path
import hashlib,json,sys,subprocess,tempfile,shutil,importlib.util,runpy
D=Path(__file__).resolve().parent;P=D.parent;UP=Path(sys.argv[1]).resolve()
G='2607c4629fe3eddad4e957247c6955358fc96e04'
sha=lambda b:hashlib.sha256(b).hexdigest();protoc=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert protoc
sys.dont_write_bytecode=True
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
oracle_h=P/'peer-header-transport/verify_headers.py';oracle_b=P/'peer-block-body-transport/verify_block.py'
h=module(oracle_h,'header_oracle');b=module(oracle_b,'body_oracle')
oraclep=P/'cli-replay/smoke_same_block.py';oracle=runpy.run_path(str(oraclep),run_name='offline_public_oracle')
vectors=oracle['check']()[:3]
sourcep=P/'cli-replay/public-tn10-same-block/source.json';vectorsp=P/'cli-replay/public-tn10-same-block/vectors.json'
source=json.loads(sourcep.read_text());prior_manifest=P/'peer-block-delivery-driver/FIXTURES.json';previous=json.loads(prior_manifest.read_text())
assert sha(sourcep.read_bytes())==previous['archive_source_sha256']
actualp=P/'peer-sync-checkpoint/fixtures/genesis-capture.json';actual=json.loads(actualp.read_text())
assert sha(actualp.read_bytes())==previous['reference_capture_sha256']
actual_frames={(x['field'],x['route']):bytes.fromhex(x['wire_hex']) for x in actual['frames']}
for x in actual['frames']:assert sha(bytes.fromhex(x['wire_hex']))==x['sha256'] and x['protoc_identical']
def varint(raw,p):
 v=0;shift=0
 while True:
  z=raw[p];p+=1;v|=(z&127)<<shift
  if z<128:return v,p
  shift+=7
def nested(raw,p,field):
 tag,p=varint(raw,p);assert tag==field*8+2
 n,p=varint(raw,p);assert p+n<=len(raw)
 return raw[p:p+n]
full_genesis=actual_frames[(13,23)];split_genesis=actual_frames[(57,24)]
genesis_hdr=nested(nested(full_genesis,0,13),0,1)
# These exact raw nested bytes are from the existing official capture;
# independent canonical genesis preimage retained in prior public vector.
from ast import literal_eval
import re
genesisp=P/'peer-header-transport/transport/public_fixture.blood';txt=genesisp.read_text()
gen_wire=bytes(literal_eval(re.search(r'fn genesis_wire\(\)->Vec<u8> \{ (\[.*\]) \}',txt).group(1)))
gen_pre=bytes(literal_eval(re.search(r'fn genesis_preimage\(\)->Vec<u8> \{ (\[.*\]) \}',txt).group(1)))
g=bytes.fromhex('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370')
assert genesis_hdr==gen_wire and h.digest(gen_pre)==g
pinpaths=['protocol/p2p/proto/messages.proto','protocol/p2p/proto/p2p.proto','protocol/flows/src/v10/request_block_bodies.rs','protocol/flows/src/v10/request_ibd_blocks.rs','protocol/flows/src/ibd/flow.rs','protocol/flows/src/ibd/streams.rs','protocol/p2p/src/convert/header.rs','protocol/p2p/src/convert/block.rs','protocol/p2p/src/convert/tx.rs','protocol/p2p/src/common.rs','consensus/core/src/hashing/tx.rs','consensus/core/src/merkle.rs','crypto/merkle/src/lib.rs']
pins={};v={};headertext={};bodytext={};canonical={};pub={}
with tempfile.TemporaryDirectory(prefix='body-progression-proto-') as td:
 t=Path(td)
 for p in pinpaths:
  content=subprocess.check_output(['git','-C',str(UP),'show',G+':'+p]);pins[p]=sha(content)
  if p.endswith('.proto'):(t/Path(p).name).write_bytes(content)
 def enc(kind,text,schema='p2p.proto'):
  return subprocess.check_output([protoc,f'-I{t}',f'--encode=protowire.{kind}',schema],input=text.encode())
 def env(name,text='',req=0,resp=0):
  return enc('KaspadMessage',f'{name} {{ {text} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else ''),'messages.proto')
 def request(ids,route,full=False):
  return env('requestIBDBlocks'if full else 'requestBlockBodies',' '.join(h.hash_text('hashes',x)for x in ids),req=route)
 def body(key,route):return env('blockBody',bodytext[key],resp=route)
 def full(key,route):return env('ibdBlock','header { '+headertext[key]+' } '+bodytext[key],resp=route)
 v.update(genesis=g,genesis_header=gen_wire,genesis_canonical=gen_pre,actual_full=full_genesis,actual_body=split_genesis,genesis_body_request=request([g],24),genesis_full_request=request([g],23,True))
 # Reuse independent canonical oracle and pinned original source, not any
 # invented new transaction data or missing mass/signature material.
 for k,row,expected,prev in zip('abc',source['blocks'],vectors,previous['public']):
  raw=bytes.fromhex(expected['header_hex']);hash_=bytes.fromhex(expected['hash'])
  hh=h.parse_preimage(raw)
  assert h.make_preimage(hh)==raw and h.digest(raw)==hash_ and prev['id']==hash_.hex()
  ht=h.header_text(hh);headertext[k]=ht;canonical[k]=raw
  v[k]=hash_;v['header_'+k]=enc('BlockHeader',ht);v['canonical_'+k]=raw
  txs=row['transactions'];txtexts=[];txhash=[];txids=[]
  for tx,pre in zip(txs,expected['tx_preimages']):
   mass=tx.get('mass') or 0;pr=b.pre(tx,0,mass);assert pr.hex()==pre
   dig=b.b2(pr,b'TransactionHash');assert dig.hex()==tx['verboseData']['hash'];txhash.append(dig)
   txtexts.append('transactions { '+b.transaction_text(tx,mass)+' }')
   txids.append(bytes.fromhex(tx['verboseData']['transactionId']))
  root=b.merkle(txhash);assert root.hex()==expected['root']==prev['merkle']
  v['root_'+k]=root;bodytext[k]=' '.join(txtexts)
  pub[k]={'id':hash_.hex(),'root':root.hex(),'transactions':len(txhash),'tx_full_hashes':[x.hex()for x in txhash],'tx_ids':[x.hex()for x in txids]}
  v['txhashes_'+k]=b''.join(txhash);v['txids_'+k]=b''.join(txids)
 # Fixed one-nonce alternate header with same committed body root, not a
 # real block or mined candidate. Tests ambiguous split-root correlation.
 alt=h.parse_preimage(canonical['a']);alt['nonce']+=1
 raw=h.make_preimage(alt);v['alt']=h.digest(raw);v['canonical_alt']=raw
 assert v['alt']!=v['a'] and alt['merkle']==v['root_a']
 headertext['alt']=h.header_text(alt);v['header_alt']=enc('BlockHeader',headertext['alt']);bodytext['alt']=bodytext['a']
 for k,route in [('a',81),('b',81),('c',81),('a',0),('b',0),('c',82)]:
  v[f'body_{k}{route}']=body(k,route)
 for k,route in [('a',83),('alt',83),('c',83)]:
  v[f'full_{k}{route}']=full(k,route)
 v['full_bad_merkle83']=env('ibdBlock','header { '+headertext['a']+' } '+bodytext['c'],resp=83)
 v['req_batch81']=request([v[k]for k in 'abc'],81)
 v['req_wrongorder']=request([v[k]for k in 'bac'],81)
 v['req_single_a']=request([v['a']],81)
 v['req_single_b']=request([v['b']],81)
 v['req_single_c']=request([v['c']],81)
 v['req_single_c82']=request([v['c']],82)
 v['req_ab81']=request([v['a'],v['b']],81)
 v['req_trusted0']=request([v['a'],v['b']],0)
 v['req_duplicate']=request([v['a'],v['a']],81)
 v['req_ambiguous']=request([v['a'],v['alt']],81)
 v['req_alt81']=request([v['alt']],81)
 v['req_full_a83']=request([v['a']],83,True)
 v['req_full_alt83']=request([v['alt']],83,True)
 v['req_full_ambiguous']=request([v['a'],v['alt']],83,True)
 v['req_full_c83']=request([v['c']],83,True)
 v['req_empty']=request([],81)
 v['req_99']=request([v['a']]*99,81)
 v['req_100']=request([v['a']]*100,81)
 v['req_response_route']=env('requestBlockBodies',h.hash_text('hashes',v['a']),resp=81)
 v['empty_body81']=env('blockBody',resp=81)
 v['wrong_requestid_body']=env('blockBody',bodytext['c'],req=1,resp=81)
 v['done81']=env('DoneHeaders',resp=81)
 v['malformed']=bytes([202,3,128])
 rejp=P/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json';x=json.loads(rejp.read_text());rej=next(x for c in x['cases'] if c['mode']=='trusted-genesis'for x in c['actual_frames']if x['field']==22)
 v['reject']=bytes.fromhex(rej['wire_hex']);assert sha(v['reject'])==rej['wire_sha256']
text='namespace kaspa.bodycapture\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}'for k,x in v.items())+'\n'
doc={'scope':'Actual isolated genesis full/body wire; three complete historical public bodies independently verified and protobuf-reencoded, no actual non-genesis P2P capture or admission. One fixed-nonce synthetic alternate same-root header for ambiguity only, no PoW search.',
 'upstream':G,'upstream_sources':pins,'archive_sources':{str(p.relative_to(P)):sha(p.read_bytes())for p in [sourcep,vectorsp,prior_manifest,actualp,genesisp,oracle_h,oracle_b,oraclep,P/'cli-replay/replay_go_bodies.py',rejp]},
 'protoc':subprocess.check_output([protoc,'--version'],text=True).strip(),'historical_bodies':pub,'vectors':{k:{'bytes':len(x),'sha256':sha(x)}for k,x in v.items()}}
if '--verify' in sys.argv:
 assert (D/'vectors.blood').read_text()==text and json.loads((D/'VECTORS.json').read_text())==doc
else:
 (D/'vectors.blood').write_text(text);(D/'VECTORS.json').write_text(json.dumps(doc,indent=2)+'\n')
print(len(v),'exact fixture vectors; three actual complete historical bodies,',sum(x['transactions']for x in pub.values()),'original tx; exact captured genesis full/body')
