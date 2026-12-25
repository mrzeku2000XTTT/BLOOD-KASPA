#!/usr/bin/env python3
"""Exact source producer traversal differential on real original Go-reference archive."""
import argparse,collections,gzip,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;A=P/'archive-ancestry-authority'
PINS={'authority.blood':'5bdb5604754d4f91bb61eb7b1ce5b44464a1654e34fcd307464b981bb59396f5','coloring.blood':'03a4dfd390c1cf70ed0ed1c28931efa3b93f6bb1506bfac7fccfcfb872ee99a5','hash.blood':'9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059','header.blood':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5','parse.blood':'d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424','work.blood':'5c418d94e7578945f7abe131e58c5fae0db32b6834169774c5f460a176998f29','generate.py':'f44d3ed81eb09ce6af08fb55d2aadadd8bff00b8efa91db01f5b95649f80269f','source-receipt.json':'624f2622ef8acb09ece7bedb9283411448f23b9a934726c174ef7ab6b31b43b1'}
def pin(path,digest):b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==digest,path;return b
def read(n):return pin(A/n,PINS[n])
def sect(s,start,end):return s[s.index(start):s.index(end,s.index(start))]
def rust(root):
 mod=pin(root/'consensus/src/processes/pruning_proof/mod.rs','ae927a8e3b80238b6de406cea26ef2965e18b6010518d6c7edbe64670e3993c3').decode()
 trav=pin(root/'consensus/src/processes/traversal_manager.rs','f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae').decode()
 win=pin(root/'consensus/src/processes/window.rs','c6f5861d40cabc098cd91ab1e9cd63ed5710854aa311246588a5b6a8e53431dd').decode()
 seq=pin(root/'consensus/src/model/services/seq_commit_accessor.rs','2dd18ece15612dccc14ac6124c9e73811d9d2b17f5fa2c446081d43170ffe2d9').decode()
 ord=pin(root/'consensus/src/processes/ghostdag/ordering.rs','8b6716afbaddd2becd1910e8d80108747daaa97970669cb50c22ff0fca0dc47f').decode()
 prod=sect(mod,'    pub(crate) fn get_ghostdag_chain_k_depth(','    pub fn get_pruning_point_proof(')
 tr=sect(trav,'    pub fn anticone(','        Ok(output)')+'        Ok(output)\n    }\n'
 co=win[win.index('    fn consecutive_cover_for_window(&self, mut ghostdag:'):]
 co=co[:co.index('\n}\n')]
 sortable=sect(ord,'#[derive(', 'impl<T: GhostdagStoreReader').replace(', Serialize, Deserialize','')
 sort=ord[ord.index('    pub fn sort_blocks('):];sort=sort[:sort.index('\n    }')+6]
 threshold=sect(seq,'pub fn seq_commit_within_threshold','#[derive(Copy, Clone)]')
 t=(H/'oracle.template.rs').read_text()
 for k,v in {'TRAVERSAL':tr,'PRODUCER':prod,'COVER':co,'SORTABLE':sortable,'SORT':sort,'THRESHOLD':threshold}.items():t=t.replace('/*'+k+'*/',v)
 return t
def source(root,count):
 archive=root/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 pin(archive,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 with gzip.open(archive,'rt')as f:
  config=json.loads(next(f));rows=[json.loads(next(f))['header']for _ in range(count)]
 assert config['skip_proof_of_work'] and config['blockrate']['ghostdag_k']==20 and config['blockrate']['finality_depth']==200
 # Reuse independently vetted pure fixture functions only; no generation
 # side effects, no code executes from the archive itself.
 env={'__file__':str(A/'generate.py')}
 exec(compile(read('generate.py').decode().split("paths=[")[0],str(A/'generate.py'),'exec'),env)
 records,dig,ancestry=env['calculate'](rows,1)
 receipt=json.loads(read('source-receipt.json'))['fixtures']['custom_small'if count==25 else 'custom_full']
 assert records==receipt['results'] and dig.hex()==receipt['contexts_digest'] and ancestry.hex()==receipt['ancestry_digest']
 pin_digest=env['make_pin'](rows,1).hex();assert pin_digest==receipt['pin']
 raw=[(r['hash'],env['hb'](r))for r in rows]
 return records,raw,pin_digest
def reference(rows,point):
 n=len(rows);past=[];used=set()
 for r in rows:
  past.append({r['row']}.union(*(past[p]for p in r['ps'])));used.update(r['ps'])
 tips=sorted(set(range(n))-used)
 def bfs(anti):
  q=collections.deque(tips);seen=set(tips);out=[]
  while q:
   cur=q.popleft()
   if cur in past[point]:continue
   if not anti or point not in past[cur]:out.append(cur)
   for p in rows[cur]['ps']:
    if p not in seen:seen.add(p);q.append(p)
  return out
 ap=bfs(False);anti=bfs(True);assert set(ap)==set().union(*(past[t]for t in tips))-past[point]
 assert set(anti)=={i for i in ap if point not in past[i]}
 key=lambda i:(rows[i]['work'],bytes.fromhex(rows[i]['id']))
 bodies=[point]+sorted(anti,key=key)
 sampled=set();legacy=set()
 for target in bodies:
  todo=set(rows[target]['dw']);cover=set();cur=target
  while todo:
   assert cur>0
   for m in rows[cur]['merge']:
    cover.add(m)
    if m in todo:todo.remove(m);cover.add(rows[m]['sp'])
   cur=rows[cur]['sp']
  cover.discard(n);sampled|=cover
  cur=target
  for _ in range(21):
   legacy.add(cur);cur=rows[cur]['sp']
   if cur in (0,n):break
 initial=sampled|legacy;floor=min(rows[i]['work']for i in initial);metadata=set(initial)
 q=collections.deque(bodies);seen=set(bodies);skipped=set()
 while q:
  cur=q.popleft()
  if cur not in metadata:
   if rows[cur]['work']<floor:skipped.add(cur);continue
   metadata.add(cur)
  for p in rows[cur]['ps']:
   if p not in seen:seen.add(p);q.append(p)
 tail=[];cur=point;cutoff=None;context=rows[rows[point]['sp']]['score']
 while cur!=n:
  if cur not in metadata:tail.append(cur)
  if rows[cur]['score']+200<=context:cutoff=cur;break
  cur=rows[cur]['sp']
 return dict(tips=tips,ap=ap,anti=anti,bodies=bodies,sampled=sorted(sampled),legacy=sorted(legacy),initial=sorted(initial),added=sorted(metadata-initial),skipped=sorted(skipped),metadata=sorted(metadata),tail=tail,cutoff=cutoff,floor=floor)
def vec(v):return [str(len(v))]+list(map(str,v))
def line(rows,point,expected):
 w=[str(len(rows)),str(point)]+vec(expected['tips'])
 for r in rows:w.extend([r['id'],r['work'].to_bytes(24,'big').hex(),str(r['score']),str(r['sp'])]+vec(r['ps'])+vec(r['merge'])+vec(r['dw']))
 return ' '.join(w)
def rust_expected(e):
 return '|'.join([','.join(map(str,e[k]))for k in ('ap','anti','bodies','sampled','legacy','initial','added','metadata','tail')]+['-'if e['cutoff']is None else str(e['cutoff']),e['floor'].to_bytes(24,'big').hex()])
def tests(raw,pin,rows,cases):
 out=['namespace kaspa.archive_authority','fn hx(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let b=s[2*j+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};v}',
 'test "actual immutable archive producer roster compared with compiled upstream" {','let input:Vec<HeaderInput>=[]']
 for id,rawdata in raw:out.append(f'input.push(HeaderInput{{id:hx(b"{id}"),preimage:hx(b"{rawdata.hex()}")}})')
 out += [f'let pin=hx(b"{pin}")','let .Ok(a)=open_archive(.CustomPruning,input,pin) else{assert false;return}']
 for i,(point,e) in enumerate(cases):
  r=f'r{i}';s=f's{i}'
  out+= [f'let .Ok({r})=trusted_roster(a,input[{point}].id,pin) else{{assert false;return}}',f'let {s}=roster_summary({r})']
  for name,k in [('tips','tips'),('antipast','ap'),('body_roster','bodies'),('sampled_cover','sampled'),('legacy_ghostdag_roster','legacy'),('metadata_before_closure','initial'),('contiguous_added','added'),('below_floor_skipped','skipped'),('metadata_rows','metadata'),('header_only_tail','tail')]:
   out.append(f'assert {s}.{name}=={e[k]}')
  out.append(f'assert {s}.min_work_be=={list(e["floor"].to_bytes(24,"big"))}')
  out.append(f'assert {s}.threshold_cutoff=='+('.None'if e['cutoff']is None else f'.Some({e["cutoff"]})'))
  out.append(f'assert {s}.archive_only && {s}.skip_pow && !{s}.proof_to_trusted_allowed')
  out.append(f'assert current_trusted_request({r}) is .Err(.ScopeNotCurrent)')
  out.append(f'assert archive_antipast(a,{point},true,{len(e["ap"])})==.Ok({e["anti"]})')
  out.append(f'assert archive_antipast(a,{point},false,{len(e["ap"])})==.Ok({e["ap"]})')
  out.append(f'assert archive_antipast(a,{point},false,{len(e["ap"])-1}) is .Err(.TraversalBound)')
  # Inspect every returned record against actual canonical input/context.
  out.append(f'for j in 0..{s}.metadata_rows.len() {{ let k={s}.metadata_rows[j]; let .Some(h)=roster_header({r},j) else{{assert false;return}}; let .Some(g)=roster_context({r},j) else{{assert false;return}}; let .Some(c)=context_at(a,k) else{{assert false;return}}; assert h.id==input[k].id && h.preimage==input[k].preimage && g.record.id==c.record.id && g.selected_parent==c.selected_parent && g.difficulty_cache==c.difficulty_cache && g.ordered_mergeset==c.ordered_mergeset }}')
  out.append(f'for j in 0..{s}.header_only_tail.len() {{let .Some(h)=roster_tail_header({r},j) else{{assert false;return}}; assert h.id==input[{s}.header_only_tail[j]].id && h.preimage==input[{s}.header_only_tail[j]].preimage}}')
 out+=['assert trusted_roster(a,input[0].id,pin) is .Err(.PointNotChainQualified)','assert trusted_roster(a,Vec.filled(32,0u8),pin) is .Err(.PointMissing)','assert trusted_roster(a,input[1].id,Vec.filled(32,0u8)) is .Err(.WrongArchive)','}']
 return '\n'.join(out)+'\n'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',required=True,type=Path);ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');a=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 def run(cmd,**kw):return subprocess.run(cmd,env=env,check=True,**kw)
 for k in PINS:read(k)
 with tempfile.TemporaryDirectory(prefix='trusted-roster-parity-')as t:
  t=Path(t);p=t/'oracle.rs';p.write_text(rust(a.rust_root));run([a.rustc,'--version']);run([a.rustc,'--edition=2024','-A','warnings',p,'-o',t/'oracle'])
  for engine,count,points in [('native',221,[206,220]),('vm',25,[18])]:
   rows,raw,sourcepin=source(a.rust_root,count);cases=[(i,reference(rows,i))for i in points]
   res=run([t/'oracle'],input='\n'.join(line(rows,i,e)for i,e in cases)+'\n',text=True,capture_output=True).stdout.splitlines()
   assert res==[rust_expected(e)for _,e in cases]
   for i,e in cases:
    print(engine,'genuine archive rows',count,'projected point',i,'tips',len(e['tips']),'antipast',len(e['ap']),'required bodies',len(e['bodies']),'sampled cover',len(e['sampled']),'K-chain',len(e['legacy']),'closure added',e['added'],'metadata',len(e['metadata']),'tail',len(e['tail']),'cutoff',e['cutoff'],flush=True)
   pkg=t/engine;pkg.mkdir()
   for n in PINS:
    if n.endswith('.blood'):(pkg/n).write_bytes(read(n))
   for name in ('package.blood','roster.blood'):shutil.copyfile(H/name,pkg/name)
   (pkg/'actual_tests.blood').write_text(tests(raw,sourcepin,rows,cases))
   for cmd in (['check'],['lint'],['test','--engine',engine,'--timeout','240']):
    run([a.blood,'--db',t/(engine+'-db'),*cmd],cwd=pkg)
   shutil.rmtree(pkg);shutil.rmtree(t/(engine+'-db'))
if __name__=='__main__':main()
