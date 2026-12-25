#!/usr/bin/env python3
"""Actual pinned DAA diff algebra + two rooted original sibling states + current refusal."""
import argparse,base64,gzip,hashlib,importlib.util,itertools,json,os,random,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;REC=H.parent;V=REC/'next-tn10-virtual-acceptance-review'
def pin(p,x):b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==x,p;return b
def mod(p,name):s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
v=mod(V/'verify.py','virtual_prior');le=v.le;blob=v.blob;hashes=v.hashes;hx=v.hx;lit=v.lit;vec=v.vec;sha=v.sha
DIF='f4b41e69c9a5d9e6f4230ccbb1a08af2516914e3887dbc298f2cf82110ced3d6'
COL='8bf2e12bf10bb890a9b6ababdd49cb44eb74e1789a6e2c4aaede97f30c28ade7'
PROC='dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb'
STATUS='2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73'
ROSTER='cd474775eb7d4a094e023a500f147cddbd664fe13017aab7a7b8f2a5006235a4'
OLD='af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15'
ARCH_PRIOR='1cf2dc55f86fe90b15e86eb7be9cb651888196d870befc709f8170cd4904fb5e'
CUR_PRIOR='6bc7fdbc5e122810513c1c0a7e84962ebdf98d4f6272011c9fc4005dd81cee9f'
def key(r):return (hx(r['id']),r['index'])
def record_bytes(r):return blob(hx(r['id']))+le(r['index'])+le(r['value'])+le(r['version'])+blob(hx(r['script']))+le(r['daa'])+bytes([r['coinbase'],0])
def diff_pin(d):
 a,r=d;return sha(b'KBVDIF01'+le(len(a))+b''.join(record_bytes(q)for q in sorted(a,key=key))+le(len(r))+b''.join(record_bytes(q)for q in sorted(r,key=key)))
def output(d):
 return '|'.join(','.join(f'{q["id"]}:{q["index"]}:{q["daa"]}:{q["value"]}'for q in sorted(side,key=key))for side in d)
def net(a,b):
 aa,ar=({key(x):x for x in z}for z in a);ba,br=({key(x):x for x in z}for z in b)
 # Independent per-outpoint source algebra, keyed score comparison.
 if any(k in ar and (k not in aa or aa[k]['daa']!=x['daa'])for k,x in br.items()):return 'R',None
 if any(k in aa and (k not in br or br[k]['daa']!=aa[k]['daa'])for k in ba):return 'A',None
 for k,x in br.items():
  if k in aa and aa[k]['daa']==x['daa']:del aa[k]
  else:ar[k]=x
 for k,x in ba.items():
  if k in ar and ar[k]['daa']==x['daa']:del ar[k]
  else:aa[k]=x
 return 'OK',(list(aa.values()),list(ar.values()))
def enc(d):return ' '.join(' '.join([str(len(side)),*(' '.join(map(str,(q['id'],q['index'],q['daa'],q['value'])))for q in side)])for side in d)
def old_sibling(root,bp,b,archive):
 p=root/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';pin(p,v.AR)
 with gzip.open(p,'rt')as f:next(f);a=[json.loads(next(f))for _ in range(693)]
 ids={z['header']['hash']:i for i,z in enumerate(a)};past=[]
 for i,r in enumerate(a):
  ps=[ids[x]for x in(r['header']['parentsByLevel'][0]if r['header']['parentsByLevel']else [])];anc={i}
  for j in ps:anc|=past[j]
  past.append(anc)
  if i in (691,692):
   sp=max(ps,key=lambda j:(int(a[j]['header']['blueWork'],16),hx(a[j]['header']['hash'])))
   merges=[sp]+sorted(anc-past[sp]-{i},key=lambda j:(int(a[j]['header']['blueWork'],16),hx(a[j]['header']['hash'])))
   assert sp==ps[0]==688 and merges==list(v.ORDER)
 h=a[692]['header'];assert h['hash']==OLD and h['blueWork']==a[691]['header']['blueWork'] and hx(h['hash'])<hx(a[691]['header']['hash'])
 assert h['utxoCommitment']==a[691]['header']['utxoCommitment'] and h['acceptedIdMerkleRoot']==a[691]['header']['acceptedIdMerkleRoot']
 w=hx(h['blueWork']).lstrip(b'\0');pre=le(h['version'],2)+le(len(h['parentsByLevel']))+b''.join(le(len(ps))+b''.join(hx(x)for x in ps)for ps in h['parentsByLevel'])
 pre+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint'])
 codec=runpy.run_path(str(bp/'cli-replay/replay_go_bodies.py'),run_name='archive_old');assert codec['hashd'](pre,b'BlockHash').hex()==OLD
 txs=[codec['tx'](t)for t in a[692]['transactions']];assert codec['merkle']([codec['hashd'](x,b'TransactionHash')for x in txs]).hex()==h['hashMerkleRoot']
 return dict(id=hx(OLD),pre=pre,root=hx(h['utxoCommitment']),seq=hx(h['acceptedIdMerkleRoot']),tx=txs)
