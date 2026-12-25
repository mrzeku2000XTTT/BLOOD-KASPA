#!/usr/bin/env python3
"""Pinned processor status projections and exact historical current24 refusal."""
import argparse,hashlib,importlib.util,itertools,json,os,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;J=P/'next-tn10-candidate-pipeline-binding'
def sha(x):return hashlib.sha256(x).digest()
def pin(p,x):b=p.read_bytes();assert sha(b).hex()==x,p;return b
def mod(p,x,name):
 pin(p,x);s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
j=mod(J/'verify.py','0c7d80cbd4e5f4881e8cb9c8443c9c7b998566d47670ab5049958caa05317e11','joined')
b=j.b;ALL=j.ALL;parents=j.parents;ident=j.ident;lit=j.lit;vec=j.vec;blob=j.blob;le=j.le;hashes=j.hashes
JP='374e82b8f08c67bad4e1a3f438a656e5c8c1df48bfca81e7d42fcbaf8f6bdb0f'
SRC={
 'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73',
 'consensus/src/pipeline/header_processor/processor.rs':'71c5f6385ffb24ed0a2e457d93d10bbf16d0f8c8d1eb65f36223cbede27a5c0c',
 'consensus/src/pipeline/body_processor/processor.rs':'aa39ed16501b8d518dfeefe3f862ad7344fa958179964848ff7fb430e1ddfdd6',
 'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
 'consensus/src/pipeline/pruning_processor/processor.rs':'5d9c24024f745eb05200327be9a873f630b12b1d127bbc33114885d3d30203ca',
 'consensus/src/pipeline/deps_manager.rs':'cf305e3b73f0737bcee74f2aedea644ce94f0dfa7ecf2ea314c4513ad0a9da57',
}
# Actual original selected-parent hash chain within the incomplete current
# source. Status/cached-diff/verdict labels below are hypothetical only.
PATH_ROWS=[17,18,20,22,23]
def oracle(root,rustc,tmp):
 d={k:pin(root/k,v).decode()for k,v in SRC.items()}
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 stat='#[derive('+d['consensus/core/src/blockstatus.rs'].split('#[derive(',1)[1]
 stat=stat.replace('Serialize, Deserialize, ','').replace('#[cfg(feature = "mem_size")]\nimpl MemSizeEstimator for BlockStatus {}\n','')
 hd=sec(d['consensus/src/pipeline/header_processor/processor.rs'],'    fn process_header(','    fn build_processing_context(')
 bo=sec(d['consensus/src/pipeline/body_processor/processor.rs'],'    fn process_body(','    fn commit_body(')
 vp=sec(d['consensus/src/pipeline/virtual_processor/processor.rs'],'    fn calculate_utxo_state_relatively(','    fn commit_utxo_state(')
 # Confirm exact durable status effects in upstream commit functions,
 # which are adapted write-intent recording only (no DB is opened).
 assert 'StatusHeaderOnly).unwrap()'in d['consensus/src/pipeline/header_processor/processor.rs']
 assert 'StatusUTXOPendingVerification).unwrap()'in d['consensus/src/pipeline/body_processor/processor.rs']
 assert 'StatusUTXOValid).unwrap()'in d['consensus/src/pipeline/virtual_processor/processor.rs']
 assert 'task.requires_virtual_processing()'in d['consensus/src/pipeline/body_processor/processor.rs']
 assert 'self.is_ordinary()'in d['consensus/src/pipeline/deps_manager.rs']
 z=(H/'oracle.template.rs').read_text().replace('/*STATUS*/',stat).replace('/*HEADER*/',hd).replace('/*BODY*/',bo).replace('/*VIRTUAL*/',vp)
 f=tmp/'oracle.rs';f.write_text(z);exe=tmp/'oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 for p,c in zip(PATH_ROWS,PATH_ROWS[1:]):assert b.context(c,list(range(24)))[0]==ident(p)
 hcases=list(itertools.product(range(6),range(2),range(5)))
 bcases=[(s,t,a)for s,t in itertools.product(range(1,6),range(2))for a in (range(5)if not t else (0,1,4))]
 vcases=list(itertools.product(range(4),repeat=4))
 data=[]
 for s,t,a in hcases:data.append(f'H {ident(2).hex()} {s} {t} {a}')
 for s,t,a in bcases:data.append(f'B {ident(23).hex()} {s} {t} {a}')
 for c in vcases:data.append('V '+ident(PATH_ROWS[0]).hex()+' '+' '.join(ident(i).hex()+f' {v}'for i,v in zip(PATH_ROWS[1:],c)))
 got=[tuple(map(int,z.split()))for z in subprocess.run([exe],input='\n'.join(data)+'\n',text=True,capture_output=True,check=True).stdout.splitlines()]
 assert len(got)==len(data)
 hg=got[:len(hcases)];bg=got[len(hcases):len(hcases)+len(bcases)];vg=got[len(hcases)+len(bcases):]
 for (s,t,a),v in zip(hcases,hg):
  x=(1,1,0,0,0)if s==1 else (s,0,0,0,0)if s else (0,2,0,0,0)if a==1 else (0,a+1,0,0,0)if not t and a in (2,3)else (1,5,1,0,0)if not t and a==4 else (5,0,1,1,0)
  assert x==v,((s,t,a),x,v)
 for (s,t,a),v in zip(bcases,bg):
  x=(1,1,0,0,0)if s==1 else (s,0,0,0,int(not t))if s!=5 else (3,0,1,1,int(not t))if a==0 else (5,a+5,0,0,0)if a in (1,2,3)else (1,9,1,0,0)
  assert x==v
 for case,v in zip(vcases,vg):
  status=[(2,3,3,4)[k]for k in case];dp=mask=cached=commits=fail=0
  if case[-1]!=3:
   for i,k in enumerate(case):
    if dp!=i:
     if status[i]!=4:status[i]=4;mask|=1<<i;fail+=1
    elif k==0:cached+=1;dp=i+1
    elif k==1:status[i]=2;mask|=1<<i;commits+=1;dp=i+1
    elif k==2:status[i]=4;mask|=1<<i;fail+=1
  assert (dp,*status,mask,cached,commits,fail)==v,(case,v)
 print('compiled exact pinned header/body processor + validate paths and relative virtual state method on original IDs:',len(hcases),'header cases',len(bcases),'body cases',len(vcases),'forward selected-chain status/diff cases',flush=True)
 return (hcases,hg,bcases,bg,vcases,vg)
