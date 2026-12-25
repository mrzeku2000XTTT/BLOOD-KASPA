#!/usr/bin/env python3
import argparse,hashlib,importlib.util,json,random,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;S=H.parent/'next-tn10-virtual-sequence-commit-review'
def mod(path,name):
 z=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(z);z.loader.exec_module(m);return m
s=mod(S/'verify.py','prior_seq');r=s.r;p=s.p;v=s.v;sha=p.sha;hx=p.hx;le=p.le;blob=p.blob;hashes=p.hashes;lit=p.lit;vec=p.vec
L='fa32b8cf5d0bc5404d3252990e63ca5953b3c97279fbf1171ca695f053c8da7b';MF='0e0e271cf8a255dcdb197fdf0549c2ae1071a45799a88445d8e27c476f4761ef';K='cc80fbbdbe45aa6e5727eacf11d80c4ab866272f5750de46eb728aa602e7ec1f';BO='5b6f7e5b796ddcfc99282733bf9bb30bf16d5ca7f6f9c6a00d6494e864b07123';PROC='25ebb900e4456c8007422ade85a319f8b14615b1d133b64172ab844d83d7cca4';PR=p.PROC;SI='dcfa9143d80359a05e61348778bec02d0ba92832b7a0bac835b146d2e136c5fa';P='c58d779cc5a2aef0cb7ba08d21542beb7fa56191074b2401335fde55b305f9a4';C='db76b0e85f04c7603491868102b3fcc1acada4aa2a5d3bcc25af85d7dc98b48b'
def store_pin(rows,markers):
 d=b'KBVLST01'+le(len(rows))
 for k,bs,b,t in sorted(rows,key=lambda x:(x[0],-x[1],x[2])):d+=blob(k)+le(bs)+blob(b)+blob(t)
 d+=le(len(markers))
 for bs,b,kind,keys in sorted(markers,key=lambda x:(-x[0],x[2],x[1])):d+=le(bs)+blob(b)+bytes([kind])+hashes(keys)
 return sha(d)
def original(g):
 states=g['states'];heads=g['heads'];ids=[hx(x['hash'])for x in heads];ids.append(hx(p.OLD));rows=[];markers=[]
 for i in range(1,693):
  j=min(i,691);bs=heads[j]['blueScore']
  if bs<487:continue
  x=states[j];keys=[]
  for k,l in sorted(x['lanes'].items()):
   if l['last']==bs:rows.append((k,bs,ids[i],l['tip']));keys.append(k)
  if keys:markers.append((bs,ids[i],0,keys))
 paths=[[ids[j]for j in states[i]['chain']]for i in (688,691)];par,new=paths;old=par+[ids[692]];assert len(par)==233 and new[-2]==par[-1] and len(old)==len(new)==234
 return rows,markers,[par,old,new]
def canonical(known,b):return b==bytes(32)or known[b]==0
def query(rows,known,after,lo,hi,limit):
 out=[];keys=sorted({x[0]for x in rows if after is None or x[0]>after})
 for k in keys:
  a=next((x for x in sorted(rows,key=lambda x:(x[0],-x[1],x[2]))if x[0]==k and lo<=x[1]<=hi and canonical(known,x[2])),None)
  if a:out.append(a)
  if len(out)==limit:break
 return out
def expiry(rows,marks,known,parent,current,f):
 lo=max(0,parent-f);hi=max(0,current-f);seen=set();out=[]
 for bs,b,t,keys in sorted(marks,key=lambda x:(-x[0],x[2],x[1])):
  if t or not lo<=bs<hi or not canonical(known,b):continue
  for k in keys:
   if k in seen:continue
   seen.add(k)
   if not any(x[0]==k and hi<=x[1]<=parent and canonical(known,x[2])for x in rows):out.append(k)
 return out
