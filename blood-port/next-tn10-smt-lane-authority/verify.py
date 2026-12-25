#!/usr/bin/env python3
"""Exact pinned source, compiled Rust cutoff/bounds, real TN10 candidate and
official genesis wire refusal; separate wholly synthetic proof content."""
import argparse,hashlib,json,os,random,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('--upstream',type=Path,required=True);P.add_argument('--native',action='store_true');args=P.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;sha=lambda x:hashlib.sha256(x).hexdigest();hx=bytes.fromhex;arr=lambda b:'['+','.join(map(str,b))+']';le=lambda x,w=8:x.to_bytes(w,'little')
def check(p,h):raw=p.read_bytes();assert sha(raw)==h,(p,sha(raw));return raw
refs={
'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
'consensus/smt-store/src/processor.rs':'25ebb900e4456c8007422ade85a319f8b14615b1d133b64172ab844d83d7cca4',
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'}
commit='2607c4629fe3eddad4e957247c6955358fc96e04'
S={}
for p,h in refs.items():
 raw=subprocess.check_output(['git','-C',str(args.upstream),'show',commit+':'+p]);assert sha(raw)==h;assert raw==check(args.upstream/p,h);S[p]=raw.decode()
processor=S['consensus/src/pipeline/virtual_processor/processor.rs'];store=S['consensus/smt-store/src/processor.rs'];flow=S['protocol/flows/src/ibd/flow.rs'];cons=S['consensus/src/consensus/mod.rs']
assert 'if pp == self.genesis.hash' in processor and 'cannot export SMT metadata: pruning point is genesis' in processor
assert 'let parent = pp_header.direct_parents()[0];' in processor
assert 'let min_score = max_score.saturating_sub(self.config.params.finality_depth());' in cons
assert 'iter_all_canonical_owned(None, min_score, Some(max_score), is_canonical)' in cons
assert 'idx as usize).is_multiple_of(SMT_PROOF_INTERVAL)' in cons
assert 'async_inactivity_shortcut_block_for_pov(pruning_point)' in flow and 'verify_smt_metadata(' in flow
assert 'unknown field `toccata_activation`' in S['consensus/core/src/config/params.rs'] and 'ForkActivation::new(88_657_000)' in S['consensus/core/src/config/params.rs']
def method(s,n):
 m=re.search(r'fn '+n+r'\(',s);i=s.index('{',m.start())+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[m.start():i]
rust='''#![allow(dead_code)]
use std::io::{self,BufRead};
type Hash=u64;
mod kaspa_consensus_core {pub mod errors{pub mod consensus{pub enum ConsensusError{GeneralOwned(String)}pub type ConsensusResult<T>=Result<T,ConsensusError>;}}}
struct H{blue_score:u64}
struct Headers(Vec<u64>);impl Headers{fn get_header(&self,h:Hash)->Result<H,()>{self.0.get(h as usize).map(|&v|H{blue_score:v}).ok_or(())}fn get_blue_score(&self,h:Hash)->Result<u64,()>{self.0.get(h as usize).copied().ok_or(())}}
struct Reach(usize);impl Reach{fn default_backward_chain_iterator(&self,_h:Hash)->impl Iterator<Item=Hash>{0..self.0 as u64}}
struct G{hash:Hash}
struct V{headers_store:Headers,reachability_service:Reach,genesis:G,finality_depth:u64}
impl V{'''+method(processor,'inactivity_shortcut_block_for_pov')+'''}
struct SmtReadBounds{min_blue_score:u64,target_blue_score:u64}
impl SmtReadBounds{'''+method(store,'for_pov')+'''}
fn main(){for l in io::stdin().lock().lines(){let l=l.unwrap();let mut p=l.split_whitespace();let f:u64=p.next().unwrap().parse().unwrap();let g:u64=p.next().unwrap().parse().unwrap();let a:Vec<u64>=p.map(|x|x.parse().unwrap()).collect();let bounds=SmtReadBounds::for_pov(a[0],f);let v=V{reachability_service:Reach(a.len()),headers_store:Headers(a),genesis:G{hash:g},finality_depth:f};let k=v.inactivity_shortcut_block_for_pov(0).map(|x|x as i64).unwrap_or(-1);println!("{} {} {}",bounds.min_blue_score,bounds.target_blue_score,k);}}
'''
cases=[(432000,[432000,2,0],2),(432000,[432001,2,0],2),(432000,[432005,5,4,3,0],4),(432000,[432005,6,5],-1),(432000,[432005,1],-1),(432000,[0],0),(1,[2,1,0],2),(432000,[(1<<64)-1,(1<<64)-1-432000,(1<<64)-2-432000],-1)]
r=random.Random(210026)
for _ in range(96):
 f=432000;blue=f+r.randrange(-16,100000);small=r.randrange(1,100)
 a=sorted({blue,blue-r.randrange(1,100),max(1,blue-f+small),max(1,blue-f-small)},reverse=True)
 with_g=r.randrange(2);g=len(a) if with_g else -1
 if with_g:a.append(0)
 cases.append((f,a,g))
assert len(cases)==104
# Exact public recorded source, canonical current candidate; no accepted status.
v=json.loads(check(B/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
source=json.loads(check(B/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))
h=source['blocks'][0]['header'];h['parentsByLevel']=[p['parentHashes'] for p in h['parents']]
for key in ('version','timestamp','bits','nonce','daaScore','blueScore'):h[key]=int(h[key])
h['blueWork']=('0' if len(h['blueWork'])%2 else '')+h['blueWork']
cid=hx(v['hash']);canon=hx(v['header_hex']);assert hashlib.blake2b(canon,key=b'BlockHash',digest_size=32).digest()==cid and h['blueScore']==646451196
gproof=json.loads(check(B/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json','f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'));gen=hx(gproof['configured_genesis'])
ref=json.loads(check(B/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json','9316054909d53ad05b179c2fdf372a46c4d9b43e70114e3c11931d5ab54d1cd1'))
assert gproof['reference_commit']==ref['reference_commit']==commit
def var(n):
 out=bytearray()
 while n>=128:out.append((n&127)|128);n>>=7
 out.append(n);return bytes(out)
def fv(n,v):return var(n*8)+var(v)
def fb(n,b):return var(n*8+2)+var(len(b))+b
def gv(b,p):
 v=0;s=0
 while True:
  x=b[p];p+=1;v|=(x&127)<<s
  if x<128:return v,p
  s+=7
def fs(b):
 p=0;out=[]
 while p<len(b):
  k,p=gv(b,p)
  if k%8==0:v,p=gv(b,p)
  else:
   assert k%8==2;n,p=gv(b,p);v=b[p:p+n];p+=n
  out.append((k//8,v))
 return dict(out)
frames=[hx(x['wire_hex']) for x in gproof['frames'] if x['field'] in (64,65)]
assert len(frames)==252 and all(sha(hx(x['wire_hex']))==x['wire_sha256'] for x in gproof['frames'])
gwire=fs(fs(frames[0])[64])[1];assert all(f==fb(64,fb(1,gwire)+(fv(2,250-i) if i<250 else b''))+fv(101,71) for i,f in enumerate(frames[:251]))
assert frames[-1]==fb(65,b'')+fv(101,71)
reject=hx(ref['cases'][0]['actual_frames'][0]['wire_hex']);assert sha(reject)==ref['cases'][0]['actual_frames'][0]['wire_sha256'] and b'cannot export SMT metadata' in reject
# Wholly synthetic nonarchive valid content: exact BLAKE3/SMT tree and
# sequence hashes, canonical fake headers; not accepted/PoW fixtures.
check(B/'transaction-codec/fixtures/blake3_fixture.py','5e3decca19ed68fad817c1ebcaeef67910b4949ee800b6e3d3ee9b5d2e1a58c6')
check(B/'kip21-smt-proof-stream/generate.py','ed60259e8038ec56021fcf67f5d7d16df432dd5f5726f2f49aa9b20e4a689574')
ns=runpy.run_path(str(B/'kip21-smt-proof-stream/generate.py'),run_name='independent_smt');ns['headwire'].__globals__['SCHEMA']=args.upstream/'protocol/p2p/proto'
p=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert p
headwire=lambda h:ns['headwire'](h,p)
Z=bytes(32);hh=lambda tag,b:ns['b3'](tag,b)
def new_header(parent,bs,seq,prune=Z,daa=88657000):
 hd=dict(version=2,timestamp=1000+bs,bits=0x207fffff,nonce=bs,daaScore=daa,blueScore=bs,hashMerkleRoot=bytes([11])*32,acceptedIdMerkleRoot=seq,utxoCommitment=bytes([12])*32,pruningPoint=prune,blueWork=b'\1',parentsByLevel=[] if parent is None else [[parent]])
 for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint','blueWork']:hd[k]=hd[k].hex()
 if parent is not None:hd['parentsByLevel']=[[parent.hex()]]
 hd['hash']=ns['blockhash'](hd);return hd
s0=new_header(None,0,bytes([17])*32);s1=new_header(hx(s0['hash']),3,bytes([18])*32);s2=new_header(hx(s1['hash']),4,bytes([19])*32);s3=new_header(hx(s2['hash']),432003,bytes([20])*32)
lid=bytes(range(20));k=hh('SeqCommitLaneKey',lid);tip=bytes([44])*32;score=4;leaf=ns['leaf'](tip,score);root=ns['tree']([(k,leaf)])
pr=ns['proof']([(k,leaf)],k);payload=bytes([23])*32;parent=hx(s3['acceptedIdMerkleRoot']);short=hx(s1['acceptedIdMerkleRoot'])
seq=ns['seq'](root,payload,parent,short);s4=new_header(hx(s3['hash']),432004,seq)
synthetic_path=[headwire(q)for q in [s4,s3,s2,s1]]
scand=new_header(hx(s4['hash']),432005,bytes([40])*32,hx(s4['hash']))
scand_old=new_header(hx(s4['hash']),432005,bytes([40])*32,hx(s4['hash']),daa=88656999)
md=fb(60,ns['mdwire'](root,payload,parent,1,p));lane=fb(61,ns['lanewire']([(k,tip,score,pr)],p))
bad=fb(61,ns['lanewire']([(k,bytes([99])*32,score,pr)],p))
# Real current candidate wire identity from exact JSON source.
currentwire=headwire(h);assert ns['canon'](h)==canon
def vec(b):return arr(b)
def fn(n,b):return f'priv fn {n}()->Vec<u8>{{{arr(b)}}}'
def vvec(n,bs):return f'priv fn {n}()->Vec<Vec<u8>>{{['+','.join(arr(x) for x in bs)+']}'
common=['namespace kaspa.tn10_lane_authority',
 fn('candidate',canon),fn('candidate_id',cid),fn('candidate_wire',currentwire),fn('sgen',hx(s0['hash'])),fn('spoint',hx(s4['hash'])),fn('sshort',hx(s1['hash'])),fn('lid',lid),fn('sroot',root),fn('sseq',seq),fn('md',md),fn('lane',lane),fn('bad',bad),vvec('spath',synthetic_path),
 'test "pure exact current TN10 stable profile and rejects scope or activation substitutions"{let p=configured();assert p.suffix==10&&p.protocol==11&&p.version==2&&p.finality==432000&&p.crescendo==88657000;assert check_profile(p)==.Ok(true);p.suffix=14;assert check_profile(p) is .Err(.Profile);p.suffix=10;p.protocol=10;assert check_profile(p) is .Err(.Profile);p.protocol=11;p.version=1;assert check_profile(p) is .Err(.Version);p.version=2;p.crescendo=0;assert check_profile(p) is .Err(.Activation)}',
 'test "pure current captured canonical header and missing authenticated current proof"{let .Ok(d)=inspect_current(configured(),candidate(),candidate_id(),.None,[],[]) else{assert false;return};assert d.canonical_header_content&&d.barrier==.MissingProof&&d.declared_point=='+arr(hx(h['pruningPoint']))+'&&!d.proof_point_matches&&!d.lane_content_checked&&!d.selected_history_authenticated&&!d.smt_request_allowed&&!d.import_allowed;assert bind_path(candidate_id(),[candidate_wire()],kaspa.consensus_params.parameters(.Testnet10).genesis.hash,432000) is .Err(.MissingAnchor)}',
 'test "pure no omitted cutoff anchor or earlier forged shortcut"{let p=spath();assert bind_path(spoint(),[],sgen(),432000) is .Err(.MissingAnchor);assert bind_path(spoint(),[p[0].clone(),p[1].clone(),p[2].clone()],sgen(),432000) is .Err(.MissingAnchor);assert bind_path(spoint(),[p[0].clone(),p[1].clone(),p[3].clone()],sgen(),432000) is .Err(.Chain);let .Ok(q)=bind_path(spoint(),p,sgen(),432000) else{assert false;return};assert path_shortcut(q)==sshort()&&!path_authority(q)}',
 'test "pure exact compact lane from full raw roster, no wrong lane ID"{let .Ok(q)=bind_path(spoint(),spath(),sgen(),432000) else{assert false;return};let .Ok(c)=replay_content(q,sgen(),432000,[md(),lane()]) else{assert false;return};assert roster_count(c)==1&&content_root(c)==sroot()&&content_sequence(c)==sseq()&&!import_allowed(c);let .Some(z)=roster_row(c,0) else{assert false;return};assert verify_lane_id(c,lid(),z)==.Ok(true);let wrong=lid();wrong[0]=255;assert verify_lane_id(c,wrong,z) is .Err(.Lane);z.tip[0]=77;assert verify_sample(c,z) is .Err(.Lane);assert roster_row(c,1).is_none()}',
 'test "pure no partial or corrupted raw lane proof ever yields retained roster"{let .Ok(q)=bind_path(spoint(),spath(),sgen(),432000) else{assert false;return};assert replay_content(q,sgen(),432000,[]) is .Err(.Incomplete);assert replay_content(q,sgen(),432000,[md()]) is .Err(.Incomplete);assert replay_content(q,sgen(),432000,[md(),bad()]) is .Err(.CompactProof);assert replay_content(q,sgen(),432000,[md(),lane(),lane()]) is .Err(.Wire);assert replay_content(q,sgen(),432001,[md(),lane()]) is .Err(.Bounds)}']
native=common+[
 fn('genwire',gwire),fn('genid',gen),fn('reject',reject),
 'priv fn put_var(mut b:Vec<u8>,value:u64){let x=value;while x>=128{b.push(((x&127)|128).to_u8());x=x>>7};b.push(x.to_u8())}',
 'priv fn proof_chunk(l:u64,w:[u8])->Vec<u8>{let b:Vec<u8>=[10];put_var(mut b,w.len());for x in w{b.push(x)};if l!=0{b.push(16);put_var(mut b,l)};move b}',
 'priv fn genuine_genesis()->Option<kaspa.pruningwire.ProofReview>{let .Ok(t)=kaspa.pruningwire.start_proof(11,71,genid(),0) else{return .None};let s=t.state;for i in 0..251{let m=kaspa.peerstream.Envelope{payload_field:64,request_id:0,response_id:71,payload:proof_chunk(250-i,genwire())};if !(kaspa.pruningwire.receive_proof(mut s,m,i+1) is .Ok(.Data)){return .None}};let .Some(m)=kaspa.peerstream.decode_envelope([138,4,0,168,6,71],262144) else{return .None};if !(kaspa.pruningwire.receive_proof(mut s,m,252) is .Ok(.Done)){return .None};kaspa.pruningwire.proof_review(s)}',
 'test "actual official 251-level TN10 genesis proof is not the current candidate pruning point; genesis SMT refusal"{let .Some(p)=genuine_genesis() else{assert false;return};assert kaspa.pruningwire.proof_refs(p)==251&&kaspa.pruningwire.proof_chunks(p)==251&&kaspa.pruningwire.proof_point(p)==genid()&&!kaspa.pruningwire.proof_import_allowed(p);let .Ok(d)=inspect_current(configured(),candidate(),candidate_id(),.Some(p.clone()),[],[]) else{assert false;return};assert d.barrier==.Point&&d.proof_point==.Some(genid())&&!d.proof_point_matches&&!d.import_allowed;let .Some(h)=kaspa.peerheader.decode_header(genwire()) else{assert false;return};assert inspect_current(configured(),h.canonical,h.hash,.Some(p),[],[]) is .Err(.Genesis);let .Ok(s0)=kaspa.pruningwire.start_smt(genid(),0) else{assert false;return};let s=s0.state;let .Some(r)=kaspa.peerstream.decode_envelope(reject(),262144) else{assert false;return};assert r.payload_field==22&&kaspa.pruningwire.receive_smt(mut s,r,1) is .Err(.Order)&&kaspa.pruningwire.smt_review(s).is_none()}']
native += [fn('scand',ns['canon'](scand)),fn('scid',hx(scand['hash'])),fn('scand_old',ns['canon'](scand_old)),fn('scid_old',hx(scand_old['hash'])),
 'priv fn fake_proof(include:bool)->Option<kaspa.pruningwire.ProofReview>{let .Ok(t)=kaspa.pruningwire.start_proof(11,71,spoint(),0) else{return .None};let s=t.state;let path=spath();for i in 0..251{let raw:Vec<u8>=[];if i==250&&include{for j in 1..4{let q=proof_chunk(0,path[4-j]);for b in q{raw.push(b)}}};let q=proof_chunk(250-i,path[0]);for b in q{raw.push(b)};let m=kaspa.peerstream.Envelope{payload_field:64,request_id:0,response_id:71,payload:move raw};if !(kaspa.pruningwire.receive_proof(mut s,m,i+1) is .Ok(.Data)){return .None}};let m=kaspa.peerstream.Envelope{payload_field:65,request_id:0,response_id:71,payload:[]};if !(kaspa.pruningwire.receive_proof(mut s,m,252) is .Ok(.Done)){return .None};kaspa.pruningwire.proof_review(s)}',
 'test "synthetic proof and exact path plus compact lane composition remains no authority"{let .Some(p)=fake_proof(true) else{assert false;return};let .Ok(d)=inspect_current(configured(),scand(),scid(),.Some(p.clone()),spath(),[md(),lane()]) else{assert false;return};assert d.proof_point_matches&&d.lane_content_checked&&d.barrier==.NoConsensusAuthority&&!d.selected_history_authenticated&&!d.smt_request_allowed&&!d.import_allowed;assert inspect_current(configured(),scand(),scid(),.Some(p.clone()),[],[]) is .Err(.MissingAnchor);assert inspect_current(configured(),scand(),scid(),.Some(p.clone()),spath(),[md()]) is .Err(.Incomplete);assert inspect_current(configured(),scand_old(),scid_old(),.Some(p),spath(),[md(),lane()]) is .Err(.Activation);let .Some(q)=fake_proof(false) else{assert false;return};assert inspect_current(configured(),scand(),scid(),.Some(q),spath(),[md(),lane()]) is .Err(.ProofRoster)}']
# Minimal exact source-only stage; proof and SMT sections are unchanged.
wire=check(B/'peer-pruning-wire-sync/core/wire.blood','59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc').decode()
obs=wire[:wire.index('// Snapshot stream of actual protobuf UTXO rows.')]+wire[wire.index('// Current KIP21 SMT wire stream.'):]
modules={
 'header':('kaspa_header_parser',[],[('peer-block-body-transport/deps/peer-header/deps/header-parser/'+f,h)for f,h in [('hash.blood','9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059'),('header.blood','da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5'),('parse.blood','d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424')]]),
 'transport':('kaspa_peer_header_transport',['kaspa_header_parser'],[('peer-block-body-transport/deps/peer-header/transport/wire.blood','5cdfdff84c0e4b2c7a7e863ce6206f905cbfcc5a233be2a0520549b13e0aaf2c')]),
 'params':('kaspa_consensus_params_activation',[],[('consensus-params-activation/params.blood','aa3f8b372738e80a37120346e66cfd28591bb93ba7f0c57e33632d01dcfa31c9'),('consensus-params-activation/genesis.blood','4a760da957b070664ebb045cd49e030202cac067dc25dbfdebff99886d25e2b4')]),
 'record':('kaspa_grpc_record',[],[('peer-message-stream/deps/grpc-record/record.blood','862f803c86f71048a75839c0d65976e5e484e8768bcee1c658fdcbfdc66dc32b')]),
 'outer':('kaspa_peer_message_stream',['kaspa_grpc_record'],[('peer-message-stream/stream/envelope.blood','dcaf7c0e90fcf3a394c07b6272ee5c2fcf97d2930124b47ee176413db139dbc9')]),
 'sequence':('kaspa_sequence_commit',[],[('sequence-commit/'+x,h)for x,h in [('primitive.blood','209aa3f75f490c74ad910fc20fae0041a7ee5fd2b8e5e2005c6564246be8b9c6'),('short_hash.blood','3bceb8a343b9c4ea6605fa8b1215f3ba91f807bc8a86f7ad745f7c42054458dd'),('tags.blood','fbf08d512d9aaf8b03c1d78ae7f0be4ffa65d52cf21938bd84c95f1f28de513c')]]),
 'observer':('kaspa_peer_pruning_wire_sync',['kaspa_peer_message_stream','kaspa_peer_header_transport'],[]),
 'smt':('kaspa_kip21_smt_proof_stream',['kaspa_sequence_commit','kaspa_peer_pruning_wire_sync','kaspa_peer_header_transport','kaspa_peer_message_stream'],[('kip21-smt-proof-stream/core/smt.blood','76c32a81df0bb7ebe019f372b4c47c6b1345462515b65cef3e741e6ad082a5c0')])}
with tempfile.TemporaryDirectory(prefix='tn10-smt-lane-authority-') as t:
 w=Path(t);(w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 req=''.join(f'{f} {g if g>=0 else 999} '+' '.join(map(str,sc))+'\n' for f,sc,g in cases)
 ans=subprocess.run([str(w/'oracle')],input=req,text=True,capture_output=True,check=True).stdout.splitlines()
 checks=[]
 for (f,sc,g),line in zip(cases,ans,strict=True):
  low,high,idx=map(int,line.split());assert (low,high)==(max(0,sc[0]-f),sc[0])
  want=None if idx==-1 or idx>=len(sc) else idx
  # Shallow missing local genesis is an intentional stricter evidence refusal.
  assert want==next((i for i,x in enumerate(sc)if x<=sc[0]-f-1 or i==g),None) if sc[0]>f else want==(g if g>=0 else None)
  name='.None' if g<0 else f'.Some({g})';cut='.None' if high<=f else f'.Some({high-f-1})'
  check_line=f'let .Ok(b)=active_bounds({high},{f}) else{{assert false;return}};assert b.min=={low}&&b.max=={high}&&b.cutoff=={cut};assert latest_cutoff({arr(sc)},{name},{f}) '+('is .Err(.MissingAnchor)' if want is None else f'==.Ok({want})')
  checks.append(check_line)
 tmp=[]
 for i in range(0,len(checks),8):tmp += [f'test "pure compiled Rust bounds and cutoff cases {i} to {i+7}"{{']+checks[i:i+8]+['}']
 common+=tmp;native+=tmp
 print('104 compiled exact Rust source cutoff/bounds cases; 251+1 byte-identical original official genesis proof frames; 1 actual genesis SMT reject; wholly synthetic exact lane proof path',flush=True)
 for axis,(name,deps,files) in modules.items():
  d=w/axis;d.mkdir();(d/'package.blood').write_text(f'Package {{name:"{name}",src:".",caps:[],deps:['+','.join(f'Dep{{name:"{x}"}}'for x in deps)+']}\n')
  for f,pin in files:(d/Path(f).name).write_bytes(check(B/f,pin))
 (w/'observer/wire.blood').write_text(obs)
 lab=w/'lab';lab.mkdir()
 for f in ['package.blood','authority.blood']:shutil.copyfile(D/f,lab/f)
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(modules)+['lab'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for backend,tests in [('vm',common)]+([('native',native)]if args.native else []):
  (lab/'tests.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',backend,'--timeout','180']+(['--release']if backend=='native'else []),['blood','lint','lab']]:
   subprocess.run(cmd,cwd=w,env=env,check=True)
