#!/usr/bin/env python3
"""Actual archived TN10 candidate header/body join; sealed source only."""
import argparse,hashlib,importlib.util,itertools,json,os,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(x):return hashlib.sha256(x).digest()
def pin(p,x):b=p.read_bytes();assert sha(b).hex()==x,p;return b
def mod(p,x,name):
 pin(p,x);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=mod(P/'next-tn10-body-provenance-review/verify.py','36db51a6739c553c913e00b78ba29c63f0e054e63c2f95c8f0e3e9f50e21ef0a','prior_body')
hp=b.hp;ALL=b.ALL;BY=b.BY;le=b.le;blob=b.blob;hashes=b.hashes;rows=b.rows;fc=b.fc;iv=b.iv
A=P/'next-tn10-ibd-header-progression'
SRC={
 'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73',
 'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs':'7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767',
 'consensus/src/pipeline/body_processor/body_validation_in_context.rs':'69b316fe40aeb1f35b57258085cb2fa1fd0d8fd10251eb058568bfd2a864d2f0',
 'consensus/src/pipeline/deps_manager.rs':'cf305e3b73f0737bcee74f2aedea644ce94f0dfa7ecf2ea314c4513ad0a9da57',
 'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
 'consensus/src/processes/sync/mod.rs':'6fd4c4e8ff27381ffcf31dc93523443f9ab25d57b4e397fe297fa7b9b79c31fc',
}
PRIOR='e6844dfda40ff27110565fcba3a71e0574275e93383a20053c71933c7266a7d6'
GEN='df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e'
SOURCE='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
BODY='71231ceaa586cbbcb1165128cc81168306c97e0cac054d600436a4b5123394f9'
BR='7e675fd5c641c394e491531d03cf44f4661fd11f646887c1fd24f0075c87c132'
CP='c16c92427456ffa402df16979c7903f4cba07f29e488170a935941d6b3753c3e'
MAN='124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'
CAP='27345aba7632b075c830185c18944794427f40a6e08efe8f7b1d6a439c17a91e'
parents=lambda i:[bytes.fromhex(x)for x in ALL[i]['header']['parents'][0]['parentHashes']]
ident=lambda i:bytes.fromhex(ALL[i]['id'])
lit=lambda v:'hx(b"'+v.hex()+'")'
vec=lambda v:'['+','.join(lit(x)for x in v)+']'
def oracle(root,rustc,tmp):
 d={k:pin(root/k,v).decode()for k,v in SRC.items()}
 assert 'async_get_missing_block_body_hashes(high)'in d['protocol/flows/src/ibd/flow.rs'] and 'async_get_header(expected_hash)' in d['protocol/flows/src/ibd/flow.rs']
 assert 'PruningPointNotInChain(pp, high)' in d['consensus/src/processes/sync/mod.rs']
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 stat=d['consensus/core/src/blockstatus.rs'].split('#[derive(',1)[1]
 stat='#[derive('+stat;stat=stat.replace('Serialize, Deserialize, ','')
 stat=stat.replace('#[cfg(feature = "mem_size")]\nimpl MemSizeEstimator for BlockStatus {}\n','')
 header=sec(d['consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs'],'    fn check_parents_exist(','    fn check_parents_incest(')
 body=sec(d['consensus/src/pipeline/body_processor/body_validation_in_context.rs'],'    fn check_parent_bodies_exist(','    fn check_coinbase_blue_score_and_subsidy(')
 dep=sec(d['consensus/src/pipeline/deps_manager.rs'],'    pub fn try_begin(','    /// Report the completion')
 z=(H/'oracle.template.rs').read_text().replace('/*STATUS*/',stat).replace('/*HEADER*/',header).replace('/*BODY*/',body).replace('/*TRY_BEGIN*/',dep)
 f=tmp/'oracle.rs';f.write_text(z);exe=tmp/'oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 combos=[]
 for i in (0,2,23):
  for status in itertools.product(range(6),repeat=len(parents(i))):combos.append((i,status,0))
  for p in range(1,1<<len(parents(i))):combos.append((i,(0,)*len(parents(i)),p))
 data=[]
 for i,s,p in combos:data.append(' '.join(x.hex()+f' {s[j]} {(p>>j)&1}'for j,x in enumerate(parents(i))))
 got=[tuple(map(int,z.split()))for z in subprocess.run([exe],input='\n'.join(data)+'\n',text=True,capture_output=True,check=True).stdout.splitlines()]
 assert len(got)==len(combos)
 for (_,s,p),v in zip(combos,got):
  iv=next((j+1 for j,k in enumerate(s)if k==1),0);hm=sum(1<<j for j,k in enumerate(s)if k==0)if not iv else 0
  exp=(2 if iv else 1 if hm else 0,hm,iv,sum(1<<j for j,k in enumerate(s)if k not in (2,3,4)),next((j+1 for j in range(len(s))if p>>j&1),0))
  assert v==exp
 print('compiled exact official header parent gate/body parent gate/try_begin; actual A,C,target IDs: status cases',sum(p==0 for _,_,p in combos),'and pending cases',sum(p!=0 for _,_,p in combos),flush=True)
 return combos,got

