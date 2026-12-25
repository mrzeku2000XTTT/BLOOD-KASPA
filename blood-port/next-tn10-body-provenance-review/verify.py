#!/usr/bin/env python3
"""Actual original source body and ordered receiver provenance; no network."""
import argparse,ast,gzip,hashlib,importlib.util,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;A=P/'next-tn10-ibd-body-progression';B=P/'tn10-header-bundle-context'
def sha(x):return hashlib.sha256(x).digest()
def pin(p,x):b=p.read_bytes();assert sha(b).hex()==x,p;return b
def mod(p,x,name):
 pin(p,x);sp=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
hp=mod(P/'next-tn10-header-provenance-review/verify.py','d85681e815b99668531ba0158e0dd6dc3d19f5e6f8f43a441a457b5b509833d2','header_ref')
t=hp.t;le=t.le;blob=t.blob;rows=t.rows;hashes=t.hashes;fields=t.fields;one=t.one;fc=t.consumer.field;iv=t.consumer.integer
BY=hp.byid;ALL=hp.rows_all;PROOFS=hp.proofs;CP=bytes.fromhex('5fa41da9a95f4c9407e7abe0a308820764dfdc97045a25791f9b88371ba9f7f5')
V=json.loads(pin(A/'VECTORS.json','dbc5beb49f6d1dd0cec86be08d597ebe90be4ea196ebb2c4b337e1f6d9f072aa'))
vec_source=pin(A/'vectors.blood','324d1cdc27628557cefb1b430803be9c43be300a9138b39bcf86c507823cf1b8').decode()
VV={}
for line in vec_source.splitlines():
 z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\{(.*)\}',line)
 if z:
  v=bytes(ast.literal_eval(z[2]));assert sha(v).hex()==V['vectors'][z[1]]['sha256'];VV[z[1]]=v
bh=pin(P/'block-body-validation/generate.py','d94eb460790fb99d6c5b78bb0a158f273d04c62b00e7ebcb86492593b42974ea')
br=runpy.run_path(str(P/'block-body-validation/generate.py'),run_name='body_reference')
cv=pin(P/'peer-block-body-transport/verify_block.py','51e9bfa55ac37dc5f194f0b1ba1001366e4c3cfdbd534316b54414e50223ab3a')
codec=runpy.run_path(str(P/'peer-block-body-transport/verify_block.py'),run_name='body_codec')
gen=pin(P/'tn10-transaction-evidence/generate_vectors.py','1c60d0e3953e71a5e533a7f80547695b930b662fcf9b932a5d4de6f26ee53158')
fn=next(x for x in ast.parse(gen.decode()).body if isinstance(x,ast.FunctionDef) and x.name=='parse')
scope={'full':br['full']};exec(compile(ast.Module(body=[fn],type_ignores=[]),'source_parse','exec'),scope);parse=scope['parse']
def rpc_tx(t):
 outs=[]
 for x in t['outputs']:
  s=bytes.fromhex(x['scriptPublicKey']);outs.append(dict(amount=x['value'],scriptPublicKey=dict(version=int.from_bytes(s[:2],'little'),scriptPublicKey=s[2:].hex()),covenant=None))
 return dict(version=t['version'],inputs=t['inputs'],outputs=outs,lockTime=t['lockTime'],subnetworkId=t['subnetworkId'],gas=t['gas'],payload=t['payload'])