def actual_diff(proof):
 a=(proof['coinbase_add'],[])
 for s in proof['sources']:
  for t in s['accepted']:
   e,a=net(a,(t['add'],[t['spent']]));assert e=='OK'
 return a
# 7 canonical one-point diff shapes, 0 absent, 1/2 add DAA0/1,
# 3/4 remove DAA0/1, 5 replace 0->1, 6 replace 1->0.
SHAPES=[(0,0),(1,0),(2,0),(0,1),(0,2),(2,1),(1,2)]
def diag_record(r,n):
 return dict(**{k:r[k]for k in ('id','index','version','script','coinbase')},daa=n-1,value=n*10)
def shape(rows,codes):
 d=[[],[]]
 for row,c in zip(rows,codes):
  for j,n in enumerate(SHAPES[c]):
   if n:d[j].append(diag_record(row,n))
 return tuple(d)
def oracle(root,rustc,tmp,rows,real,ar,old):
 r=pin(root/'consensus/core/src/utxo/utxo_diff.rs',DIF).decode();c=pin(root/'consensus/core/src/utxo/utxo_collection.rs',COL).decode()
 st='#[derive('+pin(root/'consensus/core/src/blockstatus.rs',STATUS).decode().split('#[derive(',1)[1]
 st=st.replace('Serialize, Deserialize, ','').replace('#[cfg(feature = "mem_size")]\nimpl MemSizeEstimator for BlockStatus {}\n','')
 p=pin(root/'consensus/src/pipeline/virtual_processor/processor.rs',PROC).decode()
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 col=sec(c,'pub type UtxoCollection','impl UtxoView for UtxoCollection')+sec(c,'impl UtxoCollectionExtensions for UtxoCollection','//\n// Functions for UTXO diff algebra')+sec(c,'pub(super) fn intersection_with_remainder_having_daa_score_in_place','/// Calculates the subtraction between two utxo collections.')
 rev=sec(r,"pub struct ReversedUtxoDiff<'a>",'impl UtxoDiff {')
 revm=sec(r,'    pub fn as_reversed(','    pub fn to_reversed(')
 comp=sec(r,'    pub fn with_diff_in_place(','    /// Returns a new UTXO diff with the difference')
 relative=sec(p,'    fn calculate_utxo_state_relatively(','    fn commit_utxo_state(')
 commit=sec(p,'    fn commit_virtual_state(','    /// Caches the DAA and Median time windows')
 assert commit.index('write_diff_batch')<commit.index('state.set_batch')<commit.index('apply_changes')<commit.index('self.db.write(batch)')
 z=(H/'oracle.template.rs').read_text().replace('/*COLLECTION*/',col).replace('/*REVERSE_STRUCT*/',rev).replace('/*REVERSE*/',revm).replace('/*COMPOSE*/',comp).replace('/*STATUS*/',st).replace('/*RELATIVE*/',relative)
 f=tmp/'oracle.rs';f.write_text('mod reference {\n'+z+'\n}\nfn main(){reference::main()}\n');exe=tmp/'oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 cases=[((a,0,0),(b,0,0))for a,b in itertools.product(range(7),repeat=2)]
 rng=random.Random(692691688)
 for _ in range(256):cases.append((tuple(rng.randrange(7)for _ in rows),tuple(rng.randrange(7)for _ in rows)))
 feed=[];want=[];out=[]
 for a,b in cases:
  da,db=shape(rows,a),shape(rows,b);e,d=net(da,db);feed.append('D '+enc(da)+' '+enc(db));want.append(e+' '+output(d)if d is not None else e);out.append((a,b,e,d))
 feed.append('D '+enc((real[1],real[0]))+' '+enc(real));want.append('OK |')
 par,new=ar[688],ar[691]
 feed.append('R '+old['id'].hex()+' '+par['id'].hex()+' '+new['id'].hex()+' '+enc(real)+' '+enc(real));want.append('REORG '+new['id'].hex()+' '+old['id'].hex()+','+new['id'].hex()+' |')
 got=subprocess.run([exe],input='\n'.join(feed)+'\n',text=True,capture_output=True,check=True).stdout.splitlines();assert got==want,(len(got),len(want),next((x for x in zip(got,want)if x[0]!=x[1]),None))
 print('compiled pinned exact DAA composition + helpers',len(cases),'one/multi-key diagnostic cases; actual archive reverse+forward empty net and exact Rust relative cached-diff path',got[-1],flush=True)
 return out