def gate_test(comp):
 combos,got=comp
 lines=['namespace kaspa.candidatepipeline','fn to_status(n:u8)->Status{match n{0=>.Unknown,1=>.Invalid,2=>.UtxoValid,3=>.UtxoPending,4=>.Disqualified,_=>.HeaderOnly}}',
 'fn mask(p:[Vec<u8>],s:[Vec<u8>])->u64{let m:u64=0;for j in 0..p.len(){for x in s{if x==p[j]{m=m|(1u64<<j)}}};m}',
 'fn index(p:[Vec<u8>],h:Option<Vec<u8>>)->u64{if h is .Some(x){for j in 0..p.len(){if p[j]==x{return j+1}}};0}']
 for i in (0,2,23):
  cases=[(s,p,g)for (j,s,p),g in zip(combos,got)if j==i]
  ps=parents(i)
  lines.append(f'test "pinned Rust parent status and dependency oracle on actual row {i}" {{')
  lines.append(f'let ps:Vec<Vec<u8>>={vec(ps)}')
  vals=[]
  for s,p,g in cases:vals.extend([*s,p,*g])
  lines.append('let cases:Vec<u8>=['+','.join(map(str,vals))+'];let stride=ps.len()+6')
  lines.append('for j in 0..cases.len()/stride{let o=j*stride;let ss:Vec<Status>=[];let pp:Vec<Vec<u8>>=[];for k in 0..ps.len(){ss.push(to_status(cases[o+k]));if ((cases[o+ps.len()]>>k.to_u8())&1)==1{pp.push(ps[k].clone())}}')
  lines.append('let e=o+ps.len()+1;let .Some(g)=header_gate(ps,ss)else{assert false;return};let .Some(m)=body_missing(ps,ss)else{assert false;return}')
  lines.append('assert g.code==cases[e]&&mask(ps,g.missing)==cases[e+1].to_u64()&&index(ps,g.invalid)==cases[e+2].to_u64()&&mask(ps,m)==cases[e+3].to_u64()&&index(ps,first_pending_parent(ps,pp))==cases[e+4].to_u64();};}')
 return '\n'.join(lines)+'\n'