def src_data(hydrated,body23=None):
 body=pin(hydrated/'tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801')
 d=json.loads(body);source={r['row']:r for r in d['exact_bodies']}
 prior=json.loads(pin(hydrated/'tn10-transaction-evidence/source-receipt.json','c2b3ec3f8c4ff9859b320cc19c610d17fb1e5d5ac6795d50b709c58f16808dc8'))
 assert prior['source_projection_sha256']==sha(body).hex()
 old=json.loads(pin(P/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))
 src={}
 for i in (0,1,2,23):
  r=source[i];h=ALL[i]['header'];id=bytes.fromhex(r['id']);assert id.hex()==ALL[i]['id']
  canonical=hp.g.canonical(h)[0];assert hashlib.blake2b(canonical,key=b'BlockHash',digest_size=32).digest()==id
  tx=[(bytes.fromhex(p),bytes.fromhex(tid),bytes.fromhex(fh))for p,tid,fh in zip(r['preimages'],r['transaction_ids'],r['full_hashes'])]
  for raw,tid,fh in tx:
   txo=parse(raw);assert br['full'](txo)==raw and br['txid'](txo)==tid and hashlib.blake2b(raw,key=b'TransactionHash',digest_size=32).digest()==fh
  root=codec['merkle']([z[2]for z in tx]);assert root.hex()==h['hashMerkleRoot']
  if i<3:
   assert old[i]['hash']==id.hex() and old[i]['header_hex']==canonical.hex() and old[i]['tx_preimages']==r['preimages']
   ref=V['historical_bodies']['abc'[i]];assert ref['id']==id.hex() and ref['tx_ids']==r['transaction_ids']and ref['tx_full_hashes']==r['full_hashes']
  src[i]=dict(id=id,header=canonical,tx=tx,root=root)
 manifest=json.loads(pin(P/'tn10-public-capture24-adapter/fixture-manifest.json','124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'))
 actual_local=b'KBNBODY1'+le(len(src[23]['tx']),2)+b''.join(le(len(z[0]),4)+z[0]for z in src[23]['tx'])
 assert sha(actual_local).hex()==manifest['files']['body23.bin']['sha256']=='561e8136660f6d96f8e834f62962d0c2fc228a9a0e54a73588cae9fda35bb9f8'
 if body23 is not None:
  assert pin(body23,manifest['files']['body23.bin']['sha256'])==actual_local
  print('actual prior capture24 local body23.bin exact original canonical bytes',len(actual_local),flush=True)
 return src
def catalogue(src,idx):return sha(b'KBBDSRC1'+le(len(idx))+b''.join(blob(src[i]['id'])+blob(src[i]['header'])+le(len(src[i]['tx']))+b''.join(blob(p)+blob(t)+blob(h)for p,t,h in src[i]['tx'])for i in idx))
def official_target(root,src):
 protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc;schema=root/'protocol/p2p/proto'
 for f in ('p2p.proto','messages.proto'):pin(schema/f,V['upstream_sources']['protocol/p2p/proto/'+f])
 h=ALL[23]['header'];ht=hp.g.headertext(h)
 body=' '.join('transactions { '+codec['transaction_text'](rpc_tx(parse(p)),parse(p)['storageMass'])+' }'for p,_,_ in src[23]['tx'])
 def pack(n,text,sch):return subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.'+n,sch],input=text.encode())
 hdr=pack('BlockHeader',ht,'p2p.proto')
 assert t.header(hdr)['canonical']==src[23]['header']
 reqb=fc(58,fc(1,fc(1,src[23]['id'])))+iv(102,84)
 bodywire=pack('KaspadMessage','blockBody { '+body+' } response_id:84','messages.proto')
 reqf=fc(26,fc(1,fc(1,src[23]['id'])))+iv(102,85)
 fullwire=pack('KaspadMessage','ibdBlock { header { '+ht+' } '+body+' } response_id:85','messages.proto')
 return hdr,reqb,bodywire,reqf,fullwire
def tx_header_genesis():
 full=one(fields(VV['actual_full']),13);split=one(fields(VV['actual_body']),57);hf=one(fields(full),1);tx=fields(split)[1][0]
 assert fields(full)[2]==fields(split)[1] and hf==VV['genesis_header']
 d=fields(tx);assert not d.get(2) and not d.get(3)
 obj=dict(version=one(d,1,0),inputs=[],outputs=[],lockTime=one(d,4,0),subnetworkId=one(fields(one(d,5)),1).hex(),gas=one(d,6,0),payload=one(d,8,b'').hex())
 pre=codec['pre'](obj,0,0);fh=hashlib.blake2b(pre,key=b'TransactionHash',digest_size=32).digest();tid=hashlib.blake2b(pre,key=b'TransactionID',digest_size=32).digest()
 h=t.header(hf)
 # Merkle root from original canonical header, not the UTXO root field.
 root=t.hh(one(fields(hf),3));assert root==fh and h['canonical']==VV['genesis_canonical']
 return h,pre,tid,fh,root