def generate_oracle(root,rustc,tmp,g):
 a=p.pin(root/'consensus/smt-store/src/lane_version_store.rs',L).decode();m=p.pin(root/'consensus/smt-store/src/maybe_fork.rs',MF).decode();b=p.pin(root/'consensus/src/pipeline/virtual_processor/bounds.rs',BO).decode();c=p.pin(root/'consensus/src/pipeline/virtual_processor/processor.rs',PR).decode();d=p.pin(root/'consensus/smt-store/src/processor.rs',PROC).decode();p.pin(root/'consensus/smt-store/src/keys.rs',K);p.pin(root/'consensus/smt-store/src/score_index.rs',SI)
 method=g['method'];sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 z=(H/'oracle.template.rs').read_text().replace('/*MAYBE*/',m.replace('use kaspa_hashes::Hash;','')).replace('/*CURSOR*/',sec(a,'fn start_seek_key(', '#[cfg(test)]\nmod tests')).replace('/*LATEST*/',method(a,'get_at_canonical')).replace('/*BOUNDS*/','\n'.join(method(b,x)for x in ('new','selected_parent_read_bounds','newly_expired_range','inclusive_prune_cutoff')).replace('            #[cfg(test)]\n            current_blue_score,\n','')).replace('/*CANONICAL*/',method(c,'is_smt_canonical')).replace('/*EXPIRY*/',method(c,'expire_stale_lanes')).replace('/*CHANGES*/','\n'.join(method(d,x)for x in ('new','expire','update','flush_score_index')))
 # First new() in processor is SmtReadBounds; actual BlockLaneChanges new.
 wrong=method(d,'new');z=z.replace(wrong,method(d[d.index('impl BlockLaneChanges'):],'new'),1)
 file=tmp/'oracle.rs';file.write_text(z);exe=tmp/'oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',file,'-o',exe],check=True);return exe
def cases(exe,rows,markers,ops):
 feed=[str(len(rows))]+[f'{k.hex()} {bs} {b.hex()} {tip.hex()}'for k,bs,b,tip in rows]+[str(len(markers))]+[f'{bs} {b.hex()} {kind} '+' '.join(k.hex()for k in keys)for bs,b,kind,keys in markers];want=[];out=[]
 for op,t,lo,known,param in ops:
  line=f'{op} {t} {lo} {len(known)} '+' '.join(k.hex()+' '+str(x)for k,x in known.items())+' '
  if op=='P':
   after,lim=param;line+=('-'if after is None else after.hex())+' '+str(lim)
   q=query(rows,known,after,lo,t,lim);o=','.join(f'{k.hex()}:{bs}:{b.hex()}:{tip.hex()}'for k,bs,b,tip in q)
  elif op=='E':
   f=param;line+=str(f);q=expiry(rows,markers,known,t,lo,f);o=str(len(q))+'|'+','.join(k.hex()for k in q)+'|'+str(max(0,lo-f-1))
  else:
   e,u,extra,before=param;line+=' '.join([str(len(e)),*(k.hex()for k in e),str(len(u)),*(z for k,tip,new in u for z in(k.hex(),tip.hex())),*(k.hex()for k in extra)])
   a=sorted(k for k,tip,new in u);st=sorted(set(e)-set(a))+extra;q=(a,st,sum(int(x[2])for x in u),len(e),before+sum(int(x[2])for x in u)-len(e))
   o='|'.join(f'{t}:{kind}:'+','.join(k.hex()for k in ks)for kind,ks in enumerate((a,st))if ks)
  feed.append(line);want.append(o);out.append((op,t,lo,known,param,q))
 got=subprocess.run([exe],input='\n'.join(feed)+'\n',text=True,capture_output=True,check=True).stdout.splitlines();assert got==want,(got,want)
 return out
