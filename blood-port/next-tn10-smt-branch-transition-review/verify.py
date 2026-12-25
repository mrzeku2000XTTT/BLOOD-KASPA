#!/usr/bin/env python3
import argparse,importlib.util,json,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;S=H.parent/'next-tn10-virtual-lane-store-review'
def mod(path,name):
 z=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(z);z.loader.exec_module(m);return m
l=mod(S/'verify.py','prior_lanestore');s=l.s;r=l.r;p=l.p;v=l.v;sha=p.sha;hx=p.hx;le=p.le;blob=p.blob;hashes=p.hashes;lit=p.lit;vec=p.vec
TREE='732d7b417e59da1fd187b26a5b1513389f33471c2e2d688ea6f3096950731663';STORE='60e160c1d435d59ef1e8d2db03c4de7d54ca6aec95ce628e0b7fc76909989879';LIB='b42d0afe0bb9933907bf2ec090bd00ae75b2570c895830e9362431007a3ca4de';PROC=l.PROC;P='8409dbbd2034e7c82ffcb7edf1859358fa6db06208e1d0ee74d3b8e876a40a37';C='2a9edaff17c679673421aeacbbf0ed83f29195fdfd038995d3c74cb049350f5a';Z=bytes(32)
def compiler(root,rustc,t,g):
 a=p.pin(root/'crypto/smt/src/store.rs',STORE).decode();b=p.pin(root/'crypto/smt/src/tree.rs',TREE).decode();c=p.pin(root/'crypto/smt/src/lib.rs',LIB).decode();d=p.pin(root/'consensus/smt-store/src/processor.rs',PROC).decode()
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 store=sec(a,'/// Key for a branch node','#[cfg(test)]\nmod tests');store='\n'.join(x for x in store.splitlines()if 'zerocopy::' not in x)
 tree=sec(b,'/// Map of changed nodes:','#[cfg(test)]\nmod tests')
 trait=sec(c,'pub trait SmtHasher:','// Build-time generated')
 h=sec(g['rust'],'const IV:','trait HasherBase').replace('->Hash{','->[u8;32]{')
 # Actual precomputed empty roots independently generated from real tag, not
 # a Rust database. Actual SMT tree and key/node codecs are unmodified.
 empty='['+','.join('Hash('+g['arr'](x)+')'for x in g['empty'])+']'
 meth=g['method'];lc=d[d.index('impl BlockLaneChanges'):]
 z=(H/'oracle.template.rs').read_text().replace('/*BLAKE*/',h).replace('/*HASH_NODE*/',meth(c,'hash_node')).replace('/*BIT_AT*/',meth(c,'bit_at')).replace('/*HASH_TRAIT*/',trait).replace('/*EMPTY*/',empty).replace('/*STORE*/',store).replace('/*TREE*/',tree).replace('/*PRUNE*/',meth(d,'prune')).replace('/*CHUNK*/',meth(d,'prune_chunk')).replace('/*LANECHANGES*/','\n'.join(meth(lc,n)for n in ('new','expire','update','flush_lanes','flush_score_index'))).replace('/*FLUSH*/',meth(d,'flush'))
 file=t/'oracle.rs';file.write_text(z);exe=t/'oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',file,'-o',exe],check=True);return exe
def lf(g,tip,score):return g['h']('SeqCommitActiveLeaf',tip+le(score))
def root(g,rows):return g['smt'](list(rows))
def input_pin(cases):
 d=b'KBSMAI01'+le(len(cases))
 for c in cases:
  d+=blob(c['block'])+le(c['score'])+blob(c['before'])+blob(c['after'])+le(len(c['old']))
  for k,h in c['old']:d+=blob(k)+blob(h)
  d+=le(len(c['touches']))
  for k,t in c['touches']:d+=blob(k)+(b'\0'if t is None else b'\1'+blob(t))
 return sha(d)
