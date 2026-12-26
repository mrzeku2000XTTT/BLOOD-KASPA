#!/usr/bin/env python3
"""Independent selected original stale range and exact two-endpoint protobuf."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,runpy,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;R=P/'archive-live-dynamic-reconnect';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
o=runpy.run_path(str(P/'peer-discovery-reconnect-loopback/discovery_oracle.py'),run_name='prior_address_oracle');pack=o['pack'];addr=o['addr']
def wire(direction,b):return dict(direction=direction,wire_hex=b.hex(),wire_bytes=len(b),wire_sha256=sha(b))
def ev(direction,text):return wire(direction,pack(text))
def build():
 raw=gzip.decompress(base64.b64decode((R/'FIXTURES.json.gz.b64').read_bytes()));assert sha(raw)=='a1df69473baad90bd95a582415e9cfadbbbe9cbd4bd6bb14c57b3f93a00145ae';j=json.loads(raw)
 # Exact independent original selected-chain traversal. The alternate high
 # is a genuine retained previous selected original block, not a fake fork.
 p=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(p.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:cfg=json.loads(next(f));h=[json.loads(next(f))['header']for _ in range(321)]
 assert cfg['skip_proof_of_work'];ids=[x['hash']for x in h];ix={x:i for i,x in enumerate(ids)};path=[320]
 while path[-1]!=206:path.append(ix[h[path[-1]]['parentsByLevel'][0][0]])
 path.reverse();assert len(path)==42 and path[-2]==316 and 211 in path
 def loc(lo,hi):
  l=path.index(lo);i=path.index(hi);step=1;out=[]
  while i>l:out.append(path[i]);i-=step;step*=2
  return out+[lo]
 def q(i):return 'bytes:"'+''.join('\\%03o'%b for b in bytes.fromhex(ids[i]))+'"'
 def reply(r):return ev('recv','ibdChainBlockLocator {'+' '.join('blockLocatorHashes {'+q(x)+'}'for x in r)+'}')
 stale=[ev('send','requestIBDChainBlockLocator {}')];r=loc(206,316);stale.append(reply(r));zooms=[]
 while True:
  prev=None;known=None
  for i in r:
   if i<=211:known=i;break
   prev=i
  assert known is not None and prev is not None
  stale.append(ev('send','requestIBDChainBlockLocator { lowHash { '+q(known)+' } highHash { '+q(prev)+' }}'));r=loc(known,prev);stale.append(reply(r));zooms.append(dict(low=known,high=prev,rows=r))
  if len(r)==2:break
 assert known==211
 # The client's default selected locator comes from the actual verified
 # alternate endpoint's scoped original high; original root remains same.
 a=addr([127,0,0,1],41001);b=addr([127,0,0,1],41002)
 def discover(dup=False):
  return [ev('recv','requestAddresses {}'),ev('send','addresses {}'),ev('send','requestAddresses {}'),ev('recv','addresses {'+(a+' '+b+' '+a if dup else b+' '+a)+'}')]
 return dict(scope='Exact prior original graph, two private endpoints and genuine shorter selected original range; archive-only',source_sha256=sha(p.read_bytes()),prior_reconnect_fixture_sha256=sha(raw),original_high=ids[320],shorter_high=ids[316],known=ids[211],stale_locator_zoom=zooms,stale_locator_events=stale,distinct_discovery_events=discover(),duplicate_discovery_events=discover(True),ports=[41001,41002]),j
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');o=a.parse_args();d,_=build();f=D/'ORACLE.json';s=json.dumps(d,indent=2)+'\n'
 if o.write:f.write_text(s)
 else:assert f.read_text()==s
 print('exact stale high316 with',len(d['stale_locator_events']),'actual expected locator frames, original known211; two distinct exact endpoint addresses',flush=True)
