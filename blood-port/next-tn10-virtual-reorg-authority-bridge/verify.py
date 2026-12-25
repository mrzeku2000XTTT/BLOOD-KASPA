#!/usr/bin/env python3
"""Pinned Rust path, selected-chain map and virtual batch order; actual archived sibling, current refusal."""
import argparse,gzip,hashlib,importlib.util,json,os,random,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent; P=H.parent/'next-tn10-virtual-diff-authority'
def mod(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=mod(P/'verify.py','prior_diff');v=p.v;sha=p.sha;hx=p.hx;le=p.le;blob=p.blob;hashes=p.hashes;lit=p.lit;vec=p.vec
TR='f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae'
SC='cc6d6ec4e8d4790c62bd7e844b5cadf044b6a7c32bb679930f6518b99815070f'
PR=p.PROC;AD='d49888f4ddeb7496afee79e514254cb676cb3c89400bbb8dd58977852c4e8b4b';CD='8598e410ca26f84244cd61651c9a604acd194b8416c884a43b50f7d745586e09';NP='0f2152603cb398aeeab6f1689819b6d0da946fd16815cb2b83c217d4129671f3'
def archive_ids(root,bp):
 f=root/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';p.pin(f,v.AR)
 with gzip.open(f,'rt') as z:next(z);a=[json.loads(next(z))['header'] for _ in range(693)]
 codec=runpy.run_path(str(bp/'cli-replay/replay_go_bodies.py'),run_name='reorg_archive')
 ids=[hx(h['hash']) for h in a];index={h:i for i,h in enumerate(ids)};parents={}
 for i,h in enumerate(a):
  w=hx(h['blueWork']).lstrip(b'\0')
  pre=le(h['version'],2)+le(len(h['parentsByLevel']))+b''.join(le(len(ps))+b''.join(hx(x)for x in ps)for ps in h['parentsByLevel'])
  pre+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint'])
  assert codec['hashd'](pre,b'BlockHash')==ids[i]
  ps=[index[hx(x)] for x in(h['parentsByLevel'][0]if h['parentsByLevel']else [])]
  if i:
   assert ps and max(ps)<i
   parents[i]=max(ps,key=lambda j:(int(a[j]['blueWork'],16),ids[j]))
  else:assert not ps
 assert parents[692]==parents[691]==688
 return ids,parents
def chain(parent,x):
 r=[x]
 while x in parent:x=parent[x];r.append(x)
 return r[::-1]
def index_pin(ids,first=0):return sha(b'KBVRIX01'+le(first)+hashes(ids))
def calc(ids,parents,f,t,lim,first,lower):
 a=chain(parents,f);b=chain(parents,t);split=next(i for i,z in enumerate(zip(a,b)) if z[0]!=z[1]) if a[:min(len(a),len(b))]!=b[:min(len(a),len(b))] else min(len(a),len(b))
 removed=[ids[x]for x in a[split:][::-1]];added=[ids[x]for x in b[split:]][:lim];before=[ids[x]for x in a[a.index(lower):]];retain=len(before)-len(removed);common=before[retain-1];after=before[:retain]+added
 ops=[]
 for i,h in enumerate(removed):
  idx=first+len(before)-1-i;ops.extend([(0,idx,h),(1,idx,h)])
 for i,h in enumerate(added):
  idx=first+retain+i;ops.extend([(2,idx,h),(3,idx,h)])
 ops.append((4,first+len(after)-1,b''))
 pin=sha(b'KBVRIP01'+b''.join(blob(x)for x in (index_pin(before,first),index_pin(after,first),common))+hashes(removed)+hashes(added)+le(len(ops))+b''.join(bytes([k])+le(i)+blob(h)for k,i,h in ops))
 return dict(before=before,after=after,removed=removed,added=added,common=common,ops=ops,first=first,pin=pin)
def oracle(root,rustc,tmp,ids,parents):
 a=p.pin(root/'consensus/src/processes/traversal_manager.rs',TR).decode();b=p.pin(root/'consensus/src/model/stores/selected_chain.rs',SC).decode();c=p.pin(root/'consensus/src/pipeline/virtual_processor/processor.rs',PR).decode()
 sec=lambda s,start,end:s[s.index(start):s.index(end,s.index(start))]
 path=sec(a,'    pub fn calculate_chain_path(','    pub fn anticone(').replace('self.reachability_service.','self.').replace('self\n            .reachability_service','self')
 apply=sec(b,'    fn apply_changes(&mut self, batch: &mut WriteBatch, changes: &ChainPath) -> StoreResult<()> {','    fn prune_below_point(')
 commit=sec(c,'    fn commit_virtual_state(','    /// Caches the DAA and Median time windows')
 z=(H/'oracle.template.rs').read_text().replace('/*PATH*/',path).replace('/*APPLY*/',apply).replace('/*COMMIT*/',commit)
 file=tmp/'oracle.rs';file.write_text(z);exe=tmp/'oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',file,'-o',exe],check=True)
 # Full original genesis-relative path and short anchored suffixes on genuine graph.
 raw=[(692,691,None,0,0)]
 rng=random.Random(691692)
 for f,t in [(692,691),(691,692),(688,692),(692,688),(688,688),(690,692),(692,690)]+[(rng.randrange(670,693),rng.randrange(670,693))for _ in range(10)]:
  ca,cb=chain(parents,f),chain(parents,t);n=0
  for x,y in zip(ca,cb):
   if x!=y:break
   n+=1
  lower=ca[max(0,n-3)]
  for lim in (None,0,1):raw.append((f,t,lim,100,lower))
 lines=[str(len(parents))]+[ids[i].hex()+' '+ids[j].hex()for i,j in parents.items()]+[f'{ids[f].hex()} {ids[t].hex()} {"all" if l is None else l} {first} {ids[lo].hex()}'for f,t,l,first,lo in raw]
 rs=subprocess.run([exe],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True).stdout.splitlines();assert len(rs)==len(raw)
 cases=[]
 for args,got in zip(raw,rs):
  d=calc(ids,parents,*args);o=['UTXO','STATE']+[f'{("DR","DF","WR","WF")[k]}:{i}:{h.hex()}'if k!=4 else f'H:{i}' for k,i,h in d['ops']]
  expected='|'.join([','.join(h.hex()for h in d['removed']),','.join(h.hex()for h in d['added']),','.join(o),str(d['first']+len(d['after'])-1),','.join(f'{d["first"]+i}:{h.hex()}'for i,h in enumerate(d['after']))])
  assert got==expected,(args,got,expected);cases.append(d)
 print('compiled exact Rust path, apply_changes and commit_virtual_state with in-memory iterator, maps and batch recorder:',len(cases),'actual archive-derived input cases; full sibling 234-row index',flush=True)
 return cases