def rb(r):return 'kaspa.utxostate.Record{tx_id:'+lit(hx(r['id']))+',index:'+str(r['index'])+',amount:'+str(r['value'])+',script_version:'+str(r['version'])+',script:'+lit(hx(r['script']))+',daa_score:'+str(r['daa'])+',coinbase:'+str(r['coinbase']).lower()+',covenant_id:.None}'
def pure_tests(rows,results,real):
 v=['namespace kaspa.virtualdiff','fn records()->Vec<kaspa.utxostate.Record>{['+','.join(rb(diag_record(r,1))for r in rows)+']}',
 'fn rr(i:u64,s:u8)->kaspa.utxostate.Record{let r=records()[i].clone();r.daa_score=s.to_u64()-1;r.amount=s.to_u64()*10;r}',
 'fn side(c:u8,a:bool)->u8{match c{0=>0,1=>if a{1}else{0},2=>if a{2}else{0},3=>if a{0}else{1},4=>if a{0}else{2},5=>if a{2}else{1},_=>if a{1}else{2}}}',
 'fn diff(s:[u8])->kaspa.utxostate.Diff{let a:Vec<kaspa.utxostate.Record>=[];let r:Vec<kaspa.utxostate.Record>=[];for i in 0..s.len(){let x=side(s[i],true);let y=side(s[i],false);if x>0{a.push(rr(i,x))};if y>0{r.push(rr(i,y))}};kaspa.utxostate.Diff{add:move a,remove:move r}}',
 'fn scores(s:[kaspa.utxostate.Record])->Vec<u8>{let r:Vec<u8>=Vec.filled(3,0u8);let k=records();for x in s{for i in 0..k.len(){if key(x,k[i]){r[i]=x.daa_score.to_u8()+1;assert_value(x,i)}}};move r}',
 'fn assert_value(x:kaspa.utxostate.Record,i:u64){if !exact(x,rr(i,x.daa_score.to_u8()+1)){invalid_fixture()}}',
 'fn invalid_fixture(){let _=0u64}', # use separate pin/equality assertion in test; score helper only maps key/DAA.
 ]
 # Full record content compare in each successful projection.
 v=v[:4]+['fn diff(s:[u8])->kaspa.utxostate.Diff{let a:Vec<kaspa.utxostate.Record>=[];let r:Vec<kaspa.utxostate.Record>=[];for i in 0..s.len(){let x=side(s[i],true);let y=side(s[i],false);if x>0{a.push(rr(i,x))};if y>0{r.push(rr(i,y))}};kaspa.utxostate.Diff{add:move a,remove:move r}}',
 'fn expect(a:[u8],r:[u8])->kaspa.utxostate.Diff{let x:Vec<kaspa.utxostate.Record>=[];let y:Vec<kaspa.utxostate.Record>=[];for i in 0..a.len(){if a[i]>0{x.push(rr(i,a[i]))};if r[i]>0{y.push(rr(i,r[i]))}};kaspa.utxostate.Diff{add:move x,remove:move y}}']
 data=[]
 for a,b,e,d in results:
  out=[0]*6
  if d is not None:
   for j,side in enumerate(d):
    for x in side:out[j*3+next(i for i,r in enumerate(rows)if key(r)==key(x))]=x['daa']+1
  data.extend([*a,*b,{'OK':0,'R':1,'A':2}[e],*out])
 v+=['test "exact pinned Rust DAA composition differential across original outpoints" {','let cases:Vec<u8>=['+','.join(map(str,data))+']',
 'for i in 0..cases.len()/13{let o=i*13;let a=diff(cases[o..o+3]);let b=diff(cases[o+3..o+6]);let res=compose(a,b);let c=cases[o+6]',
 'if c==1{assert res is .Err(.DuplicateRemove)}else{if c==2{assert res is .Err(.DuplicateAdd)}else{let .Ok(x)=res else{assert false;return};let e=expect(cases[o+7..o+10],cases[o+10..o+13]);assert diff_pin(x)==diff_pin(e)}}','}}']
 def side(s):return '['+','.join(rb(r)for r in s)+']'
 v+=['fn archive_diff()->kaspa.utxostate.Diff{kaspa.utxostate.Diff{add:'+side(real[0])+',remove:'+side(real[1])+'}}',
 'test "actual canonical archive reorder reverse and forward net remains empty" {',
 'let d=archive_diff();let .Ok(r)=reversed(d)else{assert false;return};let .Ok(n)=compose(r,d)else{assert false;return}',
 f'assert diff_pin(d)==.Ok({lit(diff_pin(real))})&&n.add.len()==0&&n.remove.len()==0','}',
 'test "stronger local exact same DAA value tamper refused" {',
 'let a=diff([1u8,0,0]);let b=diff([3u8,0,0]);b.remove[0].amount=11;assert compose(a,b)is .Err(.ValueMismatch)',
 'let a=diff([3u8,0,0]);let b=diff([1u8,0,0]);b.add[0].amount=11;assert compose(a,b)is .Err(.ValueMismatch)',
 'let a=diff([1u8,0,0]);let b=a.clone();b.add.push(a.add[0].clone());assert compose(a,b)is .Err(.DuplicateKey)',
 '}']
 return '\n'.join(v)+'\n'
