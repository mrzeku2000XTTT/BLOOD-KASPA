"""Independent official protobuf + canonical historical TN10 header oracle."""
from pathlib import Path
import argparse,gzip,hashlib,itertools,json,struct,subprocess
H=Path(__file__).resolve().parent;P=H.parent
G='2607c4629fe3eddad4e957247c6955358fc96e04'
ARCHIVE='6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac'
PIN={'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
'protocol/flows/src/v10/request_headers.rs':'f4273f53bdbcfebaf4a7650f0159c29595600d3241d14d5bee092595197cb8a9',
'protocol/flows/src/v10/request_antipast.rs':'bf1e336d1079d5c59f8f346b832c833fdd1cb96f60a028f90916adf242dbf725',
'protocol/flows/src/ibd/streams.rs':'3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8',
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def quote(raw):return '"'+''.join(chr(92)+f'{b:03o}'for b in raw)+'"'
def htext(name,raw):return f'{name} {{ bytes:{quote(raw)} }}'
def canonical(h):
 levels=[[bytes.fromhex(x)for x in row['parentHashes']]for row in h['parents']]
 work=h['blueWork'];work=bytes.fromhex(('0'if len(work)%2 else '')+work).lstrip(b'\0')
 fields=[struct.pack('<HQ',h['version'],len(levels))]
 for ps in levels:fields.extend([struct.pack('<Q',len(ps)),*ps])
 fields.extend(bytes.fromhex(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
 fields.append(struct.pack('<QIQQQQ',int(h['timestamp']),h['bits'],int(h['nonce']),int(h['daaScore']),int(h['blueScore']),len(work)))
 fields.extend([work,bytes.fromhex(h['pruningPoint'])]);return b''.join(fields),levels,work
def headertext(h):
 canon,levels,work=canonical(h)
 out=[f'{k}:{int(h[k])}'for k in ('version','timestamp','bits','nonce','daaScore','blueScore')]
 out.append(f'blueWork:{quote(work)}')
 out.extend(htext(k,bytes.fromhex(h[k]))for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'))
 cumulative=0
 for ps,group in itertools.groupby(levels):
  cumulative+=sum(1 for _ in group)
  out.append(f'parents {{ cumulativeLevel:{cumulative} '+' '.join(htext('parentHashes',x)for x in ps)+' }')
 return ' '.join(out)
def main(ref,protoc,write):
 # Read the exact public version from the existing authorized Git object
 # store, even if the working copy is a different revision.
 import tempfile
 src={k:subprocess.check_output(['git','-C',str(ref),'show',f'{G}:{k}'])for k in PIN}
 assert {k:sha(v)for k,v in src.items()}==PIN
 stream=src['protocol/flows/src/ibd/streams.rs'].decode()
 assert 'RequestNextHeadersMessage {}'in stream and 'if let Ok(Some(_)) = res' in stream
 ar=(P/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes();assert sha(ar)==ARCHIVE
 archive=json.loads(gzip.decompress(ar));d={r['id']:r['header']for r in archive['rows']}
 def parents(x):return d[x]['parents'][0]['parentHashes'] if d[x]['parents']else []
 chains=[]
 for x in d:
  c=[x]
  while len(parents(c[-1]))==1 and parents(c[-1])[0]in d and parents(c[-1])[0]not in c:
   c.append(parents(c[-1])[0])
   if len(c)>20:break
  if len(c)>=12:chains.append(c)
 # Deterministic longest chain distinct from acquisition's tiny examples.
 chain=list(reversed(sorted(chains,key=lambda c:(-len(c),c[0]))[0]))
 assert len(chain)==12 and all(parents(chain[i])==[chain[i-1]]for i in range(1,len(chain)))
 sibling=next(x for x in sorted(d)if x!=chain[-1]and parents(x)==[chain[-2]])
 other=next(x for x in sorted(d)if x not in chain+[sibling])
 rows=chain+[sibling,other]
 for x in rows:
  assert hashlib.blake2b(canonical(d[x])[0],key=b'BlockHash',digest_size=32).hexdigest()==x
 genesis=bytes.fromhex('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370')
 V={'genesis':genesis,'sibling':bytes.fromhex(sibling),'other':bytes.fromhex(other)}
 for i,x in enumerate(chain):V[f'hash{i}']=bytes.fromhex(x)
 with tempfile.TemporaryDirectory()as tmp:
  t=Path(tmp)
  for k,v in src.items():
   if k.endswith('.proto'):(t/Path(k).name).write_bytes(v)
  def env(name,body='',req=0,resp=0):
   data=f'{name} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')
   return subprocess.check_output([protoc,'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=data.encode())
  def request(lo,hi,r=0):return env('requestHeaders',htext('lowHash',lo)+htext('highHash',hi),req=r)
  def chunk(ids,r=0):return env('blockHeaders',' '.join('blockHeaders { '+headertext(d[x])+' }'for x in ids),resp=r)
  def anti(high,relay,r=0):return env('requestAntipast',htext('blockHash',high)+htext('contextHash',relay),req=r)
  for r in (0,77):
   V[f'request{r}']=request(V['hash0'],V['hash11'],r)
   V[f'request_first{r}']=request(V['hash0'],V['hash3'],r)
   V[f'request_second{r}']=request(V['hash3'],V['hash7'],r)
   V[f'request_third{r}']=request(V['hash7'],V['hash11'],r)
   V[f'request_wrong_low{r}']=request(V['hash2'],V['hash7'],r)
   V[f'request_wrong_high{r}']=request(V['hash0'],V['hash10'],r)
   V[f'request_equal{r}']=request(V['hash3'],V['hash3'],r)
   V[f'request_genesis{r}']=request(genesis,genesis,r)
   V[f'chunk_first{r}']=chunk(chain[1:4],r)
   V[f'chunk_second{r}']=chunk(chain[4:8],r)
   V[f'chunk_third{r}']=chunk(chain[8:12],r)
   V[f'chunk_duplicate{r}']=chunk([chain[1],chain[1]],r)
   V[f'chunk_crossdup{r}']=chunk([chain[3],chain[4]],r)
   V[f'chunk_low{r}']=chunk([chain[0]],r)
   V[f'chunk_reverse{r}']=chunk(list(reversed(chain[1:4])),r)
   V[f'chunk_high_extra{r}']=chunk([chain[11],sibling],r)
   V[f'chunk_sibling{r}']=chunk([sibling],r)
   V[f'chunk_empty{r}']=chunk([],r)
   V[f'chunk_missing_high{r}']=chunk(chain[8:11],r)
   V[f'chunk_anti_wrong{r}']=chunk([other],r)
   V[f'done{r}']=env('DoneHeaders',resp=r)
   V[f'anti{r}']=anti(V['hash11'],V['sibling'],r)
   V[f'anti_wrong{r}']=anti(V['hash10'],V['sibling'],r)
   V[f'ack_bad{r}']=env('requestNextHeaders',req=r,resp=0 if r else 77)
  V['ack']=env('requestNextHeaders')
  V['wrong_type']=env('requestPruningPointAndItsAnticone',req=77)
  V['malformed']=V['request77'][:-1]
  V['extra']=V['request77']+b'\0'
  V['chunk_short']=V['chunk_first77'][:-1]
  V['chunk_request_id']=env('blockHeaders','blockHeaders { '+headertext(d[chain[1]])+' }',req=42,resp=77)
  V['done_request_id']=env('DoneHeaders',req=42,resp=77)
  V['reject']=env('reject','reason:"fixture refusal"')
  assert V['ack'].hex()=='d20200' and V['done0'].hex()=='da0200'
 text='// Independently verified historical archive, not actual received P2P or current consensus.\nnamespace kaspa.ibd_header_regression\n'
 for k,v in V.items():text+=f'priv fn v_{k}()->Vec<u8>{{{list(v)}}}\n'
 rec={'scope':'historical public header archive only; all P2P frames independently re-encoded, structural not consensus/current authority','upstream':G,'sources_sha256':PIN,'archive_sha256':ARCHIVE,
 'chain':[{'id':x,'daa':d[x]['daaScore'],'preimage_sha256':sha(canonical(d[x])[0])}for x in rows],
 'request_and_ack_bytes':{k:v.hex()for k,v in V.items()if k in ['ack','done0','done77'] or k.startswith('request77')},
 'vectors':{k:{'bytes':len(v),'sha256':sha(v)}for k,v in V.items()}}
 f=H/'fixture.blood';j=H/'fixture-receipt.json';receipt=json.dumps(rec,indent=2)+'\n'
 if write:f.write_text(text);j.write_text(receipt)
 else:assert f.read_text()==text and j.read_text()==receipt
 print('Verified',len(rows),'historical canonical header hashes;',len(V),'official protobuf fixture vectors; no network.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('--protoc',required=True);p.add_argument('--write',action='store_true');a=p.parse_args();main(a.reference,a.protoc,a.write)
