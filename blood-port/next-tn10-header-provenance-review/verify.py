#!/usr/bin/env python3
"""Pinned archived raw and prior official genesis provenance tests."""
import argparse,ast,gzip,hashlib,importlib.util,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
R=P/'next-tn10-ibd-header-regression';B=P/'tn10-header-bundle-context';T=P/'next-tn10-trusted-transcript-binding'
def sha(x):return hashlib.sha256(x).digest()
def pin(p,x):b=p.read_bytes();assert sha(b).hex()==x,p;return b
def mod(p,x,name):
 pin(p,x);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
t=mod(T/'verify.py','081d2090a14c77ca0b14bad9bfd7add1d3ea9fa306294b23946a357dcb15155d','binding_verify')
g=mod(R/'generate.py','194d0ab16da1143f80b62a3dd13399e795144e1dc030e5f0be1140ccbd164472','original_reg')
stage_reg=mod(R/'stage.py','34b16f9a7618f728c60319d210ab1285ada52cabcf605f7c8a4a321d03e21d2b','header_stage')
ARCH=pin(B/'public-header-bundle.json.gz','6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac')
PINS=json.loads(pin(B/'source-receipt.json','f05fe16a039f20568d129dd8cc7f7f94f45c9aac307035035200a92893bdec1e'))
pin(B/'bundle.blood','ad3934753260c364b39110e865909a82cde6914390e3bf393d538360e62b58cf')
pin(B/'tn10_isolation.blood','d982f5d09fc8fac566da62d232037745601735d0f77995b08729945af5331a63')
rows_all=json.loads(gzip.decompress(ARCH))['rows'];byid={r['id']:r['header']for r in rows_all}
proofs={x['hash']:x for x in PINS['fixtures']['actual_full']['proofs']}
receipt=json.loads(pin(R/'fixture-receipt.json','8b960ba8068372f8025785c2ecd5e8bf21a506b23d09278b8a11c2bf85093b93'))
chain=[r['id']for r in receipt['chain']];CP=bytes.fromhex('c16c92427456ffa402df16979c7903f4cba07f29e488170a935941d6b3753c3e')
fields=t.fields;one=t.one;le=t.le;blob=t.blob;rows=t.rows;hashes=t.hashes;lit=t.lit;vec=t.vec;fc=t.consumer.field;iv=t.consumer.integer
def fixtures():
 a=pin(R/'fixture.blood','606e93f6382849fbf9f43428c909a505939c08a205ee41762b9f7beda61b0a65').decode();out={}
 for line in a.splitlines():
  m=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\{(.*)\}',line)
  if m:
   v=bytes(ast.literal_eval(m[2]));assert sha(v).hex()==receipt['vectors'][m[1]]['sha256'];out[m[1]]=v
 return out
def source_pin(ids):
 return sha(b'KBTN1001'+le(len(ids))+b''.join(bytes.fromhex(i)+blob(g.canonical(byid[i])[0])for i in ids))
def req(lo,hi,route):
 return fc(45,fc(1,fc(1,bytes.fromhex(lo)))+fc(2,fc(1,bytes.fromhex(hi))))+iv(102,route)
def fr_bytes(raw,mode,start,finish,ranges,anti):
 hs=[];records=[]
 for i,b in enumerate(raw):
  z=fields(b);field=next(k for k in z if k not in [101,102]);inc=field not in (45,42,55)
  if field==41:hs.extend(t.header(x)for x in fields(one(z,41))[1])
  records.append((inc,start+i,field,b))
 sizes=[sum(map(len,raw)),sum(len(h['canonical'])for h in hs),len(hs),len(raw)]
 out=le(11)+bytes([mode])+rows([start,finish])+rows(sizes)+le(len(ranges))
 for low,high,route,nh,ch,ack in ranges:out+=blob(bytes.fromhex(low))+blob(bytes.fromhex(high))+le(route)+le(nh)+le(ch)+le(ack)
 if anti:low,high,route,count=anti;out+=b'\1'+blob(bytes.fromhex(low))+blob(bytes.fromhex(high))+le(route)+le(count)
 else:out+=b'\0'
 out+=le(len(records))+b''.join(bytes([inc])+le(ms)+le(f)+le(len(b))+blob(sha(b))for inc,ms,f,b in records)
 return out,hs,records
