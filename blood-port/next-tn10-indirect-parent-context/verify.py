#!/usr/bin/env python3
"""Pinned actual parent-builder and post-PoW set check: original archive and mock pruned fixtures."""
import argparse,gzip,hashlib,json,os,re,shutil,subprocess,tempfile,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--qualification-suffix',type=Path,required=True);p.add_argument('--native',action='store_true');p.add_argument('--evidence',type=Path);a=p.parse_args();here=Path(__file__).resolve().parent;bp=here.parent
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex
pin='2607c4629fe3eddad4e957247c6955358fc96e04';assert subprocess.check_output(['git','-C',str(a.upstream),'rev-parse','HEAD'],text=True).strip()==pin
def check(p,h):b=p.read_bytes();assert sha(b)==h,p;return b
refs={'parent':('consensus/src/processes/parents_builder.rs','718685cc2b92454640e45235011d2c76e194f619aca3db1226d77938893e931e'),'post':('consensus/src/pipeline/header_processor/post_pow_validation.rs','0858b59dd43b1435ee548ee5af97320fca6b8c70b9bde51b9cef49d5b016e970'),'header':('consensus/core/src/header.rs','386a4fe50109c203a62b2f2549bb3a8c651482dbac5537ec35c6795312005d33'),'pow':('consensus/pow/src/lib.rs','5bd2384bf40b6fe087d66c7227179450a02d928cf480b5a4338c7fde79bb10bb')};s={k:check(a.upstream/f,h).decode()for k,(f,h)in refs.items()}
def method(s,n):
 i=s.index('fn '+n);j=s.index('{',i)+1;d=1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
# Reuse previously verified independent actual fixed nonce oracle and
# canonical header byte encoder only; no tool installation or nonce search.
old=bp/'pow-validation/generate.py';ns={'__file__':str(old)};saved=sys.argv;sys.argv=[str(old)];exec(compile(check(old,'77054f42effae722d88dcccaeb938c7e4c1325ddd6465722317dee6700ea56e4').decode().split('# Published fixed custom-cSHAKE sample')[0],str(old),'exec'),ns);sys.argv=saved
old2=bp/'ghostdag-bounded-archive/generate.py';g={'__file__':str(old2)};exec(compile(check(old2,'4d89922791f930ebb41546b3fea1e288e63c04c6a599914e7fe2d30d7c8ae05d').decode().split('common=')[0],str(old2),'exec'),g)
le=g['le'];hbytes=g['hbytes'];pow_value=ns['pow_value'];decode=ns['decode']
arc=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';check(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(arc,'rt')as f:cfg=json.loads(next(f));hist=[json.loads(next(f))for _ in range(693)]
headers=[x['header']for x in hist];ids=[hx(x['hash'])for x in headers];byid={x:i for i,x in enumerate(ids)};raw=[hbytes(h)for h in headers];assert all(hashlib.blake2b(x,key=b'BlockHash',digest_size=32).digest()==ids[i]for i,x in enumerate(raw));suffix=check(a.qualification_suffix,'438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c');at=10;assert suffix[:10]==b'KBQUAL01'+le(693,2)
for b in raw:n=int.from_bytes(suffix[at:at+4],'little');assert n==len(b)and suffix[at+4:at+4+n]==b;at+=4+n
assert sha(b'KBQHED01'+le(len(raw))+b''.join(le(len(x))+x for x in raw))=='d4b894532232c80f0ab76ef9ed819f2b235e8a393c2042f491ebf2e8d18a36e4'
actual_levels=[[[byid[hx(x)]for x in l]for l in h['parentsByLevel']]for h in headers];actual_edges=[[]]+[l[0]for l in actual_levels[1:]];actual_pow=[];levels=[254];passes=0
for i,h in enumerate(headers[1:],1):
 pre=hashlib.blake2b(hbytes({**h,'timestamp':0,'nonce':0}),key=b'BlockHash',digest_size=32).digest();v,_=pow_value(pre,h['timestamp'],h['nonce']);n=int.from_bytes(v,'little');levels.append(max(254-n.bit_length(),0));passes+=n<=decode(h['bits']);actual_pow.append(v)