def add_member(w,name):
 q=w/'workspace.blood';members=json.loads(q.read_text().split('members:',1)[1][:-1]);q.write_text('Workspace{members:'+json.dumps(sorted(members+[name]))+'}')
def rows(ids,start):
 return '['+','.join(f'IndexRow{{index:{start+i},hash:{lit(h)}}}'for i,h in enumerate(ids))+']'
def test_index(cases):
 s=['namespace kaspa.virtualreorg','test "exact Rust selected-chain forward reverse batch and truncation on archive-derived paths" {']
 for c in cases:
  a=c['before'];f=c['first'];b=c['after']
  ops='['+','.join('Operation{kind:.'+('DeleteReverse','DeleteForward','WriteReverse','WriteForward','Highest')[k]+f',index:{i},hash:{lit(h)}}}'for k,i,h in c['ops'])+']'
  s+=['{',f'let .Ok(x)=open_index({f},{f+len(a)-1},{rows(a,f)},{rows(a,f)})else{{assert false;return}}',
    f'let .Ok(q)=plan_index(x,{vec(c["removed"])},{vec(c["added"])})else{{assert false;return}}',
    f'assert index_pin(x)=={lit(index_pin(a,f))}&&plan_pin(q)=={lit(c["pin"])}&&plan_common(q)=={lit(c["common"])}&&index_pin(plan_after(q))=={lit(index_pin(b,f))}',
    f'let e:Vec<Operation>={ops};let o=plan_ops(q);assert o.len()==e.len();for i in 0..e.len(){{assert e[i].kind==o[i].kind&&e[i].index==o[i].index&&e[i].hash==o[i].hash}}',
    f'let r=index_rows(plan_after(q));let a:Vec<IndexRow>={rows(b,f)};assert r.len()==a.len();for i in 0..r.len(){{assert r[i].index==a[i].index&&r[i].hash==a[i].hash}}','}']
 a=cases[1]['before'];f=cases[1]['first'];assert len(a)>=2
 s+=['}','test "strict logical mapping guard rejects stale and malformed before any plan" {',
 f'let r:Vec<IndexRow>={rows(a,f)};let .Ok(x)=open_index({f},{f+len(a)-1},r,r)else{{assert false;return}}',
 f'assert open_index({f},{f+len(a)-1},r,[])is .Err(.Bounds)',
 f'let bad=r.clone();bad[0].hash=Vec.filled(32,0u8);assert open_index({f},{f+len(a)-1},r,bad)is .Err(.Map)',
 'let bad=r.clone();bad[0].index+=1;assert open_index(r[0].index,r[r.len()-1].index,bad,r)is .Err(.Map)',
 'assert plan_index(x,[r[0].hash.clone()],[])is .Err(.Path)',
 'assert plan_index(x,[],[r[0].hash.clone()])is .Err(.Path)',
 'let xh=r[0].hash.clone();let last=IndexRow{index:std.u64.MAX,hash:move xh};let .Ok(o)=open_index(std.u64.MAX,std.u64.MAX,[last.clone()],[last])else{assert false;return};assert plan_index(o,[],[Vec.filled(32,0u8)])is .Err(.Bounds)','}']
 return '\n'.join(s)+'\n'