def frame_enc(raw,bu,batches,header_wires,canonical_sizes,tx_sizes,start,finish):
 f=[];total=0
 for i,z in enumerate(raw):
  d=fields(z);k=next(x for x in d if x not in (101,102));inc=k not in (58,26);f.append((k,inc,start+i,z));total+=len(z)
 obs=[total,sum(map(len,header_wires)),sum(canonical_sizes)+sum(tx_sizes),len(tx_sizes),len(header_wires),len(raw)]
 data=le(11)+rows([start,finish])+rows(obs)+le(len(batches))
 for mode,route,ids,request_index in batches:data+=le(mode)+le(route)+hashes(ids)+le(len(ids))+le(request_index)
 data+=le(len(f))+b''.join(le(k)+bytes([inc])+le(time)+le(len(z))+blob(sha(z))for k,inc,time,z in f)
 return data,obs,f
def context(i,ids):
 # The existing VerifiedBundle's frontier contains unseen direct parents in
 # their first observation order; only positive observed direct paths.
 included=set(ids);frontier=[];past={}
 for j in ids:
  h=ALL[j];ps=h['header']['parents'][0]['parentHashes'];s={h['id']}
  for p in ps:
   if p in past:s|=past[p]
   else:
    assert p not in [ALL[k]['id']for k in ids if k>=j]
    s.add(p)
    if p not in frontier:frontier.append(p)
  past[h['id']]=s
 ps=ALL[i]['header']['parents'][0]['parentHashes'];known={ALL[j]['id']for j in ids}
 miss=[bytes.fromhex(x)for x in ps if x not in known];sp=None if miss else bytes.fromhex(max(ps,key=lambda x:(int(BY[x]['blueWork'],16),bytes.fromhex(x))))
 return sp,miss,[bytes.fromhex(x)for x in frontier if x in past[ALL[i]['id']]]
def role(src,i,ids,mode,route,index,wire):
 z=src[i];p=PROOFS[z['id'].hex()];sp,miss,front=context(i,ids)
 return blob(z['id'])+blob(sha(z['header']))+blob(sha(wire))+blob(z['root'])+le(mode)+le(route)+le(index)+blob(bytes.fromhex(p['pow']))+le(p['level'])+hashes([x[1]for x in z['tx']])+hashes([x[2]for x in z['tx']])+hashes([sha(x[0])for x in z['tx']])+(b'\0'if sp is None else b'\1'+blob(sp))+hashes(miss)+hashes(front)+bytes([mode!=2])
def receipt(src,ids,idx,raw,batches,hs,roles,start,finish):
 p=hp.source_pin([ALL[j]['id']for j in ids]);s=catalogue(src,idx);prior=len(ids)==24
 f,counts,records=frame_enc(raw,None,batches,hs,[len(src[i]['header'])for i in idx],[len(z[0])for i in idx for z in src[i]['tx']],start,finish)
 d=b'KBBPRV01'+blob(CP)+blob(bytes.fromhex('14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'))+blob(sha(hp.ARCH))+blob(p)+blob(s)+bytes([prior])
 if prior:d+=b''.join(blob(bytes.fromhex(h))for h in ('e6844dfda40ff27110565fcba3a71e0574275e93383a20053c71933c7266a7d6','df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e','124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47','561e8136660f6d96f8e834f62962d0c2fc228a9a0e54a73588cae9fda35bb9f8'))
 d+=f+le(len(roles))+b''.join(roles)
 return sha(d),p,s,counts,records
