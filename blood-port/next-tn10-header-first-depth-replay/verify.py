#!/usr/bin/env python3
"""Exact official header-first source schedule, actual archive depth through row692, and declared/processing separation."""
import argparse,gzip,hashlib,json,os,re,shutil,subprocess,tempfile,sys,importlib.util
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--qualification-suffix',type=Path,required=True);p.add_argument('--prior-qualification',type=Path,required=True);p.add_argument('--native',action='store_true');p.add_argument('--evidence',type=Path);a=p.parse_args();here=Path(__file__).resolve().parent;bp=here.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
def check(p,h):b=p.read_bytes();assert sha(b)==h,p;return b
# Exact previously tested independent methods and harness; stop before
# prior scenarios are compiled or Blood stage is created.
old=bp/'next-tn10-block-depth-admission-gate/verify.py';src=check(old,'67bd9c7a8b0a4c016de0b56c441432dc87b9f6d9722f2cfb7f02e6ef2dbf32a0').decode();saved=sys.argv;sys.argv=[str(old),'--upstream',str(a.upstream)];ns={'__file__':str(old)};exec(compile(src.split('runs=[]')[0],str(old),'exec'),ns);sys.argv=saved
le,hbytes,own_work,color,diag,method,rs=[ns[k]for k in ('le','hbytes','own_work','color','diagnostic','method','rs')]
# Verify original source and already executed independent qualification record.
q=a.prior_qualification;check(q/'headers.blood','1a45eecb2f5d76e9eb4560edb482fe85cbd377790217dd289fb242afc0c6cb9c');check(q/'qualification.blood','ed515fc3b6d60249315744d758cb469c58a79367bf848b5969f03173e9b0dc95');qr=check(q/'verification-native.txt','f22e91a570d42a80d18fc0df28e1cd771e16039031bd378d3c6d822b394e9147').decode();assert 'pruning row 206 sample 602 qualification digest 0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007' in qr and 'executed=2 passed=2' in qr
suffix=check(a.qualification_suffix,'438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c');assert len(suffix)==437582 and suffix[:8]==b'KBQUAL01' and int.from_bytes(suffix[8:10],'little')==693
raw=[];at=10
for _ in range(693):
 n=int.from_bytes(suffix[at:at+4],'little');at+=4;assert 0<n<=16384;raw.append(suffix[at:at+n]);at+=n
hp=sha(b'KBQHED01'+le(len(raw))+b''.join(le(len(x))+x for x in raw));assert hp=='d4b894532232c80f0ab76ef9ed819f2b235e8a393c2042f491ebf2e8d18a36e4'
arc=ns['arc'];assert sorted(x.name for x in arc.parent.iterdir())==['blocks.json.gz'] # no imported proof/points/trusted state
with gzip.open(arc,'rt')as f:cfg=json.loads(next(f));history=[json.loads(next(f))for _ in range(693)]
assert cfg==ns['cfg'];headers=[x['header']for x in history];ids=[bytes.fromhex(x['hash'])for x in headers];byid={x:i for i,x in enumerate(ids)};assert raw==[hbytes(x)for x in headers] and all(hashlib.blake2b(x,key=b'BlockHash',digest_size=32).digest()==ids[i]for i,x in enumerate(raw))
parents=[[]]+[[byid[bytes.fromhex(x)]for x in h['parentsByLevel'][0]]for h in headers[1:]];work=[own_work(h['bits'])for h in headers];actual_colors=color(ids,work,parents,20);declared=[0]+[byid[bytes.fromhex(h['pruningPoint'])]for h in headers[1:]];assert declared[:657]==[0]*657 and declared[657:]==[206]*36
assert all(c[3]==headers[i]['blueScore']and c[4]==int(headers[i]['blueWork'],16)for i,c in enumerate(actual_colors));assert actual_colors[691][0]==688 and actual_colors[691][1]==[688,690,687,689]
# Source schedule: actual official test no proof import, chronological
# ordinary header-only pass before body pass. Source-pinned routing, store
# initialization and worker/message conditions are checked, not assumed.
refs={
 'test':('testing/integration/src/consensus_integration_tests.rs','e285030fa4a016de54ad62dbd2b93f3482e4ad3f459319898bc8d0aafd4bcab4'),
 'header':('consensus/src/pipeline/header_processor/processor.rs','71c5f6385ffb24ed0a2e457d93d10bbf16d0f8c8d1eb65f36223cbede27a5c0c'),
 'virtual':('consensus/src/pipeline/virtual_processor/processor.rs','dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb'),
 'pruning':('consensus/src/pipeline/pruning_processor/processor.rs','5d9c24024f745eb05200327be9a873f630b12b1d127bbc33114885d3d30203ca'),
 'block':('consensus/core/src/block.rs','b936f4595caebc2f39fe476c9515e85c67cca30bd5f077ab3f34de204e2fbac9'),
 'consensus':('consensus/src/consensus/mod.rs','4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d')}