def archive_stage(w,bp,ar,rows,proof,old,real):
 v.archive_stage(w,bp,ar,rows,proof)
 roster=w/'history/archive_roster.blood';s=pin(roster,ROSTER).decode()
 a='    if row==691{return .Some('
 # Exact independent original row692 and same selected parent/mergeset.
 seq='    if row==692{return .Some(['+','.join(map(str,old['id']))+'])}\n'
 s=s.replace(a,seq+a,1);s=s.replace('    if c==Corpus.Custom450&&selected==688&&child==691{return .Some([690,687,689])}','    if c==Corpus.Custom450&&selected==688&&child==692{return .Some([690,687,689])}\n    if c==Corpus.Custom450&&selected==688&&child==691{return .Some([690,687,689])}',1)
 roster.write_text(s)
 print('isolated exact upstream archive roster extension for actual row692',sha(roster.read_bytes()).hex(),flush=True)
 r=w/'review/tests.blood';t=r.read_text().split('test "genuine original Custom archive rooted accepted order, no current authority" {',1)[0]
 t+=f'fn b692()->kaspa.historical_indexed.ArchiveBlock{{kaspa.historical_indexed.ArchiveBlock{{row:692,header:{lit(old["pre"])},body:{vec(old["tx"])}}}}}\n'
 t+='pub fn fixture_sibling()->Option<(ArchiveReceipt,kaspa.historical_indexed.ArchiveBlock,Vec<kaspa.utxostate.Record>,Vec<kaspa.historical_indexed.ArchiveBlock>,kaspa.historical_indexed.ArchiveBlock,kaspa.historical_indexed.ArchiveBlock)>{let p=b688();let r=rows();let m:Vec<kaspa.historical_indexed.ArchiveBlock>=[b690(),b687(),b689()];let n=b691();let o=b692();let .Ok(pr)=review_archive_691(p,r,m,n,'+lit(hx(ARCH_PRIOR))+')else{return .None};.Some((pr,p,r,m,o,n))}\n'
 r.write_text(t)
 order=w/'ranking';v.package(order,'kaspa_selected_parent_order',[]);shutil.copyfile(bp/'selected-parent-order/order.blood',order/'order.blood')
 d=w/'diff';v.package(d,'kaspa_virtual_diff_archive',['kaspa_virtual_acceptance_archive','kaspa_historical_indexed_state_replay','kaspa_header_parser','kaspa_selected_parent_order','kaspa_utxo_state','kaspa_utxo_commitment'])
 for f in ('diff.blood','archive.blood'):shutil.copyfile(H/f,d/f)
 names=json.loads((w/'workspace.blood').read_text().split('members:',1)[1][:-1]);names+=['ranking','diff'];(w/'workspace.blood').write_text('Workspace{members:'+json.dumps(sorted(names))+'}')
 par,new=ar[688],ar[691];dp=diff_pin(real);np=diff_pin(([],[]))
 data=b'KBVDAR01'+b''.join(blob(x)for x in (hx(ARCH_PRIOR),par['id'],old['id'],new['id'],par['root'],old['root'],new['root'],dp,dp,np,hx(DIF),hx(PROC)))+le(len(rows))+le(proof['row_count'])*2+le(len(real[1]))+le(len(real[0]))+hashes([old['id']])+hashes([new['id']])
 expected=sha(data)
 print('actual rooted sibling review expected',expected.hex(),'diff',dp.hex(),'net',np.hex(),'old/new root',new['root'].hex(),'remove/add',len(real[1]),len(real[0]),flush=True)
 t=['namespace kaspa.virtualdiff','test "actual rooted sibling reorg from 692 to higher hash 691 with empty net" {',
 'let .Some((prior,p,rows,m,old,new))=kaspa.virtualacceptance.fixture_sibling()else{assert false;return}',
 f'let .Ok(r)=review_sibling(prior,p,rows,m,old,new,{lit(expected)})else{{assert false;return}};let s=archive_summary(r)',
 f'assert s.digest=={lit(expected)}&&s.old=={lit(old["id"])}&&s.new=={lit(new["id"])}&&s.common=={lit(par["id"])}&&s.old_root=={lit(old["root"])}&&s.new_root=={lit(new["root"])}&&s.common_root=={lit(par["root"])}',
 f'assert s.common_rows=={len(rows)}&&s.old_rows=={proof["row_count"]}&&s.new_rows=={proof["row_count"]}&&s.removed_count=={len(real[1])}&&s.added_count=={len(real[0])}&&s.net_remove==0&&s.net_add==0',
 f'assert s.old_diff_pin=={lit(dp)}&&s.new_diff_pin=={lit(dp)}&&s.net_diff_pin=={lit(np)}&&s.chain_removed==[{lit(old["id"])}]&&s.chain_added==[{lit(new["id"])}]',
 'assert s.reversed_rows_verified&&s.forward_rows_verified&&s.net_root_verified&&s.equal_work_new_hash_wins&&s.chain_change_required_despite_empty_net&&!s.write_allowed&&archive_current_authority(r)is .Err(.CurrentAuthority)',
 'assert review_sibling(prior,p,[],m,old,new,Vec.filled(32,0u8))is .Err(.Proof)','}']
 (d/'tests.blood').write_text('\n'.join(t)+'\n')
