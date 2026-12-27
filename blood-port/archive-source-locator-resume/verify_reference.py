"""Compile exact upstream negotiation method; compare public archive source and all protocol oracle requests."""
from pathlib import Path
import argparse,json,gzip,hashlib,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--rustc',default='rustc');p.add_argument('--protoc',default='protoc');a=p.parse_args()
H=Path(__file__).resolve().parent;F=json.loads((H/'fixtures.json').read_text());assert __debug__
for path,want in F['sources'].items():assert hashlib.sha256((a.upstream/path).read_bytes()).hexdigest()==want,path
rust=(a.upstream/'protocol/flows/src/ibd/negotiate.rs').read_text()
begin=rust.index('pub(super) async fn negotiate_missing_syncer_chain_segment(');end=rust.index('    async fn get_syncer_chain_block_locator',begin)
body=rust[begin:end].rstrip()
assert hashlib.sha256(body.encode()).hexdigest()==F['reference_fn_sha256']
assert body in (H/'reference.rs').read_text()
source=a.upstream/F['source'];assert hashlib.sha256(source.read_bytes()).hexdigest()==F['source_sha256']
with gzip.open(source,'rt') as f:
 cfg=json.loads(next(f));assert cfg['skip_proof_of_work'];rows=[json.loads(next(f))['header'] for _ in range(221)]
def le(x,n=8):return x.to_bytes(n,'little')
def header(h):
 out=le(h['version'],2)+le(len(h['parentsByLevel']))
 for level in h['parentsByLevel']:out+=le(len(level))+b''.join(bytes.fromhex(x) for x in level)
 out+=b''.join(bytes.fromhex(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
 out+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 work=bytes.fromhex(h['blueWork']).lstrip(bytes([0]));return out+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
for row in rows:assert hashlib.blake2b(header(row),key=b'BlockHash',digest_size=32).hexdigest()==row['hash']
for count,expected in F['pins'].items():
 n=int(count);r=rows[:n];payload=b'KBARCH01'+bytes([1])+le(n)
 for h in r:
  data=header(h);payload+=bytes.fromhex(h['hash'])+le(len(data))+data
 assert hashlib.sha256(payload).hexdigest()==expected
with tempfile.TemporaryDirectory(prefix='archive-locator-generated-') as temp:
 subprocess.run(['python3','-B',str(H/'generate_tests.py'),'--upstream',str(a.upstream),'--out',temp],check=True)
with tempfile.TemporaryDirectory(prefix='archive-locator-reference-') as d:
 exe=Path(d)/'reference'
 subprocess.run([a.rustc,'--edition=2021','-Awarnings',str(H/'reference.rs'),'-o',str(exe)],check=True)
 result=subprocess.check_output([str(exe)],text=True);assert result==(H/'rust-results.txt').read_text()
 schema=a.upstream/'protocol/p2p/proto'
 def enc(txt):return subprocess.check_output([a.protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=txt.encode()).hex()
 def q(i):return '"'+''.join(chr(92)+'%03o'%v for v in bytes.fromhex(rows[i]['hash']))+'"'
 def req(l,h):return enc('requestIBDChainBlockLocator {'+(('lowHash{bytes:'+q(l)+'}')if l is not None else '')+(('highHash{bytes:'+q(h)+'}')if h is not None else '')+'}')
 def resp(x):return enc('ibdChainBlockLocator {'+' '.join('blockLocatorHashes{bytes:'+q(i)+'}'for i in x)+'}')
 for c,line in zip(F['cases'],result.splitlines(),strict=True):
  name,trace,status,*tail=line.split('|');assert name==c['name'] and status==c['status'] and tail==c['outcome']
  actual=[]
  for item in trace.rstrip(';').split(';'):
   l,h,t=item.split(',');actual.append(dict(low=None if l=='-'else int(l),high=None if h=='-'else int(h),timeout=int(t)))
  assert actual==c['reference_requests']
  assert [req(x['low'],x['high'])for x in actual]==c['request_wire']
  assert [resp(x)for x in c['replies']]==c['response_wire']
 print('PASS 221 canonical source IDs, two exact prefix pins, 8 original Rust negotiation cases, 90 original request decisions, 180 official protobuf request/response bytes')
