"""Native source-bound nonempty reconstructed header replay; not a captured peer stream."""
import argparse,ast,hashlib,json,re,shutil,struct,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def load():
 p=P/'next-tn10-ibd-header-progression';meta=p/'VECTORS.json';data=p/'vectors.blood'
 assert sha(meta.read_bytes())=='2a5f3505cc45423c4785acd4fe9691d9bf7582c03d90de9d43b441b426f1c8b5'
 assert sha(data.read_bytes())=='c1f8ac6e6fe3cf7757ef7956f61cc53ad26988491cde33b147867b1384729bc1'
 m=json.loads(meta.read_text());v={}
 for key,body in re.findall(r'priv fn v_(\w+)\(\)->Vec<u8>\{(\[[^\]]*\])\}',data.read_text()):
  q=bytes(ast.literal_eval(body));assert sha(q)==m['vectors'][key]['sha256'] and len(q)==m['vectors'][key]['bytes'];v[key]=q
 return m,v
def pack(rows):return b'KBNHDR01'+struct.pack('<H',len(rows))+b''.join(struct.pack('<BI',d,len(x))+x for d,x in rows)
def run(src,exe,store,w,out):
 w.mkdir();state=w/'state';state.mkdir()
 def tree(d):return {p.name:sha(p.read_bytes())for p in d.glob('node-*')if p.is_file()}
 initial=tree(store);assert len(initial)==70
 for p in store.glob('node-*'):
  if p.is_file():shutil.copy2(p,state/p.name)
 assert tree(state)==initial
 m,v=load();ids={k:x['hash']for k,x in m['archive_headers'].items()}
 manifest=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text());oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 t=manifest['target_id'];look=manifest['reference_pin'];r=store/'split/consumer/expanded24.roster';rp=manifest['files'][r.name]['sha256'];raw=r.read_bytes();assert sha(raw)==rp
 # Independently recover exact active roster canonical bytes and verify
 # every real archived header's BlockHash and single previous parent.
 off=10;rows={}
 for _ in range(int.from_bytes(raw[8:10],'little')):
  pin=raw[off:off+32].hex();clock,n=struct.unpack_from('<QH',raw,off+32);off+=42
  for _ in range(n):
   h=raw[off:off+32].hex();sz=struct.unpack_from('<I',raw,off+32)[0];off+=36
   if pin==look:rows[h]=raw[off:off+sz]
   off+=sz
 assert off==len(raw)and len(rows)==24
 prev=None
 for k in ('low','a','b','c'):
  h=ids[k];b=rows[h];assert b==v['canonical_'+k]and hashlib.blake2b(b,digest_size=32,key=b'BlockHash').hexdigest()==h
  if prev is not None:assert int.from_bytes(b[10:18],'little')==1 and b[18:50].hex()==prev
  prev=h
 goodrows=[(0,v['req_full73']),(1,v['ab73']),(0,v['ack']),(1,v['c73']),(0,v['ack']),(1,v['done73'])]
 calls=[]
 def call(name,data,deny=False,expected_pin=None):
  p=w/(name+'.bin');p.write_bytes(data)
  cmd=[exe,'--offline-acquire',state/'node',r,rp,'offline-header-range-review',look,p,expected_pin or sha(data)]
  run=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120)
  assert tree(state)==initial==tree(store)
  calls.append({'case':name,'exit':run.returncode})
  if deny:
   assert run.returncode==2 and not run.stdout,(name,run.returncode,run.stdout,run.stderr);calls[-1]['refusal']=run.stderr.strip();return
  assert run.returncode==0,(run.stdout,run.stderr);q=json.loads(run.stdout)
  assert q['event']=='offline-reconstructed-header-range-review'and q['network']=='kaspa-testnet-10'and q['protocol']==11
  assert q['wireBundlePin']==sha(data)and q['sourcePin']==look and q['generation']==oracle['generation']and q['candidate']==t and q['candidateReviewPin']==oracle['review_pin']
  assert q['rangeLow']==ids['low']and q['rangeHigh']==ids['c']and q['route']==73 and q['headerIds']==[ids[k]for k in ('a','b','c')]
  assert q['headerCount']==3 and q['chunkCount']==q['ackCount']==2 and q['frameCount']==6 and q['rawBytes']==sum(len(b)for _,b in goodrows)
  assert q['canonicalBytes']==sum(len(rows[ids[k]])for k in('a','b','c'))
  assert q['exactPersistedCanonicalAndDeclaredTargetProofs']and q['sourceOnlySingleParentConsecutive']and q['localKnownStatusRows']==1 and q['locallyAuthenticatedHeaderCount']==0 and q['currentBlocker']=='NeedCompletePeerProof'
  assert not any(q[k]for k in ('independentHistoricalClockVerified','actualObservedNetworkTranscript','ordinaryCurrentSyncAuthorized','currentHeaderAccepted','nextBodyRequestAllowed','stateImportAllowed','publicNetworkStarted','synced'))
  return q
 good=pack(goodrows);receipt=call('verified-reencoded-archive-range',good)
 call('wrong-pin',good,True,'00'*32)
 call('missing-credit',pack(goodrows[:2]+goodrows[3:]),True)
 call('routed-wrong-credit',pack(goodrows[:2]+[(0,v['ack_bad'])]+goodrows[3:]),True)
 call('wrong-chunk-route',pack(goodrows[:1]+[(1,v['ab74'])]+goodrows[2:]),True)
 call('wrong-direction',pack([(1,goodrows[0][1])]+goodrows[1:]),True)
 call('missing-terminal',pack(goodrows[:-1]),True)
 call('nonconsecutive-known-source',pack([(0,v['req_full73']),(1,v['other73']),(0,v['ack']),(1,v['c73']),(0,v['ack']),(1,v['done73'])]),True)
 call('skips-real-parents',pack([(0,v['req_full73']),(1,v['c73']),(0,v['ack']),(1,v['done73'])]),True)
 call('truncated-bundle',good[:-1],True)
 assert call('repeat-same-verified-source',good)==receipt
 result={'scope':'Native read-only reconstructed protocol replay of three consecutive exact real archived TN10 canonical headers already present in active verified current source; not actual network history or current consensus authority','nativeBinarySha256':sha(exe.read_bytes()),'stateFilesUnchanged':len(initial),'vectorSourceSha256':sha((P/'next-tn10-ibd-header-progression/VECTORS.json').read_bytes()),'receipt':receipt,'calls':calls}
 out.write_text(json.dumps(result,indent=2)+'\n');print('PASS',len(calls),'native source-bound archived range reviews/refusals; 70 exact durable files unchanged.')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in('src','exe','store','work','receipt'):p.add_argument(n,type=Path)
 a=p.parse_args();run(a.src,a.exe,a.store,a.work,a.receipt)