assert passes==0,passes
print('Independent fixed nonce proof levels',len(actual_pow),'target passes',passes,'max source level',max(levels[1:]),flush=True)
# Exact original upstream mocked pruned fixtures. Parse original test's
# header metadata/expected parents, not actual network pruned data.
def entries(n):
 text=method(s['parent'],n);v=text[text.index('let test_blocks = vec!['):text.index('let mut dag_builder')];out=[]
 for r in re.findall(r'TestBlock\s*\{(.*?)\}',v,re.S):
  tag=int(re.search(r'id:\s*(\d+)',r)[1]);lv=int(re.search(r'block_level:\s*(\d+)',r)[1]);direct=[int(x)for x in re.findall(r'\d+',re.search(r'direct_parents:\s*vec!\[([^]]*)\]',r)[1])];ind=r[r.index('expected_parents:'):];ls=[[int(x)for x in re.findall(r'\d+',q)]for q in re.findall(r'vec!\[([^\[\]]*)\]',ind)];assert ls[0]==direct;out.append((tag,lv,direct,ls))
 return out
up1=entries('test_calc_block_parents');up2=entries('test_multiple_pruned_parents');assert len(up1)==10 and len(up2)==3
# Fixture records: tag, measured block level (synthetic source-provided for
# source mock only), retained graph direct parent labels, declared layers.
fixtures=[dict(name='original_upstream_pruned_anticone',genesis=3000,point=1,max=250,pruned=[1001,1002,2001],nodes=[(1,0,[],[[1001],[1001],[1001],[1001],[1002]]),(3001,0,[],[[2001]]*5),(3002,0,[3001],[[3001],[2001],[2001],[2001],[2001]])]+up1,queries=[(tag,ps,ls)for tag,lv,ps,ls in up1]),dict(name='original_upstream_multiple_pruned',genesis=3000,point=1,max=250,pruned=[1001,1002],nodes=[(1,0,[],[[1001,1002],[1001,1002]])]+up2,queries=[(tag,ps,ls)for tag,lv,ps,ls in up2])]
# Typed standalone reduced Rust adapter, compile exact real methods.
# Ordered map/set, smallvec, graph storage and RLE expansion are minimal
# independent lookup containers; no actual daemon or RocksDB.
rs=r'''#![allow(dead_code)]
use std::{sync::Arc,collections::{HashMap,HashSet},marker::PhantomData,ops::Deref,cmp::max};type Hash=u64;type BlockLevel=u8;const ORIGIN:Hash=u64::MAX;struct BlockHasher;
trait CollectVec:Iterator+Sized{fn collect_vec(self)->Vec<Self::Item>{self.collect()}}impl<I:Iterator>CollectVec for I{}
trait Array{type Item;}impl<T,const N:usize>Array for[T;N]{type Item=T;}
struct SmallVec<A:Array>(Vec<A::Item>);impl<A:Array>SmallVec<A>{fn with_capacity(n:usize)->Self{Self(Vec::with_capacity(n))}fn push(&mut self,x:A::Item){self.0.push(x)}}impl<A:Array>Deref for SmallVec<A>{type Target=[A::Item];fn deref(&self)->&Self::Target{&self.0}}
macro_rules! smallvec{($($x:expr),*)=>{SmallVec(vec![$($x),*])}}
struct IndexMap<K,V,H>{v:Vec<(K,V)>,_h:PhantomData<H>}
impl<K:Eq,V,H>IndexMap<K,V,H>{fn insert(&mut self,k:K,v:V){if let Some(x)=self.v.iter_mut().find(|x|x.0==k){x.1=v}else{self.v.push((k,v))}}fn len(&self)->usize{self.v.len()}fn is_empty(&self)->bool{self.v.is_empty()}fn retain(&mut self,mut f:impl FnMut(&K,&mut V)->bool){self.v.retain_mut(|(k,v)|f(k,v))}fn iter(&self)->impl Iterator<Item=(&K,&V)>{self.v.iter().map(|(k,v)|(k,v))}fn keys(&self)->impl Iterator<Item=&K>{self.v.iter().map(|(k,_)|k)}}impl<K:Eq,V,H>FromIterator<(K,V)>for IndexMap<K,V,H>{fn from_iter<I:IntoIterator<Item=(K,V)>>(i:I)->Self{let mut r=Self{v:vec![],_h:PhantomData};for(k,v)in i{r.insert(k,v)}r}}
struct IndexSet<K,H>{v:Vec<K>,_h:PhantomData<H>}impl<K:Eq,H>IndexSet<K,H>{fn len(&self)->usize{self.v.len()}}impl<K:Eq,H>Extend<K>for IndexSet<K,H>{fn extend<I:IntoIterator<Item=K>>(&mut self,i:I){for k in i{if !self.v.contains(&k){self.v.push(k)}}}}impl<K:Eq,H>FromIterator<K>for IndexSet<K,H>{fn from_iter<I:IntoIterator<Item=K>>(i:I)->Self{let mut r=Self{v:vec![],_h:PhantomData};r.extend(i);r}}impl<K,H>IntoIterator for IndexSet<K,H>{type Item=K;type IntoIter=std::vec::IntoIter<K>;fn into_iter(self)->Self::IntoIter{self.v.into_iter()}}
trait ExpandRle<'a>:Iterator<Item=(usize,&'a[Hash])>+Sized{fn expand_rle(self)->std::vec::IntoIter<&'a[Hash]>{let mut p=0;let mut out=vec![];for(c,v)in self{for _ in p..c{out.push(v)}p=c;}out.into_iter()}}impl<'a,I:Iterator<Item=(usize,&'a[Hash])>>ExpandRle<'a>for I{}
#[derive(Clone,Debug,Default)]struct CompressedParents(Vec<(u8,Vec<Hash>)>);impl CompressedParents{COMPRESS_METHODS}
impl From<CompressedParents>for Vec<Vec<Hash>>{fn from(v:CompressedParents)->Self{v.expanded_iter().map(|x|x.to_vec()).collect()}}impl From<&CompressedParents>for Vec<Vec<Hash>>{fn from(v:&CompressedParents)->Self{v.expanded_iter().map(|x|x.to_vec()).collect()}}
#[derive(Clone)]struct Header{hash:Hash,parents_by_level:CompressedParents}impl Header{fn direct_parents(&self)->&[Hash]{self.parents_by_level.get(0).unwrap_or(&[])}}
#[derive(Clone)]struct HeaderWithBlockLevel{header:Arc<Header>,block_level:u8}struct Headers(HashMap<Hash,HeaderWithBlockLevel>);impl Headers{fn get_header_with_block_level(&self,h:Hash)->Option<HeaderWithBlockLevel>{self.0.get(&h).cloned()}fn get_header(&self,h:Hash)->Option<Arc<Header>>{self.0.get(&h).map(|x|x.header.clone())}}
struct Reach(HashMap<Hash,Vec<Hash>>);impl Reach{fn has_reachability_data(&self,h:Hash)->bool{self.0.contains_key(&h)}fn is_dag_ancestor_of(&self,a:Hash,b:Hash)->bool{assert!(self.has_reachability_data(a)&&self.has_reachability_data(b));let mut stack=vec![b];let mut seen=HashSet::new();while let Some(h)=stack.pop(){if h==a{return true}if seen.insert(h){stack.extend(self.0[&h].iter().copied())}}false}fn is_any_dag_ancestor(&self,a:&mut impl Iterator<Item=Hash>,b:Hash)->bool{a.any(|x|self.is_dag_ancestor_of(x,b))}fn is_dag_ancestor_of_any(&self,a:Hash,b:&mut impl Iterator<Item=Hash>)->bool{b.any(|x|self.is_dag_ancestor_of(a,x))}}
struct Roots(Vec<Hash>);impl Roots{fn read(&self)->&Vec<Hash>{&self.0}}struct Relations(Roots);impl Relations{fn get_children(&self,h:Hash)->Result<&Roots,()>{assert_eq!(h,ORIGIN);Ok(&self.0)}}
struct ParentsManager{max_block_level:BlockLevel,genesis_hash:Hash,headers_store:Headers,reachability_service:Reach,relations_service:Relations}impl ParentsManager{PARENT_METHODS}
struct HeaderProcessingContext{pruning_point:Hash}struct TwoDimVecDisplay(Vec<Vec<Hash>>);enum RuleError{UnexpectedIndirectParents(TwoDimVecDisplay,TwoDimVecDisplay)}type BlockProcessResult<T>=Result<T,RuleError>;struct HeaderProcessor{parents_manager:ParentsManager}impl HeaderProcessor{CHECK_METHOD}
struct Uint256([u8;32]);impl Uint256{fn bits(&self)->u32{for i in(0..32).rev(){let x=self.0[i];if x!=0{return (i as u32)*8+(8-x.leading_zeros())}}0}}
LEVEL_METHOD
fn comp(x:Vec<Vec<Hash>>)->CompressedParents{let mut p=CompressedParents::default();for l in x{p.push(l)}p}
fn scenario(i:usize,max:u8,genesis:Hash,point:Hash,nodes:Vec<(Hash,u8,Vec<Hash>,Vec<Vec<Hash>>)>,queries:Vec<(Hash,Vec<Hash>,Vec<Vec<Hash>>)>) {let roots=nodes.iter().filter(|x|x.2.is_empty()).map(|x|x.0).collect();let mut graph=HashMap::new();let mut headers=HashMap::new();for(tag,lv,dp,ls)in nodes{graph.insert(tag,dp);headers.insert(tag,HeaderWithBlockLevel{header:Arc::new(Header{hash:tag,parents_by_level:comp(ls)}),block_level:lv});}let p=HeaderProcessor{parents_manager:ParentsManager{max_block_level:max,genesis_hash:genesis,headers_store:Headers(headers),reachability_service:Reach(graph),relations_service:Relations(Roots(roots))}};for (tag,dp,ls) in queries{let actual=p.parents_manager.calc_block_parents(point,&dp);let values:Vec<Vec<Hash>>=actual.clone().into();let input=Header{hash:tag,parents_by_level:comp(ls)};assert!(p.check_indirect_parents(&mut HeaderProcessingContext{pruning_point:point},&input).is_ok());println!("parents {} {} {}",i,tag,values.iter().map(|l|l.iter().map(|x|x.to_string()).collect::<Vec<_>>().join(",")).collect::<Vec<_>>().join(";"));}}
fn main(){RUNS}
'''
rs=rs.replace('COMPRESS_METHODS','\n'.join(method(s['header'],n)for n in ('expanded_len','is_empty','get','expanded_iter','push'))).replace('PARENT_METHODS','\n'.join(method(s['parent'],n)for n in ('calc_block_parents','parents_at_level'))).replace('CHECK_METHOD',method(s['post'],'check_indirect_parents')).replace('LEVEL_METHOD',method(s['pow'],'calc_level_from_pow'))
rv=lambda x:'vec!['+','.join(rv(v)if isinstance(v,list)else str(v)for v in x)+']'
scenarios=[dict(name='actual693_header_first',genesis=0,point=0,max=254,pruned=[],nodes=[(i,levels[i],actual_edges[i],actual_levels[i])for i in range(693)],queries=[(i,actual_edges[i],actual_levels[i])for i in range(1,693)])]+fixtures
runs=[]
# Compile exact original fixed proof->block-level getter on each independent
# existing nonce result; native Blood recalculates those actual proofs itself.
for i,rawp in enumerate(actual_pow,1):runs.append(f'let l=calc_level_from_pow(Uint256({list(rawp)}),254);assert_eq!(l,{levels[i]});')
for i,c in enumerate(scenarios):
 nodes='vec!['+','.join(f'({tag},{lv},{rv(dp)},{rv(ls)})'for tag,lv,dp,ls in c['nodes'])+']';qs='vec!['+','.join(f'({tag},{rv(dp)},{rv(ls)})'for tag,dp,ls in c['queries'])+']';runs.append(f'scenario({i},{c["max"]},{c["genesis"]},{c["point"]},{nodes},{qs});')
