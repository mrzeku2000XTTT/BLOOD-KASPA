#!/usr/bin/env python3
"""Independent Custom450 archive wire reference from pinned Rust source, no network.
Uses original JSON rows and pinned protobuf source to generate, not replay, the
archive reader's route-zero header-range message bytes. Prior fixture is only an
optional AFTER-generation equality check, never an input to expected ordering.
"""
import argparse, gzip, hashlib, json, pathlib, struct, subprocess

REF='2607c4629fe3eddad4e957247c6955358fc96e04'
SOURCE='testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
SOURCE_SHA='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
PINS={
 'protocol/flows/src/v10/request_headers.rs':'eb586f3aec2ce46926afb53041795b6608e9a0be',
 'protocol/flows/src/ibd/streams.rs':'91e9ab377c5a811ef51379ed5c943518d1598026',
 'protocol/flows/src/ibd/negotiate.rs':'98a731da360c0036a6df80c5acc5a39ec21550e3',
 'protocol/flows/src/v10/request_ibd_chain_block_locator.rs':'010482ed93a28551b621437aa3c19376e1d22a80',
 'protocol/flows/src/v11/mod.rs':'162edb3a55c7f067d6917e1406b22101a8bde90f',
 'consensus/src/processes/sync/mod.rs':'9d233aabe06a2676f31580b0dfd1778740a09df6',
 'consensus/src/model/stores/ghostdag.rs':'15a8c040d724dbcc7750d3c168ff95dd51c79d9e',
 'protocol/p2p/proto/p2p.proto':'29c7dc98b9c6b775157bfaa9ddeafb3c468193c3',
 'protocol/p2p/proto/messages.proto':'563e3dcb23ab1e50c549e01a2c7620d887055234',
}
ADDITIONAL=['protocol/p2p/src/convert/header.rs','protocol/p2p/src/convert/messages.rs',
 'protocol/flows/src/v10/mod.rs','consensus/core/src/hashing/header.rs',
 'consensus/core/src/hashing/mod.rs','consensus/core/src/header.rs',
 'consensus/src/processes/ghostdag/ordering.rs']
