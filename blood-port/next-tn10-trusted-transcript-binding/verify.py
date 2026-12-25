#!/usr/bin/env python3
"""Independent transcript/parsed role fingerprints over prior pinned receiver and actual archived original data."""
import argparse,ast,hashlib,importlib.util,itertools,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;C=P/'next-tn10-trusted-data-consumer';A=P/'next-tn10-trusted-inbound-framing';F=P/'next-tn10-trusted-wire-transport'
def sha(x):return hashlib.sha256(x).digest()
def pin(p,h):b=p.read_bytes();assert sha(b).hex()==h,p;return b
def le(x,n=8):return int(x).to_bytes(n,'little')
def blob(x):return le(len(x))+x
def rows(v):return le(len(v))+b''.join(le(x)for x in v)
def hashes(v):return le(len(v))+b''.join(blob(x)for x in v)
def code(ps):return sha(b'KBTRCODE'+bytes.fromhex('2607c4629fe3eddad4e957247c6955358fc96e04')+b''.join(sha((P/x).read_bytes())for x in ps))
receiver_paths=['next-tn10-trusted-inbound-framing/capture.blood','peer-pruning-wire-sync/core/wire.blood','pruning-trusted-data-transport/wire.blood','pruning-trusted-data-transport/session.blood','next-tn10-trusted-data-consumer/projection.blood']
archive_paths=receiver_paths[2:]+['next-tn10-trusted-data-consumer/consumer.blood','next-tn10-trusted-data-boundary/roster.blood']
RC=code(receiver_paths);AC=code(archive_paths)
assert RC.hex()=='b3bce044fc5c6e23e15bc32c445170d257f8f609849a0f75317fbdf20823429a' and AC.hex()=='01ec04c381a4dbbfb58c44072a43c8b2eaf948032e6a5b77f64e867122b0b776'
pin(C/'verify.py','f41f85fb478c6522da0719001a349a7e7e33089d64af1203adefd69bcddd7ad1')
pin(C/'source-ledger.json','33c3b7087bc68163e15e70bd0b86aa182fd1a7bc9f2ad13fe33886dcc3676421')
pin(C/'package.blood','e0ea640559495ff34de340c514c80be9f58d38d7601361c7b8c337332b206556')
pin(A/'package.blood','26aeb829dc34b89e0c67deee46a56ab019c06e793270e58a920c6efd15b41d25')
sp=importlib.util.spec_from_file_location('consumer_verify',C/'verify.py');consumer=importlib.util.module_from_spec(sp);sp.loader.exec_module(consumer)
# Independent oracle decoder (not production code). Exact protobuf field
# numbers from hash-pinned official p2p/messages schema.
def fields(b):
 i=0
 def var():
  nonlocal i
  n=0;s=0
  while True:
   x=b[i];i+=1;n|=(x&127)<<s
   if x<128:return n
   s+=7;assert s<70
 out={}
 while i<len(b):
  k=var();f=k>>3;t=k&7
  if t==0:v=var()
  else:
   assert t==2;k=var();assert i+k<=len(b);v=b[i:i+k];i+=k
  out.setdefault(f,[]).append(v)
 return out
def one(d,n,default=None):
 v=d.get(n,[])
 assert len(v)<=1
 return v[0]if v else default
