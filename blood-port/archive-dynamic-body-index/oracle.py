#!/usr/bin/env python3
"""Independent reference index from original body/header bytes + actually recorded wire.
Never uses new native output or creates current authority."""
from pathlib import Path
import hashlib,json,runpy,argparse,sys
H=Path(__file__).resolve().parent; P=H.parent
h=lambda x:hashlib.sha256(x).digest();sha=lambda x:h(x).hex()
hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
sys.dont_write_bytecode=True
origins=['configured-devnet-genesis','original-local-file','recorded-peer-object','independent-local-complement']
def vi(n):
 out=bytearray()
 while n>=128:out.append(n&127|128);n>>=7
 out.append(n);return bytes(out)
def take_var(b,p):
 a=p;v=0
 for i in range(5):
  assert p<len(b);x=b[p];p+=1;v|=(x&127)<<(7*i)
  if x<128:assert vi(v)==b[a:p];return v,p
 raise AssertionError('bounded varint')
def nested(b):
 p=0;fields=[]
 while p<len(b):
  k,p=take_var(b,p);n,p=take_var(b,p);assert k in (10,18) and n and p+n<=len(b)
  fields.append((k,b[p:p+n]));p+=n
 assert fields[0][0]==10 and all(k==18 for k,_ in fields[1:]) and 1<=len(fields)-1<=128
 return b''.join(b'\x0a'+vi(len(x))+x for k,x in fields[1:]),len(fields)-1
def row_bytes(r):
 return hx(r['id'])+le(r['row'],2)+bytes([origins.index(r['origin'])])+hx(r['sourcePin'])+b''.join(le(r[k],4)for k in ('locator','rawLength','bodyLength'))+b''.join(hx(r[k])for k in ('rawDigest','headerDigest','bodyDigest'))+le(65535 if r['requestOrdinal'] is None else r['requestOrdinal'],2)+le(r['route'],4)+le(r['transactions'],2)
def manifest(r):
 b=b'KBDAVAL1'+le(r['revision'])+le(r['row'])+b''.join(hx(r[k])for k in ('jointGeneration','stateGeneration','checkpointPin','catalogPin','proofReceipt','candidateGeneration','localSource','complementSource','graphPin','recordedBodyPin','refObject'))
 b+=b''.join(le(r[k],2)for k in ('total','genesis','localBodies','remoteBodies','complementBodies'))+le(r['referenceBytes'],4)
 return b+h(b)
