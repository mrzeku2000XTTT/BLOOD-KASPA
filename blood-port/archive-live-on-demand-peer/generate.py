#!/usr/bin/env python3
"""Independent original archive on-demand P2P schema oracle. Only request
plans/digests go to the independent requester; never expected response bytes."""
from pathlib import Path
import argparse,gzip,hashlib,json,sys,shutil,subprocess,runpy,struct
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;SCHEMA=U/'protocol/p2p/proto';sys.dont_write_bytecode=True
prior=runpy.run_path(str(P/'archive-ibd-witness-loopback/generate.py'),run_name='prior_original_archive_generator');smt=prior['smt'];encode_tx=prior['encode_tx'];env=prior['env'];fld=prior['fld'];hf=prior['hf'];sha=lambda b:hashlib.sha256(b).hexdigest();h=bytes.fromhex
AP=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';CHUNK=24

def generate():
 assert sha(AP.read_bytes())==prior['ARCHIVE_SHA'];p=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert p
 with gzip.open(AP,'rt')as f:cfg=json.loads(next(f));rows=[json.loads(next(f))for _ in range(321)]
 assert cfg['skip_proof_of_work'] and cfg['blockrate']['pruning_depth']==450
 hs=[x['header']for x in rows];ids=[h(x['hash'])for x in hs];pre=[smt.canon(x)for x in hs];assert len(set(ids))==321 and all(hashlib.blake2b(v,key=b'BlockHash',digest_size=32).digest()==i for v,i in zip(pre,ids));idx={i:n for n,i in enumerate(ids)}
 past=[];sp=[];merges=[]
 for i,x in enumerate(hs):
  parents=[idx[h(y)]for y in x['parentsByLevel'][0]]if x['parentsByLevel']else [];pp={i}
  for k in parents:assert k<i;pp|=past[k]
  past.append(pp);sp.append(parents[0]if parents else None);merges.append(([parents[0]]+sorted(pp-{i}-past[parents[0]],key=lambda k:(int(hs[k]['blueWork'],16),ids[k])))if parents else [])
 def order(lo,hi):
  if lo==hi:return []
  chain=[hi];cur=hi
  while cur!=lo:cur=sp[cur];assert cur is not None;chain.append(cur)
  chain.reverse();out=[]
  for cur in chain[1:]:out.extend(x for x in merges[cur]if x not in past[lo])
  out.append(hi);assert len(out)==len(set(out))and set(out)==past[hi]-past[lo];return out
 original=json.loads((P/'archive-ibd-witness-loopback/FIXTURES.json').read_text());full=order(206,320);assert full==original['header_body_order'];sub=order(313,320);assert sub==[j for j in full if j in past[320]and j not in past[313]];assert len(sub)>0
 headers={j:smt.headwire(hs[j],p)for j in set(full)|{206}};source_by_row={u['row']:u for u in original['rows']}
 for j in full:assert sha(headers[j])==source_by_row[j]['header_wire_sha'] and sha(pre[j])==source_by_row[j]['header_canonical_sha']
 def decode(kind,raw):return subprocess.check_output([p,f'-I{SCHEMA}',f'--decode=protowire.{kind}','p2p.proto'],input=raw).decode('ascii')
 def block(j):
  b=smt.pack('BlockMessage','header {'+decode('BlockHeader',headers[j])+'} '+' '.join('transactions {'+encode_tx(t)+'}'for t in rows[j]['transactions']),p)
  # Separate official BlockBodyMessage canonical packing and original prior
  # transaction/full-hash Merkle source pin (point206 trusted body checked by prior proof).
  body=smt.pack('BlockBodyMessage',' '.join('transactions {'+encode_tx(t)+'}'for t in rows[j]['transactions']),p)
  if j in source_by_row:assert sha(body)==source_by_row[j]['body_sha']
  return b,body
 def request_headers(lo,hi,req=0):return env(45,hf(1,ids[lo])+hf(2,ids[hi]),req=req)
 def request_relay(ids_,r):return env(10,b''.join(hf(1,x)for x in ids_),req=r)
 def ev(direction,field,raw,req=0,res=0,count=0):return dict(direction=direction,field=field,request_id=req,response_id=res,count=count,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex())
 pos=[]
 def header_run(lo,hi,rr):
  pos.append(ev('send',45,request_headers(lo,hi)))
  for i in range(0,len(rr),CHUNK):
   js=rr[i:i+CHUNK];payload=smt.pack('BlockHeadersMessage',' '.join('blockHeaders {'+decode('BlockHeader',headers[j])+'}'for j in js),p)
   assert payload==b''.join(fld(1,headers[j])for j in js);pos.append(ev('recv',41,env(41,payload),count=len(js)));pos.append(ev('send',42,env(42)))
  pos.append(ev('recv',43,env(43)))
 header_run(206,320,full);header_run(313,320,sub);header_run(320,320,[])
 old=json.loads((P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json').read_text())['events'];first=pos[:12];assert len(first)==12 and all(all(e[k]==v for k,v in o.items())for e,o in zip(first,old[330:342]))
 relayrows=[206,213,320,212];blocks=[]
 for js,route in [([206,213,320],701),([212],702)]:
  pos.append(ev('send',10,request_relay([ids[j]for j in js],route),req=route))
  for j in js:
   raw,body=block(j);pos.append(ev('recv',2,env(2,raw,res=route),res=route,count=len(rows[j]['transactions'])))
   blocks.append(dict(row=j,id=ids[j].hex(),canonical_header_sha=sha(pre[j]),header_wire_sha=sha(headers[j]),body_wire_sha=sha(body),merkle=hs[j]['hashMerkleRoot'],transactions=len(rows[j]['transactions']),route=route))
 assert len(pos)<80 and sum(e['direction']=='send'for e in pos)<24
 cases=[('full-and-subrange',0,pos),('atomic-unknown-relay',3,[ev('send',10,request_relay([ids[320],b'\xff'*32],701),req=701)]),('duplicate-relay',3,[ev('send',10,request_relay([ids[320],ids[320]],701),req=701)]),('early-next-headers',3,[ev('send',42,env(42))]),('off-selected-path',3,[ev('send',45,request_headers(212,320))]),('wrong-header-route',3,[ev('send',45,request_headers(206,320,99),req=99)]),('unsupported-address-discovery',12,[ev('send',6,env(6))])]
 recipes={};details=[]
 for name,status,events in cases:
  plan=b'KBAODP01'+bytes([status])+struct.pack('<H',len(events))
  for e in events:
   raw=h(e['wire_hex']);subprocess.check_output([p,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
   if e['direction']=='send':plan+=b'\0'+struct.pack('<I',len(raw))+raw
   else:plan+=b'\1'+struct.pack('<IIH',e['field'],e['response_id'],e['count'])+h(e['wire_sha256'])
  recipes[name]=plan;details.append(dict(name=name,status=status,plan_sha256=sha(plan),events=events))
 return dict(scope='Independent original archived on-demand wire oracle; reconstructed from pinned public archive using official protoc; no current or original peer capture',archive_sha256=sha(AP.read_bytes()),prior_original_range=original['plan_pin'],prior_actual_capture_sha256=sha((P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes()),point=206,high=320,full_rows=full,subrange_low=313,subrange_rows=sub,relay_rows=blocks,positive_headers=len(full)+len(sub),positive_blocks=4,positive_request_count=sum(x['direction']=='send'for x in pos),positive_response_count=sum(x['direction']=='recv'for x in pos),cases=details),recipes

def main():
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args();j,plans=generate();text=json.dumps(j,indent=2)+'\n';f=D/'FIXTURES.json'
 if o.write:f.write_text(text)
 else:assert f.read_text()==text
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True);[(o.emit/(n+'.plan')).write_bytes(w)for n,w in plans.items()]
 print('Independent exact original header range',len(j['full_rows']),'subrange',len(j['subrange_rows']),'relay blocks4. Requests',j['positive_request_count'],'responses',j['positive_response_count'],'7 scoped cases',flush=True)
if __name__=='__main__':main()