def real_cases(g):
 heads=g['heads'];states=g['states'];out=[]
 for i in (489,688,692,691):
  j=min(i,691);st=states[j];before=states[st['sp']];bs=heads[j]['blueScore']
  old=sorted((k,lf(g,x['tip'],x['last']))for k,x in before['lanes'].items())
  touches=sorted([(k,x['tip'])for k,x in st['lanes'].items()if x['last']==bs]+[(k,None)for k in before['lanes']if k not in st['lanes']])
  block=hx(p.OLD if i==692 else heads[i]['hash']);assert root(g,old)==before['root']
  out.append(dict(block=block,score=bs,old=old,touches=touches,before=before['root'],after=st['root'],row=i))
 assert [x['score']for x in out]==[489,687,691,691]
 return out
def synthetic(g):
 k=lambda n:bytes([n])+bytes(31);f=lambda n:bytes([n])*32
 a,b,c,d,e=k(0x10),k(0x90),k(0x92),k(0xA0),k(0x12)
 # Distinct branches, promotion, stale forced tombstone, resplit, no-op,
 # expiry/reactivation, full clear. All synthetic, no archive authority.
 src=[([],[(a,f(10)),(b,f(11))]), ([(a,f(10)),(b,f(11))],[(a,None)]),
 ([(b,f(11))],[(a,f(12))]), ([(a,f(12)),(b,f(11))],[(b,f(13))]),
 ([(a,f(12)),(b,f(13))],[(a,None),(b,None)]),([],[]),
 ([(a,f(12)),(b,f(13)),(c,f(14))],[(b,None),(a,f(15))]),
 ([(a,f(12)),(b,f(13)),(c,f(14))],[(a,None),(b,None)]),
 ([(b,f(13))],[(c,f(14)),(d,f(15)),(e,f(16))]),
 ([(a,f(12)),(b,f(13))],[(e,None)]),
 ([(a,f(12)),(e,f(13)),(b,f(14))],[(e,None)]),
 ([(a,f(12)),(e,f(13)),(b,f(14))],[])]
 # One deep leaf-parent control (both updated), and one sided update which
 # the pinned method may not preserve; fail closed rather than claim a
 # semantic consensus success if Rust and full leaf root diverge.
 deep0=bytes([0xAA])*31+b'\x10';deep1=deep0[:-1]+b'\x11'
 src.extend([([(deep0,f(12)),(deep1,f(13))],[(deep0,f(20)),(deep1,f(21))]), ([(deep0,f(12)),(deep1,f(13))],[(deep0,f(22))])])
 out=[]
 for i,(before,ts) in enumerate(src):
  bs=100+i;old=sorted((k,lf(g,t,bs-1))for k,t in before);aft=dict(old)
  for k,t in ts:
   if t is None:aft.pop(k,None)
   else:aft[k]=lf(g,t,bs)
  out.append(dict(block=f(70+i),score=bs,old=old,touches=sorted(ts),before=root(g,old),after=root(g,sorted(aft.items())),row=i))
 return out
def key_prefix(k,d):return (int.from_bytes(k,'big')&(((1<<256)-1)^((1<<(256-d))-1))).to_bytes(32,'big')
def flush_pin(c,branch,lp,leaf,st,extra,md):
 d=b'KBSMFL01'+blob(c['block'])+le(c['score'])+blob(c['after'])+bytes([md])+le(len(branch))
 for depth,key,val in branch:d+=bytes([depth])+blob(key)+blob(val)
 d+=hashes(leaf)+hashes(st)+hashes(extra)+le(len(lp))
 for k,t in lp:d+=blob(k)+blob(t)
 return sha(d)