def build():
 c=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text());f=json.loads((P/'archive-live-dynamic-receiver/FIXTURES.json').read_text());a=json.loads((P/'archive-dynamic-admission/FIXTURES.json').read_text())
 mg,mrows,*_=runpy.run_path(str(P/'archive-dynamic-block-catalog/oracle.py'),run_name='independent_prior_metadata')['build']()
 assert mg==json.loads((P/'archive-dynamic-block-catalog/oracle.json').read_text())
 src=json.loads((P/'archive-context-windows/source-receipt.json').read_text())
 g=json.loads((P/'genesis-bootstrap/source-receipt.json').read_text())['fixtures']['Devnet']
 ids=[g['genesis_hash']]+[x['id']for x in src['source_rows'][:320]]
 hdr=[hx(g['header_preimage'])]+[hx(x['header_preimage'])for x in src['source_rows'][:320]];bodies=[hx(g['body_fixture'])]+[hx(x['body_wire'])for x in src['source_rows'][:320]]
 assert len(ids)==321;assert len(set(ids))==321
 m0={x['row']:x for x in mrows[0]}
 def ref(row,o,pin,offset,raw,req=None,route=0):
  z=dict(id=ids[row],row=row,origin=origins[o],sourcePin=pin,locator=offset,rawLength=len(raw),bodyLength=len(bodies[row]),rawDigest=sha(raw),headerDigest=sha(hdr[row]),bodyDigest=sha(bodies[row]),requestOrdinal=req,route=route,transactions=m0[row]['transactions'])
  assert len(row_bytes(z))==183 and z['id']==m0[row]['id']and z['headerDigest']==m0[row]['headerDigest']and z['bodyDigest']==m0[row]['bodyDigest']
  return z
 refs=[ref(0,0,sha(b'KBBDGEN1'+hdr[0]+bodies[0]),0,bodies[0])]
 local=b'KBDLOC01'+le(211);comp=b'KBDARC01'+le(321)+b''.join(map(hx,ids))+le(319)+le(len(hdr[319]))+hdr[319]+le(len(bodies[319]))
 for row in range(1,212):
  local+=hx(ids[row])+le(len(hdr[row]))+hdr[row]+le(len(bodies[row]))
  refs.append(ref(row,1,a['local_prefix_pin'],len(local),bodies[row]));local+=bodies[row]
 assert sha(local)==a['local_prefix_pin'];refs.append(ref(319,3,a['supplement_sha256'],len(comp),bodies[319]));comp+=bodies[319];assert sha(comp)==a['supplement_sha256']
 d=json.loads((P/'archive-live-dynamic-receiver/ACTUAL-DYNAMIC.json').read_text());ev=d['cases'][0]['events'];unwrap=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='prior_wire_decoder')['envelope'];n=0;wire={}
 assert len(ev)==len(c['edges'])==146
 for i,(edge,e) in enumerate(zip(c['edges'],ev)):
  raw=hx(e['wire_hex']);assert edge['ordinal']==i and edge['length']==len(raw)==e['wire_bytes'] and sha(raw)==e['wire_sha256'] and sha(b'KBDOB001'+le(len(raw),4)+raw)==edge['object']
  field,req,res,payload=unwrap(raw)
  assert field==edge['field']==e['field']
  if field==2 and edge['incoming']:
   row=f['body_order'][n];n+=1;rr=edge['requestOrdinal'];ask=c['edges'][rr]
   assert req==0 and res==edge['route']==ask['route'] and rr<i and ask['field']==10 and not ask['incoming']
   body,txs=nested(payload);assert body==bodies[row] and txs==m0[row]['transactions']
   refs.append(ref(row,2,edge['object'],i,raw,rr,res));wire[row]=raw
 assert n==108 and len(refs)==321 and set(x['row']for x in refs)==set(range(321))
 refs.sort(key=lambda x:x['id']);b=b'KBDREF01'+le(321,2)+b''.join(map(row_bytes,refs));b+=h(b);assert len(b)==58785
 key='ref-object-'+sha(b);objects={key:b};reports=[];trees=[]
 for m in mg['reports']:
  r={k:m[k]for k in ('revision','row','jointGeneration','stateGeneration','checkpointPin','catalogPin','proofReceipt')}
  r.update(candidateGeneration=c['generations'][-1]['digest'],localSource=a['local_prefix_pin'],complementSource=a['supplement_sha256'],graphPin=a['graph_pin'],recordedBodyPin=a['body_pin'],refObject=sha(b),total=321,genesis=1,localBodies=211,remoteBodies=108,complementBodies=1,referenceBytes=len(b))
  raw=manifest(r);assert len(raw)==422;r['indexPin']=sha(raw);reports.append(r);objects['manifest-'+m['jointGeneration']]=raw;trees.append(dict(objects))
 assert len(objects)==4 and len(set(x['indexPin']for x in reports))==3
 d=dict(scope='original archival body reference index; no duplicated body storage, no candidate/current authority; one existing joint pointer',reports=reports,source_local_sha256=sha(local),source_complement_sha256=sha(comp),candidate_capture_sha256=c['capture_sha256'],body_ref_records=321,canonical_body_bytes=sum(map(len,bodies)),remote_envelope_bytes=sum(map(len,wire.values())),index_files=len(objects),file_hashes={k:sha(v)for k,v in sorted(objects.items())},ids={'genesis':ids[0],'local211':ids[211],'comp319':ids[319],'remote_first':ids[f['body_order'][0]],'remote_last':ids[f['body_order'][-1]]},recorded_cross_checks=108,current_admission=False)
 return d,refs,bodies,objects,trees,mrows,local,comp,wire
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,*_=build();p=H/'oracle.json';x=json.dumps(d,indent=2,sort_keys=True)+'\n'
 if o.check:assert p.read_text()==x
 else:p.write_text(x)
 print('Independent actual source/index bytes',d['body_ref_records'],d['canonical_body_bytes'],d['remote_envelope_bytes'],[r['indexPin']for r in d['reports']],flush=True)