def header_fixture(root,inds,low,route=91):
 protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
 schema=root/'protocol/p2p/proto'
 for f in ('p2p.proto','messages.proto'):pin(schema/f,hp.g.PIN['protocol/p2p/proto/'+f])
 parts=[]
 for i in inds:
  z=subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.BlockHeader','p2p.proto'],input=hp.g.headertext(ALL[i]['header']).encode())
  assert b.t.header(z)['canonical']==hp.g.canonical(ALL[i]['header'])[0]
  parts.append(z)
 lo=low.hex();hi=ident(inds[-1]).hex()
 req=hp.req(lo,hi,route)
 payload=fc(41,b''.join(fc(1,z)for z in parts))+iv(101,route)
 raw=[req,payload,bytes([210,2,0]),fc(43,b'')+iv(101,route)]
 enc,hs,frame=hp.fr_bytes(raw,0,0,4,[(lo,hi,route,len(inds),1,1)],None)
 return raw,[sum(map(len,raw)),sum(len(h["canonical"])for h in hs),len(hs),len(raw)],frame
def preflight_fixture(root,source,engine):
 inds=list(range(1,24))if engine=='native'else [2]
 low=ident(0)
 raw,sizes,frames=header_fixture(root,inds,low)
 text=['namespace kaspa.candidatepipeline']
 text.append(f'fn capture_range(raw:Vec<Vec<u8>>,lo:Vec<u8>,hi:Vec<u8>)->Option<kaspa.headercapture.Observation>{{let .Ok(c)=kaspa.headercapture.start(11,.Ordinary,lo,hi,raw[0],0)else{{return .None}};if kaspa.headercapture.receive(mut c,raw[1],1)is .Err(_){{return .None}};if kaspa.headercapture.ack(mut c,raw[2],2)is .Err(_){{return .None}};if kaspa.headercapture.receive(mut c,raw[3],3)is .Err(_){{return .None}};match kaspa.headercapture.finish(mut c,4){{.Ok(o)=>.Some(o),.Err(_)=>.None}}}}')
 prefix=['let i=kaspa.bodyprovenance.fixture_inputs();let .Ok(b)=kaspa.tn10_bundle.open_bundle(i,kaspa.bodyprovenance.fixture_pin(),kaspa.bodyprovenance.fixture_clock())else{assert false;return};',
 'let .Ok(br)=kaspa.bodyprovenance.fixture_body(b,i)else{assert false;return}',f'let .Some(h)=capture_range({vec(raw)},{lit(low)},{lit(ident(inds[-1]))})else{{assert false;return}}']
 if engine=='vm':
  text+=['test "actual reduced original C body cannot satisfy prior current24 generation join" {',*prefix,'assert review(b,i,h,br,Vec.filled(32,0u8))is .Err(.Source);}','']
  return '\n'.join(text)
 assert len(frames)==4
 d=b'KBIBDP01'+b''.join(blob(bytes.fromhex(x))for x in (SOURCE,GEN,PRIOR,BODY,MAN,CAP,CP,BR))
 d+=le(11)+rows([0,4])+rows(sizes)+blob(low)+blob(ident(23))+le(91)+le(23)+le(1)+le(1)+le(4)
 for inc,time,f,z in frames:d+=bytes([inc])+le(time)+le(f)+le(len(z))+blob(sha(z))
 d+=le(24)
 for i in range(24):d+=blob(ident(i))+blob(sha(hp.g.canonical(ALL[i]['header'])[0]))+blob(bytes.fromhex(b.PROOFS[ident(i).hex()]['pow']))+hashes(parents(i))
 d+=le(4)
 for i in (0,1,2,23):d+=le(i)+blob(ident(i))+hashes([x[1]for x in source[i]['tx']])
 digest=sha(d)
 allids=[ident(i)for i in range(24)];bodyids=[ident(i)for i in (0,1,2,23)]
 hedges=sum(x in allids for i in range(24)for x in parents(i))
 bedges=sum(x in bodyids for i in (0,1,2,23)for x in parents(i))
 miss=sum(len(parents(i))for i in (0,1,2,23))
 print('native current24 exact prior provenance',digest.hex(),'header rows 24 (23 reconstructed + low source only), body rows 4, tx 23, header edges',hedges,'body observed-order edges',bedges,'missing authenticated direct body statuses',miss,flush=True)
 text+=['test "current24 exact archived header body join refuses all state promotion" {',*prefix,
 f'let .Ok(r)=review(b,i,h,br,{lit(digest)})else{{assert false;return}};let s=summary(r)',
 f'assert s.digest=={lit(digest)}&&s.source_pin=={lit(bytes.fromhex(SOURCE))}&&s.generation=={lit(bytes.fromhex(GEN))}&&s.body_receipt=={lit(bytes.fromhex(BODY))}&&s.prior_native_receipt=={lit(bytes.fromhex(PRIOR))}',
 f'assert s.headers.len()==24&&s.frames.len()==4&&s.bodies.len()==4&&s.joined_body_count==4&&s.body_tx_count==23&&s.header_edges_ordered=={hedges}&&s.body_edges_ordered=={bedges}&&s.missing_authenticated_body_status=={miss}',
 'assert s.no_current_proof&&s.no_processing_pruning&&s.no_full_daa_pmt&&s.reconstructed_wire_only&&!s.live_authority&&!s.can_import&&!s.can_request_bodies_as_ibd',
 'assert current_authority(r)is .Err(.CurrentScope)']
 for i in range(24):
  ps=parents(i);sp=b.context(i,list(range(24)))[0];m=[x for x in ps if x not in allids]
  text.append(f'assert s.headers[{i}].id=={lit(ident(i))}&&s.headers[{i}].canonical_pin=={lit(sha(hp.g.canonical(ALL[i]["header"])[0]))}&&s.headers[{i}].returned_on_range=={str(i>0).lower()}&&s.headers[{i}].parents=={vec(ps)}&&s.headers[{i}].missing_header_payloads=={vec(m)}&&s.headers[{i}].missing_authenticated_header_status=={vec(ps)}&&s.headers[{i}].conditional_selected=='+('.None'if sp is None else f'.Some({lit(sp)})'))
 for j,i in enumerate((0,1,2,23)):
  ps=parents(i);observed=[x for x in ps if x in bodyids];m=[x for x in ps if x not in bodyids]
  text.append(f'assert s.bodies[{j}].id=={lit(ident(i))}&&s.bodies[{j}].header_returned=={str(i>0).lower()}&&s.bodies[{j}].txids=={vec([x[1]for x in source[i]["tx"]])}&&s.bodies[{j}].observed_direct_parent_bodies=={vec(observed)}&&s.bodies[{j}].missing_parent_body_payloads=={vec(m)}&&s.bodies[{j}].missing_authenticated_parent_body_status=={vec(ps)}&&s.bodies[{j}].first_observed_pending_parent=='+(f'.Some({lit(observed[0])})'if observed else '.None'))
 text+=['assert review(b,i,h,br,Vec.filled(32,0u8))is .Err(.Binding)']
 # Receiver accepts structurally stable high and counts after changing
 # B/C order; the join must reject the inconsistent source ordering.
 bad,_,_=header_fixture(root,[2,1,*range(3,24)],low)
 partial,_,_=header_fixture(root,[23],ident(22))
 text+=[f'let .Some(o)=capture_range({vec(bad)},{lit(low)},{lit(ident(23))})else{{assert false;return}};assert review(b,i,o,br,{lit(digest)})is .Err(.HeaderOrder)',
 f'let .Some(o)=capture_range({vec(partial)},{lit(ident(22))},{lit(ident(23))})else{{assert false;return}};assert review(b,i,o,br,{lit(digest)})is .Err(.HeaderOrder)','}']
 return '\n'.join(text)+'\n'