def current_stage(w,st,root,source,priorco,co):
 v.current_stage(w,st,root,source,priorco,co)
 r=w/'virtual/tests.blood';t=r.read_text();a='test "exact prior status receipt and current body identity cannot mint acceptance" {'
 pre=t.split(a,1)[0];body=t.split(a,1)[1].split(';let s=current_summary(r)',1)[0].replace('assert false;return','return .None')
 r.write_text(pre+'pub fn fixture_current_refusal()->Option<CurrentReceipt>{'+body+';.Some(r)}\n')
 d=w/'diff';v.package(d,'kaspa_virtual_diff_current',['kaspa_virtual_acceptance_current'])
 shutil.copyfile(H/'current.blood',d/'current.blood')
 names=json.loads((w/'workspace.blood').read_text().split('members:',1)[1][:-1]);names+=['diff'];(w/'workspace.blood').write_text('Workspace{members:'+json.dumps(sorted(names))+'}')
 j=st.j;b=st.b
 q=b'KBVDCU01'+b''.join(blob(hx(x))for x in (CUR_PRIOR,j.SOURCE,j.GEN,DIF,PROC))+le(4)
 for i in (0,1,2,23):
  h=b.ALL[i]['header'];z=source[i];q+=blob(z['id'])+blob(hx(h['utxoCommitment']))+blob(hx(h['acceptedIdMerkleRoot']))+hashes(j.parents(i))+hashes([t[1]for t in z['tx']])
 expected=sha(q)
 print('current exact prior acceptance receipt refusal binding',expected.hex(),'four candidates, no diff/root or virtual chain authority',flush=True)
 t=['namespace kaspa.virtualdiffcurrent','test "actual previous current acceptance receipt cannot issue diff authority" {',
 'let .Some(p)=kaspa.virtualacceptance.fixture_current_refusal()else{assert false;return}',
 f'let .Ok(r)=review(p,{lit(expected)})else{{assert false;return}};let s=summary(r)',
 f'assert s.digest=={lit(expected)}&&s.previous_acceptance=={lit(hx(CUR_PRIOR))}&&s.candidates.len()==4&&!s.can_issue_diff_authority&&current_authority(r)is .Err(.CurrentAuthority)']
 for k,i in enumerate((0,1,2,23)):
  t.append(f'let c=s.candidates[{k}];assert c.id=={lit(j.ident(i))}&&c.missing_parent_status=={vec(j.parents(i))}&&c.own_txids=={vec([x[1]for x in source[i]["tx"]])}&&!c.authenticated_before&&!c.authenticated_after&&!c.accepted_diff_available&&!c.can_reorg&&!c.can_commit_virtual')
 t+=['assert review(p,Vec.filled(32,0u8))is .Err(.Binding)','}'];(d/'tests.blood').write_text('\n'.join(t)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--hydrated',type=Path,required=True);p.add_argument('--rustc',default='rustc');p.add_argument('--blood',default='blood');p.add_argument('--part',choices=['diff','archive','current','all'],default='all');a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='virtual-diff-')as f:
  tmp=Path(f);st=v.overlay(tmp/'source',a.repo);source=v.current_src(st,a.hydrated)
  ar,rows,proof=v.archival(a.reference,a.repo,st.b);old=old_sibling(a.reference,a.repo,st.b,ar);real=actual_diff(proof)
  if a.part in ('diff','all'):
   rr=rows[:3];co=oracle(a.reference,a.rustc,tmp,rr,real,ar,old)
   for e in ('vm','native'):
    w=tmp/e;w.mkdir();d=w/'diff';v.package(d,'kaspa_virtual_diff_algebra',['kaspa_utxo_state'])
    shutil.copyfile(H/'diff.blood',d/'diff.blood');(d/'tests.blood').write_text(pure_tests(rr,co,real));ut=w/'utxo';ut.mkdir()
    for x in ('package.blood','state.blood'):shutil.copyfile(a.repo/'utxo-state'/x,ut/x)
    (w/'workspace.blood').write_text('Workspace{members:["diff","utxo"]}')
    v.run(w,tmp/(e+'db'),e,'diff',a.blood);shutil.rmtree(w);shutil.rmtree(tmp/(e+'db'))
  if a.part in ('archive','all'):
   w=tmp/'archive';w.mkdir();archive_stage(w,a.repo,ar,rows,proof,old,real);v.run(w,tmp/'adb','native','diff',a.blood);shutil.rmtree(w);shutil.rmtree(tmp/'adb')
  if a.part in ('current','all'):
   w=tmp/'current';w.mkdir();rd=tmp/'r';rd.mkdir();co=st.oracle(a.reference,a.rustc,rd);pd=tmp/'p';pd.mkdir();priorco=st.j.oracle(a.reference,a.rustc,pd)
   current_stage(w,st,a.reference,source,priorco,co);v.run(w,tmp/'cdb','native','diff',a.blood)
if __name__=='__main__':main()