def parse(exe,cs,cutoff):
 lines=[str(cutoff)]
 for c in cs:
  x=[str(c['score']),c['block'].hex(),str(len(c['old']))]
  for k,h in c['old']:x.extend([k.hex(),h.hex()])
  x.append(str(len(c['touches'])))
  for k,t in c['touches']:x.extend([k.hex(),'-'if t is None else t.hex()])
  lines.append(' '.join(x))
 got=subprocess.run([exe],input='\n'.join(lines)+'\n',capture_output=True,text=True,check=True).stdout.splitlines();assert len(got)==len(cs)+1
 out=[];markers=[]
 for c,line in zip(cs,got):
  if line.startswith('ROOT_MISMATCH:'):
   _,b,a,expected=line.split(':');assert hx(b)==c['before'] and hx(expected)==c['after'] and a!=expected
   print('bounded depth255 reference mismatch: original synthetic leaf keys',','.join(k.hex()for k,_ in c['old']),'touch',','.join(k.hex()for k,_ in c['touches']),'old root',b,'actual pinned Rust root',a,'independent complete surviving-leaf root',expected,flush=True);out.append(dict(mismatch=True,actual=hx(a)));continue
  b,a,ops=line.split('|');assert hx(b)==c['before'] and hx(a)==c['after']
  branch=[];lp=[];m={}
  for op in ops.split(';')if ops else []:
   x=op.split(':')
   if x[0]=='BP':assert int(x[3])==c['score'] and hx(x[4])==c['block'];branch.append((int(x[1]),hx(x[2]),hx(x[5])))
   elif x[0]=='LP':assert int(x[2])==c['score'] and hx(x[3])==c['block'];lp.append((hx(x[1]),hx(x[4])))
   else:assert x[0]=='M' and int(x[1])==c['score'] and hx(x[3])==c['block'];m[int(x[2])]=(int(x[4]),[hx(k)for k in x[5].split(',')])
  leaf=sorted(k for k,t in c['touches']if t is not None);expired=sorted(k for k,t in c['touches']if t is None)
  extra=sorted({value[:32]for _,_,value in branch if len(value)==64}-set(k for k,_ in c['touches']))
  st=expired+extra;md=max([d for d,_,_ in branch],default=0)
  assert lp==[(k,t)for k,t in c['touches']if t is not None]and (m.get(0)==(md,leaf)if leaf else 0 not in m)and(m.get(1)==(md,st)if st else 1 not in m)
  for kind,(depth,keys)in m.items():markers.append((c['score'],kind,c['block'],depth,keys))
  d=dict(mismatch=False,branch=branch,lp=lp,leaf=leaf,st=st,extra=extra,md=md,pin=flush_pin(c,branch,lp,leaf,st,extra,md));out.append(d)
 lanes=[];branches=set()
 for score,kind,b,md,ks in sorted(markers,key=lambda m:(-m[0],m[1],m[2])):
  if score>cutoff:continue
  for k in ks:
   lanes.append((k,score,b))
   for depth in range(md+1):branches.add((depth,key_prefix(k,depth),score,b))
 branches=sorted(branches)
 ops=[f'LD:{k.hex()}:{bs}:{b.hex()}'for k,bs,b in lanes]+[f'BD:{depth}:{k.hex()}:{bs}:{b.hex()}'for depth,k,bs,b in branches]
 if lanes:ops.append('BATCH')
 ops.append(f'RANGE:{cutoff}')
 assert got[-1]=='PRUNE|'+';'.join(ops)+'|'+str(cutoff),(got[-1],ops)
 pp=b'KBSMPR01'+le(cutoff)+le(len(lanes))+b''.join(blob(k)+le(bs)+blob(b)for k,bs,b in lanes)+le(len(branches))+b''.join(bytes([d])+blob(k)+le(bs)+blob(b)for d,k,bs,b in branches)
 return out,dict(lane=lanes,branch=branches,pin=sha(pp),cutoff=cutoff)
