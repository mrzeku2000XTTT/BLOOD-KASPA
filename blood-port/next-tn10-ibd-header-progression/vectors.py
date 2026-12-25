"""Exact retained real configured-genesis Done and re-encoded archived TN10 header witnesses."""
from pathlib import Path
import hashlib,json,sys,subprocess,tempfile,shutil,importlib.util,gzip
D=Path(__file__).resolve().parent;P=D.parent
UP=Path(sys.argv[1]).resolve();G='2607c4629fe3eddad4e957247c6955358fc96e04'
sha=lambda b:hashlib.sha256(b).hexdigest();protoc=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert protoc
sys.dont_write_bytecode=True
oraclep=P/'peer-header-transport/verify_headers.py';spec=importlib.util.spec_from_file_location('oracle',oraclep);o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o)
old=P/'live-header-fixtures/fixtures';headers=old/'tn10-headers.json';getblocks=old/'tn10-getblocks.json';vectors=old/'expected-vectors.json'
f=json.loads(headers.read_text());gb=json.loads(getblocks.read_text());ev={v['hash']:v for v in json.loads(vectors.read_text())}
assert f['network']==gb['network']=='kaspa-testnet-10'
# Do not use the partial level-zero getBlock projections: the prior source
# explicitly recorded the reconstructed canonical mismatch for all five.
assert all(v['rejected_incomplete_projection'] and o.digest(bytes.fromhex(v['preimage_hex'])).hex()!=v['hash'] for v in ev.values() if 'rejected_incomplete_projection' in v)
archive=P/'tn10-header-bundle-context/public-header-bundle.json.gz'
bundle=json.loads(gzip.decompress(archive.read_bytes()))
assert sha(getblocks.read_bytes())==bundle['pinned_first_five_sha256']
for i,b in enumerate(gb['capture']['response']['blocks']):
 assert bundle['rows'][i]=={'id':b['verboseData']['hash'],'header':b['header']}
arch={x['id']:x['header'] for x in bundle['rows']}
ids=list(next(k for k in arch if k.startswith(p)) for p in ['6d95717960b9','c4fd22980105','a21519899e7a','100484c518b1','8fd74661768b','8573dfbcbf3d'])
keys=['low','a','b','c','relay','other'];records={k:arch[h] for k,h in zip(keys,ids)}
source_hashes={};parsed={};canonical={}
for k,h in zip(keys,ids):
 row=records[k]
 hh=dict(version=row['version'],levels=[[bytes.fromhex(p) for p in lev['parentHashes']]for lev in row['parents']],
  merkle=bytes.fromhex(row['hashMerkleRoot']),accepted=bytes.fromhex(row['acceptedIdMerkleRoot']),commitment=bytes.fromhex(row['utxoCommitment']),
  timestamp=int(row['timestamp']),bits=row['bits'],nonce=int(row['nonce']),daa=int(row['daaScore']),blue=int(row['blueScore']),work=int(row['blueWork'],16).to_bytes(24,'big').lstrip(bytes(1)),pruning=bytes.fromhex(row['pruningPoint']))
 raw=o.make_preimage(hh)
 assert o.parse_preimage(raw)==hh and o.digest(raw).hex()==h,(k,h,o.digest(raw).hex())
 if h in ev:assert raw.hex()==ev[h]['preimage_hex']
 parsed[k]=hh;canonical[k]=raw
for parent,child in zip(keys[:3],keys[1:4]):
 p=ids[keys.index(parent)]
 assert records[child]['parents'][0]['parentHashes']==[p]
 assert parsed[child]['daa']==parsed[parent]['daa']+1 and parsed[child]['blue']==parsed[parent]['blue']+1