s={k:check(a.upstream/f,h).decode()for k,(f,h)in refs.items()};t=method(s['test'],'json_test');assert 'json_test("testdata/dags_for_json_tests/goref_custom_pruning_depth", false).await' in method(s['test'],'goref_custom_pruning_depth_test')
assert 'let proof_exists = common::file_exists(&main_path.join("proof.json.gz"));' in t and 'if proof_exists {\n        config.process_genesis = false;'in t
assert t.index('let block = Block::from_header_arc(block.header);')<t.index('assert!(status.is_header_only());')<t.index('let missing_bodies = tc.get_missing_block_body_hashes')<t.index('let block = Block::from_arcs(tc.get_header(hash).unwrap(), external_block_store.get(hash).unwrap());')
assert 'tc.validate_and_insert_block(block).virtual_state_task.await' in t and 'virtual_processor.init();'in s['consensus'] and 'virtual_processor.process_genesis();'in s['consensus']
ctx=method(s['header'],'build_processing_context');assert 'self.pruning_point_store.read().pruning_point().unwrap()' in ctx
queue=method(s['header'],'queue_block');pred=re.search(r'if (res\.is_err\(\) \|\| task\.block\(\)\.is_header_only\(\)) \{',queue)[1];assert queue.index(pred)<queue.index('.send(BlockProcessingMessage::Process(task, block_result_transmitter, virtual_state_result_transmitter))')
init=method(s['virtual'],'init(self');stmt='pruning_point_write.set_batch(&mut batch, self.genesis.hash, 0).unwrap();';assert stmt in init and 'pruning_point_read.pruning_point().optional().unwrap().is_none()'in init
assert 'self.pruning_sender.send(PruningProcessingMessage::Process { sink_ghostdag_data: compact_sink_ghostdag_data })'in s['virtual'];worker=method(s['pruning'],'worker');assert 'while let Ok(PruningProcessingMessage::Process { sink_ghostdag_data }) = self.receiver.recv()'in worker and 'self.advance_pruning_point_if_possible(sink_ghostdag_data);'in worker
# Compile exact Block::from_header_arc, is_header_only and routing predicate,
# plus exact genesis stored-point setter from the original initialization.
# Typed narrow test adapter only; no daemon, database or original replay run.
route=r'''
#[derive(Clone)]struct Header{hash:Hash}type Transaction=u8;
struct Block{header:std::sync::Arc<Header>,transactions:std::sync::Arc<Vec<Transaction>>}use std::sync::Arc;
impl Block{BLOCK_METHODS}
struct Task(Block);impl Task{fn block(&self)->&Block{&self.0}}
struct PpStore(Option<(Hash,u64)>);impl PpStore{fn set_batch(&mut self,_:&mut (),hash:Hash,index:u64)->Result<(),()>{self.0=Some((hash,index));Ok(())}}
struct VirtualInit{genesis:Header}impl VirtualInit{fn new_store(&self)->PpStore{let mut pruning_point_write=PpStore(None);let mut batch=();INIT_STMT pruning_point_write}}
fn route_header_first(n:usize)->(usize,usize,Hash){let store=VirtualInit{genesis:Header{hash:0}}.new_store();let mut returned=0;let mut body=0;for row in 1..n{let task=Task(Block::from_header_arc(Arc::new(Header{hash:row})));let res:Result<(),()>=Ok(());if ROUTE_PRED {returned+=1}else{body+=1}};let (point,index)=store.0.unwrap();assert_eq!(index,0);(returned,body,point)}
'''.replace('BLOCK_METHODS',method(s['block'],'from_header_arc')+method(s['block'],'is_header_only')).replace('INIT_STMT',stmt).replace('ROUTE_PRED',pred)
rs=rs.replace('fn main(){',route+'\nfn main(){let (returned,bodies,pp)=route_header_first(693);assert_eq!((returned,bodies,pp),(692,0,0));println!("schedule {} {} {}",returned,bodies,pp);',1)
cases=[]
def add(name,ps,ws,k,points,md,fd,source_ids=None):
 hs=source_ids or [(i+1).to_bytes(32,'big')for i in range(len(ps))];cs=color(hs,ws,ps,k);cases.append(dict(name=name,parents=ps,work=ws,k=k,points=points,md=md,fd=fd,ids=hs,colors=cs,expected=diag(ps,cs,points,md,fd)))