for x in [bytes(32),bytes([1])+bytes(31),bytes(31)+bytes([128]),bytes(31)+bytes([64]),bytes([255])*32]:runs.append(f'assert_eq!(calc_level_from_pow(Uint256({list(x)}),254),{max(254-int.from_bytes(x,"little").bit_length(),0)});')
rs=rs.replace('RUNS','\n'.join(runs));hb=lambda b:'hex_bytes("'+b.hex()+'")';arr=lambda b:'['+','.join(map(str,b))+']'
helpers='''namespace kaspa.tn10_indirect_parents
fn hex_bytes(s:str)->Vec<u8>{let out:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let b=s.byte(i*2+1);out.push((if a>=97{a-87}else{a-48})*16+(if b>=97{b-87}else{b-48}))};move out}
'''
current=json.loads(check(bp/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
current_raw=hx(current['header_hex']);assert hashlib.blake2b(current_raw,key=b'BlockHash',digest_size=32).hexdigest()==current['hash'];current_levels=int.from_bytes(current_raw[2:10],'little');pos=10
for _ in range(current_levels):n=int.from_bytes(current_raw[pos:pos+8],'little');pos+=8+32*n
pos+=96;stamp=int.from_bytes(current_raw[pos:pos+8],'little');bits=int.from_bytes(current_raw[pos+8:pos+12],'little');nonce=int.from_bytes(current_raw[pos+12:pos+20],'little');pre_raw=current_raw[:pos]+bytes(8)+current_raw[pos+8:pos+12]+bytes(8)+current_raw[pos+20:];pre=hashlib.blake2b(pre_raw,key=b'BlockHash',digest_size=32).digest();curpow,_=pow_value(pre,stamp,nonce);assert int.from_bytes(curpow,'little')<=decode(bits);current_level=max(250-int.from_bytes(curpow,'little').bit_length(),0)

with tempfile.TemporaryDirectory(prefix='retained-parents-',dir=os.environ.get('BLOOD_DEPTH_TMP'))as tmp:
 w=Path(tmp);(w/'oracle.rs').write_text(rs);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024','-Awarnings',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True);out=subprocess.run([str(w/'oracle')],text=True,capture_output=True,check=True).stdout.splitlines();seen={i:{}for i in range(len(scenarios))}
 for l in out:
  _,i,j,z=l.split();i=int(i);j=int(j);seen[i][j]=[list(map(int,x.split(',')))for x in z.split(';')]
 for i,c in enumerate(scenarios):
  assert len(seen[i])==len(c['queries'])
  for tag,dp,ls in c['queries']:assert len(ls)==len(seen[i][tag]) and all(set(a)==set(b)for a,b in zip(ls,seen[i][tag]))
 total=sum(len(x)for x in seen[0].values());print('Actual compiled original Rust parent builder + indirect sets:',len(seen[0]),'original headers,',total,'expanded levels;',sum(len(seen[i])for i in [1,2]),'actual upstream pruned mock queries',flush=True)
 lines=[helpers]
 for j,c in enumerate(fixtures,1):
  nodes=c['nodes'];off=[0];edges=[];tagidx={x[0]:i for i,x in enumerate(nodes)}
  for tag,lv,dp,ls in nodes:edges.extend(tagidx[x]for x in dp);off.append(len(edges))
  vv='['+','.join(f'HeaderInfo{{tag:{tag},block_level:{lv},levels:{ls}}}'for tag,lv,dp,ls in nodes)+']';lines.extend([f'test "actual upstream pruned fixture {c["name"]}" {{',f'let nodes={vv};let .Ok(v)=open(nodes,{off},{edges},{c["pruned"]},{c["genesis"]},{c["max"]})else{{assert false;return}}'])
  for tag,dp,ls in c['queries']:
   expect=seen[j][tag];lines.extend([f'let .Ok(r{tag})=derive(v,{c["point"]},{dp})else{{assert false;return}}',f'assert r{tag}.levels=={expect}&&matches_declared(r{tag}.levels,{ls})'])
  if j==1:lines+=['assert r10.swapped&&r11.swapped&&r10.first_future_parent==1&&r11.first_future_parent==1','assert r10.ignored_pruned>0&&r10.pruned_reference_checks>0','assert !matches_declared(r10.levels,[[1],[1001]])','assert derive(v,1,[3001]) is .Err(.MissingPruningFuture)','assert derive(v,1,[1,2]) is .Err(.RelatedParents)','assert derive(v,9999,[1]) is .Err(.MissingHistory)']
  lines+= [f'assert open(nodes,{off},{edges},[],{c["genesis"]},{c["max"]}) is .Err(.MissingHistory)','}']
 # Source level conversion boundaries + genuine current fixed target only.
 ls=[bytes(32),bytes([1])+bytes(31),bytes(31)+bytes([128]),bytes(31)+bytes([64]),bytes([255])*32]
 lines+=['test "original fixed proof level bit width boundaries" {']+[f'assert proof_level({hb(x)},254)==.Some({max(254-int.from_bytes(x,"little").bit_length(),0)})'for x in ls]+['assert proof_level([],254).is_none()&&proof_level(Vec.filled(32,0u8),255).is_none()','}']
 lines+=['test "genuine current TN10 fixed target without retained ancestry remains blocked" {',f'let h={hb(hx(current["header_hex"]))};let id={hb(hx(current["hash"]))};let .Ok(r)=wait_current(h,id)else{{assert false;return}}',f'assert r.fixed_declared_pow&&r.own_level=={current_level}&&r.declared_levels=={current_levels}&&r.missing_authenticated_parent_levels&&r.missing_retained_graph&&r.missing_origin_child_roster&&r.missing_processing_pruning_point&&!r.current_authorized','assert wait_current(h,Vec.filled(32,0u8))is .Err(.Identity)','}']
 lines+=['test "expanded sets require equal cardinality and all levels" {','assert matches_declared([[1u64,2],[3]],[[2u64,1],[3]])','assert !matches_declared([[1u64,2],[3]],[[2u64,2],[3]])','assert !matches_declared([[1u64,2],[3]],[[2u64,1]])','}']
 native=lines+['test "original 693 header-first complete retained parent reconstruction" {','provide {std.sys.Host} {','let .Ok(f)=try std.sys.Fs.read_regular_bounded_nofollow("qualification.bin",437582)else{assert false;return};let raw=vb(f.view_of())','let .Ok(prev)=kaspa.header_first_depth.review_reference_replay(raw)else{assert false;return}','let z=review_archive(raw,prev);assert !(z is .Err(.Source));assert !(z is .Err(.Scope));assert !(z is .Err(.Identity));assert !(z is .Err(.Graph));assert !(z is .Err(.WrongLevels));assert !(z is .Err(.Proof));let .Ok(a)=z else{assert false;return}','let s=summary(a)',f'assert s.blocks==692&&s.expanded_levels=={total}&&s.fixed_pow_checked==692&&s.pow_met_target==0','assert s.archive_scope_only&&s.header_first_reference_schedule&&!s.producer_retention_authenticated&&!s.full_header_valid&&!s.current_authorized']
 native+=['let expected_levels:Vec<u64>='+str(levels),'let expected_parents:Vec<Vec<Vec<u64>>>='+str([[]]+[seen[0][i]for i in range(1,693)]),'for i in 1..693{let .Some(r)=at(a,i)else{assert false;return};assert r.block_level==expected_levels[i]&&r.levels==expected_parents[i]}']
 for row in (1,320,657,688,691,692):native.extend([f'let .Some(r{row})=at(a,{row})else{{assert false;return}}',f'assert r{row}.id=={hb(ids[row])}&&r{row}.block_level=={levels[row]}&&r{row}.levels=={seen[0][row]}&&r{row}.processing_point_row==0&&!r{row}.current_authorized'])
 native+=['raw[50]^=1;assert review_archive(raw,prev) is .Err(.Source)','}','}']
 prior=bp/'next-tn10-header-first-depth-replay';check(prior/'depth_core.blood','2f8a537fe5c55fb7b477ec5eafb9e8f7c37ab09b4e345785be5c76e92eafee45');check(prior/'replay.blood','963277ed534555c5397f1a385b5e5f92f49eadd727fa8deb4e77a2d54f341daf')
 mods={'gd':('scalable-pruning-proof-context','coloring'),'reach':('reachability','reachability'),'header':('core-workspace/header','header hash parse'),'work':('block-work','work'),'pow':('pow-validation','pow target'),'depth':('next-tn10-header-first-depth-replay','depth_core replay'),'review':(here.name,'parents archive')}
 for alias,(folder,names)in mods.items():
  dst=w/alias;dst.mkdir();m=(bp/folder/'package.blood').read_text();m=re.sub(r'\s*toolchain:\s*"0\.0\.22"','',m)
  if alias=='gd':m='Package{name:"kaspa_scalable_pruning_proof_context",src:".",caps:[]}'
  if alias=='pow':m=m.replace('caps: []','caps: []\n    deps:[Dep{name:"kaspa_header_parser"}]')
  if alias=='review':m=m.replace('caps:[],','caps:[],test_caps:[.Fs],',1)
  (dst/'package.blood').write_text(m)
  for n in names.split():shutil.copyfile(bp/folder/(n+'.blood'),dst/(n+'.blood'))
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods))+',toolchain:"0.0.22"}\n');(w/'qualification.bin').write_bytes(suffix)
 for engine,tests in [('vm',lines)]+([('native',native)]if a.native else[]):
  (w/'review/fixtures.blood').write_text('\n'.join(tests)+'\n')
  for cmd in [['blood','check'],['blood','test','--engine',engine,'--timeout','420'],['blood','lint']]:subprocess.run(cmd,cwd=w,check=True)
 if a.evidence:a.evidence.write_text(json.dumps(dict(pin=pin,refs=refs,source_sha256=sha(suffix),actual_headers=[dict(row=i,id=ids[i].hex(),level=levels[i],proof_le=actual_pow[i-1].hex(),declared=actual_levels[i],rust=seen[0][i])for i in range(1,693)],archive_expanded_levels=total,actual_upstream_synthetic_pruned=[dict(name=c['name'],genesis=c['genesis'],point=c['point'],pruned=c['pruned'],queries=seen[i])for i,c in enumerate(scenarios)if i],current=dict(id=current['hash'],pow_le=curpow.hex(),own_level=current_level,authorized=False),vm_test_count=sum(x.startswith('test ')for x in lines),native_test_count=sum(x.startswith('test ')for x in native)if a.native else None),separators=(',',':'))+'\n')
