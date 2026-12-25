"""Compile exact Rust orphan-root BFS and reconstruct genuine archive wires."""
import argparse, ast, hashlib, json, pathlib, re, shutil, subprocess, tempfile, gzip
D=pathlib.Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--port-root',type=pathlib.Path,required=True);p.add_argument('--upstream',type=pathlib.Path,required=True);p.add_argument('--rustc',type=pathlib.Path,required=True);p.add_argument('--verify',action='store_true');a=p.parse_args()
P=a.port_root;G='2607c4629fe3eddad4e957247c6955358fc96e04'
R=D.parent/'next-tn10-relay-orphan-progression';assert sha((R/'relay.blood').read_bytes())=='8a324a741fb16fdd2e2d7530ad4e26fdf3abe5d6944c4faac56ee25128fbdbf9';assert sha((R/'VECTORS.json').read_bytes())=='dbf148a89d6901b75dbcfa2c3785bcac2933f8b30e6ccec93514b5443e47741c'
B=P/'next-tn10-ibd-body-progression';assert sha((B/'SHA256SUMS').read_bytes())=='009b39bcb4955dbaf731c283059fa1bc52ea685e90b007ae20cb49997d6cfab0'
def parse(d):
 out={};m=json.loads((d/'VECTORS.json').read_text())
 for l in (d/'vectors.blood').read_text().splitlines():
  z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',l)
  if z:
   b=bytes(ast.literal_eval(z.group(2)));assert sha(b)==m['vectors'][z.group(1)]['sha256'];out[z.group(1)]=b
 assert len(out)==len(m['vectors']);return out
bv=parse(B);rv=parse(R);v={k:rv[k] for k in ['genesis','cap_pin','cap_locator','cap_done','cap_block','cap_body','req_genesis400','actual_genesis_relay400']}
source=P/'tn10-header-bundle-context/public-header-bundle.json.gz';blob=source.read_bytes();heads=json.loads(gzip.decompress(blob))['rows']
parents={}
for i,k in enumerate('abc'):
 r=heads[i];h=bv[k];assert r['id']==h.hex()
 v[k]=h;parents[k]=[bytes.fromhex(x)for x in r['header']['parents'][0]['parentHashes']]
 assert hashlib.blake2b(bv['canonical_'+k],key=b'BlockHash',digest_size=32).digest()==h
 assert bv['canonical_'+k][10:18]==len(parents[k]).to_bytes(8,'little')
 assert bv['canonical_'+k][18:18+32*len(parents[k])]==b''.join(parents[k])
assert parents['c']==[v['a'],v['b']] and len(set(parents['a'])&set(parents['b']))==2
source_pins={}
def src(path):
 r=subprocess.check_output(['git','-C',str(a.upstream),'show',G+':'+path]);source_pins[path]=sha(r);return r
rs=src('protocol/flows/src/flowcontext/orphans.rs').decode()
src('protocol/flows/src/v10/blockrelay/flow.rs');src('consensus/core/src/blockstatus.rs')
def extract(s,needle):
 start=s.index(needle);lo=s.index('{',start);i=lo+1;depth=1
 while depth:
  depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[start:i]
exact=extract(rs,'async fn get_orphan_roots(&self')
assert 'status.is_none_or(|s| s.is_header_only())' in exact
protoc=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13');assert protoc
cases=[('c',[]),('c',['a']),('c',['b']),('c',['a','b']),('c',['b','a']),('a',['b','c']),('b',['a','c']),('a',[]),('b',[])]
def lit(b):return '['+','.join(map(str,b))+']'
def vec(xs):return 'vec!['+','.join(lit(x)for x in xs)+']'
rust='''use std::{collections::{HashMap,HashSet,VecDeque},future::Future,task::{Context,Poll,Waker}};
type Hash=[u8;32];
struct Header(Vec<Hash>); impl Header {fn direct_parents(&self)->&[Hash]{&self.0}}
struct Block{header:Header} struct OrphanBlock{block:Block}
struct OrphanBlocksPool{orphans:HashMap<Hash,OrphanBlock>}
#[derive(Clone,Copy)] struct Status; impl Status{fn is_header_only(&self)->bool{false}}
struct ConsensusProxy{genesis:Hash}
impl ConsensusProxy{ async fn async_get_block_status(&self,h:Hash)->Option<Status>{if h==self.genesis{Some(Status)}else{None}} }
enum FindRootsOutput{Roots(Vec<Hash>,HashSet<Hash>),NoRoots(HashSet<Hash>)}
impl OrphanBlocksPool {
'''+exact+'''
}
fn run<F:Future>(f:F)->F::Output {let mut p=std::pin::pin!(f);let mut c=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut c){Poll::Ready(x)=>x,Poll::Pending=>panic!("oracle stateless future must complete")}}
fn hex(h:&Hash)->String{h.iter().map(|x|format!("{:02x}",x)).collect()}
fn main(){
'''
for i,(target,pool) in enumerate(cases):
 rust+='let mut orphans=HashMap::new();\n'
 for k in pool:rust+=f'orphans.insert({lit(v[k])},OrphanBlock{{block:Block{{header:Header({vec(parents[k])})}}}});\n'
 rust+=f'let pool=OrphanBlocksPool{{orphans}};let consensus=ConsensusProxy{{genesis:{lit(v["genesis"])}}};\n'
 rust+=f'let o=run(pool.get_orphan_roots(&consensus,VecDeque::from({vec(parents[target])})));\n'
 rust+='let (roots,anc)= match o {FindRootsOutput::Roots(r,a)=>(r,a),FindRootsOutput::NoRoots(a)=>(vec![],a)};let mut anc:Vec<_>=anc.into_iter().collect();anc.sort();println!("{}|{}",roots.iter().map(hex).collect::<Vec<_>>().join(","),anc.iter().map(hex).collect::<Vec<_>>().join(","));\n'