add('actual693_header_first',parents,work,20,[0]*693,128,200,ids)
# Synthetic post-adoption, with known effective processing point schedules in
# a complete graph; never claimed as original producer or current live state.
chain=[[]]+[[i-1]for i in range(1,13)];cw=[1]*len(chain)
add('synthetic_adopt2_origin_then_exact_boundary',chain,cw,0,[0,0,0]+[2]*10,2,4)
add('synthetic_adopt2_then4_with_complete_context',chain,cw,0,[0,0,0]+[2]*5+[4]*5,2,4)
side=[[],[0],[0],[1],[2],[3],[4],[5,6]];sw=[1,9,1,9,1,9,1,1]
add('synthetic_adopt_side_not_on_selected_chain',side,sw,1,[0]*7+[2],2,4)
add('synthetic_adopt_outside_candidate_past',[[],[0],[0],[1]],[1]*4,1,[0,0,0,2],2,4)
ks=[[],[0],[0],[1,2],[2],[1,4],[4],[5],[3,4],[3,6],[7,9],[6,1],[6,5]];kw=[6,2,4,4,1,2,6,5,4,9,5,5,6]
add('synthetic_adopt2_kosher_red_repair',ks,kw,1,[0]*12+[2],3,5)
# Actual post-adoption synthetic bounded-red failure where processing point
# is non-genesis and the first violating red occurs after a valid prefix.
ps=[[],[0],[0],[0],[1,2,3],[1,2],[4,5],[5],[6,7],[6,7],[8,9],[10]];ws=[1,3,2,1,1,8,1,5,1,2,1,1]
for pp in (1,2,3,4,5,6,7):
 add(f'synthetic_adopt_{pp}_red_or_pruning',ps[:9],ws[:9],0,[0]*8+[pp],2,4)
# The intended exact-depth boundary and non-selected-PP case actually exercised.
assert cases[1]['expected']['frames'][3]['merge']==len(chain) and cases[1]['expected']['frames'][4]['merge']==2 and cases[1]['expected']['frames'][6]['finality']==2
assert cases[3]['expected']['frames'][-1]['merge']==len(side) and cases[3]['expected']['frames'][-1]['selected']==5
assert cases[4]['expected']=={'error':'Pruning','row':3}
assert cases[5]['expected']['frames'][-1]['kosher']==1
assert any('error'in x['expected']and x['expected']['error']=='DepthRejected'for x in cases[6:])
runs=[]
for i,c in enumerate(cases):
 ps='vec!['+','.join('vec!'+str(x)for x in c['parents'])+']';g='vec!['+','.join('GhostdagData{selected_parent:'+('ORIGIN'if j==0 else str(x[0]))+',blue_score:'+str(x[3])+',mergeset_blues:vec!'+str(x[1])+',mergeset_reds:vec!'+str(x[2])+'}'for j,x in enumerate(c['colors']))+']';runs.append(f'scenario({i},{ps},{g},vec!{c["points"]},{c["md"]},{c["fd"]});')