def leaves(a):return '['+','.join(f'Leaf{{key:{lit(k)},hash:{lit(h)}}}'for k,h in a)+']'
def touches(a):return '['+','.join(f'Touch{{key:{lit(k)},tip:'+('.None' if t is None else '.Some('+lit(t)+')')+'}'for k,t in a)+']'
def node_lit(a):return '['+','.join(f'Node{{key:Key{{depth:{d},prefix:{lit(k)}}},value:{lit(h)}}}'for d,k,h in a)+']'
def case_test(c,o):
 t=[f'let .Ok(base)=open({leaves(c["old"])},{lit(c["before"])})else{{assert false;return}}',f'let ts:Vec<Touch>={touches(c["touches"])};let up:Vec<Leaf>=[];for x in ts{{let h=if x.tip is .Some(t){{let .Ok(h)=leaf_hash(t,{c["score"]})else{{assert false;return}};h}}else{{zero()}};up.push(Leaf{{key:x.key.clone(),hash:h}})}}']
 if o['mismatch']:return t+['assert transition(base,up)is .Err(.Root)']
 t+=[f'let .Ok(tr)=transition(base,up)else{{assert false;return}};assert tree_root(after(tr))=={lit(c["after"])}',
 f'let e:Vec<Node>={node_lit(o["branch"])};let a=transition_nodes(tr);assert a.len()==e.len();for i in 0..a.len(){{assert same(a[i].key,e[i].key)&&a[i].value==e[i].value}}',
 f'let .Ok(f)=plan_flush(tr,{lit(c["block"])},{c["score"]},ts)else{{assert false;return}};let q=flush_summary(f);assert q.digest=={lit(o["pin"])}&&q.max_depth=={o["md"]}&&q.leaf_markers=={vec(o["leaf"])}&&q.structural_markers=={vec(o["st"])}&&q.promoted_extra=={vec(o["extra"])}','fs.push(f)']
 return t
def test_pure(cs,out,pr,engine):
 # shallow VM and native exact differential, deep cases native only to
 # exercise depth255 and reference mismatch guard without VM stack cap.
 t=['namespace kaspa.smtbranch','test "actual Rust SLO physical node value and prune order differential" {','let fs:Vec<Flush>=[]']
 for c,o in zip(cs,out):t+=['{',*case_test(c,o),'}']
 t+=[f'let .Ok(p)=plan_prune(fs,{pr["cutoff"]})else{{assert false;return}};let q=prune_summary(p);assert q.digest=={lit(pr["pin"])}&&q.lane_deletes.len()=={len(pr["lane"])}&&q.branch_deletes.len()=={len(pr["branch"])}&&q.score_range_intent&&q.cache_intent&&!q.actual_delete_allowed','}',
 'test "prefix mask boundaries and absent root fail closed" {',
 'let k=Vec.filled(32,255u8);let .Ok(a)=branch_key(255,k)else{assert false;return};assert a.prefix[31]==254&&a.prefix[0]==255',
 'let .Ok(a)=branch_key(0,k)else{assert false;return};assert a.prefix==zero()',
 'assert open([],zero())is .Err(.Root);assert branch_key(1,[])is .Err(.Malformed)','}']
 return '\n'.join(t)+'\n'
def archive_input(cs):
 return '['+','.join(f'ArchiveInput{{block:{lit(c["block"])},score:{c["score"]},before_leaves:{leaves(c["old"])},before_root:{lit(c["before"])},touches:{touches(c["touches"])},after_root:{lit(c["after"])}}}'for c in cs)+']'
