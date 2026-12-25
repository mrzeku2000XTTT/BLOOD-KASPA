#!/usr/bin/env python3
"""Actual pinned Rust depth and bounded merge methods; original 321-header archive and synthetic diagnostics."""
import argparse,gzip,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');p.add_argument('--evidence',type=Path);a=p.parse_args();here=Path(__file__).resolve().parent;bp=here.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def check(p,d):b=p.read_bytes();assert sha(b)==d,p;return b
pin='2607c4629fe3eddad4e957247c6955358fc96e04';assert subprocess.check_output(['git','-C',str(a.upstream),'rev-parse','HEAD'],text=True).strip()==pin
ref={
 'depth':('consensus/src/processes/block_depth.rs','8431326df4e7e8974a19bbbf8caa78d720e4d6d0ec3aa79fe4525222709b8e8e'),
 'post':('consensus/src/pipeline/header_processor/post_pow_validation.rs','0858b59dd43b1435ee548ee5af97320fca6b8c70b9bde51b9cef49d5b016e970'),
 'pre':('consensus/src/pipeline/header_processor/pre_pow_validation.rs','eb7fff5ab623244161ccb68ef9b4e3c67d6900c7dc2607e39e39ea667ffc3c04'),
 'bps':('consensus/core/src/config/bps.rs','83d237e2160d7ccb6d4400bc0cf32e4409ae67aef751559344bc533e2b625957'),
 'constants':('consensus/core/src/config/constants.rs','e7994573e3cd7fa8e558ef12dd7366beb1a1ef2579a7093fe6666c793a5ea5e1'),
 'params':('consensus/core/src/config/params.rs','dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233')}
src={k:check(a.upstream/f,h).decode()for k,(f,h)in ref.items()}
def method(s,n):
 i=s.index('fn '+n);j=s.index('{',i)+1;d=1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
# Extract only the deterministic original independent Python GHOSTDAG oracle,
# no fixture generator CLI, source mutation or live node access.
old=bp/'ghostdag-bounded-archive/generate.py';ns={'__file__':str(old)};exec(compile(check(old,'4d89922791f930ebb41546b3fea1e288e63c04c6a599914e7fe2d30d7c8ae05d').decode().split('common=')[0],str(old),'exec'),ns)
color,hbytes,own_work,le=[ns[x]for x in ('oracle','hbytes','own_work','le')]
arc=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';arcsha='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970';check(arc,arcsha)
with gzip.open(arc,'rt')as f:
 cfg=json.loads(next(f));history=[json.loads(next(f))for _ in range(321)]
headers=[x['header']for x in history];raw=[hbytes(h)for h in headers];ids=[bytes.fromhex(h['hash'])for h in headers];known={h:i for i,h in enumerate(ids)};assert all(hashlib.blake2b(b,key=b'BlockHash',digest_size=32).digest()==ids[i]for i,b in enumerate(raw));source_pin=sha(le(len(raw))+b''.join(le(len(b))+b for b in raw));assert source_pin=='180ee052b5fb805c1bd35647ab69f69e1a37d0cccaca09fcb4b3a4139c6a84a5'
assert cfg['skip_proof_of_work'] and cfg['blockrate']['ghostdag_k']==20 and cfg['blockrate']['merge_depth']==128 and cfg['blockrate']['finality_depth']==200 and cfg['blockrate']['pruning_depth']==450
assert all(h['blueScore']<450 and h['pruningPoint']==ids[0].hex()for h in headers[1:])
parents=[[]]+[[known[bytes.fromhex(x)]for x in h['parentsByLevel'][0]]for h in headers[1:]];work=[own_work(h['bits'])for h in headers];colors=color(ids,work,parents,20)
assert all(c[3]==headers[i]['blueScore']and c[4]==int(headers[i]['blueWork'],16)for i,c in enumerate(colors));assert all(c[0]==parents[i][0]for i,c in enumerate(colors)if i)
# Independent Python complete-chain model, verifies Rust results over original
# and synthetic DAGs. It starts from complete prior depth markers and uses
# actual strict cutoff, inclusive ancestry; only fully available graph data.
def diagnostic(ps,cs,points,md,fd):
 n=len(ps);past=[];chain=[];out=[];mergeroot=[];fpoint=[]
 for i,p in enumerate(ps):
  sp,blues,reds,score,_=cs[i];past.append({i}.union(*(past[x]for x in p)));chain.append({i}|(chain[sp]if i else set()));point=points[i]
  if i and not any(point in past[x]for x in p):return dict(error='Pruning',row=i)
  def locate(d,previous):
   if not i:return n
   if score<d:return 0
   if score<cs[point][3]+d:return n
   if point not in chain[sp]:return n
   at=previous[sp]if previous[sp]!=n else point
   path=sorted(chain[sp]);assert at in path
   for j in path[path.index(at):]:
    if cs[j][3]>=score-d:break
    at=j
   return at
  m=locate(md,mergeroot);f=locate(fd,fpoint);mergeroot.append(m);fpoint.append(f);direct=rescued=0;kosher=None
  for red in reds:
   if m==n or m in past[red]:direct+=1;continue
   if kosher is None:kosher=[b for b in blues if m==n or m in chain[b]]
   if not any(red in past[b]for b in kosher):return dict(error='DepthRejected',row=i)
   rescued+=1
  out.append(dict(row=i,selected=sp,score=score,point=point,merge=m,finality=f,red_count=len(reds),direct=direct,kosher=rescued,kosher_blues=kosher or []))
 return dict(frames=out)
