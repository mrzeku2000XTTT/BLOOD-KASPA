#!/usr/bin/env python3
"""Independent deterministic lifecycle oracle + exact original Rust method harness."""
import argparse,gzip,hashlib,itertools,json,os,re,shutil,struct,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref={
'mining/src/mempool/model/orphan_pool.rs':'7105956eb598b943827f80e38cd15bbfd506d113d920fe1e65bb77ee38e33e06',
'mining/src/mempool/model/transactions_pool.rs':'efe1a2ceecb22890b6a86a1ae9eba9fe8d3ceeb59c00a0dd76b626082b5b396d',
'mining/src/mempool/model/pool.rs':'a81f96054a4e1ddd1938ef17a8e0ff8e1db69795fc499a1ecd020f6c0312514e',
'mining/src/mempool/model/accepted_transactions.rs':'4b21d03451629fc0e2a797b07b194bb7fe4bc8a27ddcec3b36aa5a91410ea6f2',
'mining/src/mempool/model/tx.rs':'50b798a5fdfa1c923eda4c8b3fe465931dcc2d32d72ceea0d3565918d624a393',
'mining/src/mempool/model/map.rs':'46e32358925cfea525102da32fe6565136169439f36024751456ff8a75188caf',
'mining/src/mempool/config.rs':'862f3161f6561c300de83a6d97f2b1ede25e7c2a30117f78737fb44502a23bf7',
'mining/src/mempool/remove_transaction.rs':'4c09f8882e4bd42fb384718a7090a1dd713669b60499bfd371ac7d84dcc18f46',
'mining/src/mempool/validate_and_insert_transaction.rs':'a7b8a207f65dd2fd87b8c40e5ad2d2106f212ea39d74adc3989a640338638610',
'mining/src/mempool/handle_new_block_transactions.rs':'c91cb3514799b922facb277926dd3b390f4e783180d40079e85715c06f7ef793',
'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695',
'mining/src/manager.rs':'c784b12d49a362feee87b237fc53fdd9c58fe4f24ea243ad95fb65a513bf26cc',
'mining/src/mempool/model/frontier/feerate_key.rs':'9fbfe3a284e0468117abc6a17034b3c42577fa9cfbb05e2caa2333a97f861a0d',
}
MAX=2**64-1
default=[86400,60,60000,60,10,120,10,10000];tiny=[100,10,100,50,5,20,5,100]
hx=lambda i:(bytes([i])*32).hex()
def e(i,ps,added=0,high=False,fee=1,mass=100,bytes_=10,outputs=2):
 return dict(id=hx(i),inputs=[(hx(p),j)for p,j in ps],outputs=outputs,added=added,high=high,fee=fee,mass=mass,bytes=bytes_)
def from_raw(i,raw,added,high,fee,mass):
 b=bytes.fromhex(raw);n=struct.unpack_from('<Q',b,2)[0];p=10;inputs=[]
 for _ in range(n):
  k=b[p:p+32].hex();idx,sl=struct.unpack_from('<IQ',b,p+32);inputs.append((k,idx));p+=44+sl+9
 outputs=struct.unpack_from('<Q',b,p)[0]
 return dict(id=i,inputs=inputs,outputs=outputs,added=added,high=high,fee=fee,mass=mass,bytes=0)
def desc(v,k):
 if k not in v:return set()
 seen=set();todo=[k]
 for p in todo:
  for a,x in v.items():
   if a not in seen and any(i==p for i,_ in x['inputs']):seen.add(a);todo.append(a)
 return seen
def frontier(v):
 rows=[x for x in v.values()if not any(i in v for i,_ in x['inputs'])]
 def f(x):a=float(x['fee'])/x['mass'];return a*a*a,x['fee'],x['id']
 return sorted(rows,key=f)