actualp=P/'peer-sync-checkpoint/fixtures/genesis-capture.json';actual=json.loads(actualp.read_text());done=next(x for x in actual['frames'] if x['field']==43)
assert actual['protocol']==11 and done['route']==0 and done['protoc_identical']
raw_done=bytes.fromhex(done['wire_hex']);assert sha(raw_done)==done['sha256']
pinned=['protocol/p2p/proto/messages.proto','protocol/p2p/proto/p2p.proto','protocol/p2p/src/convert/header.rs','protocol/flows/src/v10/request_headers.rs','protocol/flows/src/v10/request_antipast.rs','protocol/flows/src/ibd/streams.rs','protocol/flows/src/ibd/flow.rs','consensus/src/processes/sync/mod.rs','consensus/src/consensus/mod.rs','protocol/p2p/src/common.rs']
with tempfile.TemporaryDirectory(prefix='header-progression-proto-') as td:
 t=Path(td)
 for p in pinned:
  b=subprocess.check_output(['git','-C',str(UP),'show',G+':'+p]);source_hashes[p]=sha(b)
  if p.endswith('.proto'):(t/Path(p).name).write_bytes(b)
 def env(name,body='',req=0,resp=0):
  text=f'{name} {{ {body} }}'+(f' request_id:{req}' if req else '')+(f' response_id:{resp}' if resp else '')
  return subprocess.check_output([protoc,f'-I{t}','--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 def req(low,high,route=0,anti=False):
  a='blockHash' if anti else 'lowHash';b='contextHash' if anti else 'highHash'
  return env('requestAntipast' if anti else 'requestHeaders',o.hash_text(a,low)+' '+o.hash_text(b,high),req=route)
 def chunk(*names,route=0,request_id=0):
  return env('blockHeaders',' '.join('blockHeaders { '+o.header_text(parsed[k])+' }' for k in names),req=request_id,resp=route)
 v={k:bytes.fromhex(h) for k,h in zip(keys,ids)}
 genesis=bytes.fromhex('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370')
 v['genesis']=genesis
 v['req_genesis']=req(genesis,genesis)
 v['actual_done']=raw_done
 assert raw_done==env('DoneHeaders')
 v['req_full']=req(v['low'],v['c'])
 v['req_full73']=req(v['low'],v['c'],73)
 v['req_first']=req(v['low'],v['b'],73)
 v['req_second']=req(v['b'],v['c'],74)
 v['req_wrong_low']=req(v['a'],v['c'],74)
 v['req_back']=req(v['c'],v['a'],74)
 v['req_equal']=req(v['c'],v['c'],74)
 v['req_wrongresponse']=env('requestHeaders',o.hash_text('lowHash',v['low'])+' '+o.hash_text('highHash',v['c']),resp=73)
 v['req_antipast']=req(v['c'],v['relay'],75,True)
 v['req_antipast_wrong']=req(v['b'],v['relay'],75,True)
 v['req_antipast_known']=req(v['c'],v['a'],75,True)
 v['ack']=env('requestNextHeaders')
 v['ack_bad']=env('requestNextHeaders',req=73)
 for route in [0,73,74,75]:
  for label,msg in [('a',['a']),('b',['b']),('c',['c']),('ab',['a','b']),('bc',['b','c']),('cb',['c','b']),('dup',['a','a']),('low',['low']),('relay',['relay']),('other',['other']),('relay_other',['relay','other']),('empty',[])]:
   v[label+str(route)]=chunk(*msg,route=route)
  v['done'+str(route)]=env('DoneHeaders',resp=route)
 v['incoming_request']=chunk('a',route=73,request_id=71)
 v['malformed']=bytes([202,2,128])
 # actual previous blank rejection is not a header response; negative control only.
 rejp=P/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json';x=json.loads(rejp.read_text())
 rej=next(x for c in x['cases'] if c['mode']=='trusted-genesis' for x in c['actual_frames']if x['field']==22)
 v['reject']=bytes.fromhex(rej['wire_hex']);assert sha(v['reject'])==rej['wire_sha256']
 # Preserve exact independent canonical header bytes for the archive comparison.
 for k,h in zip(keys,ids):v['canonical_'+k]=canonical[k]
text='namespace kaspa.headercapture\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}' for k,x in v.items())+'\n'
metadata={'scope':'Actual isolated official genesis Done43 wire only; historical public TN10 header content independently canonical/preimage verified and re-encoded as illustrative protobuf chunks, NOT actual range network capture or current authority. Antipast fixture unrelated to actual verified ancestry.',
 'upstream':G,'source_sha256':source_hashes,'archive_sha256':{str(p.relative_to(P)):sha(p.read_bytes())for p in [headers,getblocks,vectors,archive,actualp,rejp,oraclep]},'protoc':subprocess.check_output([protoc,'--version'],text=True).strip(),
 'archive_headers':{k:{'hash':h,'level_zero_parents':records[k]['parents'][0]['parentHashes'],'daa':parsed[k]['daa'],'blue':parsed[k]['blue']}for k,h in zip(keys,ids)},
 'vectors':{k:{'bytes':len(x),'sha256':sha(x)}for k,x in v.items()}}
result=json.dumps(metadata,indent=2)+'\n'
if '--verify' in sys.argv:
 assert (D/'vectors.blood').read_text()==text and (D/'VECTORS.json').read_text()==result
else:
 (D/'vectors.blood').write_text(text);(D/'VECTORS.json').write_text(result)
print(len(v),'exact protocol/archived/reconstructed fixture vectors; actual real genesis Done; four consecutive archived headers')
