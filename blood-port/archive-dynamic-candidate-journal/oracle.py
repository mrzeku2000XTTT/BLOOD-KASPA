#!/usr/bin/env python3
"""Independent physical/provenance oracle from actual native discovery + original fixture."""
from pathlib import Path
import hashlib,json,sys,argparse
P=Path(__file__).resolve().parent.parent;H=Path(__file__).resolve().parent
h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();le=lambda x,n=8:x.to_bytes(n,'little');hx=bytes.fromhex;ZERO='00'*32
STOPS=[0,1,3,10,12,18,24,25,28,33,60,87,114,146]
def source():
 p=P/'archive-live-dynamic-receiver';raw=(p/'ACTUAL-DYNAMIC.json').read_bytes();assert sha(raw)=='267565a015ae988793e8e57c49e5b538713e8b24ce0aecdb19f09d4ba7ae5bb3'
 a=json.loads(raw);f=json.loads((p/'FIXTURES.json').read_text());v=json.loads((p/'VERIFICATION.json').read_text())
 assert a['cases'][0]['exact_native_sender_receiver_raw'] and a['cases'][0]['official_protoc_checked'] and a['cases'][0]['local_prefix_verified'] and a['cases'][0]['candidate_only']
 assert a['local_source_sha256']==f['source_sha'] and a['acquisition']==f['expected'] and not a['current_admission'] and not a['archive_state_applied']
 assert a['unavailable_nonancestor_row']==319 and 319 not in f['body_order']
 raw_events=a['cases'][0]['events'];expected=f['cases'][0]['events'];assert len(raw_events)==len(expected)==146
 for e,x in zip(raw_events,expected):
  assert all(e[k]==x[k]for k in ('direction','field','request_id','response_id','wire_sha256','wire_bytes','wire_hex'))
  assert len(hx(e['wire_hex']))==e['wire_bytes'] and sha(hx(e['wire_hex']))==e['wire_sha256']
 return a,f,raw_events
def obj(raw):return b'KBDOB001'+le(len(raw),4)+raw
def edge_bytes(e):return bytes([e['incoming']])+hx(e['object'])+le(e['length'],4)+le(e['requestOrdinal'])+le(e['field'],4)+le(e['route'],4)
def report(r,edges,source):
 t=sha(b'KBDTR001'+hx(source)+b''.join(map(edge_bytes,edges)))
 s=b'KBDSUM01'+bytes([r['phase']])+hx(source)+hx(t)+b''.join(hx(r[k])for k in ('point','high','low','scoreAnchor','graphPin','bodyPrefixPin'))
 s+=b''.join(le(r[k])for k in ('events','rawBytes','zooms','scoreHashes','headers','headerFrames','echo','missing','bodies','transactions','batches','batchEnd','pendingRoute'))
 pending=r['pendingSend'];s+=bytes([pending is not None])+(h(hx(pending))if pending is not None else bytes(32))+le(r['lastRequest']if r['lastRequest']is not None else 2**64-1)
 return dict(r,transcriptPin=t,reportPin=sha(s))