cases=[]
def add(name,ps,ws,k,points,md,fd,source_ids=None):
 hs=source_ids or [(i+1).to_bytes(32,'big')for i in range(len(ps))];cs=color(hs,ws,ps,k);report=diagnostic(ps,cs,points,md,fd);cases.append(dict(name=name,parents=ps,work=ws,k=k,points=points,md=md,fd=fd,ids=hs,colors=cs,expected=report))
add('actual321',parents,work,20,[0]*321,128,200,ids)
ps=[[],[0],[0],[0],[1,2,3],[1,2],[4,5],[5],[6,7],[6,7],[8,9],[10]];ws=[1,3,2,1,1,8,1,5,1,2,1,1]
for k in [0,1,2,3,4]:
 for d in [1,2,3,4,5,6,8]:add(f'synthetic_k{k}_d{d}',ps,ws,k,[0]*len(ps),d,d+2)
# A distinct synthetic complete DAG whose red is genuinely rescued by an
# eligible blue (not blanket allow when merge root is old).
ks=[[],[0],[0],[1,2],[2],[1,4],[4],[5],[3,4],[3,6],[7,9],[6,1],[6,5]];kw=[6,2,4,4,1,2,6,5,4,9,5,5,6]
add('synthetic_kosher_repair',ks,kw,1,[0]*len(ks),3,5)
assert cases[-1]['expected']['frames'][-1]['kosher']==1
# Move processing point only at final row so earlier state stays coherent.
# Covers pruning violation, point too recent, strict cutoff and point on DAG
# past but not the selected chain. All are synthetic diagnostic contexts.
for k in [1,2,4]:
 for point in [1,2,3,5,6,7,8,9,10]:
  add(f'synthetic_processing_point_{k}_{point}',ps,ws,k,[0]*(len(ps)-1)+[point],6,8)