def sat(a,b):return min(MAX,a+b)
def scan(c,main,orph,cache,clock,daa,ms):
 oe=daa>=sat(clock[2],c[4]);me=daa>=sat(clock[0],c[1]) and ms>=sat(clock[1],c[2]);ce=daa>=sat(clock[3],c[6]) and ms>=sat(clock[4],c[7])
 o=set();d=set();m=set();k=set();cl=clock.copy()
 if oe:
  o={i for i,x in orph.items()if not x['high']and daa>sat(x['added'],c[3])};cl[2]=daa
 if ce:
  k={i for i,t in cache.items()if daa>sat(t,c[5])};cl[3:5]=[daa,ms]
 if me:
  d={i for i,x in main.items()if not x['high']and daa>sat(x['added'],c[0])};m=d.union(*(desc(main,i)for i in d));cl[:2]=[daa,ms]
 return dict(gates=[me,oe,ce],direct=sorted(d),main_removed=sorted(m),orphan_removed=sorted(o),cache_removed=sorted(k),main=sorted(main.keys()-m),orphans=sorted(orph.keys()-o),cache=sorted(cache.keys()-k),clock=cl)
def orphan_room(v,new,cap,ml,order):
 cur=v.copy();ev=[]
 if cap==0:return 'Disabled',ev,cur
 if new['id'] in cur:return 'Duplicate',ev,cur
 if new['mass']>ml:return 'Mass',ev,cur
 if any(set(x['inputs'])&set(new['inputs'])for x in v.values()):return 'DoubleSpend',ev,cur
 while len(cur)+1>cap:
  victim=next((i for i in order if i in cur and not cur[i]['high']),None)
  if victim is None:return 'Full',ev,cur
  ev.append(victim);del cur[victim]
 cur[new['id']]=new;return 'Inserted',ev,cur
def main_room(v,p,count,limit):
 total=sum(x['bytes']for x in v.values());sel=[];s=0;ok=len(v)<count and total+p['bytes']<=limit
 if not ok:
  for x in frontier(v):
   if x['high']:continue
   d=desc(v,x['id'])|{x['id']}
   if any(k in d for k,_ in p['inputs']):continue
   if float(x['fee'])/x['mass']>float(p['fee'])/p['mass']:break
   sel.append(x['id']);s+=x['bytes']
   if len(v)+1-len(sel)<=count and total+p['bytes']-s<=limit:ok=True;break
 cur=v.copy();gone=set()
 if ok:
  for k in sel:
   if k in cur:
    d=desc(cur,k)|{k};gone|=d
    for i in d:del cur[i]
   if len(cur)<count and sum(x['bytes']for x in cur.values())+p['bytes']<=limit:break
 else:sel=[]
 return dict(enough=ok,selected=sel,removed=sorted(gone),remaining=sorted(cur),bytes=sum(x['bytes']for x in cur.values()))
def extract(p,name):
 s=(R/p).read_text();m=re.search(r'^    (?:pub\(crate\) )?fn '+name+r'\(',s,re.M);assert m,(p,name);start=m.start();a=s.index('{',start);i=a+1;level=1
 while level:
  level+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[start:i]
methods={
'pool_methods.rs':('mining/src/mempool/model/pool.rs','trait Pool {fn all(&self)->&MempoolTransactionCollection;fn chained(&self)->&TransactionsEdges;','has get len get_parent_transaction_ids_in_pool get_redeemer_ids_in_pool'),
'orphan_methods.rs':('mining/src/mempool/model/orphan_pool.rs','impl OrphanPool {','outpoint_orphan outpoint_orphan_mut try_add_orphan limit_orphan_pool_size check_orphan_mass check_orphan_duplicate check_orphan_double_spend add_orphan remove_orphan remove_single_orphan get_random_low_priority_orphan chained_mut expire_low_priority_transactions'),
'main_methods.rs':('mining/src/mempool/model/transactions_pool.rs','impl TransactionsPool {','limit_transaction_count collect_expired_low_priority_transactions'),
'cache_methods.rs':('mining/src/mempool/model/accepted_transactions.rs','impl AcceptedTransactions {','expire'),
}
def rl(x):
 ps=','.join(f'("{i}",{j})'for i,j in x['inputs'])
 return f'entry("{x["id"]}",vec![{ps}],{x["outputs"]},{x["added"]},{str(x["high"]).lower()},{x["fee"]},{x["mass"]},{x["bytes"]})'