def archive_stage(w,bp,ar,rs,proof,old,real,cx,ids,g,witness,no,rs0,marks,paths,cs,out,pr):
 l.archive_stage(w,bp,ar,rs,proof,old,real,cx,ids,g,witness,no,rs0,marks,paths)
 d=w/'lane/tests.blood';t=d.read_text().split('test "actual original same-score sibling lane versions distinct provenance and equal roots" {',1)[1].split(';let q=summary(r)',1)[0].replace('assert false;return','return .None')
 d.write_text('namespace kaspa.virtual_lanestore\npub fn fixture_lane()->Option<Receipt>{'+t+';.Some(r)}\n')
 b=w/'physical';v.package(b,'kaspa_smt_branch_archive',['kaspa_virtual_lane_archive']);r.add_member(w,'physical')
 for f in ('tree.blood','plan.blood','archive.blood'):shutil.copyfile(H/f,b/f)
 pin=input_pin(cs);assert pin.hex()in(b/'archive.blood').read_text()
 fps=[x['pin']for x in out];n0=len(out[2]['branch']);n1=len(out[3]['branch'])
 expected=sha(b'KBSMAR01'+blob(hx(P))+blob(pin)+hashes(fps)+blob(pr['pin'])+le(pr['cutoff'])+le(len(pr['lane']))+le(len(pr['branch']))+le(n0)+le(n1)+blob(cs[3]['after']))
 print('archive exact physical-branch sample receipt',expected.hex(),'input pin',pin.hex(),'flush pins',','.join(x.hex()for x in fps),'prune plan',pr['pin'].hex(),'lane and branch delete intents',len(pr['lane']),len(pr['branch']),'surviving old/new',n0,n1,flush=True)
 t=['namespace kaspa.smtbranch','test "actual original archived branch versions and protected surviving siblings at cutoff" {','let .Some(p)=kaspa.virtual_lanestore.fixture_lane()else{assert false;return}',
 f'let a:Vec<ArchiveInput>={archive_input(cs)};let .Ok(r)=review_archive(p,a,{lit(expected)})else{{assert false;return}};let q=archive_summary(r)',
 f'assert q.digest=={lit(expected)}&&q.input_pin=={lit(pin)}&&q.flush_pins=={vec(fps)}&&q.cutoff==490&&q.old_lane_deletes=={len(pr["lane"])}&&q.old_branch_deletes=={len(pr["branch"])}&&q.old_surviving_nodes=={n0}&&q.new_surviving_nodes=={n1}&&!q.physical_write_allowed&&archive_authority(r)is .Err(.Authority)',
 'let bad=a.clone();bad[0].score+=1;assert review_archive(p,bad,Vec.filled(32,0u8))is .Err(.Scope)','}'];(b/'tests.blood').write_text('\n'.join(t)+'\n')