def sbytes(id,parent,frontier):
 h=byid[id];p=proofs[id];return blob(bytes.fromhex(id))+blob(bytes.fromhex(parent))+blob(sha(g.canonical(h)[0]))+blob(bytes.fromhex(p['pow']))+le(p['level'])+le(h['daaScore'])+le(h['blueScore'])+blob(int(h['blueWork'],16).to_bytes(24,'big'))+hashes([bytes.fromhex(x)for x in frontier])
# Actual header isolation/context method source bodies, no synthetic
# complete historical window or actual pruning-point authority invented.
def compile_reference(root,rustc,tmp,ids):
 pre=pin(root/'consensus/src/pipeline/header_processor/pre_pow_validation.rs','eb7fff5ab623244161ccb68ef9b4e3c67d6900c7dc2607e39e39ea667ffc3c04').decode()
 post=pin(root/'consensus/src/pipeline/header_processor/post_pow_validation.rs','0858b59dd43b1435ee548ee5af97320fca6b8c70b9bde51b9cef49d5b016e970').decode()
 def sec(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
 s=(H/'oracle.template.rs').read_text().replace('/*BLUE*/',sec(post,'    fn check_blue_score(','    pub fn check_indirect_parents(')).replace('/*MEDIAN*/',sec(post,'    pub fn check_median_timestamp(','    pub fn check_mergeset_size_limit(')).replace('/*PRE*/',sec(pre,'    fn check_pruning_violation(','\n}\n'))
 p=tmp/'oracle.rs';p.write_text(s);exe=tmp/'oracle'
 subprocess.run([rustc,'--edition=2024','-A','warnings',p,'-o',exe],check=True)
 lines=[]
 for a,c in zip(ids,ids[1:]):
  if c==chain[12]:a=chain[10]
  pa=byid[a];child=byid[c];assert child['parents'][0]['parentHashes']==[a]
  vals=[int(pa['blueScore']),int(pa['blueWork'],16),t.consumer.own(pa['bits']),int(child['blueScore']),int(child['blueWork'],16),int(child['timestamp']),int(child['daaScore']),child['bits']]
  assert all(x<2**64 for x in vals) and int(child['daaScore'])==int(pa['daaScore'])+1
  lines.append(' '.join(map(str,[a,c,*vals])))
 out=subprocess.run([exe],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True).stdout.splitlines()
 assert out==['conditional-score-work-ancestry-pass|missing-daa-pmt-refused|score-work-prune-negatives-refused']*len(lines)
 print('compiled pinned Rust context rules',len(lines),'actual one-parent edges, conditional score/work and anchor ancestry; unavailable DAA+PMT and altered score/work/prune rejected',flush=True)
def archive_input(ids):
 return '['+','.join('kaspa.tn10_bundle.Input{id:'+lit(bytes.fromhex(x))+',preimage:'+lit(g.canonical(byid[x])[0])+'}'for x in ids)+']'
def archive_test(engine,root,rustc,tmp):
 v=fixtures();ids=chain[:13]if engine=='native'else chain[:2];sp=source_pin(ids)
 low=ids[0];high=ids[11]if engine=='native'else ids[1];mode=1;start=1
 if engine=='native':
  raw=[v['request_first77'],v['chunk_first77'],v['ack'],v['done77'],v['request_second0'],v['chunk_second0'],v['ack'],v['done0'],v['request_third77'],v['chunk_third77'],v['ack'],v['done77'],v['anti0'],v['chunk_sibling0'],v['done0']]
  ranges=[(low,ids[3],77,3,1,1),(ids[3],ids[7],0,4,1,1),(ids[7],ids[11],77,4,1,1)];anti=(high,ids[12],0,1)
 else:
  child=fields(one(fields(v['chunk_first77']),41))[1][0]
  raw=[req(low,high,77),fc(41,fc(1,child))+iv(101,77),v['ack'],v['done77']];ranges=[(low,high,77,1,1,1)];anti=None
 finish=start+len(raw);f,hs,recs=fr_bytes(raw,mode,start,finish,ranges,anti)
 frontier=byid[low]['parents'][0]['parentHashes']
 step_ids=ids[1:12]if anti else ids[1:]
 assert [h['id'].hex() for h in hs]==step_ids+([ids[12]]if anti else [])
 steps=b''.join(sbytes(x,ids[i],frontier)for i,x in enumerate(step_ids))
 sibling=b'\1'+sbytes(ids[12],ids[10],frontier)if anti else b'\0'
 digest=sha(b'KBHPAR01'+blob(CP)+blob(sha(ARCH))+blob(sp)+blob(bytes.fromhex(low))+blob(sha(g.canonical(byid[low])[0]))+f+le(len(step_ids))+steps+sibling)
 compile_reference(root,rustc,tmp,ids)
 print(engine,'archive actual PoW rows',len(ids),'range steps',len(step_ids),'raw records',len(raw),'source',sp.hex(),'binding',digest.hex(),flush=True)
 code=['namespace kaspa.headerprovenance','fn ux(s:[u8])->Vec<u8>{let o:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let b=s[2*j+1];o.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move o}']
 q=lambda x:'ux(b"'+x.hex()+'")'
 def qa(items):return '['+','.join(q(x)for x in items)+']'
 def ai(ids):return archive_input(ids).replace('hx(', 'ux(')
 code += [f'fn historical_inputs()->Vec<kaspa.tn10_bundle.Input>{{{ai(ids)}}}',f'fn source()->Vec<u8>{{{q(sp)}}}',f'fn history_raw()->Vec<Vec<u8>>{{{qa(raw)}}}',f'fn archive_digest()->Vec<u8>{{{q(digest)}}}']
 # Exact receiver operations, using previously known range/antipast modes
 # and endpoint order. The read-only provenance layer receives opaque result.
 code += ['fn observation(raw:Vec<Vec<u8>>)->Option<kaspa.headercapture.Observation>{',
 f'let .Ok(c)=kaspa.headercapture.start(11,.PostTrustedCandidate,{q(bytes.fromhex(low))},{q(bytes.fromhex(ranges[0][1]))},raw[0],1)else{{return .None}}']
 if anti:
  for i,x in enumerate(raw[1:],1):
   if i in (4,8):code.append(f'if kaspa.headercapture.continue_range(mut c,{q(bytes.fromhex(ranges[i//4][1]))},raw[{i}],{i+1})is .Err(_){{return .None}}')
   elif i==12:code.append(f'if kaspa.headercapture.begin_antipast(mut c,{q(bytes.fromhex(anti[1]))},raw[{i}],{i+1})is .Err(_){{return .None}}')
   elif i in (2,6,10):code.append(f'if kaspa.headercapture.ack(mut c,raw[{i}],{i+1})is .Err(_){{return .None}}')
   else:code.append(f'if kaspa.headercapture.receive(mut c,raw[{i}],{i+1})is .Err(_){{return .None}}')
 else:code += ['if kaspa.headercapture.receive(mut c,raw[1],2)is .Err(_){return .None}','if kaspa.headercapture.ack(mut c,raw[2],3)is .Err(_){return .None}','if kaspa.headercapture.receive(mut c,raw[3],4)is .Err(_){return .None}']
 code += [f'match kaspa.headercapture.finish(mut c,{finish}){{.Ok(o)=>.Some(o),.Err(_)=>.None}}','}']
 clock=max(int(byid[x]['timestamp'])for x in ids)+132000
 code += ['test "actual historical source fixed PoW selected chain and raw reconstructed transcript" {','let inputs=historical_inputs()',
 f'let .Ok(b)=kaspa.tn10_bundle.open_bundle(inputs,source(),{clock})else{{assert false;return}}',
 'let .Some(o)=observation(history_raw())else{assert false;return}','let .Ok(r)=review_archive(b,inputs[0],o,source(),archive_digest())else{assert false;return}','let v=archive_summary(r)',
 f'assert v.digest==archive_digest()&&v.steps.len()=={len(step_ids)}&&v.canonical_pow_rows=={len(ids)}&&v.frames.len()=={len(raw)}',
 'assert v.reconstructed_wire_only&&v.missing_complete_daa&&v.missing_complete_median&&v.missing_authenticated_processing_pruning&&!v.current_import_allowed',
 'assert archive_current_authority(r)is .Err(.CurrentScope)']
 for i,x in enumerate(step_ids):code.append(f'assert v.steps[{i}].id=={q(bytes.fromhex(x))}&&v.steps[{i}].parent=={q(bytes.fromhex(ids[i]))}&&v.steps[{i}].pow_le=={q(bytes.fromhex(proofs[x]["pow"]))}')
 for i,(inc,ms,fi,r)in enumerate(recs):code.append(f'assert v.frames[{i}].digest=={q(sha(r))}&&v.frames[{i}].monotonic_ms=={ms}&&v.frames[{i}].incoming=={str(inc).lower()}')
 if anti:code.append(f'let .Some(s)=v.optional_sibling else{{assert false;return}};assert s.id=={q(bytes.fromhex(ids[12]))}&&s.parent=={q(bytes.fromhex(ids[10]))}')
 code += ['}','test "historical provenance substituted transcript pin refuses" {','let inputs=historical_inputs()',f'let .Ok(b)=kaspa.tn10_bundle.open_bundle(inputs,source(),{clock})else{{assert false;return}}','let .Some(o)=observation(history_raw())else{assert false;return}','assert review_archive(b,inputs[0],o,source(),Vec.filled(32,0u8))is .Err(.Binding)','}']
 if anti:
  first=fields(one(fields(v['chunk_first77']),41))[1];assert len(first)==3
  reordered=fc(41,b''.join(fc(1,z)for z in [first[1],first[0],first[2]]))+iv(101,77)
  code += ['test "structurally complete reordered actual first chunk cannot prove selected chain" {','let inputs=historical_inputs()',f'let .Ok(b)=kaspa.tn10_bundle.open_bundle(inputs,source(),{clock})else{{assert false;return}}',f'let raw=history_raw();raw[1]={q(reordered)}','let .Some(o)=observation(raw)else{assert false;return}','assert review_archive(b,inputs[0],o,source(),archive_digest())is .Err(.Chain)','}']
 return '\n'.join(code)+'\n'
def current_test():
 nr=json.loads(pin(P/'next-tn10-native-trusted-progression/verified-reference.json','80fae76c44a0631889dfa2a3ccb434f24c69d533860ff17742e6e85a392bd670'))['nativeReceipt']
 rr=json.loads(pin(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json','f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'))
 prior=json.loads(pin(P/'peer-sync-checkpoint/fixtures/genesis-capture.json','6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70'))
 frames=[bytes.fromhex(x['wire_hex'])for x in rr['frames']if x['field']in(64,65)];assert len(frames)==252
 for x in rr['frames']:assert sha(bytes.fromhex(x['wire_hex'])).hex()==x['wire_sha256']
 h=t.header(fields(one(fields(frames[0]),64))[1][0]);pid=t.proof_identity(h);assert h['id'].hex()==nr['localPruningPoint']
 loc=bytes.fromhex(next(x['wire_hex']for x in prior['frames']if x['field']==54));done=bytes.fromhex(next(x['wire_hex']for x in prior['frames']if x['field']==43))
 raw=[fixtures()['request_genesis0'],done];f,hs,recs=fr_bytes(raw,0,5,7,[(h['id'].hex(),h['id'].hex(),0,0,0,0)],None)
 ids=[r['id']for r in rows_all[:24]];p=source_pin(ids);assert p.hex()==nr['sourcePin'];target=ids[-1];assert target==nr['target'];sp=byid[target]['parents'][0]['parentHashes'][0]
 vals=[bytes.fromhex(nr[k])for k in ('sourcePin','generation','candidateReviewPin','lifecycleDigest','target','declaredPruningPoint','localPruningPoint')]
 gp=bytes.fromhex('80fae76c44a0631889dfa2a3ccb434f24c69d533860ff17742e6e85a392bd670')
 digest=sha(b'KBHPGE01'+blob(CP)+blob(gp)+b''.join(map(blob,vals))+blob(bytes.fromhex('f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'))+blob(bytes.fromhex('6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70'))+blob(pid)+blob(sha(bytes([170,3,0])))+blob(sha(loc))+blob(sha(g.canonical(byid[target])[0]))+blob(bytes.fromhex(sp))+blob(bytes.fromhex(proofs[target]['pow']))+f)
 print('native prior actual genesis proof+locator empty header observation/current 24 rows target',target,'proof',pid.hex(),'binding',digest.hex(),flush=True)
 q=lambda x:'ux(b"'+x.hex()+'")';qa=lambda xs:'['+','.join(q(x)for x in xs)+']'
 return '\n'.join([f'fn current_inputs()->Vec<kaspa.tn10_bundle.Input>{{{archive_input(ids).replace("hx(","ux(")}}}',f'fn proof_frames()->Vec<Vec<u8>>{{{qa(frames)}}}',
 '''fn open_proof()->Option<kaspa.pruningwire.ProofReview>{
 let .Ok(q)=kaspa.pruningwire.start_proof(11,71,historical_prior().local_point,0)else{return .None}
 let s=q.state;let f=proof_frames()
 for i in 0..f.len(){let .Some(m)=kaspa.peerstream.decode_envelope(f[i],2097152)else{return .None};if kaspa.pruningwire.receive_proof(mut s,m,i+1)is .Err(_){return .None}}
 kaspa.pruningwire.proof_review(s)
}''',
 'test "prior actual official genesis proof locator empty Done bound exact archived current 24-row candidate" {','let input=current_inputs();let p=historical_prior()',
 f'let .Ok(b)=kaspa.tn10_bundle.open_bundle(input,p.source_pin,{max(int(byid[i]["timestamp"])for i in ids)+132000})else{{assert false;return}}',
 'let .Some(proof)=open_proof()else{assert false;return}',
 f'let .Ok(c)=kaspa.headercapture.start(11,.Ordinary,p.local_point,p.local_point,{q(raw[0])},5)else{{assert false;return}}',
 f'assert kaspa.headercapture.receive(mut c,{q(done)},6)is .Ok(.RangeDone)',
 'let .Ok(o)=kaspa.headercapture.finish(mut c,7)else{assert false;return}',
 f'let .Ok(r)=review_prior_genesis(b,input[23],p,proof,[170,3,0],{q(loc)},o,{q(digest)})else{{assert false;return}}',
 f'let v=current_summary(r);assert v.digest=={q(digest)}&&v.proof_id=={q(pid)}&&v.conditional_parent=={q(bytes.fromhex(sp))}&&v.candidate_pow_le=={q(bytes.fromhex(proofs[target]["pow"]))}',
 'assert v.no_current_proof&&v.no_authenticated_parent_status&&v.candidate_declared_target_passed&&!v.current_import_allowed',
 'assert current_authority(r)is .Err(.CurrentScope)',
 f'let bad=p.clone();bad.generation=Vec.filled(32,0u8);assert review_prior_genesis(b,input[23],bad,proof,[170,3,0],{q(loc)},o,{q(digest)})is .Err(.Source)',
 f'assert review_prior_genesis(b,input[23],p,proof,[170,3,0],[0],o,{q(digest)})is .Err(.Locator)','}'])+'\n'
def stage(ws,engine,root,rustc,tmp):
 stage_reg.run(ws,CP.hex())
 shutil.rmtree(ws/'regression')
 pkg=ws/'bundle';pkg.mkdir()
 for f in ('bundle.blood','candidate.blood','check.blood','daa.blood','isolation.blood','pow.blood','target.blood','tn10_isolation.blood','work.blood'):
  src=B/f;b=src.read_bytes()
  if f in PINS['copies']:assert sha(b).hex()==PINS['copies'][f]['sha256']
  (pkg/f).write_bytes(b)
 (pkg/'package.blood').write_text('Package{name:"kaspa_tn10_header_bundle_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}')
 proof=ws/'proof';proof.mkdir();s=pin(P/'peer-pruning-wire-sync/core/wire.blood','59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc')
 (proof/'wire.blood').write_bytes(s.split(b'// Snapshot stream of actual protobuf UTXO rows.')[0])
 (proof/'package.blood').write_text('Package{name:"kaspa_peer_pruning_wire_sync",src:".",caps:[],deps:[Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"}]}')
 bp=ws/'binding';bp.mkdir();s=pin(T/'binding.blood','2d4e098568c0f7b57a9fffd0bbb1fd77a8e63fdaecba30b15fa0feaa4a1d03d8').decode()
 # Byte-identical source spans only; no substitute proof identity/parser.
 span=lambda a,b:s[s.index(a):s.index(b,s.index(a))]
 (bp/'ident.blood').write_text('namespace kaspa.trustedprovenance\n'+span('@derive(Copy,Eq)','pub struct FramePin')+span('pub struct ProofIdentity','pub struct Scope')+span('pub fn sha(','pub fn header_role('))
 (bp/'package.blood').write_text('Package{name:"kaspa_trusted_provenance",src:".",caps:[],deps:[Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_peer_header_transport"}]}')
 rev=ws/'review';rev.mkdir();shutil.copyfile(H/'review.blood',rev/'review.blood')
 test=archive_test(engine,root,rustc,tmp)
 if engine=='native':test+=current_test()
 (rev/'tests.blood').write_text(test)
 (rev/'package.blood').write_text('Package{name:"kaspa_header_provenance",src:".",caps:[],deps:[Dep{name:"kaspa_tn10_header_bundle_context"},Dep{name:"kaspa_tn10_ibd_header_progression"},Dep{name:"kaspa_trusted_provenance"},Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_peer_message_stream"}]}')
 (ws/'workspace.blood').write_text('Workspace {members:["header","parser","envelope","record","sync","capture","bundle","proof","binding","review"],toolchain:"0.0.22"}')
def main():
 a=argparse.ArgumentParser();a.add_argument('--rust-root',required=True,type=Path);a.add_argument('--rustc',default='rustc');a.add_argument('--blood',default='blood');a.add_argument('--engine',choices=['native','vm','both'],default='both');a=a.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 for engine in ('vm','native'):
  if a.engine not in ('both',engine):continue
  with tempfile.TemporaryDirectory(prefix='header-prov-')as d:
   tmp=Path(d);ws=tmp/'ws';stage(ws,engine,a.rust_root,a.rustc,tmp)
   for op in (['check','review'],['lint','review'],['test','review','--engine',engine,'--timeout','240']):
    subprocess.run([a.blood,'--db',str(tmp/'db'),*op],cwd=ws,env=env,check=True)
if __name__=='__main__':main()