def oracle(root,rustc,tmp,src,genesis):
 # Actual original Merkle tree structure/padding via compiled pinned
 # source. Primitive branch hashes independently calculated and tabled.
 o=pin(root/'crypto/merkle/src/lib.rs','b426e604708756a1077c0bbfe24a5f3e985dec0d897335eee06de5f28ad6ae7c').decode()
 p=pin(root/'consensus/src/processes/ghostdag/protocol.rs','dbfd1297d2f10daa35b200ad1fe579acd7b9ecb93498f0e422c1dd0ac4e6a16a').decode()
 r=pin(root/'consensus/src/processes/ghostdag/ordering.rs','8b6716afbaddd2becd1910e8d80108747daaa97970669cb50c22ff0fca0dc47f').decode()
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 z=(H/'oracle.template.rs').read_text().replace('/*MERKLE*/',sec(o,'pub fn calc_merkle_root(','#[cfg(test)]')).replace('/*SORTABLE*/',sec(r,'#[derive(','impl<T: GhostdagStoreReader').replace(', Serialize, Deserialize','')).replace('/*SELECT*/',sec(p,'    pub fn find_selected_parent(','    /// Runs the GHOSTDAG protocol'))
 f=tmp/'oracle.rs';f.write_text(z);exe=tmp/'oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 table={};cases=[];expect=[]
 def rootcase(leaves):
  x=list(leaves);cases.append('M '+' '.join(h.hex()for h in x))
  while len(x)>1:
   if len(x)%2:x.append(bytes(32))
   y=[]
   for a,b in zip(x[::2],x[1::2]):
    h=hashlib.blake2b(a+b,key=b'MerkleBranchHash',digest_size=32).digest();table[(a,b)]=h;y.append(h)
   x=y
  expect.append(x[0].hex()if x else bytes(32).hex())
 for i in (0,1,2,23):rootcase([z[2]for z in src[i]['tx']]);assert expect[-1]==src[i]['root'].hex()
 rootcase([genesis[3]]);assert expect[-1]==genesis[4].hex()
 altered=[z[2]for z in src[0]['tx']];altered[0],altered[1]=altered[1],altered[0];rootcase(altered);assert expect[-1]!=src[0]['root'].hex()
 for i in (2,23):
  ps=ALL[i]['header']['parents'][0]['parentHashes'];cases.append('P '+' '.join(x+int(BY[x]['blueWork'],16).to_bytes(24,'big').hex()for x in ps))
  expect.append(max(ps,key=lambda x:(int(BY[x]['blueWork'],16),bytes.fromhex(x))))
 data=str(len(table))+'\n'+'\n'.join(a.hex()+' '+b.hex()+' '+h.hex()for (a,b),h in table.items())+'\n'+'\n'.join(cases)+'\n'
 out=subprocess.run([exe],input=data,text=True,capture_output=True,check=True).stdout.splitlines();assert out==expect
 print('compiled pinned Rust Merkle fold five original roots + wrong order; actual two known selected parents; independent branch table',len(table),flush=True)