def synthetic():
 f=lambda n:bytes([n])*32
 # lane 1 old canonical and off-chain newer, lane2 expires despite future
 # anticone and structural markers; lane3 imported zero canonical; max key.
 rows=[(f(1),90,f(20),f(100)),(f(1),96,f(21),f(101)),(f(1),100,f(22),f(102)),(f(2),91,f(20),f(103)),(f(2),104,f(23),f(104)),(f(3),99,f(0),f(105)),(f(255),99,f(21),f(106)),(f(4),94,f(24),f(107)),(f(1),96,f(25),f(108))]
 marks=[]
 for k,bs,b,t in rows:
  assert not any(z[:2]==(bs,b)for z in marks)or True
  existing=next((z for z in marks if z[:3]==(bs,b,0)),None)
  if existing:existing[3].append(k)
  else:marks.append((bs,b,0,[k]))
 marks.append((92,f(20),1,[f(5)]))
 known={f(20):0,f(21):0,f(22):1,f(23):1,f(24):2,f(25):1}
 ops=[]
 for lo,t in [(90,100),(95,100),(0,99),(101,110),(105,106),(100,99),(0,2**64-1)]:
  for after in (None,f(1),f(2),f(255)):
   ops.append(('P',t,lo,known,(after,2)))
 for pa,cu,fi in [(100,105,10),(100,100,10),(100,106,10),(99,105,10),(100,111,10),(5,8,10),(105,111,10)]:ops.append(('E',pa,cu,known,fi))
 ops.append(('C',105,0,known,([f(2),f(4)],[(f(2),f(109),True),(f(3),f(110),False)],[f(7),f(6)],4)))
 ops.append(('C',105,0,known,([],[],[],0)))
 return rows,marks,ops
def versions(rows):
 return '['+','.join(f'Version{{key:{lit(k)},score:{bs},block:{lit(b)},tip:{lit(t)}}}'for k,bs,b,t in rows)+']'
def marker_lit(m):
 return '['+','.join(f'Marker{{score:{bs},block:{lit(b)},kind:.{"LeafUpdate"if k==0 else "Structural"},keys:{vec(ks)}}}'for bs,b,k,ks in m)+']'
def known_lit(ks):
 return '['+','.join(f'Known{{block:{lit(b)},relation:.{("Canonical","Fork","Pruned")[x]}}}'for b,x in ks.items())+']'
def tests(rows,marks,out):
 k=out[0][3];t=['namespace kaspa.virtual_lanestore',f'fn fixture()->Option<Store>{{let .Ok(s)=open({versions(rows)},{marker_lit(marks)})else{{return .None}};.Some(s)}}',
 'test "compiled exact canonical cursor expiry and marker parity" {','let .Some(s)=fixture()else{assert false;return}',f'let .Ok(v)=view(s,{known_lit(k)},true)else{{assert false;return}}']
 for op,target,lo,known,param,q in out:
  if op=='P':
   after,lim=param;aft='.None'if after is None else '.Some('+lit(after)+')'
   t+=[f'{{let .Ok(x)=page(v,{aft},{lo},{target},{lim})else{{assert false;return}};let expected:Vec<Version>={versions(q)};assert x.rows.len()==expected.len();for i in 0..x.rows.len(){{let a=x.rows[i];let b=expected[i];assert a.key==b.key&&a.score==b.score&&a.block==b.block&&a.tip==b.tip}}}}']
  elif op=='E':t+=[f'assert expiry(v,{target},{lo},{param})==.Ok({vec(q)})&&prune_cutoff({lo},{param})=={max(0,lo-param-1)}']
  else:
   e,u,extra,before=param;a,st,nc,ec,count=q
   ts='['+','.join(f'Update{{key:{lit(k)},tip:{lit(t)},is_new:{str(new).lower()}}}'for k,t,new in u)+']'
   t+=[f'{{let .Ok(c)=changes({vec(e)},{ts},{vec(extra)},{before})else{{assert false;return}};assert c.leaf_updates=={vec(a)}&&c.structural=={vec(st)}&&c.new_count=={nc}&&c.expired_count=={ec}&&c.active_after=={count}}}']
 t+=['}', 'test "missing ancestry and imported marker cannot silently become authority" {','let .Some(s)=fixture()else{assert false;return}', 'let .Ok(v)=view(s,[],false)else{assert false;return}',
 'assert page(v,.None,90,100,2)is .Err(.UnknownAncestry)',f'assert latest(v,{lit(bytes([3])*32)},90,100)is .Err(.UnknownAncestry)',
 f'assert open({versions(rows)},[])is .Err(.MissingMarker)',f'assert open([],{marker_lit(marks)})is .Err(.MissingVersion)',
 'assert prune_cutoff(691,200)==490&&prune_cutoff(8,10)==0','}']
 return '\n'.join(t)+'\n'