add("synthetic_pruning_violation",[[],[0],[0],[1]],[1,1,1,1],1,[0,0,0,2],2,4)
assert any('error'in c['expected']and c['expected']['error']=='Pruning'for c in cases)
assert any('error'in c['expected']and c['expected']['error']=='DepthRejected'for c in cases)
# Provide actual full methods, unmodified; minimal typed graph/depth stores
# implement complete graph lookup. Nothing claims Rust node execution.
rs=r'''#![allow(dead_code)]
type Hash=usize;const ORIGIN:Hash=usize::MAX;
trait HashOrigin{fn is_origin(&self)->bool;}impl HashOrigin for Hash{fn is_origin(&self)->bool{*self==ORIGIN}}
#[derive(Clone)]struct GhostdagData{selected_parent:Hash,blue_score:u64,mergeset_blues:Vec<Hash>,mergeset_reds:Vec<Hash>}
#[derive(Clone)]struct Reach{parents:Vec<Vec<Hash>>,selected:Vec<Hash>}
impl Reach{
 fn is_chain_ancestor_of(&self,a:Hash,b:Hash)->bool{if a==ORIGIN{return true}let mut x=b;while x!=ORIGIN{if x==a{return true}x=self.selected[x]}false}
 fn is_dag_ancestor_of(&self,a:Hash,b:Hash)->bool{if a==ORIGIN{return true}if b==ORIGIN{return false}let mut seen=vec![false;self.parents.len()];let mut stack=vec![b];while let Some(x)=stack.pop(){if x==a{return true}if seen[x]{continue}seen[x]=true;stack.extend(self.parents[x].iter().copied());}false}
 fn is_dag_ancestor_of_any(&self,a:Hash,b:&mut impl Iterator<Item=Hash>)->bool{b.any(|b|self.is_dag_ancestor_of(a,b))}
 fn forward_chain_iterator(&self,a:Hash,b:Hash,inclusive:bool)->impl Iterator<Item=Hash>{assert!(self.is_chain_ancestor_of(a,b));let mut v=vec![];let mut x=b;while x!=a{v.push(x);x=self.selected[x]}v.push(a);v.reverse();if !inclusive{v.pop();}v.into_iter()}
}
struct GStore(Vec<GhostdagData>);impl GStore{fn get_blue_score(&self,h:Hash)->Option<u64>{self.0.get(h).map(|x|x.blue_score)}}
struct DStore(Vec<(Hash,Hash)>);impl DStore{fn merge_depth_root(&self,h:Hash)->Option<Hash>{self.0.get(h).map(|x|x.0)}fn finality_point(&self,h:Hash)->Option<Hash>{self.0.get(h).map(|x|x.1)}}
enum BlockDepthType{MergeRoot,Finality}
struct BlockDepthManager{merge_depth:u64,finality_depth:u64,genesis_hash:Hash,depth_store:DStore,reachability_service:Reach,ghostdag_store:GStore}
impl BlockDepthManager{DEPTH_METHODS}
#[derive(Debug)]enum RuleError{PruningViolation(Hash),ViolatingBoundedMergeDepth}type BlockProcessResult<T>=Result<T,RuleError>;
struct HeaderProcessingContext{gd:GhostdagData,known_direct_parents:Vec<Hash>,pruning_point:Hash,merge_depth_root:Option<Hash>,finality_point:Option<Hash>}
impl HeaderProcessingContext{fn ghostdag_data(&self)->&GhostdagData{&self.gd}}
struct HeaderProcessor{depth_manager:BlockDepthManager,reachability_service:Reach}
impl HeaderProcessor{CHECK_METHODS}
CONSTANTS
struct Bps<const BPS:u64>;impl<const BPS:u64> Bps<BPS>{BPS_METHODS}
fn scenario(case:usize,ps:Vec<Vec<Hash>>,colors:Vec<GhostdagData>,points:Vec<Hash>,md:u64,fd:u64){
 let n=ps.len();let reach=Reach{parents:ps.clone(),selected:colors.iter().map(|x|x.selected_parent).collect()};let mut processor=HeaderProcessor{reachability_service:reach.clone(),depth_manager:BlockDepthManager{merge_depth:md,finality_depth:fd,genesis_hash:0,depth_store:DStore(vec![]),reachability_service:reach,ghostdag_store:GStore(colors.clone())}};
 for i in 0..n{
  let gd=colors[i].clone();let mut ctx=HeaderProcessingContext{gd:gd.clone(),known_direct_parents:ps[i].clone(),pruning_point:points[i],merge_depth_root:None,finality_point:None};
  if i>0&&processor.check_pruning_violation(&ctx).is_err(){println!("error {} Pruning {}",case,i);return}
  if processor.check_bounded_merge_depth(&mut ctx).is_err(){println!("error {} DepthRejected {}",case,i);return}
  let m=ctx.merge_depth_root.unwrap();let f=ctx.finality_point.unwrap();let mut d=0;let mut rescued=0;let mut kosher=None;
  for &r in &gd.mergeset_reds{if processor.reachability_service.is_dag_ancestor_of(m,r){d+=1;continue}if kosher.is_none(){kosher=Some(processor.depth_manager.kosherizing_blues(&gd,m).collect::<Vec<_>>());}assert!(processor.reachability_service.is_dag_ancestor_of_any(r,&mut kosher.as_ref().unwrap().iter().copied()));rescued+=1;}
  let normal=|x|if x==ORIGIN{n}else{x};println!("frame {} {} {} {} {} {} {} {} {} {} {}",case,i,normal(gd.selected_parent),gd.blue_score,points[i],normal(m),normal(f),gd.mergeset_reds.len(),d,rescued,kosher.unwrap_or_default().iter().map(|b|b.to_string()).collect::<Vec<_>>().join(","));processor.depth_manager.depth_store.0.push((m,f));
 }
 println!("done {}",case);
}
fn main(){println!("profile {} {}",Bps::<10>::merge_depth_bound(),Bps::<10>::finality_depth());RUNS}
'''
rs=rs.replace('DEPTH_METHODS','\n'.join(method(src['depth'],n)for n in ('calc_merge_depth_root','calc_finality_point','calculate_block_at_depth','kosherizing_blues'))).replace('CHECK_METHODS',method(src['pre'],'check_pruning_violation')+'\n'+method(src['post'],'check_bounded_merge_depth')).replace('BPS_METHODS','\n'.join('const '+method(src['bps'],n)for n in ('merge_depth_bound','finality_depth'))).replace('CONSTANTS','\n'.join(re.search(fr'pub const {name}: [^;]+;',src['constants'])[0]for name in ('MERGE_DEPTH_DURATION','FINALITY_DURATION')))
runs=[]
for i,c in enumerate(cases):
 ps='vec!['+','.join('vec!'+str(x)for x in c['parents'])+']';g='vec!['+','.join('GhostdagData{selected_parent:'+('ORIGIN'if j==0 else str(x[0]))+',blue_score:'+str(x[3])+',mergeset_blues:vec!'+str(x[1])+',mergeset_reds:vec!'+str(x[2])+'}'for j,x in enumerate(c['colors']))+']'
 runs.append(f'scenario({i},{ps},{g},vec!{c["points"]},{c["md"]},{c["fd"]});')