def test_text(engine,src,root):
 hd,reqb,bw,reqf,fw=official_target(root,src)
 ids=list(range(24))if engine=='native'else [2];idx=[0,1,2,23]if engine=='native'else [2]
 hs=[VV['header_a'],VV['header_b'],VV['header_c'],hd]if engine=='native'else [VV['header_c']]
 raw=[VV['req_batch81'],VV['body_a81'],VV['body_b81'],VV['body_c81'],reqb,bw]if engine=='native'else [VV['req_single_c'],VV['body_c81']]
 bs=[(0,81,[src[i]['id']for i in idx[:3]],0),(0,84,[src[23]['id']],4)]if engine=='native'else [(0,81,[src[2]['id']],0)]
 proles=[role(src,i,ids,0,81 if j<3 else 84,j+1 if j<3 else 5,hs[j])for j,i in enumerate(idx)]
 digest,p,s,counts,frames=receipt(src,ids,idx,raw,bs,hs,proles,0,len(raw))
 print(engine,'actual fixed-PoW source rows',len(ids),'original body rows',idx,'tx count',counts[3],'binding',digest.hex(),'body catalogue',s.hex(),flush=True)
 lit=lambda b:'hx(b"'+b.hex()+'")';vec=lambda b:'['+','.join(lit(x)for x in b)+']'
 inp=hp.archive_input([ALL[i]['id']for i in ids])
 text=['namespace kaspa.bodyprovenance',f'fn inputs()->Vec<kaspa.tn10_bundle.Input>{{{inp}}}',f'fn source_pin()->Vec<u8>{{{lit(p)}}}',f'fn body_pin()->Vec<u8>{{{lit(s)}}}',f'fn expected()->Vec<u8>{{{lit(digest)}}}',
 'fn source_rows()->Vec<SourceBody>{[']
 for i in idx:
  r=src[i];text.append('SourceBody{id:'+lit(r['id'])+',header:'+lit(r['header'])+',txs:['+','.join('SourceTx{canonical:'+lit(a)+',id:'+lit(b)+',full:'+lit(c)+'}'for a,b,c in r['tx'])+']},')
 text += [']}',
 f'fn header_wires()->Vec<Vec<u8>>{{{vec(hs)}}}',f'fn raw_records()->Vec<Vec<u8>>{{{vec(raw)}}}',
 'fn capture()->Option<kaspa.bodycapture.Observation>{','let raw=raw_records();let h=header_wires()']
 if engine=='native':
  text += ['let .Ok(c)=kaspa.bodycapture.start(11,.OrdinaryBodies,[h[0].clone(),h[1].clone(),h[2].clone()],raw[0],0)else{return .None}',
  'for i in 1..4{if kaspa.bodycapture.receive(mut c,raw[i],i)is .Err(_){return .None}}',
  'if kaspa.bodycapture.next_batch(mut c,.OrdinaryBodies,[h[3].clone()],raw[4],4)is .Err(_){return .None}',
  'if kaspa.bodycapture.receive(mut c,raw[5],5)is .Err(_){return .None}']
 else:text += ['let .Ok(c)=kaspa.bodycapture.start(11,.OrdinaryBodies,h,raw[0],0)else{return .None}','if kaspa.bodycapture.receive(mut c,raw[1],1)is .Err(_){return .None}']
 text += [f'match kaspa.bodycapture.finish(mut c,{len(raw)}){{.Ok(o)=>.Some(o),.Err(_)=>.None}}','}',
  'test "original canonical body provenance and every ordered transaction hash and ID" {','let input=inputs()',
  f'let .Ok(b)=kaspa.tn10_bundle.open_bundle(input,source_pin(),{max(int(ALL[i]["header"]["timestamp"])for i in ids)+132000})else{{assert false;return}}',
  'let .Ok(s)=open_body_source(source_rows(),body_pin())else{assert false;return}','let .Some(o)=capture()else{assert false;return}',
  'let .Ok(r)=review(b,input,s,o,expected())else{assert false;return}','let v=summary(r)',
  f'assert v.digest==expected()&&v.all_original_transactions=={counts[3]}&&v.roles.len()=={len(idx)}&&v.prior_generation_bound=={str(engine=="native").lower()}',
  'assert v.reconstructed_wire_only&&!v.current_import_allowed&&!v.authenticated_parent_status&&!v.full_consensus_validated','assert current_authority(r)is .Err(.CurrentScope)']
 for j,i in enumerate(idx):
  rr=src[i];sp,miss,front=context(i,ids)
  text.append(f'assert v.roles[{j}].id=={lit(rr["id"])}&&v.roles[{j}].txids=={vec([z[1]for z in rr["tx"]])}&&v.roles[{j}].full_hashes=={vec([z[2]for z in rr["tx"]])}&&v.roles[{j}].split_has_no_embedded_id')
  text.append(f'assert v.roles[{j}].conditional_selected=='+('.None'if sp is None else f'.Some({lit(sp)})')+f'&&v.roles[{j}].missing_parent_headers=={vec(miss)}')
 for i,(f,inc,time,z)in enumerate(frames):text.append(f'assert v.frames[{i}].digest=={lit(sha(z))}&&v.frames[{i}].field=={f}&&v.frames[{i}].time=={time}')
 text += ['assert review(b,input,s,o,Vec.filled(32,0u8))is .Err(.Binding)','}']
 if engine=='native':
  # Separate exact full target request and embedded original header, no
  # split-root ambiguity. Catalog still pins full 4 archive rows.
  rf=[reqf,fw];ff,cc,recs=frame_enc(rf,None,[(2,85,[src[23]['id']],0)],[hd],[len(src[23]['header'])],[len(src[23]['tx'][0][0])],10,12)
  # digest using same 24 source + full catalogue and one requested target
  dd=b'KBBPRV01'+blob(CP)+blob(bytes.fromhex('14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'))+blob(sha(hp.ARCH))+blob(p)+blob(s)+b'\1'
  dd+=b''.join(blob(bytes.fromhex(h))for h in ('e6844dfda40ff27110565fcba3a71e0574275e93383a20053c71933c7266a7d6','df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e','124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47','561e8136660f6d96f8e834f62962d0c2fc228a9a0e54a73588cae9fda35bb9f8'))+ff+le(1)+role(src,23,ids,2,85,1,hd);dd=sha(dd)
  print('native full original target23 embedded header binding',dd.hex(),flush=True)
  alt=VV['header_alt'];ar=fc(58,fc(1,fc(1,VV['alt'])))+iv(102,82);ab=fc(57,one(fields(VV['body_a81']),57))+iv(101,82)
  text+=['test "exact full target embedded identity and same-root split/full controls" {','let i=inputs()',f'let .Ok(b)=kaspa.tn10_bundle.open_bundle(i,source_pin(),{max(int(ALL[x]["header"]["timestamp"])for x in ids)+132000})else{{assert false;return}}','let .Ok(s)=open_body_source(source_rows(),body_pin())else{assert false;return}',
   f'let .Ok(c)=kaspa.bodycapture.start(11,.FullBlockDiagnostic,[{lit(hd)}],{lit(reqf)},10)else{{assert false;return}}',
   f'assert kaspa.bodycapture.receive(mut c,{lit(fw)},11)is .Ok(.BatchComplete)','let .Ok(o)=kaspa.bodycapture.finish(mut c,12)else{assert false;return}',
   f'let .Ok(r)=review(b,i,s,o,{lit(dd)})else{{assert false;return}};assert !summary(r).roles[0].split_has_no_embedded_id',
   # Same-root split ambiguity across different routes is allowed by
   # prior raw receiver; this stronger source review refuses it.
   f'let .Ok(c2)=kaspa.bodycapture.start(11,.OrdinaryBodies,[{lit(VV["header_a"])}],{lit(VV["req_single_a"])},0)else{{assert false;return}}',
   f'assert kaspa.bodycapture.receive(mut c2,{lit(VV["body_a81"])},1)is .Ok(.BatchComplete)',
   f'assert kaspa.bodycapture.next_batch(mut c2,.OrdinaryBodies,[{lit(alt)}],{lit(ar)},2)is .Ok(())',
   f'assert kaspa.bodycapture.receive(mut c2,{lit(ab)},3)is .Ok(.BatchComplete)',
   'let .Ok(o2)=kaspa.bodycapture.finish(mut c2,4)else{assert false;return}','assert review(b,i,s,o2,expected())is .Err(.RootAmbiguous)',
   f'let .Ok(c3)=kaspa.bodycapture.start(11,.FullBlockDiagnostic,[{lit(alt)}],{lit(VV["req_full_alt83"])},0)else{{assert false;return}}',
   f'assert kaspa.bodycapture.receive(mut c3,{lit(VV["full_alt83"])},1)is .Ok(.BatchComplete)','let .Ok(o3)=kaspa.bodycapture.finish(mut c3,2)else{assert false;return}',
   'assert review(b,i,s,o3,expected())is .Err(.Source)','}']
 # Actual prior separately recorded genesis raw frames, independently
 # calculate exact canonical configured coinbase and both transcript pins.
 h,pre,tid,fh,root=tx_header_genesis()
 fa,_,_=frame_enc([VV['genesis_full_request'],VV['actual_full']],None,[(2,23,[h['id']],0)],[VV['genesis_header']],[len(h['canonical'])],[len(pre)],0,2)
 fb,_,_=frame_enc([VV['genesis_body_request'],VV['actual_body']],None,[(0,24,[h['id']],0)],[VV['genesis_header']],[len(h['canonical'])],[len(pre)],0,2)
 gd=sha(b'KBBPGE01'+blob(CP)+blob(bytes.fromhex('6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70'))+blob(h['id'])+blob(sha(h['canonical']))+blob(root)+blob(tid)+blob(fh)+blob(sha(pre))+fa+fb)
 print(engine,'actual prior configured genesis full/split binding',gd.hex(),'transaction ID',tid.hex(),flush=True)
 text+=['test "actual prior configured genesis full and split exact raw captures" {',
 f'let .Ok(a)=kaspa.bodycapture.start(11,.FullBlockDiagnostic,[{lit(VV["genesis_header"])}],{lit(VV["genesis_full_request"])},0)else{{assert false;return}}',
 f'assert kaspa.bodycapture.receive(mut a,{lit(VV["actual_full"])},1)is .Ok(.BatchComplete)','let .Ok(f)=kaspa.bodycapture.finish(mut a,2)else{assert false;return}',
 f'let .Ok(b)=kaspa.bodycapture.start(11,.OrdinaryBodies,[{lit(VV["genesis_header"])}],{lit(VV["genesis_body_request"])},0)else{{assert false;return}}',
 f'assert kaspa.bodycapture.receive(mut b,{lit(VV["actual_body"])},1)is .Ok(.BatchComplete)','let .Ok(o)=kaspa.bodycapture.finish(mut b,2)else{assert false;return}',
 f'let .Ok(r)=review_genesis(f,o,{lit(gd)})else{{assert false;return}}',
 f'let s=genesis_summary(r);assert s.digest=={lit(gd)}&&s.txid=={lit(tid)}&&s.full_hash=={lit(fh)}&&s.canonical_pin=={lit(sha(pre))}&&s.actual_prior_raw_responses&&s.split_no_embedded_id&&!s.current_import_allowed',
 'assert genesis_current_authority(r)is .Err(.CurrentScope)','}']
 return '\n'.join(text)+'\n'