def prediction_tests(c):
 h,hg,bod,bg,v,vg=c
 lines=['namespace kaspa.statustransition',
 'fn stat(n:u8)->kaspa.candidatepipeline.Status{match n{0=>.Unknown,1=>.Invalid,2=>.UtxoValid,3=>.UtxoPending,4=>.Disqualified,_=>.HeaderOnly}}',
 'fn hstep(n:u8)->HeaderStep{match n{0=>.Pass,1=>.IsolationFail,2=>.ParentRelationsFail,3=>.PrePowFail,_=>.PostPowFail}}',
 'fn bstep(n:u8)->BodyStep{match n{0=>.Pass,1=>.BadMerkleRoot,2=>.MissingParents,3=>.PrunedBlock,_=>.OtherFailure}}',
 'fn check(p:Prediction,c:[u8])->bool{p.after==stat(c[0])&&p.ok==(c[1]==0)&&p.error_code==c[1]&&p.write_intent==(c[2]==1)&&p.commit_intent==(c[3]==1)&&p.ordinary_virtual_queue_intent==(c[4]==1)}']
 for mode,cases,got in [('header',h,hg),('body',bod,bg)]:
  flat=[n for case,r in zip(cases,got)for n in (*case,*r)]
  lines+=[f'test "pinned actual Rust {mode} processor status prediction" {{',
   'let d:Vec<u8>=['+','.join(map(str,flat))+']',
   'for i in 0..d.len()/8{let o=i*8']
  if mode=='header':lines+=['let r=header_prediction(stat(d[o]),d[o+1]==1,hstep(d[o+2]))']
  else:lines+=['let .Ok(r)=body_prediction(stat(d[o]),d[o+1]==1,bstep(d[o+2]))else{assert false;return}']
  lines+=['assert check(r,d[o+3..o+8])','}']
  if mode=='body':lines+=['assert body_prediction(.Unknown,false,.Pass)is .Err(.MissingEvidence)']
  lines+=['}']
 path=[ident(i)for i in PATH_ROWS]
 lines+=['fn steps(c:[u8])->Vec<Step>{',
  f'let ids:Vec<Vec<u8>>={vec(path)};let out:Vec<Step>=[]',
  'for i in 0..c.len(){let x=c[i];out.push(Step{id:ids[i+1].clone(),selected_parent:ids[i].clone(),status:if x==0{.UtxoValid}else{if x==3{.Disqualified}else{.UtxoPending}},cached_diff:x==0,verdict:if x==1{.FullPass}else{if x==2{.FullFailure}else{.NotSupplied}}})};move out}',
  'fn smask(s:[Step],ids:[Vec<u8>])->u64{let o:u64=0;for i in 0..s.len(){for x in ids{if x==s[i].id{o=o|(1u64<<i)}}};o}',
  'test "pinned Rust relative virtual forward chain status outcomes" {',
  'let cases:Vec<u8>=['+','.join(str(n)for case,r in zip(v,vg)for n in (*case,*r))+']',
  f'let from={lit(path[0])};let ids:Vec<Vec<u8>>={vec(path)}',
  'for i in 0..cases.len()/13{let o=i*13;let s=steps(cases[o..o+4]);let .Ok(r)=virtual_prediction(from,.UtxoValid,s)else{assert false;return}',
  'assert r.projected_diff_point==ids[cases[o+4].to_u64()]&&r.target_reached==(cases[o+4]==4)&&r.after.len()==4',
  'for k in 0..4{assert r.after[k]==stat(cases[o+5+k])}',
  'assert smask(s,r.status_write_intents)==cases[o+9].to_u64()&&r.cached_diffs_used==cases[o+10].to_u64()&&r.verified_commits==cases[o+11].to_u64()&&r.disqualified_transitions==cases[o+12].to_u64()','}}',
  'test "local conservative virtual preflight refuses missing status evidence and incoherent path" {',
  f'let from={lit(path[0])};let s=steps([1u8,1,1,1])',
  'assert virtual_prediction(from,.UtxoPending,s)is .Err(.Scope)',
  'let p=s.clone();p[0].status=.Unknown;assert virtual_prediction(from,.UtxoValid,p)is .Err(.MissingEvidence)',
  'let p=s.clone();p[0].status=.HeaderOnly;assert virtual_prediction(from,.UtxoValid,p)is .Err(.MissingEvidence)',
  'let p=s.clone();p[0].status=.Invalid;assert virtual_prediction(from,.UtxoValid,p)is .Err(.MissingEvidence)',
  'let p=s.clone();p[0].verdict=.NotSupplied;assert virtual_prediction(from,.UtxoValid,p)is .Err(.MissingEvidence)',
  'let p=s.clone();p[0].cached_diff=true;assert virtual_prediction(from,.UtxoValid,p)is .Err(.MissingEvidence)',
  'let p=s.clone();p[0].status=.UtxoValid;assert virtual_prediction(from,.UtxoValid,p)is .Err(.MissingEvidence)',
  'let p=s.clone();p[1].selected_parent=from.clone();assert virtual_prediction(from,.UtxoValid,p)is .Err(.Malformed)',
  'let p=s.clone();p[0].id=from.clone();assert virtual_prediction(from,.UtxoValid,p)is .Err(.Malformed)','}']
 return '\n'.join(lines)+'\n'