def archive_stage(w,bp,ar,rs,proof,old,real,cx,ids,g,witness,no,rs0,marks,paths):
 s.archive_stage(w,bp,ar,rs,proof,old,real,cx,ids,g,witness,no)
 d=w/'bridge/tests.blood';t=d.read_text().split('test "same-root same-sequence siblings reorg exact added acceptance, virtual own sequence remains unavailable" {',1)[1].split(';let s=summary(p0)',1)[0].replace('assert false;return','return .None')
 d.write_text('namespace kaspa.virtualseq\npub fn fixture_sequence()->Option<Receipt>{'+t+';.Some(p0)}\n')
 a=w/'lane';v.package(a,'kaspa_virtual_lane_archive',['kaspa_virtual_sequence_archive','kaspa_active_sequence_state','kaspa_sequence_commit']);r.add_member(w,'lane')
 for f in ('store.blood','archive.blood'):shutil.copyfile(H/f,a/f)
 pin=store_pin(rs0,marks);par,oldp,newp=paths;pp,op,np=[r.index_pin(z)for z in paths]
 assert pin.hex()in(a/'archive.blood').read_text() and pp.hex()in(a/'archive.blood').read_text()
 pr=g['parent']['root'];nr=g['q']['lr'];keys=sorted(g['parent']['lanes'])
 expected=sha(b'KBVLAR01'+b''.join(blob(x)for x in(hx(P),hx(v.AR),pin,pp,op,np,par[-1],oldp[-1],newp[-1],pr,nr,nr))+le(2)+le(490)+hashes([])+hashes(keys)+hashes([]))
 print('exact original reconstructed lane-store archive binding',expected.hex(),'version rows',len(rs0),'leaf markers',len(marks),'store',pin.hex(),'parent path',pp.hex(),'old/new lane root',nr.hex(),flush=True)
 t=['namespace kaspa.virtual_lanestore','test "actual original same-score sibling lane versions distinct provenance and equal roots" {','let .Some(p)=kaspa.virtualseq.fixture_sequence()else{assert false;return}',
 f'let .Ok(s)=open({versions(rs0)},{marker_lit(marks)})else{{assert false;return}}',
 f'let parent={vec(par)};let old={vec(oldp)};let new={vec(newp)}',
 f'let .Ok(r)=review_archive(p,s,parent,old,new,{lit(expected)})else{{assert false;return}};let q=summary(r)',
 f'assert q.digest=={lit(expected)}&&q.store_pin=={lit(pin)}&&q.parent_root=={lit(pr)}&&q.old_root=={lit(nr)}&&q.new_root==q.old_root&&q.active_count==2&&q.expired.len()==0&&q.leaf_markers=={vec(keys)}&&q.structural_markers.len()==0&&q.prune_cutoff==490&&q.different_version_provenance&&!q.current_authority&&!q.physical_prune_allowed&&current_authority(r)is .Err(.Authority)',
 'assert review_archive(p,s,parent,new,old,Vec.filled(32,0u8))is .Err(.Scope)','}'];(a/'tests.blood').write_text('\n'.join(t)+'\n')