def stage(ws,src,root,engine):
 # Existing prior body decoder/transport closure, exact files pinned in
 # its native verification source ledger. No node or native network.
 receipt=json.loads(pin(A/'VERIFICATION.json','eaffb5d096c1cdc87e803ea71d8c3d214d06f3297aa42358ab3205e5b199db2c'))
 ledger=receipt['staged_sources'];names=set()
 for rel,dig in ledger.items():
  if rel.startswith('adapter/'):continue
  p=P/rel;out=ws/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(pin(p,dig));names.add(str(Path(rel).parent))
 cap=ws/'capture';cap.mkdir();(cap/'capture.blood').write_bytes(pin(A/'capture.blood',CP.hex()));shutil.copyfile(A/'package.blood',cap/'package.blood')
 pkg=ws/'bundle';pkg.mkdir()
 for f in ('bundle.blood','candidate.blood','check.blood','daa.blood','isolation.blood','pow.blood','target.blood','tn10_isolation.blood','work.blood'):
  srcfile=B/f;data=srcfile.read_bytes()
  if f in hp.PINS['copies']:assert sha(data).hex()==hp.PINS['copies'][f]['sha256']
  (pkg/f).write_bytes(data)
 (pkg/'package.blood').write_text('Package{name:"kaspa_tn10_header_bundle_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}')
 order=ws/'order';order.mkdir();(order/'order.blood').write_bytes(pin(P/'selected-parent-order/order.blood','b4277d7dea5fe20fc1fb265e01742bdb5acfa4d45736387e36d27d363623846a'));(order/'package.blood').write_text('Package{name:"kaspa_selected_parent_order",src:".",caps:[]}')
 review=ws/'review';review.mkdir();shutil.copyfile(H/'review.blood',review/'review.blood')
 (review/'package.blood').write_text('Package{name:"kaspa_body_provenance",src:".",caps:[],deps:[Dep{name:"kaspa_tn10_ibd_body_progression"},Dep{name:"kaspa_tn10_header_bundle_context"},Dep{name:"kaspa_selected_parent_order"},Dep{name:"kaspa_peer_block_body_transport"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_header_parser"}]}')
 (review/'tests.blood').write_text(test_text(engine,src,root))
 (ws/'workspace.blood').write_text('Workspace{members:'+json.dumps(sorted(names)+['capture','bundle','order','review'])+'}')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',required=True,type=Path);ap.add_argument('--hydrated',required=True,type=Path,help='earlier exact hydrated blood-port directory');ap.add_argument('--body23',type=Path,help='optional actual prior preserved body23.bin');ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');ap.add_argument('--engine',choices=['vm','native','both'],default='both');a=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 src=src_data(a.hydrated,a.body23)
 with tempfile.TemporaryDirectory(prefix='body-prov-')as d:
  tmp=Path(d);oracle(a.rust_root,a.rustc,tmp,src,tx_header_genesis())
  for e in ('vm','native'):
   if a.engine not in ('both',e):continue
   ws=tmp/e;ws.mkdir();stage(ws,src,a.rust_root,e)
   for op in (['check','review'],['lint','review'],['test','review','--engine',e,'--timeout','240']):
    subprocess.run([a.blood,'--db',str(tmp/(e+'-db')),*op],cwd=ws,env=env,check=True)
   shutil.rmtree(ws);shutil.rmtree(tmp/(e+'-db'))
if __name__=='__main__':main()