def current_test():
 body_rows=(0,1,2,23)
 d=b'KBSTAT01'+b''.join(blob(bytes.fromhex(x))for x in (JP,j.SOURCE,j.GEN,SRC['consensus/src/pipeline/header_processor/processor.rs'],SRC['consensus/src/pipeline/body_processor/processor.rs'],SRC['consensus/src/pipeline/virtual_processor/processor.rs']))+le(24)
 for i in range(24):
  sp=b.context(i,list(range(24)))[0];ps=parents(i)
  d+=blob(ident(i))+le(i)+bytes([i>0,i in body_rows,0])+ (b'\0'if sp is None else b'\1'+blob(sp))+hashes(ps)+hashes(ps if i in body_rows else [])
 digest=sha(d)
 print('native exact prior joined captured current24 status refusal receipt',digest.hex(),'unknown rows 24, original body observations 4, missing parent-header statuses 35, missing body-parent statuses 9, real write count 0',flush=True)
 t=['namespace kaspa.statustransition','test "actual opaque current24 join never promotes status" {',
  'let .Some(q)=kaspa.candidatepipeline.fixture_current_join()else{assert false;return}',
  f'let .Ok(r)=review_join(q,{lit(digest)})else{{assert false;return}};let s=summary(r)',
  f'assert s.digest=={lit(digest)}&&s.candidate_pipeline_pin=={lit(bytes.fromhex(JP))}&&s.source_pin=={lit(bytes.fromhex(j.SOURCE))}&&s.generation=={lit(bytes.fromhex(j.GEN))}',
  'assert s.rows.len()==24&&s.unknown_rows==24&&s.observed_body_rows==4&&s.missing_authenticated_parent_headers==35&&s.missing_authenticated_parent_bodies==9&&s.actual_status_write_count==0',
  'assert s.no_current_proof&&s.no_processing_pruning&&s.no_full_daa_pmt&&!s.can_header_commit&&!s.can_body_commit&&!s.can_virtual_commit&&current_authority(r)is .Err(.CurrentAuthority)',
  'assert review_join(q,Vec.filled(32,0u8))is .Err(.Scope)']
 for i in range(24):
  sp=b.context(i,list(range(24)))[0];ps=parents(i)
  t.append(f'let x=s.rows[{i}];assert x.id=={lit(ident(i))}&&x.source_index=={i}&&x.returned_header=={str(i>0).lower()}&&x.observed_body=={str(i in body_rows).lower()}&&x.local_status==.Unknown&&x.missing_authenticated_parent_headers=={vec(ps)}&&x.missing_authenticated_parent_bodies=={vec(ps if i in body_rows else [])}&&x.conditional_selected=='+('.None'if sp is None else f'.Some({lit(sp)})')+'&&x.header_transition_blocked&&x.body_transition_blocked&&x.virtual_transition_blocked')
 t+=['}']
 return '\n'.join(t)