def hh(x):b=one(fields(x),1);assert len(b)==32;return b
def header(w):
 d=fields(w);lv=[]
 for x in d.get(12,[]):
  p=fields(x);n=one(p,2);a=b''.join(hh(h)for h in p.get(1,[]))
  assert n>len(lv);lv.extend([a]*(n-len(lv)))
 root=hh(one(d,5));work=one(d,10,b'').lstrip(b'\0')
 canonical=le(one(d,1,0),2)+le(len(lv))+b''.join(le(len(a)//32)+a for a in lv)+hh(one(d,3))+hh(one(d,4))+root+le(one(d,6,0))+le(one(d,7,0),4)+le(one(d,8,0))+le(one(d,9,0))+le(one(d,13,0))+blob(work)+hh(one(d,14))
 id=hashlib.blake2b(canonical,digest_size=32,key=b'BlockHash').digest()
 direct=lv[0][:32]if lv else b''
 return dict(id=id,canonical=canonical,canonical_pin=sha(canonical),wire_pin=sha(w),root=root,direct=direct)
def head_bytes(h):return b''.join(blob(h[k])for k in ('id','canonical_pin','wire_pin','root','direct'))
def metadata(m):
 d=fields(m);h=header(one(d,1));g=fields(one(d,2))
 sizes=[(hh(one(fields(x),1)),one(fields(x),2,0))for x in g.get(6,[])]
 return dict(h=h,score=one(g,1,0),work=one(g,2,b'').rjust(24,b'\0'),selected=hh(one(g,3)),bl=[hh(x)for x in g.get(4,[])],red=[hh(x)for x in g.get(5,[])],sizes=sizes)
def meta_bytes(m):return head_bytes(m['h'])+le(m['score'])+blob(m['work'])+blob(m['selected'])+hashes(m['bl'])+hashes(m['red'])+le(len(m['sizes']))+b''.join(blob(h)+le(n)for h,n in m['sizes'])
def read_packed(x):
 if isinstance(x,int):return [x]
 n=0;s=0;out=[]
 for c in x:
  n|=(c&127)<<s
  if c<128:out.append(n);s=n=0
  else:s+=7
 assert s==0;return out
def entry(e):
 d=fields(e);b=one(d,1);z=fields(b);h=header(one(z,1))
 return dict(h=h,full=bool(z.get(2,[])),body=sha(b),daa=sum(map(read_packed,d.get(2,[])),[]),ghost=sum(map(read_packed,d.get(3,[])),[]))
def entry_bytes(e):return head_bytes(e['h'])+bytes([e['full']])+blob(e['body'])+rows(e['daa'])+rows(e['ghost'])
def roster(hist,m,b,t):
 return sha(b'KBTRRS01'+le(len(hist))+b''.join(map(head_bytes,hist))+le(len(m))+b''.join(map(meta_bytes,m))+le(len(b))+b''.join(map(entry_bytes,b))+le(len(t))+b''.join(map(entry_bytes,t)))
def envelopes(raw):
 frames=[];hist=[];m=[];body=[];tail=[];credit=0
 for b in raw:
  d=fields(b);f=next(k for k in d if k not in (101,102));assert len(d)==1+(101 in d)+(102 in d)
  frames.append((f,f in (40,56),b))
  v=one(d,f)
  if f==47:hist.extend(header(h)for h in fields(v)[1])
  elif f==66:m.extend(metadata(x)for x in fields(v)[1])
  elif f==51:
   e=entry(v);(body if e['full']else tail).append(e)
  elif f==56:credit+=1
 return frames,hist,m,body,tail,credit
def fp(fr):return le(len(fr))+b''.join(le(f)+bytes([out])+le(len(b))+blob(sha(b))for f,out,b in fr)
def proof_identity(h):return sha(b'KBTNPF01'+le(10)+le(11)+blob(h['id'])+blob(h['root'])+le(251)+le(251)+le(1)+blob(h['id'])+blob(h['canonical'])+le(251)+rows([0])*251)
def observed_digest(raw,source,route,pid,point,root,times,finish):
 fr,h,m,b,t,credit=envelopes(raw)
 assert h[-1]['id']==b[0]['h']['id']==point and h[-1]['root']==b[0]['h']['root']==root
 rp=roster(h,m,b,t);counts=[len(h),len(m),len(b)+len(t),len(b),credit,sum(map(len,raw)),len(raw)]
 d=sha(b'KBTRTN01'+blob(RC)+blob(source)+le(10)+le(11)+le(route)+blob(pid)+blob(point)+blob(root)+rows(counts)+rows(times)+le(finish)+fp(fr)+blob(rp))
 return d,rp,counts,fr,h,m,b,t
def fixture():
 raw=pin(A/'vectors.blood','141f8219a2c8d1095c3146794d99a71a57dde2fa53bbd10f4f4804e87cf3553e')
 vm=pin(A/'VECTORS.json','60a5d91e16dc59771a9ca6f5b25e23d14378396caeb8365ca9ac7270c65768ed')
 fm=pin(F/'FIXTURE-VECTORS.json','92e745cc466f7a610edd1053aff189aca84946e5c99ca090fabd7510cffd70bc')
 vv={}
 for ln in raw.decode().splitlines():
  z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8> \{ (\[.*\]) \}',ln)
  if z:
   x=bytes(ast.literal_eval(z[2]));assert sha(x).hex()==json.loads(vm)['vectors'][z[1]]['sha256'];vv[z[1]]=x
 vec=pin(F/'fixture_vectors.blood','719253904ee8410d11faef59756239b7bcebad7727c92ffb64b174f642b1948a').decode()
 z=re.search(r'priv fn trusted_fixture_proof\(\)->Vec<Vec<u8>>\{(.*)\}',vec);proofs=[bytes(x)for x in ast.literal_eval(z[1])]
 assert len(proofs)==252 and [sha(p).hex()for p in proofs]==[p['sha256']for p in json.loads(fm)['proof_frames']]
 point_header=header(fields(one(fields(proofs[0]),64))[1][0]);point=point_header['id'];assert point==vv['point']
 source=sha(b'KBTNFIX1'+sha(vm)+sha(fm))
 return vv,proofs,point_header,source
lit=lambda b:'hx(b"'+b.hex()+'")'
vec=lambda b:'['+','.join(lit(v)for v in b)+']'
def obs_test(engine):
 vv,proofs,p,source=fixture();pid=proof_identity(p);point=p['id'];root=p['root']
 keys=['request73','history73','chunk_a73','chunk_b73','meta_end73','pp73','tail73','done73']
 if engine=='native':keys=['request73','history73','chunk_a73','chunk_b73','meta_end73','pp73']+[f'tail_batch_{n}'for n in range(1,99)]+['credit','tail_batch_99','done73']
 raw=[vv[k]for k in keys];times=list(range(100,100+len(raw)));finish=times[-1]+1
 d,rp,counts,fr,h,m,b,t=observed_digest(raw,source,73,pid,point,root,times,finish)
 print(engine,'fixture raw records',len(raw),'counts',counts,'proof',pid.hex(),'source',source.hex(),'roster',rp.hex(),'binding',d.hex(),flush=True)
 # Actual parser accepts shape-only proof of singleton across all levels.
 # Generate exact previously pinned proof frames via hex, not manufactured
 # ProofReview constructor or claims.
 text=['namespace kaspa.trustedprovenance',
 'fn hx(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let b=s[2*j+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};v}',
 f'fn fixture_point()->Vec<u8>{{{lit(point)}}}',f'fn proof_frames()->Vec<Vec<u8>>{{{vec(proofs)}}}',f'fn fixture_frames()->Vec<Vec<u8>>{{{vec(raw)}}}',
 f'fn fixture_times()->Vec<u64>{{{times}}}',f'fn fixture_scope()->Scope{{Scope{{network_suffix:10,protocol:11,route:73,code_pin:receiver_code_pin(),declared_source_pin:{lit(source)},proof_id:{lit(pid)},point:fixture_point()}}}}',
 f'fn fixture_digest()->Vec<u8>{{{lit(d)}}}',
 '''fn open_proof()->Option<kaspa.pruningwire.ProofReview>{
 let .Ok(q)=kaspa.pruningwire.start_proof(11,71,fixture_point(),0) else{return .None}
 let s=q.state
 let frames=proof_frames()
 for i in 0..frames.len(){
  let .Some(e)=kaspa.peerstream.decode_envelope(frames[i],2097152) else{return .None}
  if kaspa.pruningwire.receive_proof(mut s,e,i+1) is .Err(_){return .None}
 }
 kaspa.pruningwire.proof_review(s)
}''',
 '''fn observe(raw:Vec<Vec<u8>>,times:Vec<u64>,finish:u64)->Option<kaspa.trustedcapture.Observation>{
 let .Ok(c)=kaspa.trustedcapture.start(11,.Candidate,fixture_point(),raw[0],times[0]) else{return .None}
 for i in 1..raw.len(){
  let .Some(e)=kaspa.peerstream.decode_envelope(raw[i],2097152) else{return .None}
  if e.payload_field==56{if kaspa.trustedcapture.credit(mut c,raw[i],times[i]) is .Err(_){return .None}}
  else{if kaspa.trustedcapture.receive(mut c,raw[i],times[i]) is .Err(_){return .None}}
 }
 match kaspa.trustedcapture.finish(mut c,finish){.Ok(o)=>.Some(o),.Err(_)=>.None}
}''']
 # Every role hash/field compared independently via roster digest and exact
 # frame/known ids explicitly checked. Full proof shape remains untrusted.
 text += [f'test "actual receiver {engine} exact fixture provenance and independently hashed parsed roster" {{',
 'let .Some(p)=open_proof() else{assert false;return}','let .Ok(proof)=identify_proof(p) else{assert false;return}',f'assert proof_id(proof)=={lit(pid)} && proof_root(proof)=={lit(root)}',
 f'let .Some(o)=observe(fixture_frames(),fixture_times(),{finish}) else{{assert false;return}}',
 f'let .Ok(r)=bind_observation(o,p,fixture_scope(),fixture_times(),{finish},fixture_digest()) else{{assert false;return}}','let s=summary(r)',
 f'assert s.digest==fixture_digest() && s.roster_pin=={lit(rp)} && s.counts=={counts}',
 f'assert s.frames.len()=={len(raw)} && s.declared_finish=={finish} && s.declared_event_times==fixture_times()',
 'assert s.replayed_clock_only && !s.current_import_allowed && !s.selected_chain_authenticated',
 'assert current_authority(r) is .Err(.CurrentScope)']
 for i,(f,out,b0)in enumerate(fr):
  text.append(f'assert s.frames[{i}].field=={f} && s.frames[{i}].outbound=={str(out).lower()} && s.frames[{i}].length=={len(b0)} && s.frames[{i}].digest=={lit(sha(b0))}')
 for i,m0 in enumerate(m):text.append(f'assert s.roster.metadata[{i}].header.id=={lit(m0["h"]["id"])} && s.roster.metadata[{i}].selected=={lit(m0["selected"])} && s.roster.metadata[{i}].score=={m0["score"]}')
 for i,e in enumerate(t):text.append(f'assert s.roster.tail[{i}].header.id=={lit(e["h"]["id"])} && s.roster.tail[{i}].body_pin=={lit(e["body"])}')
 text.append('}')
 # Small VM focused controls, native full fixture has 99-entry credit.
 # Pin rejects a syntactically valid new observation with reversed metadata,
 # missing tail, source/code/proof/time/route changes.
 if engine=='vm':
  cases=[('metadata_reorder','let raw=fixture_frames();let z=raw[2].clone();raw[2]=raw[3].clone();raw[3]=move z','let .Some(o)=observe(raw,fixture_times(),'+str(finish)+') else{assert false;return}','let s=fixture_scope();let time=fixture_times()','Binding'),
   ('tail_truncate','let raw:Vec<Vec<u8>>=[];let old=fixture_frames();for i in 0..old.len(){if i!=6{raw.push(old[i].clone())}}','let time:Vec<u64>=[100,101,102,103,104,105,107];let .Some(o)=observe(raw,time,108) else{assert false;return}','let s=fixture_scope()','Binding'),
   ('declared_source','','let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}','let s=fixture_scope();s.declared_source_pin=Vec.filled(32,3u8);let time=fixture_times()','Binding'),
   ('code','','let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}','let s=fixture_scope();s.code_pin=Vec.filled(32,3u8);let time=fixture_times()','Source'),
   ('proof','','let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}','let s=fixture_scope();s.proof_id=Vec.filled(32,3u8);let time=fixture_times()','Proof'),
   ('clock_shift','','let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}','let s=fixture_scope();let time=fixture_times();time[0]=99','Binding'),
   ('clock_backward','','let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}','let s=fixture_scope();let time=fixture_times();time[2]=100','Receiver'),
   ('route','','let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}','let s=fixture_scope();s.route=0;let time=fixture_times()','Scope'),
   ('network','','let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}','let s=fixture_scope();s.network_suffix=14;let time=fixture_times()','Scope')]
  for name,rawcode,ocode,scode,err in cases:
   text+= [f'test "receiver binding rejects {name}" {{','let .Some(p)=open_proof() else{assert false;return}',rawcode,ocode,scode,f'assert bind_observation(o,p,s,time,108,fixture_digest()) is .Err(.{err})','}']
  # Same valid framing, exact header, but one substituted raw GHOSTDAG claim.
  fc=consumer.field;iv=consumer.integer
  original=one(fields(vv['chunk_a73']),66);ds=fields(original)[1];first=fields(ds[0]);g=one(first,2)
  old=one(fields(g),3);old_hash=hh(old);new_hash=bytes([old_hash[0]^1])+old_hash[1:]
  old_field=fc(3,old);assert g.count(old_field)==1
  modified=g.replace(old_field,fc(3,fc(1,new_hash)),1)
  d0=fc(1,one(first,1))+fc(2,modified)
  change=fc(66,b''.join(fc(1,z)for z in [d0]+ds[1:]))+iv(101,73)
  text += ['test "receiver binding rejects valid same-header metadata content substitution" {',
   'let .Some(p)=open_proof() else{assert false;return}',
   f'let raw=fixture_frames();raw[2]={lit(change)}',
   'let .Some(o)=observe(raw,fixture_times(),108) else{assert false;return}',
   'assert bind_observation(o,p,fixture_scope(),fixture_times(),108,fixture_digest()) is .Err(.Binding)','}']
  # A distinct opaque ProofReview with same final point but altered
  # earlier level membership; still structural fixture, not valid consensus.
  prior_path=P/'pruning-point-ibd-coordinator/fixtures.json'
  prior=json.loads(pin(prior_path,'18162894961a63810914e9c98ec20361f8de47866527c790fed1e6946a86c3bf'));alternate=next(x for x in prior['fixed_synthetic_proofs'] if bytes.fromhex(x['id'])!=point)
  old=fields(one(fields(proofs[0]),64));new=fc(64,fc(1,bytes.fromhex(alternate['header']))+fc(1,old[1][0])+iv(2,250))+iv(101,71)
  text += ['test "same-point actual alternate structural proof cannot substitute for pinned proof ID" {',
   f'let raw=proof_frames();raw[0]={lit(new)}',
   'let .Ok(q)=kaspa.pruningwire.start_proof(11,71,fixture_point(),0) else{assert false;return}',
   'let s=q.state;for i in 0..raw.len(){let .Some(e)=kaspa.peerstream.decode_envelope(raw[i],2097152) else{assert false;return};assert !(kaspa.pruningwire.receive_proof(mut s,e,i+1) is .Err(_))}',
   'let .Some(p)=kaspa.pruningwire.proof_review(s) else{assert false;return}',
   'let .Some(o)=observe(fixture_frames(),fixture_times(),108) else{assert false;return}',
   'let .Ok(alt)=identify_proof(p) else{assert false;return};assert proof_id(alt)!=fixture_scope().proof_id',
   'assert bind_observation(o,p,fixture_scope(),fixture_times(),108,fixture_digest()) is .Err(.Proof)','}']
  # Actual old reference genesis refusal cannot produce Observation.
  text += ['test "genuine configured genesis rejection still has no complete observation" {',
   f'let .Ok(c)=kaspa.trustedcapture.start(11,.GenesisDiagnostic,{lit(vv["genesis"])},{lit(vv["request73"])},10) else{{assert false;return}}',
   f'assert kaspa.trustedcapture.receive(mut c,{lit(vv["real_0"])},11)is .Ok(.GenesisHistory)',
   f'assert kaspa.trustedcapture.receive(mut c,{lit(vv["real_1"])},12)is .Err(.PeerReject)',
   'assert kaspa.trustedcapture.finish(mut c,13)is .Err(.Terminal)','}']
 return '\n'.join(text)+'\n'
def archive_test(root,engine):
 # Actual same verified archive source and independent raw body receipt.
 count,point=(221,206)if engine=='native' else (25,1)
 r,raw,sourcepin,heads,bodies,past,sizes=consumer.read_source(root,count)
 e=consumer.producer.reference(r,point);_,ex=consumer.rust_expected(r,sizes,[(point,e)],past);x=ex[0]
 chunks,ent,_=consumer.pack_fixture(root,r,raw,heads,bodies,sizes,point,e)
 m=[metadata(x)for b in chunks for x in fields(b)[1]];es=[entry(b)for b in ent];full=[v for v in es if v['full']];tail=[v for v in es if not v['full']];rp=roster([],m,full,tail)
 p=bytes.fromhex(raw[point][0]);rootval=bytes.fromhex(heads[point]['utxoCommitment']);src=bytes.fromhex(sourcepin)
 frames=[(66,False,b)for b in chunks]+[(51,False,b)for b in ent]
 d=sha(b'KBTRAR01'+blob(AC)+blob(src)+blob(p)+blob(rootval)+fp(frames)+blob(rp)+rows(e['metadata'])+rows(e['bodies'])+rows(e['tail'])+rows(x['order'])+rows(x['chain'])+rows(x['parents'])+le(x['raw_sizes'])+le(x['pruned'])+le(x['fallback']))
 print(engine,'genuine archive point',point,'metadata',len(m),'bodies',len(full),'tail',len(tail),'chain',len(x['chain']),'roster',rp.hex(),'archive binding',d.hex(),flush=True)
 out=['namespace kaspa.archive_authority','fn hx(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let b=s[2*j+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};v}',
 'fn archive_inputs()->Vec<HeaderInput>{let a:Vec<HeaderInput>=[]']
 for id,data in raw:out.append(f'a.push(HeaderInput{{id:{lit(bytes.fromhex(id))},preimage:{lit(data)}}})')
 out += ['move a}',f'fn chunks()->Vec<Vec<u8>>{{{vec(chunks)}}}',f'fn entries()->Vec<Vec<u8>>{{{vec(ent)}}}',f'fn source_pin()->Vec<u8>{{{lit(src)}}}',f'fn point_id()->Vec<u8>{{{lit(p)}}}',f'fn expected_binding()->Vec<u8>{{{lit(d)}}}',
 f'test "genuine archive raw payload and selected chain binding {point}" {{','let .Ok(a)=open_archive(.CustomPruning,archive_inputs(),source_pin()) else{assert false;return}',
 'let .Ok(r)=bind_archive_payloads(a,point_id(),source_pin(),kaspa.trustedprovenance.archive_code_pin(),chunks(),entries(),expected_binding()) else{assert false;return}','let s=archive_binding_summary(r)',
 f'assert s.digest==expected_binding() && s.roster_pin=={lit(rp)} && s.root=={lit(rootval)}',
 f'assert s.frames.len()=={len(frames)}&&s.review.chain_rows=={x["chain"]}&&s.review.chain_parents=={x["parents"]}',
 'assert s.no_tn10_proof && s.archive_only && !s.current_import_allowed',
 'assert current_bound_archive_authority(r)is .Err(.CurrentScope)']
 for i,(f,o,raw0)in enumerate(frames):out.append(f'assert s.frames[{i}].digest=={lit(sha(raw0))} && s.frames[{i}].field=={f}&&s.frames[{i}].length=={len(raw0)} && !s.frames[{i}].outbound')
 out += ['}']
 if engine in ('vm','native'):
  out+=['test "authenticated archive metadata set may reorder but transcript binding refuses" {',
 'let .Ok(a)=open_archive(.CustomPruning,archive_inputs(),source_pin()) else{assert false;return}',
 'let c=chunks();let q=c[0].clone();c[0]=c[1].clone();c[1]=move q',
 'assert consume_archive_trusted(a,point_id(),source_pin(),c,entries()) is .Ok(_)',
 'assert bind_archive_payloads(a,point_id(),source_pin(),kaspa.trustedprovenance.archive_code_pin(),c,entries(),expected_binding()) is .Err(.Projection)','}']
 return '\n'.join(out)+'\n'
def stage(ws,root,engine):
 consumer.stage(ws,'')
 # Existing consumer stage pins all parser/roster/consumer files and copies
 # exact header-parser once. Link byte-exact prefix of original ProofReview
 # source (the unrelated UTXO/SMT services are not involved in this test).
 source=pin(P/'peer-pruning-wire-sync/core/wire.blood','59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc')
 proof=ws/'proof';proof.mkdir();(proof/'wire.blood').write_bytes(source.split(b'// Snapshot stream of actual protobuf UTXO rows.')[0])
 (proof/'package.blood').write_text('Package{name:"kaspa_peer_pruning_wire_sync",src:".",caps:[],deps:[Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_header_transport"}]}')
 capture=ws/'capture';capture.mkdir()
 (capture/'capture.blood').write_bytes(pin(A/'capture.blood','f580bc47feb1efbf8320404e489f4490e5940c4f660f1937fbe00522ee83f33b'))
 shutil.copyfile(A/'package.blood',capture/'package.blood')
 binding=ws/'binding';binding.mkdir();shutil.copyfile(H/'binding.blood',binding/'binding.blood')
 (binding/'package.blood').write_text('Package{name:"kaspa_trusted_provenance",src:".",caps:[],deps:[Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_tn10_trusted_inbound_framing"},Dep{name:"kaspa_pruning_trusted_data_transport"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_header_parser"}]}')
 text=obs_test(engine)
 if engine=='native':
  # Also run identical small-scope negative probes natively without a
  # second staged package/build. Rename only generated fixture helpers.
  small=obs_test('vm').replace('namespace kaspa.trustedprovenance\n','',1)
  for name in ('hx','fixture_point','proof_frames','fixture_frames','fixture_times','fixture_scope','fixture_digest','open_proof','observe'):
   small=re.sub(r'\b'+name+r'\b','small_'+name,small)
  text+='\n'+small.replace('actual receiver vm exact fixture','actual receiver native small exact fixture')
 (binding/'tests.blood').write_text(text)
 (ws/'consumer'/'actual_tests.blood').write_text(archive_test(root,engine));shutil.copyfile(H/'archive_binding.blood',ws/'consumer'/'archive_binding.blood')
 p=ws/'consumer'/'package.blood';s=p.read_text();p.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_trusted_provenance"},'))
 p=ws/'workspace.blood';s=p.read_text();p.write_text(s.replace('] }',',"proof","capture","binding"] }'))
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',required=True,type=Path);ap.add_argument('--blood',default='blood');ap.add_argument('--engine',choices=['native','vm','both'],default='both');a=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 pin(a.rust_root/'protocol/p2p/proto/p2p.proto','6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4')
 pin(a.rust_root/'protocol/p2p/proto/messages.proto','d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3')
 for engine in ('vm','native'):
  if a.engine not in ('both',engine):continue
  with tempfile.TemporaryDirectory(prefix='trusted-binding-')as t:
   t=Path(t);ws=t/'ws';ws.mkdir();stage(ws,a.rust_root,engine)
   for pkg in ('binding','consumer'):
    for cmd in (['check',pkg],['lint',pkg],['test',pkg,'--engine',engine,'--timeout','240']):
     subprocess.run([a.blood,'--db',str(t/'db'),*cmd],cwd=ws,env=env,check=True)
if __name__=='__main__':main()