def rc(x):return f'config({json.dumps(x["config"])},{x.get("cap",500)},{x.get("count",64)},{x.get("bytes_limit",64000000000)},{x.get("mass_limit",500000)})'
def rust_lit(case):
 pa=','.join(rl(x)for x in case['main']);oa=','.join(rl(x)for x in case['orphans']);ca=','.join(f'("{i}",{d})'for i,d in case['cache'])
 out=[f'let (mut m,mut o,mut c)=pools({rc(case)},vec![{pa}],vec![{oa}],vec![{ca}],{json.dumps(case["clock"])});']
 if case['kind']=='scan':
  for i,(d,t) in enumerate(case['scans']):out.append(f'scan("{case["name"]}_{i}",&mut m,&mut o,&mut c,{d},{t});')
 elif case['kind']=='orphan':out.append(f'orphan_insert("{case["name"]}",&mut o,{rl(case["new"])});')
 else:out.append(f'main_room("{case["name"]}",&m,{rl(case["new"])});')
 return '\n'.join(out)
def rust_run(cases,extracted):
 rust=os.environ.get('RUSTC')or shutil.which('rustc')
 if not rust:raise SystemExit('RUSTC must point to a local Rust 1.85+ compiler (offline; exact original methods)')
 version=subprocess.check_output([rust,'--version'],text=True).strip()
 with tempfile.TemporaryDirectory(prefix='original-expiry-policy-')as t:
  p=Path(t);shutil.copyfile(H/'reference_adapter.rs',p/'main.rs')
  for n,code in extracted.items():(p/n).write_text(code)
  (p/'cases.rs').write_text('fn main(){\n'+'\n'.join(rust_lit(q)for q in cases)+'\n}')
  env=dict(os.environ,RUSTC_BOOTSTRAP='1')
  subprocess.run([rust,'--edition=2024','-C','opt-level=2','-Awarnings',str(p/'main.rs'),'-o',str(p/'run')],check=True,env=env)
  out=subprocess.check_output([str(p/'run')],text=True)
 return out.splitlines(),version
def arr(a):return '['+','.join(str(x)for x in a)+']'
def sid(s):return arr(bytes.fromhex(s))
def ids(v):return '['+','.join(sid(x)for x in v)+']'
def bl(x):
 ps=','.join('LifePoint{id:'+sid(i)+',index:'+str(j)+'}'for i,j in x['inputs'])
 return f'LifeEntry{{id:{sid(x["id"])},inputs:[{ps}],output_count:{x["outputs"]},added:{x["added"]}u64,priority:LifePriority.'+('High'if x['high']else'Low')+f',fee:{x["fee"]},mass:{x["mass"]},bytes:{x["bytes"]}}}'
def clock(c):return 'LifeClock{'+','.join(k+':'+str(v)+'u64'for k,v in zip(['main_daa','main_ms','orphan_daa','cache_daa','cache_ms'],c))+'}'
def cfg(c):return 'LifeConfig{'+','.join(k+':'+str(v)+'u64'for k,v in zip(['main_age','main_scan','main_scan_ms','orphan_age','orphan_scan','cache_age','cache_scan','cache_scan_ms'],c))+'}'
def initial(q):
 return f'lifecycle_control([{",".join(bl(x)for x in q["main"])}],[{",".join(bl(x)for x in q["orphans"])}],[{",".join("CacheEntry{id:"+sid(i)+",added:"+str(t)+"u64}" for i,t in q["cache"])}],{clock(q["clock"])},{cfg(q["config"])})'