def current_stage(w,st,root,source,priorco,co):
 l.current_stage(w,st,root,source,priorco,co)
 d=w/'lane/tests.blood';t=d.read_text().split('test "current sequence refusal cannot mint lane cursor or pruning authority" {',1)[1].split(';let q=summary(r)',1)[0].replace('assert false;return','return .None')
 d.write_text('namespace kaspa.virtual_lanecurrent\npub fn fixture_current_lane()->Option<Receipt>{'+t+';.Some(r)}\n')
 b=w/'physical';v.package(b,'kaspa_smt_branch_current',['kaspa_virtual_lane_current']);shutil.copyfile(H/'current.blood',b/'current.blood');r.add_member(w,'physical')
 j=st.j;ids=[j.ident(i)for i in (0,1,2,23)];expected=sha(b'KBSMCU01'+b''.join(blob(hx(x))for x in (C,j.SOURCE,j.GEN,TREE,PROC))+le(4)+b''.join(blob(x)for x in ids))
 print('current exact branch physical planning refusal',expected.hex(),flush=True)
 t=['namespace kaspa.smtbranchcurrent','test "exact current lane refusal prevents branch version flush or prune plan" {','let .Some(p)=kaspa.virtual_lanecurrent.fixture_current_lane()else{assert false;return}',
 f'let .Ok(r)=review(p,{lit(expected)})else{{assert false;return}};let q=summary(r);assert q.digest=={lit(expected)}&&q.candidates=={vec(ids)}&&!q.branch_versions_authenticated&&!q.flush_allowed&&!q.prune_allowed&&current_authority(r)is .Err(.Authority)',
 'assert review(p,Vec.filled(32,0u8))is .Err(.Binding)','}'];(b/'tests.blood').write_text('\n'.join(t)+'\n')
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--hydrated',type=Path,required=True);q.add_argument('--rustc',default='rustc');q.add_argument('--blood',default='blood');q.add_argument('--part',choices=['tree','archive','current','all','pins'],default='all');a=q.parse_args()
 with tempfile.TemporaryDirectory(prefix='smt-physical-')as f:
  t=Path(f)
  if a.part in ('tree','archive','all','pins'):
   g,witness=s.seq_fixture(a.reference,a.repo,a.rustc,t);exe=compiler(a.reference,a.rustc,t,g);cs=real_cases(g);out,pr=parse(exe,cs,490)
   print('compiled actual Rust SLO tree and storage flush/prune methods original four cases; exact input pin',input_pin(cs).hex(),'branch puts',[len(x['branch'])for x in out],'prune',len(pr['lane']),len(pr['branch']),flush=True)
   if a.part=='pins':return
  if a.part in ('tree','all'):
   scenarios=synthetic(g)
   for e in ('vm','native'):
    q=scenarios[:12] if e=='vm'else scenarios;o,pp=parse(exe,q,111)
    print('compiled synthetic SLO/prune controls',e,len(q),'root mismatch controls',sum(x['mismatch']for x in o),'promotion extra outputs',sum(len(x.get('extra',[]))for x in o),flush=True)
    w=t/e;w.mkdir();b=w/'physical';v.package(b,'kaspa_smt_branch_algebra',[]);shutil.copyfile(H/'tree.blood',b/'tree.blood');shutil.copyfile(H/'plan.blood',b/'plan.blood');(b/'tests.blood').write_text(test_pure(q,o,pp,e));
    if e=='vm':
     tests=[]
     for i,c in enumerate(q):
      oo,ppr=parse(exe,[c],111);tt=test_pure([c],oo,ppr,e)
      if i:tt=tt.split('test "prefix mask boundaries and absent root fail closed" {',1)[0].replace('namespace kaspa.smtbranch\n','',1)
      tt=tt.replace('actual Rust SLO physical node value and prune order differential',f'actual Rust SLO branch and prune case {i}')
      tests.append(tt)
     (b/'tests.blood').write_text('\n'.join(tests))
    (w/'workspace.blood').write_text('Workspace{members:["physical"]}')
    v.run(w,t/(e+'db'),e,'physical',a.blood);shutil.rmtree(w);shutil.rmtree(t/(e+'db'))
  if a.part in ('archive','all','current'):
   st=v.overlay(t/'source',a.repo);source=v.current_src(st,a.hydrated)
  if a.part in ('archive','all'):
   no=s.oracle_notify(a.reference,a.rustc,t,g);ids,parents=r.archive_ids(a.reference,a.repo);cx=r.calc(ids,parents,692,691,None,0,0);ar,rs,proof=v.archival(a.reference,a.repo,st.b);old=p.old_sibling(a.reference,a.repo,st.b,ar);real=p.actual_diff(proof);rs0,marks,paths=l.original(g)
   w=t/'archive';w.mkdir();archive_stage(w,a.repo,ar,rs,proof,old,real,cx,ids,g,witness,no,rs0,marks,paths,cs,out,pr);v.run(w,t/'adb','native','physical',a.blood);shutil.rmtree(w);shutil.rmtree(t/'adb')
  if a.part in ('current','all'):
   w=t/'current';w.mkdir();rd=t/'r';rd.mkdir();co=st.oracle(a.reference,a.rustc,rd);pd=t/'p';pd.mkdir();priorco=st.j.oracle(a.reference,a.rustc,pd);current_stage(w,st,a.reference,source,priorco,co);v.run(w,t/'cdb','native','physical',a.blood)
if __name__=='__main__':main()
