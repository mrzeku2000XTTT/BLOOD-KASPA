"""Independent exact archived range replay vs actual current persisted source."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,os,struct,subprocess,time
import generate as g
H=Path(__file__).resolve().parent;P=H.parent;sha=g.sha
HELPER_PINS={
'next-tn10-trusted-native-regression/wiretap.py':'d01fc3dd296b22c3a9a2d9c6a04d140fd557df380d34cf65db13cafb6964a2b0',
'next-tn10-loopback-authority-regression/verify.py':'42c6927e8b542a4ee0bcf079f72399f2c533b4da84b204617a29b675d4d8bb7d',
'peer-rust-reference-loopback/isolation.py':'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c'}
def load(n,p):
 assert sha(p.read_bytes())==HELPER_PINS[str(p.relative_to(P))],p
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def packet_counts():
 r=Path('/proc/net/dev').read_text().splitlines()[2].split(':')[1].split();return tuple(map(int,(r[0],r[1],r[8],r[9])))
def pack(rows):
 return b'KBNHDR01'+struct.pack('<H',len(rows))+b''.join(bytes([d])+struct.pack('<I',len(w))+w for d,w in rows)
def run(a):
 prior=load('prior',P/'next-tn10-loopback-authority-regression/verify.py')
 iso=load('isolation',P/'peer-rust-reference-loopback/isolation.py')
 assert os.getpid()==1;isolation,check=iso.activate(a.outer)
 old=prior.tree(a.old);latest=prior.tree(a.latest);assert len(old)==29 and len(latest)==70
 m=json.loads((P/'tn10-public-capture24-adapter/fixture-manifest.json').read_text());generation=m['generations'][7]['generation'];look=m['reference_pin'];target=m['target_id']
 assert (a.latest/'node-sync-active').read_bytes()[8:40].hex()==generation
 roster=a.latest/'split/consumer/expanded24.roster';rp=m['files'][roster.name]['sha256'];assert sha(roster.read_bytes())==rp
 ar=(P/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes();assert sha(ar)==g.ARCHIVE
 rows={r['id']:r['header']for r in json.loads(gzip.decompress(ar))['rows']}
 manifest=json.loads((P/'next-tn10-ibd-header-progression/VECTORS.json').read_text())
 expected=[manifest['archive_headers'][k]['hash']for k in ('low','a','b','c')]
 # Independently select and hash real archived rows, not the agent's byte vector implementation.
 assert [int(rows[x]['daaScore'])for x in expected]==list(range(658139613,658139617))
 assert all(hashlib.blake2b(g.canonical(rows[x])[0],key=b'BlockHash',digest_size=32).hexdigest()==x for x in expected)
 assert all(rows[x]['parents'][0]['parentHashes']==[expected[i-1]]for i,x in enumerate(expected)if i)
 proto=a.source/'protocol/p2p/proto/messages.proto';assert sha(proto.read_bytes())==g.PIN['protocol/p2p/proto/messages.proto']
 assert sha((proto.parent/'p2p.proto').read_bytes())==g.PIN['protocol/p2p/proto/p2p.proto']
 def env(name,body='',req=0,resp=0):
  text=f'{name} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')
  return subprocess.check_output([a.protoc,'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=text.encode())
 def req(x,y,r):return env('requestHeaders',g.htext('lowHash',bytes.fromhex(x))+g.htext('highHash',bytes.fromhex(y)),req=r)
 def chunk(xs,r):return env('blockHeaders',' '.join('blockHeaders { '+g.headertext(rows[x])+' }'for x in xs),resp=r)
 def done(r):return env('DoneHeaders',resp=r)
 ack=env('requestNextHeaders');assert ack.hex()=='d20200'
 low,x,y,z=expected;r=73
 w=[(0,req(low,z,r)),(1,chunk([x,y],r)),(0,ack),(1,chunk([z],r)),(0,ack),(1,done(r))]
 for (_,frame),key in zip(w,['req_full73','ab73','ack','c73','ack','done73']):assert sha(frame)==manifest['vectors'][key]['sha256']
 good=pack(w)
 a.work.mkdir();d=a.work/'bundles';d.mkdir();s=prior.copy(a.latest,a.work/'state');state=prior.tree(s)
 cases=[];home=a.work/'client-home';home.mkdir()
 def unchanged(current=state):
  check();assert prior.tree(s)==current and prior.tree(a.old)==old and prior.tree(a.latest)==latest
  assert {str(p.relative_to(s))for p in s.rglob('*')}==set(current)
  assert sha(roster.read_bytes())==rp and not [q for q in home.rglob('*')if q.is_file()]
 def case(name,raw,msg=None,*,pin=None,mutate=None,selection=None,route=73,chunks=2,stale=False):
  unchanged()
  f=d/(name+'.bin');f.write_bytes(raw);dig=sha(raw)
  if stale:prior.replace(s,{'node-sync-active':(a.old/'node-sync-active').read_bytes()})
  current=prior.tree(s);cmd=[str(a.client),'--offline-acquire',str(s/'node'),str(roster),rp,'offline-header-range-review',look,str(f),pin if pin is not None else dig]
  if mutate:mutate(cmd)
  traffic=packet_counts();start=time.monotonic()
  p=subprocess.run(cmd,cwd=s,env=iso.isolated_env(home),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
  elapsed=round((time.monotonic()-start)*1000)
  assert packet_counts()==traffic and sha(f.read_bytes())==dig
  rec={'case':name,'bundle_sha256':dig,'bundle_bytes':len(raw),'exit':p.returncode,'stderr':p.stderr,'elapsed_ms':elapsed,'zero_network_packets':True}
  if msg:
   assert p.returncode==2 and msg in p.stderr and not any(x.startswith('{')for x in p.stdout.splitlines()),(name,p.returncode,p.stdout,p.stderr)
  else:
   assert p.returncode==0,(name,p.returncode,p.stdout,p.stderr)
   rr=[json.loads(x)for x in p.stdout.splitlines()if x.startswith('{')];assert len(rr)==1;t=rr[0]
   assert t['event']=='offline-reconstructed-header-range-review' and t['network']=='kaspa-testnet-10'
   assert t['wireBundlePin']==dig and t['generation']==generation and t['candidate']==target
   assert t['rangeLow']==selection[0]and t['rangeHigh']==selection[-1]and t['headerIds']==selection[1:]
   assert t['headerCount']==len(selection)-1 and t['chunkCount']==t['ackCount']==chunks and t['route']==route
   assert t['canonicalBytes']==sum(len(g.canonical(rows[q])[0])for q in selection[1:])
   assert t['locallyAuthenticatedHeaderCount']==0 and t['localKnownStatusRows']==1 and t['currentBlocker']=='NeedCompletePeerProof'
   assert t['exactPersistedCanonicalAndDeclaredTargetProofs']and t['sourceOnlySingleParentConsecutive']
   for k in ('independentHistoricalClockVerified','actualObservedNetworkTranscript','ordinaryCurrentSyncAuthorized','currentHeaderAccepted','nextBodyRequestAllowed','stateImportAllowed','publicNetworkStarted','synced'):assert t[k] is False,k
   rec['result']=t
  unchanged(current)
  if stale:prior.replace(s,prior.marker_snapshot(a.latest));unchanged()
  cases.append(rec);print('PASS',name,'no state/network authority',flush=True)
 case('exact-historical-persisted-range',good,selection=expected)
 case('independent-route-zero-subrange',pack([(0,req(x,z,0)),(1,chunk([y,z],0)),(0,ack),(1,done(0))]),selection=[x,y,z],route=0,chunks=1)
 case('wrong-wire-pin',good,'Pinned reconstructed fixture refused',pin='00'*32)
 case('malformed-wire-pin',good,'Invalid independent wire fixture pin',pin='zz')
 case('wrong-lookahead-pin',good,'Current candidate terminal authority refused',mutate=lambda cmd:cmd.__setitem__(6,'00'*32))
 case('bad-magic-rehashed',b'KBNOOPS!'+good[8:],'Malformed reconstructed frame bundle')
 case('truncated-rehashed',good[:-1],'Malformed reconstructed frame bundle')
 case('extra-byte-rehashed',good+b'\0','Malformed reconstructed frame bundle')
 case('bad-direction',good[:10]+b'\x02'+good[11:],'Malformed reconstructed frame bundle')
 case('zero-record-length',good[:11]+struct.pack('<I',0)+good[15:],'Malformed reconstructed frame bundle')
 case('oversize-record-length',good[:11]+struct.pack('<I',2097153)+good[15:],'Malformed reconstructed frame bundle')
 case('start-incoming',pack([(1,w[0][1])]+w[1:]),'Expected outbound RequestHeaders')
 case('ack-reordered-direction',pack(w[:2]+[(1,ack)]+w[3:]),'Reconstructed header response refused')
 case('chunk-outbound',pack(w[:1]+[(0,w[1][1])]+w[2:]),'Missing or incorrect header chunk credit')
 case('missing-first-credit',pack(w[:2]+w[3:]),'Reconstructed header response refused')
 case('routed-credit',pack(w[:2]+[(0,env('requestNextHeaders',req=73))]+w[3:]),'Missing or incorrect header chunk credit')
 case('early-terminal',pack(w[:3]+w[-1:]),'Reconstructed header response refused')
 case('partial-transcript',pack(w[:-1]),'Incomplete reconstructed range')
 case('wrong-chunk-route',pack(w[:1]+[(1,chunk([x,y],0))]+w[2:]),'Reconstructed header response refused')
 case('duplicate-header',pack(w[:1]+[(1,chunk([x,x],73))]+w[2:]),'Reconstructed header response refused')
 # Structurally complete and every row persisted, but reverse a,b breaks
 # independent source-only consecutive chain; this is not authorized by a
 # successful raw header observation.
 case('nonconsecutive-reordered-source-content',pack(w[:1]+[(1,chunk([y,x],73))]+w[2:]),'Not exact consecutive source-only single-parent range')
 # Another entirely real archived chain from the independent pure regression
 # is structurally valid yet absent from the candidate's current persisted source.
 separate=json.loads((H/'fixture-receipt.json').read_text())['chain'][:12]
 ids=[q['id']for q in separate]
 other=[(0,req(ids[0],ids[11],73)),(1,chunk(ids[1:12],73)),(0,ack),(1,done(73))]
 case('different-historical-range-not-current-persisted-source',pack(other),'Range low is absent from persisted current source')
 case('mixed-stale-active-generation',good,'Local authority unavailable',stale=True)
 unchanged()
 a.receipt.write_text(json.dumps({'scope':'native offline reconstructed archive bytes, not actual observed historical network or accepted current header','isolation':isolation,'binary_sha256':sha(a.client.read_bytes()),'archive_sha256':g.ARCHIVE,'original_older_files_unchanged':29,'original_latest_files_unchanged':70,'copied_state_files_unchanged':70,'cases':cases},indent=2)+'\n')
 print('PASS',len(cases),'actual native pinned archive replay cases',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('client','source','old','latest','work','receipt'):p.add_argument(n,type=Path)
 p.add_argument('--outer',required=True);p.add_argument('--protoc',required=True)
 run(p.parse_args())