def truth(v):return str(v).lower()
def check_scan(q,model,expected):
 out=[]
 for i,(daa,ms,z) in enumerate(zip([x[0]for x in q['scans']],[x[1]for x in q['scans']],expected)):
  out+=[f' let step=lifecycle_scan({model},{daa}u64,{ms}u64)',
        f' assert step.main_scanned=={truth(z["gates"][0])}&&step.orphan_scanned=={truth(z["gates"][1])}&&step.cache_scanned=={truth(z["gates"][2])}',
        ' assert step.main_expired=='+ids(z['direct'])+'&&step.main_removed=='+ids(z['main_removed'])+'&&step.orphans_removed=='+ids(z['orphan_removed'])+'&&step.cache_removed=='+ids(z['cache_removed']),
        f' {model}=life_scan_state(step);let g=lifecycle_graph({model})',
        ' assert g.main_ids=='+ids(z['main'])+'&&g.orphan_ids=='+ids(z['orphans'])+'&&g.cache_ids=='+ids(z['cache'])+'&&!g.current_admission']
  cc=z['clock'];forclock='&&'.join(f'g.clock.{k}=={v}u64'for k,v in zip(['main_daa','main_ms','orphan_daa','cache_daa','cache_ms'],cc))
  out+=[' assert '+forclock]
 return out
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--rerun-rust',action='store_true');o=a.parse_args()
 for p,h in ref.items():assert sha(R/p)==h,p
 prior=P/'archive-mempool-priority-sequence/priority-oracle.json';assert sha(prior)=='2f7f1b16bf1b60aaff9049ccd9ece748eb0dabef31baba4598b4a7cb609bd7dc'
 x=json.loads(prior.read_text());pt=P/'archive-mempool-priority-sequence/priority_tests.blood'
 missing_raw=bytes(json.loads(re.search(r'let \.Ok\(missing\)=prepare\((\[.*?\])\)',pt.read_text()).group(1))).hex()
 ad=x['descendant'];ar=[from_raw(q['id'],q['raw'],686,q['row']==710,q['fee'],q['mass'])for q in sorted(x['ready'],key=lambda r:r['row'])]
 ao=[from_raw(ad['id'],ad['raw'],686,True,0,ad['compute']),from_raw(x['missing_original']['id'],missing_raw,686,False,0,2036)]
 cases=[]
 def add(name,kind,main=[],orph=[],cache=[],cl=[0]*5,config=default,**k):cases.append(dict(name=name,kind=kind,main=main,orphans=orph,cache=cache,clock=cl,config=config,**k))
 add('archive688','scan',ar,ao,scans=[[696,10000],[746,60000],[747,60001],[756,70000],[87086,130000],[87146,190000]],archive=688)
 # Read actual child DAA from verified original archive, not row arithmetic.
 archive=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(archive)==x['archive_sha256']
 with gzip.open(archive,'rt') as src: child=json.loads(next(itertools.islice(src,692,None)))['header']
 child_daa=int(child['daaScore']);assert child_daa==690
 add('archive691','scan',[from_raw(ad['id'],ad['raw'],child_daa,False,ad['fee'],ad['mass'])],[],[(i,child_daa)for i in x['child691_accepted']],scans=[[child_daa+120,60000],[child_daa+130,70000]],archive=691)
 A=e(1,[(100,0)],outputs=2);B=e(2,[(1,0)],high=True,bytes_=80);C=e(3,[(2,0)],high=True);D=e(4,[(101,0)],added=90)
 F=e(7,[(102,0)]);G=e(8,[(7,0)],high=True);J=e(9,[(1,1),(103,0)],high=True)
 add('control_graph','scan',[A,B,C,D],[F,G,J],[(hx(30),0)],config=tiny,scans=[[4,100],[10,99],[10,100],[50,200],[55,201],[100,300],[110,400],[109,399],[120,500]])
 add('saturating','scan',[e(1,[(100,0)],added=MAX-10)],[e(2,[(101,0)],added=MAX-10)],[(hx(3),MAX-10)],cl=[MAX-2]*5,config=tiny,scans=[[MAX-1,MAX-1],[MAX,MAX]])
 high1=e(11,[(110,0)],high=True);high2=e(12,[(111,0)],high=True);new=e(15,[(115,0)])
 add('orphan_parent_eviction','orphan',orph=[F,G],cap=2,new=new)
 add('orphan_all_high','orphan',orph=[high1,high2],cap=2,new=new)
 add('orphan_partial_full','orphan',orph=[F,high1,high2],cap=1,new=new)
 add('orphan_duplicate_first','orphan',orph=[F,G],cap=2,mass_limit=1,new=F)
 add('orphan_bad_mass','orphan',orph=[F,G],cap=2,mass_limit=1,new=new)
 add('orphan_double','orphan',orph=[F,G],cap=2,new=e(18,[(102,0)]))
 add('orphan_disabled','orphan',orph=[F,G],cap=0,new=F)
 A=e(1,[(100,0)],fee=1);B=e(2,[(1,0)],high=True,bytes_=80,fee=100);C=e(3,[(101,0)],fee=2)
 add('main_cascade_early','main',[A,B,C],count=3,bytes_limit=100,new=e(15,[(115,0)],fee=3,bytes_=20))
 add('main_ancestor_protect','main',[A,B,C],count=3,bytes_limit=200,new=e(15,[(2,0)],fee=3,bytes_=20))
 add('main_fee_threshold','main',[A,B,C],count=3,bytes_limit=200,new=e(15,[(2,0)],fee=1,bytes_=20))
 add('main_equal_fee_allowed','main',[A,B,C],count=3,bytes_limit=200,new=e(15,[(2,0)],fee=2,bytes_=20))
 add('main_high_only','main',[B,high1,high2],count=3,bytes_limit=200,new=e(15,[(2,0)],fee=100,bytes_=10))
 add('main_no_eviction','main',[A,B,C],count=5,bytes_limit=200,new=e(15,[(115,0)],fee=0,bytes_=20))
 # Compute Python independently; compare native Rust exact textual rows.
 expected_lines=[];join=lambda v:','.join(v)
 def m(v):return {x['id']:x for x in v}
 for q in cases:
  mm=m(q['main']);oo=m(q['orphans']);cc=dict(q['cache']);cl=q['clock'];res=[]
  if q['kind']=='scan':
   for i,(d,t) in enumerate(q['scans']):
    z=scan(q['config'],mm,oo,cc,cl,d,t);res.append(z)
    expected_lines.append('|'.join([q['name']+'_'+str(i),*(join(z[k])for k in ('direct','main_removed','orphan_removed','cache_removed','main','orphans','cache')),join(map(str,z['clock']))]))
    mm={k:mm[k]for k in z['main']};oo={k:oo[k]for k in z['orphans']};cc={k:cc[k]for k in z['cache']};cl=z['clock']
  elif q['kind']=='orphan':
   d,v,cur=orphan_room(oo,q['new'],q['cap'],q.get('mass_limit',500000),sorted(oo));res=dict(decision=d,evicted=v,remaining=sorted(cur))
   expected_lines.append('|'.join([q['name'],d,join(sorted(v)),join(sorted(cur))]))
  else:
   res=main_room(mm,q['new'],q['count'],q['bytes_limit']);expected_lines.append('|'.join([q['name'],truth(res['enough']),join(res['selected']),join(res['removed']),join(res['remaining']),str(res['bytes'])]))
  q['expected']=res
 extracted={n:prefix+'\n'+'\n'.join(extract(p,h)for h in names.split())+'\n}\n'for n,(p,prefix,names)in methods.items()}
 methodsha={n:hashlib.sha256(v.encode()).hexdigest()for n,v in extracted.items()}
 receipt=H/'lifecycle-oracle.json'
 if o.check and not o.rerun_rust:
  old=json.loads(receipt.read_text());native=old['rust_lines'];version=old['rustc']
 else:native,version=rust_run(cases,extracted)
 assert len(native)==len(expected_lines)
 for got,want in zip(native,expected_lines):assert got==want,(got,want)
 tests=['namespace kaspa.mempool_validation','test "vm original expiry eviction and dependency controls" {']
 for q in cases[2:]:
  name=q['name'];tests +=[f' let .Ok(model)={initial(q)} else{{assert false;return}}']
  if q['kind']=='scan':
   tests+=check_scan(q,'model',q['expected'])
  elif q['kind']=='orphan':
   z=q['expected'];tests+=[' let .Ok(step)=review_control_orphan_insert(model,'+bl(q['new'])+f',{q["cap"]},{q.get("mass_limit",500000)},'+ids(sorted(a['id']for a in q['orphans']))+') else{assert false;return}',
   f' assert step.decision==OrphanDecision.{z["decision"]}&&step.evicted=='+ids(z['evicted']),
   ' let g=lifecycle_graph(orphan_insert_state(step));assert g.orphan_ids=='+ids(z['remaining'])+'&&!g.current_admission']
  else:
   z=q['expected'];tests+=[' let .Ok(room)=review_control_main_room(model,'+bl(q['new'])+f',{q["count"]},{q["bytes_limit"]}) else{{assert false;return}}',
   f' assert room.enough=={truth(z["enough"])}&&room.selected=='+ids(z['selected'])+'&&room.removed=='+ids(z['removed'])+'&&room.remaining=='+ids(z['remaining'])+f'&&room.remaining_bytes=={z["bytes"]}&&!room.current_admission']
 tests += [
 ' let .Some(c)=source_life_defaults(100) else{assert false;return};assert c.main_age==864000&&c.main_scan==600&&c.main_scan_ms==60000&&c.orphan_age==600&&c.orphan_scan==100&&c.cache_age==1200&&c.cache_scan==100&&c.cache_scan_ms==10000',
 ' assert source_life_defaults(0).is_none()&&source_life_defaults(1001).is_none()',
 ' let clk=LifeClock{main_daa:0,main_ms:0,orphan_daa:0,cache_daa:0,cache_ms:0}',
 ' assert lifecycle_control(['+bl(e(1,[(2,0)]))+','+bl(e(2,[(1,0)]))+'],[],[],clk,c) is .Err(.Cycle)',
 ' assert lifecycle_control(['+bl(e(1,[(100,0)]))+','+bl(e(2,[(1,2)]))+'],[],[],clk,c) is .Err(.InvalidPoint)',
 ' assert lifecycle_control(['+bl(e(1,[(100,0)]))+','+bl(e(2,[(100,0)]))+'],[],[],clk,c) is .Err(.Conflict)',
 ' let .Ok(s)=lifecycle_control([],['+bl(F)+'],[],clk,c) else{assert false;return}',
 ' assert review_orphan_room(s,1,[[0u8;32]]) is .Err(.WrongRoster)',
 ' let .Ok(room)=review_orphan_room(s,1,['+sid(F['id'])+']) else{assert false;return};assert room.room&&room.evicted==['+sid(F['id'])+']&&lifecycle_graph(s).orphan_ids==['+sid(F['id'])+']',
 '}','test "native actual rooted archive expiry and parent cache review" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(p)=new_fixture_pool(b,s,permissive_policy()) else{assert false;return}',
 ' let .Ok(dep)=prepare('+arr(bytes.fromhex(ad['raw']))+') else{assert false;return}',
 ' let .Ok(other)=prepare('+arr(bytes.fromhex(missing_raw))+') else{assert false;return}',
 ' let .Ok(t)=submit_fixture(p,b,s,dep,Options{allow_orphan:true,rbf:.Forbidden}) else{assert false;return};p=next_pool(t)',
 ' let .Ok(t2)=submit_fixture(p,b,s,other,Options{allow_orphan:true,rbf:.Forbidden}) else{assert false;return};p=next_pool(t2)']
 for row in sorted(x['ready'],key=lambda r:r['row']):
  tests+=[' let .Ok(v)=prepare('+arr(bytes.fromhex(row['raw']))+') else{assert false;return}',
  ' let .Ok(t)=submit_fixture(p,b,s,v,Options{allow_orphan:false,rbf:.Forbidden}) else{assert false;return};p=next_pool(t)']
 def mark(i,t,h):return 'LifeMark{id:'+sid(i)+',added:'+str(t)+'u64,priority:LifePriority.'+('High'if h else'Low')+'}'
 def marks(q):return '['+','.join([mark(v['id'],v['added'],v['high'])for v in q['main']+q['orphans']]+[mark(i,t,False)for i,t in q['cache']])+']'
 tests+=[' let clk='+clock([0]*5),
 ' let .Ok(model)=lifecycle_archive(p,b,s,'+marks(cases[0])+',clk) else{assert false;return}',
 ' let g=lifecycle_graph(model);assert g.scope==PriorityScope.Archived&&g.row==.Some(688)&&g.root=='+sid(x['root'])+'&&g.orphan_waits_for_main==[LifeEdge{parent:'+sid(ad['outpoint'][0])+',child:'+sid(ad['id'])+'}]',
 ' assert lifecycle_archive(p,b,s,[],clk) is .Err(.WrongRoster)',
 ' assert review_control_main_room(model,'+bl(new)+',3,100) is .Err(.WrongScope)',
 ' assert review_control_orphan_insert(model,'+bl(new)+',3,500000,[]) is .Err(.WrongScope)',
 ' let .Ok(room)=review_orphan_room(model,2,'+ids(sorted(z['id']for z in ao))+') else{assert false;return};assert room.room&&room.evicted==['+sid(ao[1]['id'])+']&&lifecycle_graph(orphan_room_state(room)).orphan_ids==['+sid(ao[0]['id'])+']',
 ' assert ready_count(p)==6&&orphan_count(p)==2']+check_scan(cases[0],'model',cases[0]['expected'])+[
 ' assert ready_count(p)==6&&orphan_count(p)==2',
 ' let .Ok(proof)=kaspa.historical_indexed.accept_child(b,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let cb=kaspa.historical_indexed.child_bound(proof);let .Ok(cs)=kaspa.utxo_availability.from_archive(cb) else{assert false;return}',
 f' assert kaspa.historical_indexed.daa(cb)=={child_daa}',
 ' let .Ok(cp)=new_fixture_pool(cb,cs,permissive_policy()) else{assert false;return}',
 ' let .Ok(ac)=register_archive_accepted(cp,proof) else{assert false;return}',
 ' let .Ok(t)=retry_orphan(p,ac,cb,cs,dep.id,Options{allow_orphan:false,rbf:.Forbidden}) else{assert false;return};let fresh=next_pool(t)',
 ' let .Ok(model2)=lifecycle_archive(fresh,cb,cs,'+marks(cases[1])+',clk) else{assert false;return}',
 ' let g=lifecycle_graph(model2);assert g.scope==PriorityScope.Archived&&g.row==.Some(691)&&g.root=='+sid(x['child691_root'])+'&&g.cache_ids.len()==4',
 ' assert lifecycle_archive(fresh,b,s,'+marks(cases[1])+',clk) is .Err(.WrongRoot)']+check_scan(cases[1],'model2',cases[1]['expected'])+[
 ' assert accepted_count(fresh)==4&&ready_count(fresh)==1&&ready_count(p)==6&&orphan_count(p)==2','}']
 result=dict(scope='offline projections of genuine archive identity/root with explicit counterfactual arrival/priority and clocks; control graph/capacity separate; no state writes/current admission',reference_sha256=ref,prior_oracle_sha256=sha(prior),prior_test_sha256=sha(pt),rustc=version,extracted_method_staging_sha256=methodsha,cases=cases,rust_lines=native)
 for n,v in {'lifecycle-oracle.json':json.dumps(result,indent=2,sort_keys=True)+'\n','expiry_tests.blood':'\n'.join(tests)+'\n'}.items():
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(cases),'cases',len(native),'exact original-Rust/pure-Python transitions; fresh Rust',not o.check or o.rerun_rust)
if __name__=='__main__':main()