def archive_stage(w,bp,ar,rows0,proof,old,real,c,ids):
 p.archive_stage(w,bp,ar,rows0,proof,old,real)
 d=w/'diff/tests.blood';s=d.read_text();body=s.split('test "actual rooted sibling reorg from 692 to higher hash 691 with empty net" {',1)[1].split(';let s=archive_summary(r)',1)[0].replace('assert false;return','return .None')
 d.write_text('namespace kaspa.virtualdiff\npub fn fixture_diff()->Option<ArchiveReceipt>{'+body+';.Some(r)}\n')
 a=w/'reorg';v.package(a,'kaspa_virtual_reorg_archive',['kaspa_virtual_diff_archive'])
 shutil.copyfile(H/'index.blood',a/'index.blood');shutil.copyfile(H/'archive.blood',a/'archive.blood');add_member(w,'reorg')
 bi=index_pin(c['before']);ai=index_pin(c['after']);assert len(c['before'])==234
 s=(a/'archive.blood').read_text();assert bi.hex()in s and ai.hex()in s
 old=ar[691]['root'];new=old
 q=b'KBVRJP01'+b''.join(blob(x)for x in (hx(AD),hx(p.ARCH_PRIOR),hx(v.AR),ids[692],ids[691],ids[688],old,new,hx(NP),bi,ai,c['pin'],hx(TR),hx(SC),hx(PR)))+le(233)*2+le(0)*2+blob(bytes(range(4)))
 expected=sha(q);print('actual rooted prior diff -> journal plan',expected.hex(),'old/new index',bi.hex(),ai.hex(),'index ops 5, empty net, logical batch only',flush=True)
 r=rows(c['before'],0)
 t=['namespace kaspa.virtualreorg','test "actual rooted old sibling archive chain index changes despite equal UTXO roots" {',
 'let .Some(prior)=kaspa.virtualdiff.fixture_diff()else{assert false;return}',
 f'let m:Vec<IndexRow>={r};let .Ok(i)=open_index(0,233,m,m)else{{assert false;return}}',
 f'let .Ok(p)=archive_plan(prior,i,{lit(expected)})else{{assert false;return}};let s=journal_summary(p)',
 f'assert s.digest=={lit(expected)}&&s.old_index=={lit(bi)}&&s.new_index=={lit(ai)}&&s.index_plan=={lit(c["pin"])}&&s.chain_ops.len()==5&&s.old_highest==233&&s.new_highest==233',
 f'assert s.old_tip=={lit(ids[692])}&&s.new_tip=={lit(ids[691])}&&s.common=={lit(ids[688])}&&s.net_remove==0&&s.net_add==0&&s.old_root==s.new_root&&s.logical_actions==[0u8,1,2,3]&&!s.commit_allowed&&current_authority(p)is .Err(.Authority)',
 'assert s.chain_ops[0].kind==.DeleteReverse&&s.chain_ops[1].kind==.DeleteForward&&s.chain_ops[2].kind==.WriteReverse&&s.chain_ops[3].kind==.WriteForward&&s.chain_ops[4].kind==.Highest',
 'assert s.chain_ops[0].hash==s.old_tip&&s.chain_ops[1].hash==s.old_tip&&s.chain_ops[2].hash==s.new_tip&&s.chain_ops[3].hash==s.new_tip&&s.chain_ops[4].index==233',
 'assert archive_plan(prior,i,Vec.filled(32,0u8))is .Err(.Binding)',
 'let x=m.clone();x[0].hash=Vec.filled(32,0u8);let .Ok(t)=open_index(0,233,x,x)else{assert false;return};assert archive_plan(prior,t,Vec.filled(32,0u8))is .Err(.Scope)','}']
 (a/'tests.blood').write_text('\n'.join(t)+'\n')