rs=rs.replace('RUNS','\n'.join(runs));arr=lambda b:'['+','.join(str(x)for x in b)+']';hx=bytes.fromhex;hb=lambda b:'hex_bytes("'+b.hex()+'")'
helpers='''namespace kaspa.tn10_depth_gate
fn hex_bytes(s:str)->Vec<u8>{let out:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let b=s.byte(i*2+1);out.push((if a>=97{a-87}else{a-48})*16+(if b>=97{b-87}else{b-48}))};move out}
fn test_keys(ids:[u8],work:[u8])->Vec<kaspa.ghostdag_archive.BlockKey>{let out:Vec<kaspa.ghostdag_archive.BlockKey>=[];for i in 0..ids.len()/32{out.push(kaspa.ghostdag_archive.BlockKey{hash:vec(ids[i*32..i*32+32]),own_work_le:vec(work[i*24..i*24+24])})};move out}
'''
# Existing current source captured, do not use public peer. Verify body root
# identity independently with earlier hash oracle, fixed proof rechecked in Blood.
current=json.loads(check(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
cur=json.loads(check(bp/'cli-replay/public-tn10-same-block/source.json','cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f'))['blocks'][0];h=hx(current['header_hex']);id=hx(current['hash']);assert hashlib.blake2b(h,key=b'BlockHash',digest_size=32).digest()==id;nrefs=sum(len(t['inputs'])for t in cur['transactions'])
with tempfile.TemporaryDirectory(prefix='depth-gate-',dir=os.environ.get('BLOOD_DEPTH_TMP'))as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rs);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 out=subprocess.run([str(w/'oracle')],capture_output=True,text=True,check=True).stdout.splitlines();profile=out[0].split();assert profile==['profile','36000','432000']
 observed={i:{'frames':[]}for i in range(len(cases))}
 for l in out[1:]:
  x=l.split();i=int(x[1]);c=observed[i]
  if x[0]=='frame':
   d=dict(zip(('row','selected','score','point','merge','finality','red_count','direct','kosher'),map(int,x[2:11])));d['kosher_blues']=list(map(int,x[11].split(',')))if len(x)>11 else[];c['frames'].append(d)
  elif x[0]=='error':observed[i]=dict(error=x[2],row=int(x[3]))
  else:assert x[0]=='done'
 assert all(c['expected']==observed[i]for i,c in enumerate(cases));actual=observed[0]['frames'];assert len(actual)==321
 print('Compiled Rust original depth/pre-pruning/red gate + active BPS: all',len(cases),'scenarios matched; archive',len(actual),'rows, actual nonzero depth and finality points',sum(x['merge'] not in [0,321]for x in actual),sum(x['finality'] not in [0,321]for x in actual),'synthetic refusals',sum('error'in x for x in observed.values()),flush=True)
 lines=[helpers]
 for i,c in enumerate(cases[1:],1):
  off=[0];ed=[]
  for ps in c['parents']:ed.extend(ps);off.append(len(ed))
  init='let k=test_keys('+hb(b''.join(c['ids']))+','+hb(b''.join(n.to_bytes(24,'little')for n in c['work']))+')';call=f'evaluate(k,{off},{ed},{c["k"]},{c["md"]},{c["fd"]},{c["points"]})';e=c['expected']
  lines.extend([f'test "compiled original Rust case {c["name"]}" {{',init])
  if 'error'in e:lines.append(f'assert {call} is .Err(.{e["error"]}({e["row"]}))')
  else:
   lines+= [f'let .Ok(d)={call} else{{assert false;return}}','let rows=frames(d)',f'assert rows.len()=={len(e["frames"])}']
   for f in e['frames']:
    q=f'rows[{f["row"]}]';lines.append(f'assert {q}.row=={f["row"]}&&{q}.selected=={f["selected"]}&&{q}.score=={f["score"]}&&{q}.processing_point=={f["point"]}&&{q}.merge_root=={f["merge"]}&&{q}.finality_point=={f["finality"]}&&{q}.red_count=={f["red_count"]}&&{q}.red_direct=={f["direct"]}&&{q}.red_kosher=={f["kosher"]}&&{q}.kosherizing_blues=={f["kosher_blues"]}')
  lines.append('}')
 lines+=['test "actual TN10 body and fixed target still missing all authenticated depth and temporal history" {',f'let h={hb(h)};let id={hb(id)};let body=['+','.join(hb(hx(x))for x in current['tx_preimages'])+']','let .Ok(r)=wait_current(h,id,body,1798150300000) else{assert false;return}',f'assert r.block_id==id&&r.own_declared_target_pow&&r.body_isolated&&r.unresolved_inputs=={nrefs}&&r.merge_depth==36000&&r.finality_depth==432000','assert r.missing_processing_pruning_state&&r.missing_depth_store&&r.missing_authenticated_chain_ancestry&&r.missing_dag_and_red_roster&&r.missing_daa_pmt_context&&!r.current_authorized','assert wait_current(h,id,body,0) is .Err(.Prefix)','assert wait_current(h,Vec.filled(32,0u8),body,1798150300000) is .Err(.Identity)','assert wait_current(h,id,[],1798150300000) is .Err(.Body)','}']
 lines+=['test "incomplete source and processing points refuse before depth" {','let k=test_keys(Vec.filled(32,1u8),['+','.join(str(x)for x in [1]+[0]*23)+'])','assert evaluate(k,[0,0],[],1,0,2,[0]) is .Err(.Bounds)','assert evaluate(k,[0,0],[],1,2,1,[0]) is .Err(.Bounds)','assert evaluate(k,[0,0],[],1,1,2,[]) is .Err(.Bounds)','assert review_archive([]) is .Err(.Bounds)','assert review_archive(Vec.filled(321,Vec.filled(1,0u8))) is .Err(.SourcePin)','}']
 native=lines+['fn exact_raw()->Vec<Vec<u8>>{['+','.join(hb(x)for x in raw)+']}','test "actual original pre-pruning archive 321 header depth and finality" {','let .Ok(a)=review_archive(exact_raw()) else{assert false;return}','let frames=archive_frames(a)','assert frames.len()==321']
 for attr,blood in [('selected','selected'),('score','score'),('point','processing_point'),('merge','merge_root'),('finality','finality_point'),('red_count','red_count'),('direct','red_direct'),('kosher','red_kosher')]:native.append('let '+attr+'_expected:Vec<u64>='+str([f[attr]for f in actual]))
 native+=['for i in 0..321{let f=frames[i];assert f.row==i&&f.selected==selected_expected[i]&&f.score==score_expected[i]&&f.processing_point==point_expected[i]&&f.merge_root==merge_expected[i]&&f.finality_point==finality_expected[i]&&f.red_count==red_count_expected[i]&&f.red_direct==direct_expected[i]&&f.red_kosher==kosher_expected[i]}']
 for row in (283,320):
  r=actual[row];choice=lambda j:bytes([254])*32 if j==321 else ids[j];native.extend([f'let .Some(r{row})=archive_receipt(a,{row}) else{{assert false;return}}',f'assert r{row}.id=={hb(ids[row])}&&r{row}.selected_parent=={hb(choice(r["selected"]))}&&r{row}.merge_root=={hb(choice(r["merge"]))}&&r{row}.finality_point=={hb(choice(r["finality"]))}&&r{row}.processing_point=={hb(ids[0])}',f'assert r{row}.archive_scope_only&&r{row}.archive_pow_skipped&&!r{row}.temporal_context_verified&&!r{row}.full_header_valid&&!r{row}.current_authorized'])
 native+=['assert archive_receipt(a,321).is_none()','}']
 mods={'gd':('ghostdag-bounded-archive','coloring'),'reach':('reachability','reachability'),'header':('core-workspace/header','header hash parse'),'work':('block-work','work'),'pow':('pow-validation','pow target'),'prefix':('header-validity-lab','header_prefix'),'body':('core-workspace/body','parse'),'txcodec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'isolation':('transaction-validation','validation'),'blockbody':('block-body-validation','body_isolation'),'mass':('storage-mass','mass'),'coinbase':('coinbase-reward','coinbase params subsidies genesis'),'roster':('next-tn10-tx-context-integration','roster'),'review':(here.name,'depth')}
 for alias,(folder,names)in mods.items():
  dst=w/alias;dst.mkdir();manifest=(bp/folder/'package.blood').read_text();manifest=re.sub(r'\s*toolchain:\s*"0\.0\.22"','',manifest)
  if alias=='pow':manifest=manifest.replace('caps: []','caps: []\n    deps:[Dep{name:"kaspa_header_parser"}]')
  (dst/'package.blood').write_text(manifest)
  for name in names.split():shutil.copyfile(bp/folder/(name+'.blood'),dst/(name+'.blood'))
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n')
 for engine,tests in [('vm',lines)]+([('native',native)]if a.native else[]):
  (w/'review/fixtures.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check'],['blood','test','--engine',engine,'--timeout','360'],['blood','lint']]:subprocess.run(cmd,cwd=w,check=True)
 if a.evidence:a.evidence.write_text(json.dumps(dict(pin=pin,archive_sha256=arcsha,source_pin=source_pin,reference=ref,profile=[36000,432000],archive=actual,archive_ids=[x.hex()for x in ids],synthetic=[dict(name=c['name'],parents=c['parents'],work=c['work'],k=c['k'],points=c['points'],merge_depth=c['md'],finality_depth=c['fd'],rust=observed[i])for i,c in enumerate(cases)if i],current=dict(id=current['hash'],input_refs=nrefs,authorized=False),vm_test_count=sum(x.startswith('test ')for x in lines),native_test_count=sum(x.startswith('test ')for x in native)if a.native else None),indent=2)+'\n')