def stage(ws,root,source,engine,comp):
 # Reuse verified prior body staging source; tests regenerated narrowly.
 b.stage(ws,source,root,engine)
 rev=ws/'review';pin(rev/'review.blood',BR)
 orig=(rev/'tests.blood').read_text().split('test "original canonical body provenance',1)[0]
 i=list(range(24))if engine=='native'else [2]
 clock=max(int(ALL[j]['header']['timestamp'])for j in i)+132000
 orig+=f'pub fn fixture_inputs()->Vec<kaspa.tn10_bundle.Input>{{inputs()}}\npub fn fixture_pin()->Vec<u8>{{source_pin()}}\npub fn fixture_clock()->u64{{{clock}}}\n'
 orig+='pub fn fixture_body(b:kaspa.tn10_bundle.VerifiedBundle,i:[kaspa.tn10_bundle.Input])->Result<Receipt,Error>{let .Ok(s)=open_body_source(source_rows(),body_pin())else{return .Err(.Source)};let .Some(o)=capture()else{return .Err(.Wire)};review(b,i,s,o,expected())}\n'
 (rev/'tests.blood').write_text(orig)
 ledger=json.loads(pin(A/'VERIFICATION.json','28c678e745ce932a0d5dd36c831c927a6bae7045024813848a0c20f0209b3563'))['staged_sources']
 names=set(json.loads((ws/'workspace.blood').read_text().split('members:',1)[1][:-1]))
 for rel,x in ledger.items():
  if rel.startswith('adapter/'):continue
  if rel.startswith('peer-header-transport/'):
   nested=rel.replace('peer-header-transport/','peer-block-body-transport/deps/peer-header/',1);assert (ws/nested).read_bytes()==pin(P/rel,x);continue
  f=ws/rel;data=pin(P/rel,x);f.parent.mkdir(exist_ok=True,parents=True)
  if f.exists():assert f.read_bytes()==data
  else:f.write_bytes(data)
  names.add(str(Path(rel).parent))
 cap=ws/'header_capture';cap.mkdir();(cap/'capture.blood').write_bytes(pin(A/'capture.blood',CP));(cap/'package.blood').write_bytes(pin(A/'package.blood',ledger['adapter/package.blood']))
 names.add('header_capture')
 j=ws/'join';j.mkdir();shutil.copyfile(H/'join.blood',j/'join.blood')
 deps=['kaspa_body_provenance','kaspa_tn10_ibd_header_progression','kaspa_tn10_header_bundle_context','kaspa_peer_message_stream','kaspa_selected_parent_order','kaspa_header_parser']
 (j/'package.blood').write_text('Package{name:"kaspa_candidate_pipeline_binding",src:".",caps:[],deps:['+','.join('Dep{name:"'+x+'"}'for x in deps)+']}')
 (j/'gate_tests.blood').write_text(gate_test(comp));(j/'join_tests.blood').write_text(preflight_fixture(root,source,engine))
 names.add('join');(ws/'workspace.blood').write_text('Workspace{members:'+json.dumps(sorted(names))+'}')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',type=Path,required=True);ap.add_argument('--hydrated',type=Path,required=True);ap.add_argument('--body23',type=Path,required=True);ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');ap.add_argument('--engine',choices=['vm','native','both'],default='both');a=ap.parse_args()
 r=json.loads(pin(P/'next-tn10-dag-cli-integration/native-regression.json',PRIOR));assert r['source_pin']==SOURCE and r['generation']==GEN and r['source_manifest_sha256']==MAN and r['capture_receipt_sha256']==CAP and r['durable_store_files']==70
 pin(P/'next-tn10-body-provenance-review/review.blood',BR);src=b.src_data(a.hydrated,a.body23)
 with tempfile.TemporaryDirectory(prefix='candidate-bind-')as d:
  tmp=Path(d);co=oracle(a.rust_root,a.rustc,tmp)
  for e in ('vm','native'):
   if a.engine not in ('both',e):continue
   ws=tmp/e;ws.mkdir();stage(ws,a.rust_root,src,e,co)
   env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
   for op in (['check','join'],['lint','join'],['test','join','--engine',e,'--timeout','240']):
    subprocess.run([a.blood,'--db',str(tmp/(e+'-db')),*op],cwd=ws,env=env,check=True)
   shutil.rmtree(ws);shutil.rmtree(tmp/(e+'-db'))
if __name__=='__main__':main()