rust+='}\n'
with tempfile.TemporaryDirectory(prefix='relay-dependency-oracle-') as w:
 t=pathlib.Path(w);(t/'roots.rs').write_text(rust)
 subprocess.run([str(a.rustc),'--edition=2021',str(t/'roots.rs'),'-o',str(t/'roots')],check=True)
 result=subprocess.check_output([str(t/'roots')],text=True).splitlines();assert len(result)==len(cases)
 for k in ['p2p.proto','messages.proto']:(t/k).write_bytes(src('protocol/p2p/proto/'+k))
 def q(x):return '"'+''.join(f'\\{b:03o}'for b in x)+'"'
 def hf(n,x):return f'{n} {{ bytes:{q(x)} }}'
 def env(n,txt='',req=0,resp=0):
  text=f'{n} {{ {txt} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')
  return subprocess.check_output([protoc,'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 def var(raw,p):
  n=0;shift=0
  while True:
   b=raw[p];p+=1;n|=(b&127)<<shift
   if b<128:return n,p
   shift+=7
 def sub(raw,field):
  k,p=var(raw,0);assert k==field*8+2
  n,p=var(raw,p);assert p+n<=len(raw);return raw[p:p+n]
 for i,k in enumerate('abc'):
  route=400+i
  ht=subprocess.check_output([protoc,'-I'+str(t),'--decode=protowire.BlockHeader','p2p.proto'],input=bv['header_'+k]).decode()
  bt=subprocess.check_output([protoc,'-I'+str(t),'--decode=protowire.BlockBodyMessage','p2p.proto'],input=sub(bv['body_'+k+'81'],57)).decode()
  v['inv_'+k]=env('invRelayBlock',hf('hash',v[k]))
  v['req_'+k]=env('requestRelayBlocks',hf('hashes',v[k]),req=route)
  v['block_'+k]=env('block','header { '+ht+' } '+bt,resp=route)
  v['loc_req_'+k]=env('requestBlockLocator',hf('highHash',v[k])+' limit:9',req=route)
  # Explicit fabricated locator genesis claim to prove BFS ignores it.
  v['loc_'+k]=env('blockLocator',hf('hashes',v[k])+' '+hf('hashes',v['genesis']),resp=route)
  v['loc_no_genesis_'+k]=env('blockLocator',hf('hashes',v[k]),resp=route)
metadata=[]
for i,((target,pool),line) in enumerate(zip(cases,result)):
 roots,ancs=line.split('|');roots=[bytes.fromhex(x)for x in roots.split(',')if x];ancs=[bytes.fromhex(x)for x in ancs.split(',')if x]
 # Independent check of exact BFS ordering plus actual shared-parent dedup.
 waiting=parents[target].copy();seen=waiting.copy();exp=[];ar=[];poolmap={v[k]:parents[k]for k in pool}
 for cur in waiting:
  if cur in poolmap:
   ar.append(cur)
   for p in poolmap[cur]:
    if p not in seen:seen.append(p);waiting.append(p)
  elif cur!=v['genesis']:exp.append(cur)
 assert roots==exp and sorted(ar)==ancs
 v[f'roots_{i}']=b''.join(roots);v[f'ancestors_{i}']=b''.join(ar);v[f'visited_{i}']=b''.join(seen)
 metadata.append({'target':target,'pool':pool,'roots':[x.hex()for x in roots],'ancestors_sorted':[x.hex()for x in ancs]})
out='namespace kaspa.relaydeps\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}'for k,x in v.items())+'\n'
m={'scope':'Actual archived A/B/C canonical headers and complete bodies; source-bound illustrative original-protobuf relay captures with fabricated locator genesis claims only. Rust BFS uses exact extracted upstream method with typed pure input stubs, no live node/consensus.','upstream':G,'source_sha256':source_pins,'archive_headers_sha256':sha(blob),'body_ledger_sha256':sha((B/'SHA256SUMS').read_bytes()),'relay_vector_manifest_sha256':sha((R/'VECTORS.json').read_bytes()),'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_method_source_sha256':sha(exact.encode()),'rust_oracle_source_sha256':sha(rust.encode()),'cases':metadata,'vectors':{k:{'bytes':len(x),'sha256':sha(x)}for k,x in v.items()}}
if a.verify:
 assert (D/'vectors.blood').read_text()==out and json.loads((D/'VECTORS.json').read_text())==m
else:
 (D/'vectors.blood').write_text(out);(D/'VECTORS.json').write_text(json.dumps(m,indent=2)+'\n')
print(len(cases),'compiled exact Rust BFS cases;',len(v),'vectors')