def current_stage(w,st,root,source,priorco,co):
 p.current_stage(w,st,root,source,priorco,co)
 d=w/'diff/tests.blood';s=d.read_text();body=s.split('test "actual previous current acceptance receipt cannot issue diff authority" {',1)[1].split(';let s=summary(r)',1)[0].replace('assert false;return','return .None')
 d.write_text('namespace kaspa.virtualdiffcurrent\npub fn fixture_current_diff()->Option<Receipt>{'+body+';.Some(r)}\n')
 a=w/'reorg';v.package(a,'kaspa_virtual_reorg_current',['kaspa_virtual_diff_current']);shutil.copyfile(H/'current.blood',a/'current.blood');add_member(w,'reorg')
 j=st.j;b=st.b;q=b'KBVRCU01'+b''.join(blob(hx(x))for x in (CD,j.SOURCE,j.GEN,SC,PR))+le(4)
 for i in (0,1,2,23):
  q+=blob(j.ident(i))+blob(hx(b.ALL[i]['header']['utxoCommitment']))+hashes(j.parents(i))+hashes([x[1]for x in source[i]['tx']])
 expected=sha(q);print('current exact refusal',expected.hex(),flush=True)
 t=['namespace kaspa.virtualreorgcurrent','test "current source exact prior receipt cannot issue any virtual journal actions" {',
 'let .Some(p)=kaspa.virtualdiffcurrent.fixture_current_diff()else{assert false;return}',
 f'let .Ok(r)=review(p,{lit(expected)})else{{assert false;return}};let s=summary(r)',
 f'assert s.digest=={lit(expected)}&&s.ids=={vec([j.ident(i)for i in (0,1,2,23)])}&&s.missing_status_counts==[{",".join(str(len(j.parents(i)))for i in (0,1,2,23))}]&&s.authenticated_roots==0&&s.prepared_actions==0&&!s.commit_allowed&&current_authority(r)is .Err(.Authority)',
 'assert review(p,Vec.filled(32,0u8))is .Err(.Binding)','}'];(a/'tests.blood').write_text('\n'.join(t)+'\n')
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--hydrated',type=Path,required=True);q.add_argument('--rustc',default='rustc');q.add_argument('--blood',default='blood');q.add_argument('--part',choices=['index','archive','current','all','pins'],default='all');a=q.parse_args()
 with tempfile.TemporaryDirectory(prefix='virtual-reorg-')as f:
  t=Path(f);ids,parents=archive_ids(a.reference,a.repo);cases=oracle(a.reference,a.rustc,t,ids,parents);c=cases[0]
  if a.part=='pins':
   print('PIN',index_pin(c['before']).hex(),index_pin(c['after']).hex(),c['pin'].hex());return
  if a.part in ('index','all'):
   for e in ('vm','native'):
    w=t/e;w.mkdir();d=w/'reorg';v.package(d,'kaspa_virtual_reorg_index',[]);shutil.copyfile(H/'index.blood',d/'index.blood');(d/'tests.blood').write_text(test_index(cases[1:]));(w/'workspace.blood').write_text('Workspace{members:["reorg"]}')
    v.run(w,t/(e+'db'),e,'reorg',a.blood);shutil.rmtree(w);shutil.rmtree(t/(e+'db'))
  if a.part in ('archive','all','current'):
   st=v.overlay(t/'source',a.repo);source=v.current_src(st,a.hydrated)
  if a.part in ('archive','all'):
   ar,rs,proof=v.archival(a.reference,a.repo,st.b);old=p.old_sibling(a.reference,a.repo,st.b,ar);real=p.actual_diff(proof)
   w=t/'archive';w.mkdir();archive_stage(w,a.repo,ar,rs,proof,old,real,c,ids);v.run(w,t/'adb','native','reorg',a.blood);shutil.rmtree(w);shutil.rmtree(t/'adb')
  if a.part in ('current','all'):
   w=t/'current';w.mkdir();rd=t/'r';rd.mkdir();co=st.oracle(a.reference,a.rustc,rd);pd=t/'p';pd.mkdir();priorco=st.j.oracle(a.reference,a.rustc,pd)
   current_stage(w,st,a.reference,source,priorco,co);v.run(w,t/'cdb','native','reorg',a.blood)
if __name__=='__main__':main()