H=lambda x:hashlib.sha256(x).hexdigest()
B=lambda x:bytes.fromhex(x)
def blob(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()
def u(n,k=8):return int(n).to_bytes(k,'little')
def work(h):
 n=int(h['blueWork'],16)
 return n.to_bytes((n.bit_length()+7)//8,'big')
def preimage(h):
 levels=h['parentsByLevel']; w=work(h)
 return (u(h['version'],2)+u(len(levels))+b''.join(u(len(ps))+b''.join(map(B,ps))for ps in levels)
  +B(h['hashMerkleRoot'])+B(h['acceptedIdMerkleRoot'])+B(h['utxoCommitment'])
  +u(h['timestamp'])+u(h['bits'],4)+u(h['nonce'])+u(h['daaScore'])+u(h['blueScore'])
  +u(len(w))+w+B(h['pruningPoint']))
def quoted(x): return '"'+''.join('\\%03o'%n for n in x)+'"'
def hash_text(name,h):return name+' { bytes: '+quoted(h)+' } '
def header_text(h):
 levels=h['parentsByLevel']; runs=[]
 for j,ps in enumerate(levels,1):
  if runs and ps==runs[-1][1]:runs[-1]=(j,ps)
  else:runs.append((j,ps))
 parents=' '.join('parents { cumulativeLevel: '+str(j)+' '+''.join(hash_text('parentHashes',B(v))for v in ps)+'}'for j,ps in runs)
 return ('version: '+str(h['version'])+' '+parents+' '+''.join(hash_text(k,B(h[k]))for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'])
  +' '.join(k+': '+str(h[k])for k in ['timestamp','bits','nonce','daaScore','blueScore'])+' blueWork: '+quoted(work(h)))

def generate(ref,protoc):
 def git(*a):return subprocess.check_output(['git','--no-replace-objects','-C',str(ref),*a]).decode().strip()
 assert git('rev-parse','HEAD')==REF
 pins={}
 for p in [*PINS,*ADDITIONAL,SOURCE]:
  x=(ref/p).read_bytes(); b=blob(x)
  assert git('rev-parse',REF+':'+p)==b
  if p in PINS:assert PINS[p]==b
  pins[p]={'gitBlob':b,'sha256':H(x)}
 assert pins[SOURCE]['sha256']==SOURCE_SHA
 schema=ref/'protocol/p2p/proto'
 def encode(kind,t,outer=False):return subprocess.check_output([str(protoc),f'-I{schema}',f'--encode=protowire.{kind}','messages.proto' if outer else 'p2p.proto'],input=t.encode('ascii'))
 def decode(kind,v,outer=False):return subprocess.check_output([str(protoc),f'-I{schema}',f'--decode=protowire.{kind}','messages.proto' if outer else 'p2p.proto'],input=v)
 with gzip.open(ref/SOURCE,'rt') as f:
  c=json.loads(next(f)); rows=[json.loads(next(f))for _ in range(321)]
 assert c['skip_proof_of_work'] and c['blockrate']['pruning_depth']==450
 h=[r['header'] for r in rows]; ids=[B(x['hash']) for x in h]; index={v:i for i,v in enumerate(ids)}
 assert len(index)==321
 pp=[preimage(x)for x in h]
 assert all(hashlib.blake2b(p,key=b'BlockHash',digest_size=32).digest()==i for p,i in zip(pp,ids))
 prefix_pin=H(b'KBARCH01'+bytes([1])+u(212)+b''.join(v+u(len(p))+p for v,p in zip(ids[:212],pp[:212])))
 # Architect's already-landed large pinned locator-resume source. This is
 # distinct from the existing KBDLOC01 body-bearing local prefix digest.
 assert prefix_pin=='83636b0db121544619ef5e60d92dcb76717f57e6f52ed217cff08db4a58d0285'
 # Compute DAG past sets and selected-parent candidates from original direct parents.
 # Reference candidate key: SortableBlock ordering (blue_work, hash).
 past=[]; parent=[]; selected=[]; ordered_merge=[]
 key=lambda j:(int(h[j]['blueWork'],16),ids[j])
 for i,x in enumerate(h):
  ps=[index[B(j)]for j in x['parentsByLevel'][0]]if x['parentsByLevel']else []
  assert all(j<i for j in ps); p={i}
  for j in ps:p|=past[j]
  s=max(ps,key=key) if ps else None
  # Exact archive also presents that candidate as first recorded direct parent.
  if ps: assert s==ps[0]
  parent.append(ps); past.append(p);selected.append(s)
  ordered_merge.append([s]+sorted(p-{i}-past[s],key=key)if ps else [])
 chain=[320]
 while chain[-1]!=206:chain.append(selected[chain[-1]])
 chain.reverse();assert len(chain)==42 and 211 in chain
 def locator(lo,hi):
  l=chain.index(lo); k=chain.index(hi); step=1; out=[]
  while k>l:out.append(chain[k]);k-=step;step*=2
  return out+[lo]
 # Dynamic negotiation using ONLY local 0..211 membership. No restart logic is
 # implemented here: that assignment belongs to the architect, not this oracle.
 def event(direction,field,raw,count=0):
  assert encode('KaspadMessage',decode('KaspadMessage',raw,True).decode('ascii'),True)==raw
  return dict(direction=direction,field=field,request_id=0,response_id=0,count=count,wire_sha256=H(raw),wire_bytes=len(raw),wire_hex=raw.hex())
 def loc_req(lo=None,hi=None):
  t='' if lo is None else hash_text('lowHash',ids[lo])+hash_text('highHash',ids[hi])
  return event('send',53,encode('KaspadMessage','requestIBDChainBlockLocator {'+t+'}',True))
 def loc_reply(a):return event('recv',54,encode('KaspadMessage','ibdChainBlockLocator {'+''.join(hash_text('blockLocatorHashes',ids[i])for i in a)+'}',True),len(a))
 rr=locator(206,320); loc_events=[loc_req(),loc_reply(rr)]; zoom=[]
 while True:
  lo=next(i for i in rr if i<=211);hi=rr[rr.index(lo)-1]
  nr=locator(lo,hi);loc_events.extend([loc_req(lo,hi),loc_reply(nr)]);zoom.append(dict(low=lo,high=hi,response=nr))
  assert nr[0]==hi and nr[-1]==lo
  if len(nr)==2:break
  assert len(zoom)<=14;rr=nr
 assert lo==211 and len(zoom)==4
 # Exact original Rust antipast order for this selected chain range. Low is
 # excluded and high included, not a chronological block-ID slice.
 order=[]
 for j in chain[chain.index(lo)+1:]:order.extend(i for i in ordered_merge[j]if i not in past[lo])
 order.append(320)
 assert len(order)==112 and len(set(order))==112 and set(order)==past[320]-past[lo]
 known=[j for j in order if j<=211];missing=[j for j in order if j>211]
 assert len(known)==4 and len(missing)==108 and 319 not in order
 req=event('send',45,encode('KaspadMessage','requestHeaders {'+hash_text('lowHash',ids[lo])+hash_text('highHash',ids[320])+'}',True))
 ack=event('send',42,encode('KaspadMessage','requestNextHeaders {}',True));done=event('recv',43,encode('KaspadMessage','DoneHeaders {}',True))
 headers={j:encode('BlockHeader',header_text(h[j]))for j in order}
 # Existing sealed archive peer has an intentional 24-header laboratory cap.
 # Rust's normal 20 MiB partition is a distinct contract, not this test.
 chunks=[];ev=[req]
 for start in range(0,len(order),24):
  js=order[start:start+24];text='blockHeaders {'+''.join('blockHeaders {'+header_text(h[j])+'}'for j in js)+'}'
  e=event('recv',41,encode('KaspadMessage',text,True),len(js)); ev.extend([e,ack]);chunks.append(dict(rows=js,sha256=e['wire_sha256'],bytes=e['wire_bytes']))
 ev.append(done)
 ready=set(range(212));topo=[]
 while len(topo)<len(missing):
  j=next(j for j in missing if j not in ready and set(parent[j])<=ready);topo.append(j);ready.add(j)
 return {'scope':'Independent original Custom450 archive skip-PoW structural reference; no current authority or network execution',
  'reference':REF,'pins':pins,'originalSourceSha256':SOURCE_SHA,'headersRehashed':321,
  'localPrefixRows':211,'knownIDs':212,'architectLocatorLargeSourcePin':prefix_pin,'point206':ids[206].hex(),'localTip211':ids[211].hex(),
  'localTipRoot':h[211]['utxoCommitment'],'localTipSequence':h[211]['acceptedIdMerkleRoot'],'remoteHigh320':ids[320].hex(),
  'selectedPath206To320':chain,'localKnownEchoRows':known,'missingBodyRows':topo,'unavailableNonAncestor':319,
  'zoomSteps':zoom,'locatorEvents':loc_events,'headerOrder':order,'headers':[{'row':j,'id':ids[j].hex(),'canonicalSha256':H(pp[j]),'headerWireSha256':H(headers[j]),'headerWireBytes':len(headers[j]),'merkleRoot':h[j]['hashMerkleRoot']}for j in order],
  'chunks':chunks,'headersEvents':ev,'currentAdmission':False,'archiveStateApplied':False}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--reference',type=pathlib.Path,required=True);ap.add_argument('--protoc',type=pathlib.Path,required=True);ap.add_argument('--prior-fixture',type=pathlib.Path);ap.add_argument('--out',type=pathlib.Path,required=True);args=ap.parse_args()
 assert __debug__; r=generate(args.reference,args.protoc)
 if args.prior_fixture:
  prior=json.loads(args.prior_fixture.read_text()); assert prior['header_order']==r['headerOrder'] and prior['known_echo']==r['localKnownEchoRows'] and prior['body_order']==r['missingBodyRows']
  old=prior['cases'][0]['events']; assert [e for e in old if e['field'] in (53,54)]==r['locatorEvents']
  assert [e for e in old if e['field'] in (45,41,42,43)]==r['headersEvents'];r['matchedExistingMainReferenceAfterDerivation']=True
 # Source-only aggregate expectation: large raw regenerated payload bytes are
 # not published. Test rerun regenerates their exact digests/lengths.
 for e in r['headersEvents']:
  if e['field']==41:del e['wire_hex']
 args.out.write_text(json.dumps(r,indent=2)+'\n')
 print('321 original header hashes; 112 ordered headers / 5 exact chunks+ACKs; 4 local echoes / 108 topological missing bodies; no network')