def build():
 a,f,ev=source();expected=f['expected'];records={x['row']:x for x in json.loads((P/'archive-ibd-witness-loopback/FIXTURES.json').read_text())['rows']}
 raw=0;edges=[];objects={};reports=[]
 r=dict(source=f['source_sha'],phase=0,events=0,rawBytes=0,point=ZERO,high=ZERO,low=ZERO,scoreAnchor=ZERO,zooms=0,scoreHashes=0,headers=0,headerFrames=0,echo=0,missing=0,graphPin=ZERO,bodies=0,transactions=0,batches=0,bodyPrefixPin=ZERO,batchEnd=0,pendingSend=ev[0]['wire_hex'],pendingRoute=0,lastRequest=None,structuralAncestryComplete=False,actualLiveReceiveClaim=False,archivalOnly=True,currentAdmission=False,archivalStateApplied=False)
 reports.append(report(r,edges,f['source_sha']));body=None
 for i,e in enumerate(ev):
  incoming=e['direction']=='recv';payload=hx(e['wire_hex']);wire=obj(payload);d=sha(wire);name='candidate-object-'+d
  assert name not in objects or objects[name]==wire;objects[name]=wire
  if not incoming:
   assert r['pendingSend']==e['wire_hex'] and r['pendingRoute']==e['request_id'];r.update(pendingSend=None,lastRequest=i)
   if e['field']==10:r['batches']+=1
  else:
   assert r['pendingSend']is None and r['pendingRoute']==e['response_id']
   if e['field']==54:
    if r['high']==ZERO:r.update(point=expected['point'],high=expected['high'])
    else:r['zooms']+=1
    if r['zooms']==expected['zoom']:
     r.update(phase=1,low=expected['known'],pendingRoute=801)
   elif e['field']==5:r.update(scoreAnchor=expected['scoreAnchor'],scoreHashes=expected['scoreHashes'],phase=2,pendingRoute=0)
   elif e['field']==41:r['headers']+=f['cases'][0]['events'][i]['count'];r['headerFrames']+=1
   elif e['field']==43:
    r.update(headerFrames=r['headerFrames']+1,phase=3,echo=4,missing=108,graphPin=expected['graph'],structuralAncestryComplete=True,batchEnd=8,pendingRoute=802)
    body=b'KBDBODY1'+hx(expected['graph'])+le(108);r['bodyPrefixPin']=sha(body)
   elif e['field']==2:
    q=records[f['body_order'][r['bodies']]];r['bodies']+=1;r['transactions']+=q['transactions'];body+=hx(q['id'])+b''.join(hx(x)+hx(y)for x,y in zip(q['txids'],q['full_hashes']));r['bodyPrefixPin']=sha(body)
    if r['bodies']==r['batchEnd']:
     if r['bodies']==108:r.update(phase=4,pendingRoute=0)
     else:r.update(batchEnd=min(108,r['bodies']+8),pendingRoute=802+r['batches'])
   else:raise AssertionError(e)
   if i+1<len(ev) and ev[i+1]['direction']=='send':r['pendingSend']=ev[i+1]['wire_hex'];assert r['pendingRoute']==ev[i+1]['request_id']
  raw+=len(payload);r.update(events=i+1,rawBytes=raw)
  edges.append(dict(ordinal=i,incoming=incoming,object=d,length=len(payload),requestOrdinal=r['lastRequest'],field=e['field'],route=e['response_id']if incoming else e['request_id']))
  reports.append(report(r,edges,f['source_sha']))
 assert r['phase']==4 and r['bodies']==108 and r['bodyPrefixPin']==expected['body'] and r['transactions']==216 and raw==156938
 generations=[];prev=ZERO;old=0;acc={};trees=[];manifests={}
 for rev,end in enumerate(STOPS):
  r=reports[end];delta=edges[old:end]
  b=b'KBDGEN01'+le(rev)+hx(f['source_sha'])+hx(prev)+le(old)+le(end)+le(r['rawBytes'])+hx(r['transcriptPin'])+hx(r['reportPin'])+le(len(delta),2)+b''.join(map(edge_bytes,delta))
  b+=h(b);d=sha(b);assert len(b)==202+53*len(delta)
  name='candidate-manifest-'+d;manifests[name]=b
  for e in delta:acc['candidate-object-'+e['object']]=objects['candidate-object-'+e['object']]
  acc[name]=b;ptr=b'KBDPTR01'+hx(d);ptr+=h(ptr);trees.append(dict(acc,**{'candidate-active':ptr}))
  generations.append(dict(revision=rev,digest=d,previous=prev,**r));old=end;prev=d
 return dict(scope='recorded actual native dynamic candidate structural provenance, no live or state authority',source=f['source_sha'],capture_sha256='267565a015ae988793e8e57c49e5b538713e8b24ce0aecdb19f09d4ba7ae5bb3',stops=STOPS,generations=generations,edges=edges,unique_objects=len(objects),manifest_count=len(manifests),final_files=len(trees[-1]),final_file_hashes={k:sha(v)for k,v in sorted(trees[-1].items())}),trees,objects,manifests,ev
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,_,_,_,_=build();p=H/'oracle.json';s=json.dumps(d,indent=2,sort_keys=True)+'\n'
 if o.check:assert p.read_text()==s
 else:p.write_text(s)
 print('independent exact dynamic',len(d['edges']),'events',d['unique_objects'],'objects',d['manifest_count'],'generations',d['final_files'],'files',d['generations'][-1]['digest'])