rs=rs.replace('RUNS','\n'.join(runs));hb=lambda b:'hex_bytes("'+b.hex()+'")'
helpers='''namespace kaspa.header_first_depth
fn hex_bytes(s:str)->Vec<u8>{let out:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let b=s.byte(i*2+1);out.push((if a>=97{a-87}else{a-48})*16+(if b>=97{b-87}else{b-48}))};move out}
fn test_keys(ids:[u8],work:[u8])->Vec<kaspa.fullarchive_ghostdag.BlockKey>{let out:Vec<kaspa.fullarchive_ghostdag.BlockKey>=[];for i in 0..ids.len()/32{out.push(kaspa.fullarchive_ghostdag.BlockKey{hash:vec(ids[i*32..i*32+32]),own_work_le:vec(work[i*24..i*24+24])})};move out}
'''
with tempfile.TemporaryDirectory(prefix='header-first-depth-',dir=os.environ.get('BLOOD_DEPTH_TMP'))as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rs);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 out=subprocess.run([str(w/'oracle')],capture_output=True,text=True,check=True).stdout.splitlines();assert out[:2]==['schedule 692 0 0','profile 36000 432000']
 obs={i:{'frames':[]}for i in range(len(cases))}
 for l in out[2:]:
  x=l.split();i=int(x[1]);c=obs[i]
  if x[0]=='frame':d=dict(zip(('row','selected','score','point','merge','finality','red_count','direct','kosher'),map(int,x[2:11])));d['kosher_blues']=list(map(int,x[11].split(',')))if len(x)>11 else[];c['frames'].append(d)
  elif x[0]=='error':obs[i]=dict(error=x[2],row=int(x[3]))
  else:assert x[0]=='done'
 assert all(c['expected']==obs[i]for i,c in enumerate(cases));actual=obs[0]['frames'];assert len(actual)==693 and all(x['point']==0 for x in actual)
 print('Actual original compiled routing 692 header-only returns, zero body routes, initialized point genesis; compiled Rust depth for all',len(actual),'original frames and',len(cases)-1,'synthetic post-adoption cases; row691',actual[691],'declared point',declared[691],flush=True)
 lines=[helpers]
 for i,c in enumerate(cases[1:],1):
  off=[0];ed=[]
  for ps in c['parents']:ed.extend(ps);off.append(len(ed))
  init='let k=test_keys('+hb(b''.join(c['ids']))+','+hb(b''.join(x.to_bytes(24,'little')for x in c['work']))+')';call=f'evaluate(k,{off},{ed},{c["k"]},{c["md"]},{c["fd"]},{c["points"]})';e=c['expected'];lines.extend([f'test "compiled actual Rust post-adoption {c["name"]}" {{',init])
  if 'error'in e:lines.append(f'assert {call} is .Err(.{e["error"]}({e["row"]}))')
  else:
   lines.extend([f'let .Ok(d)={call} else{{assert false;return}}','let rows=frames(d)',f'assert rows.len()=={len(e["frames"])}'])
   for f in e['frames']:
    q=f'rows[{f["row"]}]';lines.append(f'assert {q}.row=={f["row"]}&&{q}.selected=={f["selected"]}&&{q}.score=={f["score"]}&&{q}.processing_point=={f["point"]}&&{q}.merge_root=={f["merge"]}&&{q}.finality_point=={f["finality"]}&&{q}.red_count=={f["red_count"]}&&{q}.red_direct=={f["direct"]}&&{q}.red_kosher=={f["kosher"]}&&{q}.kosherizing_blues=={f["kosher_blues"]}')
  lines.append('}')
 lines+=['test "missing exact source refuses" {assert review_reference_replay([]) is .Err(.SourcePin)}']
 native=lines+['test "actual qualification source reference header-first depth to row691 and sibling" {','provide {std.sys.Host} {','let .Ok(f)=try std.sys.Fs.read_regular_bounded_nofollow("qualification.bin",SOURCE_BYTES)else{assert false;return};let raw=vec(f.view_of())','let .Ok(r)=review_reference_replay(raw)else{assert false;return}','let fs=reference_frames(r);assert fs.len()==693']
 for attr,blood in [('selected','selected'),('score','score'),('point','processing_point'),('merge','merge_root'),('finality','finality_point'),('red_count','red_count'),('direct','red_direct'),('kosher','red_kosher')]:native.append(f'let {attr}_expected:Vec<u64>='+str([x[attr]for x in actual]))
 native+=['for i in 0..693{let f=fs[i];assert f.row==i&&f.selected==selected_expected[i]&&f.score==score_expected[i]&&f.processing_point==point_expected[i]&&f.merge_root==merge_expected[i]&&f.finality_point==finality_expected[i]&&f.red_count==red_count_expected[i]&&f.red_direct==direct_expected[i]&&f.red_kosher==kosher_expected[i]}']
 for row in (656,657,688,691,692):
  x=actual[row];choice=lambda j:bytes([254])*32 if j==693 else ids[j];y=f'r{row}';native.extend([f'let .Some({y})=reference_receipt(r,{row})else{{assert false;return}}',f'assert {y}.id=={hb(ids[row])}&&{y}.selected_parent=={hb(choice(x["selected"]))}&&{y}.merge_root=={hb(choice(x["merge"]))}&&{y}.finality_point=={hb(choice(x["finality"]))}&&{y}.processing_point=={hb(ids[0])}&&{y}.processing_point_row==0&&{y}.declared_point=={hb(ids[declared[row]])}&&{y}.declared_point_row=={declared[row]}',f'assert {y}.merge_root_row=={x["merge"]}&&{y}.finality_point_row=={x["finality"]}&&{y}.score=={x["score"]}&&{y}.source_pin=={hb(bytes.fromhex(sha(suffix)))}&&{y}.header_pin=={hb(bytes.fromhex(hp))}',f'assert {y}.archive_scope_only&&{y}.archive_pow_skipped&&{y}.header_first_reference_schedule&&{y}.reference_depth_gate_passed&&!{y}.producer_adoption_known&&!{y}.full_header_valid&&!{y}.current_authorized'])
 native+=['assert r691.ordered_blues==[688u64,690,687,689]&&r692.ordered_blues==r691.ordered_blues','assert require_producer_adoption(r,691,r691.declared_point) is .Err(.MissingHistory)','assert require_producer_adoption(r,691,r691.processing_point) is .Err(.MissingHistory)','raw[50]^=1;assert review_reference_replay(raw) is .Err(.SourcePin)','}','}']
 # Explicit unchanged prior algorithm transform.
 ov=importlib.util.spec_from_file_location('depth_overlay',here/'overlay.py');m=importlib.util.module_from_spec(ov);ov.loader.exec_module(m);assert (here/'depth_core.blood').read_bytes()==m.source(bp)
 mods={'gd':('scalable-pruning-proof-context','coloring'),'reach':('reachability','reachability'),'header':('core-workspace/header','header hash parse'),'work':('block-work','work'),'review':(here.name,'depth_core replay')}
 for alias,(folder,names)in mods.items():
  dst=w/alias;dst.mkdir();manifest=(bp/folder/'package.blood').read_text();manifest=re.sub(r'\s*toolchain:\s*"0\.0\.22"','',manifest)
  if alias=='gd':manifest='Package{name:"kaspa_scalable_pruning_proof_context",src:".",caps:[]}'
  if alias=='review':manifest=manifest.replace('caps:[],','caps:[],test_caps:[.Fs],',1)
  (dst/'package.blood').write_text(manifest)
  for name in names.split():shutil.copyfile(bp/folder/(name+'.blood'),dst/(name+'.blood'))
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n');(w/'qualification.bin').write_bytes(suffix)
 for engine,tests in [('vm',lines)]+([('native',native)]if a.native else[]):
  (w/'review/fixtures.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check'],['blood','test','--engine',engine,'--timeout','360'],['blood','lint']]:subprocess.run(cmd,cwd=w,check=True)
 if a.evidence:a.evidence.write_text(json.dumps(dict(pin='2607c4629fe3eddad4e957247c6955358fc96e04',source_pin=sha(suffix),header_pin=hp,prior_qualification='0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007',schedule_refs=refs,actual_header_first=dict(header_only_returns=692,body_routes=0,initialized_processing_point=0,producer_adoption_known=False),ids=[x.hex()for x in ids],declared_points=declared,reference_depth=actual,synthetic=[dict(name=c['name'],parents=c['parents'],work=c['work'],k=c['k'],points=c['points'],merge_depth=c['md'],finality_depth=c['fd'],rust=obs[i])for i,c in enumerate(cases)if i],vm_test_count=sum(s.startswith('test ')for s in lines),native_test_count=sum(s.startswith('test ')for s in native)if a.native else None),indent=2)+'\n')
