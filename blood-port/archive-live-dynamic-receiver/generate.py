#!/usr/bin/env python3
"""Independent original archive oracle. ONLY local original 1..211 source is delivered to receiver.
All expected future locator/header/body records remain verifier-only."""
from pathlib import Path
import argparse,gzip,hashlib,json,sys,shutil,subprocess,runpy,struct
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';sys.dont_write_bytecode=True
old=runpy.run_path(str(P/'archive-live-on-demand-peer/generate.py'),run_name='original_reader');smt=old['smt'];env=old['env'];hf=old['hf'];encode_tx=old['encode_tx'];sha=lambda b:hashlib.sha256(b).hexdigest();h=bytes.fromhex;le=lambda n:struct.pack('<Q',n);AP=old['AP']
def generate():
 oracle,_=old['generate']();assert oracle==json.loads((P/'archive-live-on-demand-peer/FIXTURES.json').read_text());p=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert p
 with gzip.open(AP,'rt')as f:cfg=json.loads(next(f));rows=[json.loads(next(f))for _ in range(321)]
 assert cfg['skip_proof_of_work'];hs=[x['header']for x in rows];ids=[h(x['hash'])for x in hs];pre=[smt.canon(x)for x in hs];assert all(hashlib.blake2b(v,key=b'BlockHash',digest_size=32).digest()==i for v,i in zip(pre,ids));ix={x:i for i,x in enumerate(ids)}
 past=[];parents=[];merges=[]
 for i,x in enumerate(hs):
  ps=[ix[h(k)]for k in x['parentsByLevel'][0]]if x['parentsByLevel']else [];q={i}
  for k in ps:q|=past[k]
  past.append(q);parents.append(ps);merges.append(([ps[0]]+sorted(q-{i}-past[ps[0]],key=lambda k:(int(hs[k]['blueWork'],16),ids[k])))if ps else [])
 def proto(kind,text):return smt.pack(kind,text,p)
 def bh(i):return 'bytes:'+smt.quote(ids[i])
 def decode(kind,raw):return subprocess.check_output([p,f'-I{SCHEMA}',f'--decode=protowire.{kind}','p2p.proto'],input=raw).decode('ascii')
 def body(i):return proto('BlockBodyMessage',' '.join('transactions {'+encode_tx(t)+'}'for t in rows[i]['transactions']))
 def block(i,hw):return proto('BlockMessage','header {'+decode('BlockHeader',hw)+'} '+' '.join('transactions {'+encode_tx(t)+'}'for t in rows[i]['transactions']))
 local=b'KBDLOC01'+le(211)
 for i in range(1,212):
  assert len(rows[i]['transactions'])==1;b=body(i);local+=ids[i]+le(len(pre[i]))+pre[i]+le(len(b))+b
 locpath=[320]
 while locpath[-1]!=206:locpath.append(parents[locpath[-1]][0])
 locpath.reverse();assert len(locpath)==42
 def loc(lo,hi):
  l=locpath.index(lo);i=locpath.index(hi);step=1;out=[]
  while i>l:out.append(locpath[i]);i-=step;step*=2
  return out+[lo]
 def ev(direction,field,raw,req=0,res=0,count=0):return dict(direction=direction,field=field,request_id=req,response_id=res,count=count,wire_sha256=sha(raw),wire_bytes=len(raw),wire_hex=raw.hex())
 def locator_reply(rr,field,route=0):
  kind,k=('IbdChainBlockLocatorMessage','blockLocatorHashes')if field==54 else ('BlockLocatorMessage','hashes');b=proto(kind,' '.join(k+' {'+bh(i)+'}'for i in rr));assert b==b''.join(hf(1,ids[i])for i in rr);return ev('recv',field,env(field,b,res=route),res=route,count=len(rr))
 events=[ev('send',53,env(53))];rr=loc(206,320);events.append(locator_reply(rr,54));zooms=[]
 while True:
  prev=None;known=None
  for i in rr:
   if i<=211:known=i;break
   prev=i
  assert prev is not None and known is not None
  events.append(ev('send',53,env(53,hf(1,ids[known])+hf(2,ids[prev]))));rr=loc(known,prev);events.append(locator_reply(rr,54));zooms.append(dict(low=known,high=prev,rows=rr))
  if len(rr)==2:break
 assert known==211
 score=[320,320,320,316,312,296,265,206];events.append(ev('send',46,env(46,hf(1,ids[320]),req=801),req=801));events.append(locator_reply(score,5,801))
 header_start=len(events);events.append(ev('send',45,env(45,hf(1,ids[known])+hf(2,ids[320]))));path=locpath[locpath.index(known):];order=[]
 for cur in path[1:]:order.extend(i for i in merges[cur]if i not in past[known])
 order.append(320);assert order==[i for i in oracle['full_rows']if i in past[320]-past[known]] and len(order)==112
 header={i:smt.headwire(hs[i],p)for i in order};md={x['row']:x for x in json.loads((P/'archive-ibd-witness-loopback/FIXTURES.json').read_text())['rows']}
 for i in order:assert sha(header[i])==md[i]['header_wire_sha'] and sha(pre[i])==md[i]['header_canonical_sha']
 for i in range(0,len(order),24):
  o=order[i:i+24];payload=proto('BlockHeadersMessage',' '.join('blockHeaders {'+decode('BlockHeader',header[k])+'}'for k in o))
  events.append(ev('recv',41,env(41,payload),count=len(o)));events.append(ev('send',42,env(42)))
 events.append(ev('recv',43,env(43)));body_start=len(events)
 missing=[i for i in order if i>211];ready=set(range(212));topo=[]
 while len(topo)<len(missing):
  k=next(i for i in missing if i not in ready and all(j in ready for j in parents[i]));topo.append(k);ready.add(k)
 assert len(missing)==108 and len(order)-len(missing)==4 and [i for i in range(212,321)if i not in past[320]]==[319]
 graph=b'KBDGRAPH1'+ids[known]+ids[320]+le(len(order))+le(4)+le(len(topo))+b''.join(ids[k]+h(sha(pre[k]))for k in topo);gp=sha(graph);bp=b'KBDBODY1'+h(gp)+le(len(topo));tx_count=0
 for batch in range(0,len(topo),8):
  route=802+batch//8;js=topo[batch:batch+8];events.append(ev('send',10,env(10,b''.join(hf(1,ids[i])for i in js),req=route),req=route))
  for i in js:
   raw=block(i,header[i]);m=md[i];assert sha(body(i))==m['body_sha'];events.append(ev('recv',2,env(2,raw,res=route),res=route,count=m['transactions']));tx_count+=m['transactions'];bp+=ids[i]+b''.join(h(a)+h(b)for a,b in zip(m['txids'],m['full_hashes']))
 # Negative actual test sender alters only the first targeted response.
 malformed_route=ev('recv',54,env(54,b''.join(hf(1,ids[i])for i in loc(206,320)),res=901),res=901,count=len(loc(206,320)))
 no_point=ev('recv',54,env(54,hf(1,b'\xff'*32)+hf(1,b'\xfe'*32)),count=2)
 def unpack(e):return runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='decode_wire')['envelope'](h(e['wire_hex']))
 head=events[header_start+1];_,_,_,payload=unpack(head);badhead=ev('recv',41,env(41,payload,res=901),res=901,count=head['count'])
 first=events[body_start+1];_,_,_,payload=unpack(first);badbody=ev('recv',2,env(2,payload,res=803),res=803,count=first['count'])
 cases=[dict(mode='full',events=events),dict(mode='locator-route',events=[events[0],malformed_route]),dict(mode='unknown-intersection',events=[events[0],no_point]),dict(mode='header-route',events=events[:header_start+1]+[badhead]),dict(mode='body-route',events=events[:body_start+1]+[badbody])]
 for c in cases:
  for e in c['events']:subprocess.check_output([p,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=h(e['wire_hex']))
 pin='namespace kaspa.archive_dynamic\npriv fn local_source_pin()->Vec<u8>{'+str(list(h(sha(local))))+'}\n'
 expected=dict(point=ids[206].hex(),known=ids[211].hex(),high=ids[320].hex(),scoreAnchor=ids[206].hex(),zoom=len(zooms),scoreHashes=len(score),headers=112,localEcho=4,missing=108,bodies=108,transactions=tx_count,batches=14,graph=gp,body=sha(bp))
 return dict(scope='Independent original archive dynamic ancestry reference, local prefix only to native requester, no current',source_sha=sha(local),local_count=211,local_tip=ids[211].hex(),local_root=hs[211]['utxoCommitment'],local_sequence=hs[211]['acceptedIdMerkleRoot'],zoom_steps=zooms,header_order=order,known_echo=[i for i in order if i<=211],body_order=topo,unavailable_nonancestor_row=319,expected=expected,cases=cases),local,pin

def main():
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args();j,local,pin=generate();f=D/'FIXTURES.json';s=json.dumps(j,indent=2)+'\n';q=D/'receiver/pins.blood'
 if o.write:f.write_text(s);q.write_text(pin)
 else:assert f.read_text()==s and q.read_text()==pin
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True);(o.emit/'local-prefix.bin').write_bytes(local)
 print('Local211 only; independent dynamic locator zoom',j['expected']['zoom'],'112 headers/4 known echoes/108 missing bodies/14 batches; missing row319 beyond high past, no state adoption',flush=True)
if __name__=='__main__':main()