def stage(ws,root,source,engine,co,priorco):
 j.stage(ws,root,source,engine,priorco)
 join=ws/'join';pin(join/'join.blood','db799b98773ba02049ddf2b2a9a0788d52a3d632dbaa9b9e3ce3ce14978d7eda')
 orig=(join/'join_tests.blood').read_text()
 # Reuse the actual prior fixture creation without changing its reviewed
 # production sources. Reduced VM reuses the original scope refusal.
 if engine=='native':
  a='test "current24 exact archived header body join refuses all state promotion" {'
  fixture=orig.split(a,1)[0]
  s=orig.split(a,1)[1].split(';let s=summary(r)',1)[0].replace('assert false;return','return .None')
  fixture+='pub fn fixture_current_join()->Option<Receipt>{'+s+';.Some(r)}\n'
  (join/'join_tests.blood').write_text(fixture)
 else:
  a='test "actual reduced original C body cannot satisfy prior current24 generation join" {'
  fixture=orig.split(a,1)[0];s=orig.split(a,1)[1].split('assert review(b,i,h,br,Vec.filled(32,0u8))is .Err(.Source)',1)[0].replace('assert false;return','return false')
  (join/'join_tests.blood').write_text(fixture+'pub fn fixture_reduced_blocked()->bool{'+s+'review(b,i,h,br,Vec.filled(32,0u8))is .Err(.Source)}\n')
 (join/'gate_tests.blood').unlink()
 s=ws/'statuses';s.mkdir();shutil.copyfile(H/'review.blood',s/'review.blood')
 (s/'package.blood').write_text('Package{name:"kaspa_status_transition_review",src:".",caps:[],deps:[Dep{name:"kaspa_candidate_pipeline_binding"}]}')
 (s/'predictions.blood').write_text(prediction_tests(co))
 (s/'current_tests.blood').write_text(current_test()if engine=='native'else 'namespace kaspa.statustransition\ntest "real reduced C observation cannot enter current24 status gate" {assert kaspa.candidatepipeline.fixture_reduced_blocked()}\n')
 names=json.loads((ws/'workspace.blood').read_text().split('members:',1)[1][:-1]);names.append('statuses');(ws/'workspace.blood').write_text('Workspace{members:'+json.dumps(sorted(names))+'}')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',type=Path,required=True);ap.add_argument('--hydrated',type=Path,required=True);ap.add_argument('--body23',type=Path,required=True);ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');ap.add_argument('--engine',choices=['vm','native','both'],default='both');a=ap.parse_args()
 pin(J/'verification-native.txt','16a9f207279471b481b4d5d1b43ef501dc4d189c492d4209b5b78ccb3b5455f6')
 prior=json.loads(pin(P/'next-tn10-dag-cli-integration/native-regression.json',j.PRIOR));assert prior['source_pin']==j.SOURCE and prior['generation']==j.GEN
 source=b.src_data(a.hydrated,a.body23)
 with tempfile.TemporaryDirectory(prefix='status-transition-')as tmp:
  d=Path(tmp);rd=d/'oracle';rd.mkdir();co=oracle(a.rust_root,a.rustc,rd);pd=d/'prior-oracle';pd.mkdir();priorco=j.oracle(a.rust_root,a.rustc,pd)
  for e in ('vm','native'):
   if a.engine not in ('both',e):continue
   ws=d/e;ws.mkdir();stage(ws,a.rust_root,source,e,co,priorco)
   env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
   for op in (['check','statuses'],['lint','statuses'],['test','statuses','--engine',e,'--timeout','240']):subprocess.run([a.blood,'--db',str(d/(e+'-db')),*op],cwd=ws,env=env,check=True)
   shutil.rmtree(ws);shutil.rmtree(d/(e+'-db'))
if __name__=='__main__':main()