def current_stage(w,st,root,source,priorco,co):
 s.current_stage(w,st,root,source,priorco,co)
 d=w/'bridge/tests.blood';t=d.read_text().split('test "actual current journal refusal prevents virtual sequence and notification" {',1)[1].split(';let s=summary(r)',1)[0].replace('assert false;return','return .None')
 d.write_text('namespace kaspa.virtualseqcurrent\npub fn fixture_current_sequence()->Option<Receipt>{'+t+';.Some(r)}\n')
 a=w/'lane';v.package(a,'kaspa_virtual_lane_current',['kaspa_virtual_sequence_current']);shutil.copyfile(H/'current.blood',a/'current.blood');r.add_member(w,'lane')
 j=st.j;ids=[j.ident(i)for i in (0,1,2,23)];expected=sha(b'KBVLCU01'+b''.join(blob(hx(x))for x in (C,j.SOURCE,j.GEN,L,PR))+le(4)+b''.join(blob(x)for x in ids))
 print('current exact lane-store refusal',expected.hex(),flush=True)
 t=['namespace kaspa.virtual_lanecurrent','test "current sequence refusal cannot mint lane cursor or pruning authority" {','let .Some(p)=kaspa.virtualseqcurrent.fixture_current_sequence()else{assert false;return}',
 f'let .Ok(r)=review(p,{lit(expected)})else{{assert false;return}};let q=summary(r);assert q.digest=={lit(expected)}&&q.ids=={vec(ids)}&&!q.active_store_authenticated&&!q.cursor_authenticated&&!q.prune_allowed&&current_authority(r)is .Err(.Authority)',
 'assert review(p,Vec.filled(32,0u8))is .Err(.Binding)','}'];(a/'tests.blood').write_text('\n'.join(t)+'\n')
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--hydrated',type=Path,required=True);q.add_argument('--rustc',default='rustc');q.add_argument('--blood',default='blood');q.add_argument('--part',choices=['store','archive','current','all','pins'],default='all');a=q.parse_args()
 with tempfile.TemporaryDirectory(prefix='virtual-lanestore-')as f:
  t=Path(f)
  if a.part in ('store','archive','all','pins'):
   g,witness=s.seq_fixture(a.reference,a.repo,a.rustc,t);rs0,marks,paths=original(g);exe=generate_oracle(a.reference,a.rustc,t,g)
   ar_ops=[]
   for path in paths:
    known={b:0 if b in path else 1 for _,_,b,_ in rs0};parent=path==paths[0];hi=687 if parent else 691;lo=hi-200
    ar_ops.extend([('P',hi,lo,known,(None,64)),('P',hi,lo,known,(None,1)),('P',hi,lo,known,(sorted(g['parent']['lanes'])[0],1)),('E',687,691,{b:0 if b in paths[0]else 1 for _,_,b,_ in rs0},200)])
   real=cases(exe,rs0,marks,ar_ops);print('actual source original bounded version/leaf-marker reconstruction',len(rs0),len(marks),'actual archive cursor and expiry oracle cases',len(real),flush=True)
   if a.part=='pins':
    print('PINS',store_pin(rs0,marks).hex(),r.index_pin(paths[0]).hex());return
  if a.part in ('store','all'):
   rs1,m1,ops=synthetic();out=cases(exe,rs1,m1,ops);print('compiled exact Rust cursor and expiry + marker output synthetic diagnostic controls',len(out),flush=True)
   for e in ('vm','native'):
    w=t/e;w.mkdir();d=w/'lane';v.package(d,'kaspa_virtual_lane_store',[]);shutil.copyfile(H/'store.blood',d/'store.blood');(d/'tests.blood').write_text(tests(rs1,m1,out));(w/'workspace.blood').write_text('Workspace{members:["lane"]}')
    v.run(w,t/(e+'db'),e,'lane',a.blood);shutil.rmtree(w);shutil.rmtree(t/(e+'db'))
  if a.part in ('archive','all','current'):
   st=v.overlay(t/'source',a.repo);source=v.current_src(st,a.hydrated)
  if a.part in ('archive','all'):
   no=s.oracle_notify(a.reference,a.rustc,t,g);ids,parents=r.archive_ids(a.reference,a.repo);cx=r.calc(ids,parents,692,691,None,0,0);ar,rs,proof=v.archival(a.reference,a.repo,st.b);old=p.old_sibling(a.reference,a.repo,st.b,ar);real=p.actual_diff(proof)
   w=t/'archive';w.mkdir();archive_stage(w,a.repo,ar,rs,proof,old,real,cx,ids,g,witness,no,rs0,marks,paths);v.run(w,t/'adb','native','lane',a.blood);shutil.rmtree(w);shutil.rmtree(t/'adb')
  if a.part in ('current','all'):
   w=t/'current';w.mkdir();rd=t/'r';rd.mkdir();co=st.oracle(a.reference,a.rustc,rd);pd=t/'p';pd.mkdir();priorco=st.j.oracle(a.reference,a.rustc,pd);current_stage(w,st,a.reference,source,priorco,co);v.run(w,t/'cdb','native','lane',a.blood)
if __name__=='__main__':main()
