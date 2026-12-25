#!/usr/bin/env python3
"""Archive consumer: original immutable header/body data, compiled pinned Rust, Blood raw payload review."""
import argparse,gzip,hashlib,itertools,json,os,shutil,subprocess,tempfile,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;B=P/'next-tn10-trusted-data-boundary'
def pin(path,digest):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==digest,path;return b
def sect(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
def rust(root):
 pr=pin(root/'consensus/src/processes/ghostdag/protocol.rs','dbfd1297d2f10daa35b200ad1fe579acd7b9ecb93498f0e422c1dd0ac4e6a16a').decode()
 gs=pin(root/'consensus/src/model/stores/ghostdag.rs','9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4').decode()
 ap=pin(root/'consensus/src/processes/pruning_proof/apply.rs','f37466ddc447d27c9d8cad759af156a4e5ddb4597d436c41ee8a168d26f04ebb').decode()
 bu=pin(root/'protocol/p2p/src/convert/model/trusted.rs','1e6b2e5e3362190fa8485f889105c6f15a0a79a2ba1cb2851774a820e1efca60').decode()
 seq=pin(root/'consensus/src/model/services/seq_commit_accessor.rs','2dd18ece15612dccc14ac6124c9e73811d9d2b17f5fa2c446081d43170ffe2d9').decode()
 ord=pin(root/'consensus/src/processes/ghostdag/ordering.rs','8b6716afbaddd2becd1910e8d80108747daaa97970669cb50c22ff0fca0dc47f').decode()
 t=(H/'oracle.template.rs').read_text()
 replacements={
 'NEW':sect(gs,'    pub fn new_with_selected_parent(','    pub fn mergeset_size('),
 'ADD':sect(gs,'    pub fn add_blue(','\n}\npub trait GhostdagStoreReader'),
 'SELECT':sect(pr,'    pub fn find_selected_parent(','    /// Runs the GHOSTDAG protocol'),
 'COLOR':sect(pr,'    fn ghostdag_from_mergeset(','\n}\n\n/// Chain block'),
 'TYPES':pr[pr.index('/// Chain block'):],
 'SORTABLE':sect(ord,'#[derive(','impl<T: GhostdagStoreReader').replace(', Serialize, Deserialize',''),
 'BUILD':sect(bu,'    pub fn build_trusted_subdag(','\n}\n\n/// A block with DAA/Ghostdag indices'),
 'CHAIN':sect(ap,'    fn verify_and_build_chain_segment_map(','\n}\n\n#[cfg(test)]'),
 'SANITY':sect(ap,'        // Sanity check\n','        // Populate ghostdag_store').split('// Sanity check\n',1)[1],
 'THRESHOLD':sect(seq,'pub fn seq_commit_within_threshold','#[derive(Copy, Clone)]')}
 for k,v in replacements.items():t=t.replace('/*'+k+'*/',v)
 return t
# Prior verified source helper is pinned independently and only pure functions
# used; no generated tests or Rust outputs supply the archive context.
pin(B/'verify.py','30d24147be2c771aad0b5aaf3700445de30c37440c97f640cf28715aa4964494')
sys.path.insert(0,str(B))
# module name is __main__ on direct invocation; import via exact file path.
import importlib.util
sp=importlib.util.spec_from_file_location('producer_verifier',B/'verify.py');producer=importlib.util.module_from_spec(sp);sp.loader.exec_module(producer)
def vector(x):return [str(len(x))]+list(map(str,x))
def var(n):
 b=bytearray()
 while n>127:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def field(n,b):return var(n*8+2)+var(len(b))+b
def integer(n,v):return var(n*8)+var(v)if v else b''
def hf(n,b):return field(n,field(1,b))
def read_fields(b):
 i=0
 def take():
  nonlocal i
  v=0;s=0
  while True:
   n=b[i];i+=1;v|=(n&127)<<s
   if n<128:return v
   s+=7;assert s<70
 while i<len(b):
  k=take();assert k%8==2
  n=take();assert i+n<=len(b);yield k//8,b[i:i+n];i+=n
def own(bits):
 shift=(bits>>24)-3;m=bits&0xffffff
 target=((m<<(8*shift))if shift>=0 else(m>>(-8*shift)))&((1<<256)-1)
 assert 0<target<(1<<256)-1
 return (1<<256)//(target+1)
def read_source(root,count):
 rows,raw,sourcepin=producer.source(root,count)
 archive=root/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 with gzip.open(archive,'rt')as f:
  next(f);heads=[json.loads(next(f))['header']for _ in range(count)]
 bodies=json.loads(pin(P/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'))['source_rows']
 past=[];blue_past=[];sizes=[]
 for r,h,rd in zip(rows,heads,raw):
  i=r['row'];ps=r['ps'];pa={i}.union(*(past[j]for j in ps));past.append(pa)
  assert r['work']<2**64 and own(h['bits'])<2**64
  if not i:blue_past.append(set());sizes.append({});continue
  s=r['sp'];live=blue_past[s]|set(r['bl'])
  def anti(a,b):return a not in past[b]and b not in past[a]
  changed=set(r['bl'])|{j for c in r['bl'][1:]for j in live if anti(c,j)}
  sizes.append({j:sum(anti(j,b)for b in live)for j in changed})
  assert len(live)==r['score'];blue_past.append(live)
  assert bytes.fromhex(bodies[i-1]['header_preimage'])==rd[1] and bodies[i-1]['id']==rd[0]
 return rows,raw,sourcepin,heads,bodies,past,sizes
def rust_input(rows,heads,cases):
 w=[str(len(rows))]
 for r,h in zip(rows,heads):w.extend([r['id'],str(r['work']),str(r['score']),str(h['bits']),str(own(h['bits'])),str(r['sp'])]+vector(r['ps'])+vector(r['bl'])+vector(r['red']))
 return ' '.join(w)+'\n'+'\n'.join(' '.join([str(i)]+vector(e['bodies'])+vector(e['metadata'])+vector(e['tail']))for i,e in cases)+'\n'
def csv(v):return ','.join(map(str,v))
def fmt_sizes(d):return ','.join(f'{i}:{d[i]}'for i in sorted(d))
def rust_expected(rows,sizes,cases,past):
 lines=[f"G|{r['score']}|{r['work']}|{r['sp']}|{csv(r['bl'])}|{csv(r['red'])}|{fmt_sizes(sizes[i])}" for i,r in enumerate(rows)]
 all_expected=[];n=len(rows)
 for pt,e in cases:
  meta=e['metadata'];body=e['bodies'];tail=e['tail'];seen=set(meta)
  order=sorted(body+[i for i in meta if i not in body],key=lambda i:rows[i]['work'])
  cur=pt;chain=[];parents=[];context=rows[rows[pt]['sp']]['score']
  while cur<n and rows[cur]['score']+200>context and rows[cur]['ps']:
   chain.append(cur);par=rows[cur]['ps'][0];parents.append(par);assert par==rows[cur]['sp'];cur=par
  lines.append(f'P|{csv(order)}|{csv(chain)}|{csv(parents)}')
  pruned=fallback=0
  for i in order:
   r=rows[i];s=r['sp'];new_s=s if s in seen else n
   if s<n and new_s==n:fallback+=1
   b=[j for j in r['bl']if j in seen];red=[j for j in r['red']if j in seen];sz={j:v for j,v in sizes[i].items()if j in seen}
   pruned+=len(r['bl'])+len(r['red'])+len(sizes[i])-len(b)-len(red)-len(sz)
   lines.append(f"T|{i}|{str(i in body).lower()}|{new_s}|{csv(b)}|{csv(red)}|{fmt_sizes(sz)}")
  lines.append(f'N|{5+any(pt in p and i!=pt for i,p in enumerate(past))}')
  all_expected.append(dict(order=order,chain=chain,parents=parents,raw_sizes=sum(len(sizes[i])for i in meta),pruned=pruned,fallback=fallback))
 return lines,all_expected
def pack_fixture(root,rows,raw,heads,bodies,sizes,point,e):
 protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
 schema=root/'protocol/p2p/proto';pin(schema/'p2p.proto','6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4')
 hx=bytes.fromhex;ids=[hx(r['id'])for r in rows];n=len(rows)
 def q(b):return '"'+''.join('\\%03o'%x for x in b)+'"'
 def head(i):
  h=heads[i];p=[f'{k}: {h[k]}'for k in ['version','timestamp','bits','nonce','daaScore','blueScore']]
  p.append('blueWork: '+q(hx(h['blueWork'])))
  p.extend(k+' { bytes: '+q(hx(h[k]))+' }'for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'])
  cum=0
  for lv,g in itertools.groupby(h['parentsByLevel']):
   cum+=sum(1 for _ in g);p.append(f'parents {{ cumulativeLevel: {cum} '+' '.join('parentHashes { bytes: '+q(hx(x))+' }'for x in lv)+' }')
  return subprocess.check_output([protoc,f'-I{schema}','--encode=protowire.BlockHeader','p2p.proto'],input=' '.join(p).encode())
 heads_wire={i:head(i)for i in set(e['metadata']+e['tail']+e['bodies'])}
 def meta(i,kind=None):
  r=rows[i];sp=r['sp'];s=r['score'];work=r['work'];bl=r['bl'][:];red=r['red'][:];sz=dict(sizes[i])
  if kind=='sp':sp=0 if sp!=0 else 1
  if kind=='work':work+=1
  if kind=='score':s+=1
  if kind=='merge':red.append(bl.pop())
  if kind=='sizes':j=next(iter(sz));sz[j]=(sz[j]+1)%21
  g=integer(1,s)+field(2,work.to_bytes(24,'big').lstrip(b'\0'))+hf(3,ids[sp]if sp<n else bytes([254])*32)
  g+=b''.join(hf(4,ids[j])for j in bl)+b''.join(hf(5,ids[j])for j in red)
  g+=b''.join(field(6,hf(1,ids[j])+integer(2,z))for j,z in sorted(sz.items()))
  return field(1,field(1,heads_wire[i])+field(2,g))
 def mkbody(i):
  tx=list(read_fields(hx(bodies[i-1]['body_wire'])));assert tx and all(k==1 for k,_ in tx)
  return b''.join(field(2,b)for _,b in tx)
 def entry(i,full=True,bad=False):
  return field(1,field(1,heads_wire[i])+(mkbody(next(j for j in range(1,n)if mkbody(j)!=mkbody(i)) if bad else i)if full else b''))
 chunks=[meta(i)for i in e['metadata']]
 ent=[entry(i)for i in e['bodies']]+[entry(i,False)for i in e['tail']]
 # Raw fault probes preserve actual source except the tested alteration.
 index=e['metadata'].index(point)
 changes=[('metadata_missing',chunks[:-1],ent,'MetadataRoster'),('metadata_duplicate',chunks+[chunks[0]],ent,'MetadataRoster')]
 for kind,error in [('sp','SelectedParent'),('work','MetadataDecode'),('score','MetadataDecode'),('merge','MergeRoles'),('sizes','AnticoneSizes')]:
  m=chunks[:];m[index]=meta(point,kind);changes.append((kind,m,ent,error))
 x=ent[:];x[0],x[1]=x[1],x[0];changes.append(('body_order',chunks,x,'BodyRoster'))
 x=ent[:];x[0]=entry(point,False);changes.append(('body_missing',chunks,x,'BodyRoster'))
 # Actual different archive tx commitment; compare body bytes to ensure distinct.
 x=ent[:];x[0]=entry(point,True,True);assert x[0]!=ent[0];changes.append(('body_wrong_tx',chunks,x,'BodyDecode'))
 if len(e['tail'])>1:
  x=ent[:];x[-1],x[-2]=x[-2],x[-1];changes.append(('tail_order',chunks,x,'TailRoster'))
 return chunks,ent,changes
def tests(raw,pin,rows,cases,expected,fixtures,engine):
 out=['namespace kaspa.archive_authority','fn cx(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let b=s[2*j+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};v}']
 lit=lambda x:'cx(b"'+x.hex()+'")'
 bits=lambda x:'['+','.join(lit(y)for y in x)+']'
 out.append('fn archive_headers()->Vec<HeaderInput>{let input:Vec<HeaderInput>=[]')
 for i,d in raw:out.append(f'input.push(HeaderInput{{id:cx(b"{i}"),preimage:{lit(d)}}})')
 out.append('move input}')
 for a,((pt,e),x,(chunks,ent,changes))in enumerate(zip(cases,expected,fixtures)):
  out += [f'fn chunks{a}()->Vec<Vec<u8>>{{{bits(chunks)}}}',f'fn entries{a}()->Vec<Vec<u8>>{{{bits(ent)}}}']
  for j,(name,m,t,err)in enumerate(changes):
   # Reuse unchanged rows instead of many copies of long vectors in compiler.
   if m!=chunks:
    if name=='metadata_missing':body=f'let old=chunks{a}();let v:Vec<Vec<u8>>=[];for i in 0..old.len()-1{{v.push(old[i].clone())}};move v'
    elif name=='metadata_duplicate':body=f'let v=chunks{a}();v.push(v[0].clone());move v'
    else:
     i=next(i for i in range(len(m))if m[i]!=chunks[i]);body=f'let v=chunks{a}();v[{i}]={lit(m[i])};move v'
    out.append(f'fn meta{a}_{j}()->Vec<Vec<u8>>{{{body}}}')
   if t!=ent:
    dif=[i for i in range(len(t))if t[i]!=ent[i]]
    body=f'let v=entries{a}();'+''.join(f'v[{i}]={lit(t[i])};'for i in dif)+'move v'
    out.append(f'fn entry{a}_{j}()->Vec<Vec<u8>>{{{body}}}')
  # Native checks all actual rows. VM reduced actual prefix + all controls.
  out += [f'test "actual trusted consumer archive point {pt} pinned metadata, bodies, chain and retained projection" {{',
    'let input=archive_headers()',f'let pin=cx(b"{pin}")','let .Ok(a)=open_archive(.CustomPruning,input,pin) else{assert false;return}',
    f'let point=input[{pt}].id.clone()',f'let .Ok(r)=consume_archive_trusted(a,point,pin,chunks{a}(),entries{a}()) else{{assert false;return}}','let s=consumer_summary(r)']
  for key,val in [('metadata_rows',e['metadata']),('full_body_rows',e['bodies']),('header_tail_rows',e['tail']),('sorted_retained_rows',x['order']),('chain_rows',x['chain']),('chain_parents',x['parents']),('raw_antichain_sizes',x['raw_sizes']),('pruned_refs',x['pruned']),('parent_fallbacks',x['fallback'])]:
   out.append(f'assert s.{key}=={val}')
  out+=['assert s.archive_only&&!s.current_import_allowed && s.point==point && s.archive_pin==pin','assert current_consumer_authority(r) is .Err(.CurrentScope)','}']
  for j,(name,m,t,err)in enumerate(changes):
   # Keep the full large source test to positive + essential distinct controls;
   # all negative controls execute in small VM scope and native point206.
   if engine=='native' and a>0:continue
   mcall=f'chunks{a}()'if m==chunks else f'meta{a}_{j}()'
   tcall=f'entries{a}()'if t==ent else f'entry{a}_{j}()'
   out += [f'test "archive point {pt} rejects {name}" {{','let input=archive_headers()',f'let pin=cx(b"{pin}")','let .Ok(a)=open_archive(.CustomPruning,input,pin) else{assert false;return}',f'let point=input[{pt}].id.clone()',f'assert consume_archive_trusted(a,point,pin,{mcall},{tcall}) is .Err(.{err})','}']
  out+= [f'test "archive point {pt} refuses substituted source pin" {{','let input=archive_headers()',f'let pin=cx(b"{pin}")','let .Ok(a)=open_archive(.CustomPruning,input,pin) else{assert false;return}',f'let point=input[{pt}].id.clone()',f'assert consume_archive_trusted(a,point,Vec.filled(32,0u8),chunks{a}(),entries{a}()) is .Err(.WrongArchive)','}']
 return '\n'.join(out)+'\n'
def stage(t,test):
 names=["peer-ibd-session/deps/block-transport/body","peer-ibd-session/deps/block-transport/deps/transaction-codec","peer-ibd-session/deps/block-transport/deps/merkle","peer-ibd-session/deps/block-transport/deps/peer-header/transport","peer-ibd-session/deps/block-transport/deps/peer-header/deps/header-parser","peer-message-stream/stream","peer-message-stream/deps/peer-handshake","peer-message-stream/deps/p2p-codec","peer-message-stream/deps/grpc-record"]
 sourcepins=json.loads((H/'source-ledger.json').read_text())
 def copy(p,target):
  rel=str(p.relative_to(P));b=pin(p,sourcepins[rel]);target.write_bytes(b)
 for name in names:
  d=t/name;d.mkdir(parents=True)
  for file in sorted((P/name).glob('*.blood')):
   if not file.name.endswith('_tests.blood'):copy(file,d/file.name)
 adapter=t/'adapter';adapter.mkdir()
 for fn in ('wire.blood','session.blood','package.blood'):copy(P/'pruning-trusted-data-transport'/fn,adapter/fn)
 shutil.copyfile(H/'projection.blood',adapter/'archive_projection.blood')
 archive=t/'consumer';archive.mkdir()
 for fn in ('authority.blood','coloring.blood','work.blood'):copy(P/'archive-ancestry-authority'/fn,archive/fn)
 copy(B/'roster.blood',archive/'roster.blood')
 shutil.copyfile(H/'consumer.blood',archive/'consumer.blood')
 # Exact duplicate header parser source lives only in wire dependency.
 for fn in ('hash.blood','header.blood','parse.blood'):
  assert (P/'archive-ancestry-authority'/fn).read_bytes()==(P/names[4]/fn).read_bytes()
 pkg=(H/'package.blood').read_text().replace('Dep {name:"kaspa_pruning_trusted_data_transport"}','Dep {name:"kaspa_pruning_trusted_data_transport"},Dep {name:"kaspa_header_parser"}')
 (archive/'package.blood').write_text(pkg)
 (archive/'actual_tests.blood').write_text(test)
 (t/'workspace.blood').write_text('Workspace { members: ['+','.join('"'+n+'"'for n in names+['adapter','consumer'])+'] }\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',required=True,type=Path);ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');ap.add_argument('--engine',choices=['native','vm','both'],default='both');a=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 def run(cmd,**kw):return subprocess.run(cmd,env=env,check=True,**kw)
 with tempfile.TemporaryDirectory(prefix='trusted-consumer-')as d:
  t=Path(d);p=t/'oracle.rs';p.write_text(rust(a.rust_root));run([a.rustc,'--version']);run([a.rustc,'--edition=2024','-A','warnings',p,'-o',t/'oracle'])
  for engine,count,points in [('native',221,[206,220]),('vm',25,[1])]:
   if a.engine not in (engine,'both'):continue
   rows,raw,sourcepin,heads,bodies,past,sizes=read_source(a.rust_root,count)
   cases=[(i,producer.reference(rows,i))for i in points]
   expected,extra=rust_expected(rows,sizes,cases,past)
   got=run([t/'oracle'],input=rust_input(rows,heads,cases),text=True,capture_output=True).stdout.splitlines();assert got==expected
   fixtures=[pack_fixture(a.rust_root,rows,raw,heads,bodies,sizes,i,e)for i,e in cases]
   for (i,e),x,(chunks,ent,changes)in zip(cases,extra,fixtures):
    print(engine,'original rows',count,'point',i,'metadata',len(e['metadata']),'bodies',len(e['bodies']),'tail',len(e['tail']),'chain',len(x['chain']),'anticone sizes',x['raw_sizes'],'pruned refs',x['pruned'],'fallback',x['fallback'],'raw bytes',sum(map(len,chunks+ent)),'available negative fixtures',len(changes)+1,'actual executed negatives',(1 if engine=='native' and i!=points[0] else len(changes)+1),flush=True)
   ws=t/(engine+'-ws');ws.mkdir()
   stage(ws,tests(raw,sourcepin,rows,cases,extra,fixtures,engine))
   for cmd in (['check','consumer'],['lint','consumer'],['test','consumer','--engine',engine,'--timeout','240']):
    run([a.blood,'--db',t/(engine+'-db'),*cmd],cwd=ws)
   shutil.rmtree(ws);shutil.rmtree(t/(engine+'-db'))
if __name__=='__main__':main()
