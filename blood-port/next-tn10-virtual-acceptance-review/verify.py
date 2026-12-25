#!/usr/bin/env python3
"""Actual archived rooted acceptance, pinned virtual order oracle, current refusal."""
import argparse,base64,gzip,hashlib,importlib.util,itertools,json,os,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;REC=H.parent
PIN='dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0'
AR='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
RECEIPT='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'
JP='374e82b8f08c67bad4e1a3f438a656e5c8c1df48bfca81e7d42fcbaf8f6bdb0f'
SP='251cc4c5a90b1438f872069a99d2d5c12b79f5f1fd209d7518a8aaa3f1b60a95'
ORDER=(688,690,687,689)
sha=lambda b:hashlib.sha256(b).digest()
le=lambda x,w=8:int(x).to_bytes(w,'little')
blob=lambda b:le(len(b))+b
hashes=lambda v:le(len(v))+b''.join(blob(x)for x in v)
hx=bytes.fromhex
lit=lambda x:'hx(b"'+x.hex()+'")'
vec=lambda v:'['+','.join(lit(x)for x in v)+']'
def pin(p,x):v=p.read_bytes();assert sha(v).hex()==x,p;return v
def mod(p,name):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def overlay(dest,repo):
 dest.mkdir()
 for p in repo.iterdir():(dest/p.name).symlink_to(p.resolve(),target_is_directory=p.is_dir())
 for f in ('next-tn10-candidate-pipeline-binding','next-tn10-status-transition-review'):
  if (dest/f).exists() or (dest/f).is_symlink():(dest/f).unlink()
  shutil.copytree(REC/f,dest/f)
 return mod(dest/'next-tn10-status-transition-review/verify.py','status_recovery')
def archival(root,bp,b):
 raw=pin(root/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz',AR)
 with gzip.open(root/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','rt')as f:
  cfg=json.loads(next(f));history=[json.loads(next(f))for _ in range(692)]
 assert cfg['skip_proof_of_work'] and cfg['blockrate']['ghostdag_k']==20 and cfg['storage_mass_parameter']==10000
 cp=bp/'historical-indexed-state-replay/checkpoints';man=json.loads((cp/'manifest.json').read_bytes())['files']['source-receipt.json']
 packed=b''.join(base64.b64decode(pin(cp/x['file'],x['sha256']))for x in man['chunks'])
 p=gzip.decompress(packed);assert sha(p).hex()==RECEIPT;prior=json.loads(p);assert prior['config']==cfg
 proof=prior['actual_children']['691'];assert proof['merges']==list(ORDER)
 codec=runpy.run_path(str(bp/'cli-replay/replay_go_bodies.py'),run_name='archive_body_encoder')
 def cv(i):
  z=history[i];h=z['header'];w=hx(h['blueWork']).lstrip(b'\0')
  pre=le(h['version'],2)+le(len(h['parentsByLevel']))+b''.join(le(len(ps))+b''.join(hx(x)for x in ps)for ps in h['parentsByLevel'])
  pre+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(w))+w+hx(h['pruningPoint'])
  assert codec['hashd'](pre,b'BlockHash').hex()==h['hash']
  txs=[]
  for j,t in enumerate(z['transactions']):
   raw=codec['tx'](t);txs.append(dict(raw=raw,id=b.br['txid'](b.parse(raw)),full=codec['hashd'](raw,b'TransactionHash'),cb=j==0,fee=0))
  assert codec['merkle']([t['full']for t in txs]).hex()==h['hashMerkleRoot']
  return dict(row=i,pre=pre,id=hx(h['hash']),daa=h['daaScore'],root=hx(h['utxoCommitment']),seq=hx(h['acceptedIdMerkleRoot']),tx=txs)
 result={i:cv(i)for i in (*ORDER,691)}
 for i,r in zip(ORDER,proof['sources']):
  assert r['row']==i and not r['declined'] and len(r['accepted'])==1
  q=r['accepted'][0];t=result[i]['tx'][1]
  assert q['ordinal']==1 and hx(q['id'])==t['id'] and hx(q['full_hash'])==t['full'];t['fee']=q['fee']
 return result,prior['selected_seeds']['688']['rows'],proof
def current_src(s,hydrated):
 # The prior preserved physical store was lost in the reset. Independently
 # regenerate exact body23 from unchanged original archive and pinned manifest,
 # do not claim a new durable-store observation.
 b=s.b;data=b.src_data(hydrated)
 return data
def plan_bytes(sources,pov,masks):
 sf=sources[0]['id'];diff=[];bs=[];total=0;global_ord=0
 for i,(s,mask) in enumerate(zip(sources,masks)):
  entries=[]
  if i==0:
   t=s['tx'][0];diff.append(t['id']);entries.append((0,global_ord,t,0));global_ord+=1
  before=diff.copy();fee=0
  for k in mask:
   t=s['tx'][k];entries.append((k,global_ord,t,t['fee']));global_ord+=1;fee+=t['fee']
  diff+=[t['id']for k,_,t,_ in entries if k!=0];total+=fee
  bs.append((s,0 if i==0 else 1,before,entries,fee))
 d=b'KBVAOR01'+blob(sf)+le(pov)+le(len(bs))
 for s,mode,before,ent,fee in bs:
  d+=blob(s['id'])+le(s['daa'])+le(pov)+blob(sf)+bytes([mode])+hashes(before)+le(len(ent))
  for k,g,t,f in ent:d+=blob(s['id'])+le(k)+le(g)+blob(t['id'])+blob(t['full'])+blob(sha(t['raw']))+le(f)
  d+=le(fee)
 d+=hashes(diff)+le(total)
 return sha(d),bs,diff,total
def oracle(root,rustc,tmp,cases):
 r=pin(root/'consensus/src/pipeline/virtual_processor/utxo_validation.rs',PIN).decode()
 f=r[r.index('    pub(super) fn calculate_utxo_state<'):r.index('    /// Verify that the current block fully respects its own UTXO view.')]
 z='mod compiled {\n'+(H/'oracle.template.rs').read_text().replace('/*CALCULATE*/',f).replace('fn main(){','pub fn main(){',1)+'\n}\nfn main(){compiled::main()}\n';p=tmp/'oracle.rs';p.write_text(z);exe=tmp/'oracle'
 subprocess.run([rustc,'--edition=2024','-A','warnings',p,'-o',exe],check=True)
 feed=[];want=[];digests=[]
 for sources,pov,masks in cases:
  line=[str(pov)]
  digest,bs,diff,_=plan_bytes(sources,pov,masks);digests.append(digest)
  for s,mask in zip(sources,masks):
   line.extend([s['id'].hex(),str(s['daa']),str(len(s['tx']))])
   for i,t in enumerate(s['tx']):line.extend([t['id'].hex(),str(int(i in mask)),str(t['fee'])])
  feed.append(' '.join(line))
  for s,mode,before,ent,fee in bs:
   want.append(' '.join([s['id'].hex(),str(s['daa']),str(pov),str(mode),sources[0]['id'].hex(),','.join(x.hex()for x in before),','.join(str(k)+':'+t['id'].hex()for k,_,t,_ in ent),str(fee)]))
  want.append('DIFF '+','.join(x.hex()for x in diff))
 got=subprocess.run([exe],input='\n'.join(feed)+'\n',text=True,capture_output=True,check=True).stdout.splitlines()
 assert got==want,(next((x for x in zip(got,want)if x[0]!=x[1]),None),len(got),len(want))
 print('compiled exact upstream calculate_utxo_state, ordered source/coinbase/diff-view/DAA/flag/fee outputs',len(got),'lines across',len(cases),'cases; one genuine archive source roster, all other outcomes hypothetical',flush=True)
 return digests
def source_b(s):
 tx='['+','.join('TxRef{id:'+lit(t['id'])+',full_hash:'+lit(t['full'])+',canonical_pin:'+lit(sha(t['raw']))+',coinbase:'+str(t['cb']).lower()+'}'for t in s['tx'])+']'
 fees='['+','.join(str(t['fee']) for t in s['tx'])+']'
 return 'let txs:Vec<TxRef>='+tx+';let fees:Vec<u64>='+fees+';let a:Vec<Accepted>=[];for k in mask{a.push(Accepted{ordinal:k,id:txs[k].id.clone(),full_hash:txs[k].full_hash.clone(),fee:fees[k]})};Source{id:'+lit(s['id'])+',daa:'+str(s['daa'])+',txs:move txs,accepted:move a}'
def order_tests(cases,digs):
 src={s['row']:s for ss,_,_ in cases for s in ss}
 t=['namespace kaspa.virtualacceptance']
 for i,s in src.items():t.append(f'fn src{i}(mask:[u64])->Source{{'+source_b(s)+'}')
 t+=['test "actual pinned calculate_utxo_state projection across source order and accepted masks" {']
 for (ss,pov,masks),d in zip(cases,digs):
  s='['+','.join(f'src{r["row"]}({list(m)})'for r,m in zip(ss,masks))+']'
  t.append(f'let .Ok(p)=project({lit(ss[0]["id"])},{pov},{s})else{{assert false;return}};assert projection_pin(p)=={lit(d)}')
 t+=['}']
 a=src[0];bb=src[1];pov=max(a['daa'],bb['daa'])+1
 t+=['test "local roster scope and canonical ordinal refusals" {',
  f'let a=src0({list(range(1,len(a["tx"])))});let b=src1([]);let pov:u64={pov}',
  'assert project(a.id,pov,[a.clone(),b.clone(),a.clone()])is .Err(.Order)','let wrong=b.clone();wrong.daa=pov+1;assert project(a.id,pov,[a.clone(),wrong])is .Err(.Order)',
  'let wrong=a.clone();wrong.accepted.truncate(wrong.accepted.len()-1);assert project(a.id,pov,[wrong,b.clone()])is .Err(.Order)',
  'let wrong=a.clone();wrong.accepted[0].id=Vec.filled(32,255u8);assert project(a.id,pov,[wrong,b.clone()])is .Err(.Identity)',
  'let wrong=a.clone();let x=wrong.accepted[0].clone();wrong.accepted[0]=wrong.accepted[1].clone();wrong.accepted[1]=x;assert project(a.id,pov,[wrong,b.clone()])is .Err(.Order)',
  'let wrong=src1([0]);assert project(a.id,pov,[a.clone(),wrong])is .Err(.Order)',
  'let wrong=src1(['+str(next(i for i,t in enumerate(bb['tx'])if i>0 and t['id']in {x['id']for x in a['tx'][1:]}))+']);assert project(a.id,pov,[a.clone(),wrong])is .Err(.Identity)',
  'assert project(b.id,pov,[a.clone(),b.clone()])is .Err(.Scope)','}']
 return '\n'.join(t)+'\n'
def package(path,name,deps):
 path.mkdir();(path/'package.blood').write_text('Package{name:"'+name+'",src:".",caps:[],deps:['+','.join('Dep{name:"'+x+'"}'for x in deps)+']}')
def archive_stage(w,bp,archive,rows,proof):
 mods={'history':('historical-indexed-state-replay','archive_roster index replay'),'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'txcodec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'isolation':('transaction-validation','validation'),'blockbody':('block-body-validation','body_isolation'),'context':('transaction-context-validation','contextual'),'mass':('storage-mass','mass'),'digest':('script-crypto','hash_ops sighash'),'verification':('signature-verification','verify'),'sigcontext':('script-signature-context','context'),'utxo':('utxo-state','state'),'commitment':('utxo-commitment','commitment')}
 for alias,(folder,names) in mods.items():
  d=w/alias;d.mkdir();shutil.copyfile(bp/folder/'package.blood',d/'package.blood')
  for x in names.split():shutil.copyfile(bp/folder/(x+'.blood'),d/(x+'.blood'))
 d=w/'review';package(d,'kaspa_virtual_acceptance_archive',['kaspa_historical_indexed_state_replay','kaspa_header_parser','kaspa_body','kaspa_txcodec','kaspa_utxo_state'])
 for f in ('order.blood','archive.blood'):shutil.copyfile(H/f,d/f)
 (w/'workspace.blood').write_text('Workspace{members:'+json.dumps(list(mods)+['review'])+'}')
 ss=[archive[i]for i in ORDER];par=archive[688];child=archive[691];dig,_,_,fees=plan_bytes(ss,child['daa'],[(1,)]*4);assert fees==5
 own=[t['id']for t in child['tx']]
 data=b'KBVAAR01'+b''.join(blob(hx(x))for x in (AR,RECEIPT,PIN))+b''.join(blob(x)for x in (par['id'],child['id'],par['root'],child['root'],par['seq'],child['seq']))+le(len(rows))+le(proof['count'] if 'count'in proof else 1164)+blob(dig)+hashes(own)
 expected=sha(data)
 print('archive actual row691 expected plan',dig.hex(),'binding',expected.hex(),'parent UTXOs',len(rows),'child root',child['root'].hex(),flush=True)
 t=['namespace kaspa.virtualacceptance']
 def rb(r):return 'kaspa.utxostate.Record{tx_id:'+lit(hx(r['id']))+',index:'+str(r['index'])+',amount:'+str(r['value'])+',script_version:'+str(r['version'])+',script:'+lit(hx(r['script']))+',daa_score:'+str(r['daa'])+',coinbase:'+str(r['coinbase']).lower()+',covenant_id:.None}'
 t+=['fn rows()->Vec<kaspa.utxostate.Record>{['+','.join(rb(r)for r in rows)+']}']
 for i,s in archive.items():t.append(f'fn b{i}()->kaspa.historical_indexed.ArchiveBlock{{kaspa.historical_indexed.ArchiveBlock{{row:{i},header:{lit(s["pre"])},body:{vec([t["raw"]for t in s["tx"]])}}}}}')
 t+=['test "genuine original Custom archive rooted accepted order, no current authority" {',
 f'let .Ok(r)=review_archive_691(b688(),rows(),[b690(),b687(),b689()],b691(),{lit(expected)})else{{assert false;return}};let s=archive_summary(r)',
 f'assert s.digest=={lit(expected)}&&s.plan_pin=={lit(dig)}&&s.parent_root=={lit(par["root"])}&&s.child_root=={lit(child["root"])}&&s.parent_utxos=={len(rows)}&&s.child_utxos==1164',
 f'assert s.plan.applied_ids.len()==5&&s.plan.fees==5&&s.own_txids=={vec(own)}&&s.child_ordinary_excluded==1&&s.archive_utxo_root_checked&&!s.current_authority&&archive_current_authority(r)is .Err(.CurrentAuthority)',
 'assert review_archive_691(b688(),[],[b690(),b687(),b689()],b691(),Vec.filled(32,0u8))is .Err(.Proof)',
 '}']
 (d/'tests.blood').write_text('\n'.join(t)+'\n')
def current_stage(w,s,root,source,priorco,co):
 s.stage(w,root,source,'native',co,priorco)
 join=w/'join/join_tests.blood';t=join.read_text()
 assert 'pub fn fixture_current_join()->Option<Receipt>' in t and ';.Some(r)}'in t
 t=t.replace('pub fn fixture_current_join()->Option<Receipt>','pub fn fixture_current_parts()->Option<(Receipt,kaspa.tn10_bundle.VerifiedBundle,Vec<kaspa.tn10_bundle.Input>,kaspa.bodyprovenance.Receipt)>').replace(';.Some(r)}',';.Some((r,b,i,br))}')
 join.write_text(t)
 for f in ('predictions.blood','current_tests.blood'):(w/'statuses'/f).unlink()
 d=w/'virtual';package(d,'kaspa_virtual_acceptance_current',['kaspa_status_transition_review','kaspa_candidate_pipeline_binding','kaspa_body_provenance','kaspa_tn10_header_bundle_context','kaspa_header_parser'])
 for f in ('order.blood','current.blood'):shutil.copyfile(H/f,d/f)
 names=json.loads((w/'workspace.blood').read_text().split('members:',1)[1][:-1]);names.append('virtual');(w/'workspace.blood').write_text('Workspace{members:'+json.dumps(sorted(names))+'}')
 j=s.j;b=s.b;allids=[j.ident(i)for i in range(24)];roles=[0,1,2,23];bodyids=[j.ident(i)for i in roles]
 data=b'KBVACU01'+b''.join(blob(hx(x))for x in (SP,JP,j.BODY,j.SOURCE,j.GEN,PIN))+le(4)
 def opt(x):return b'\0'if x is None else b'\1'+blob(x)
 t=['namespace kaspa.virtualacceptance','test "exact prior status receipt and current body identity cannot mint acceptance" {',
 'let .Some((j,b,i,v))=kaspa.candidatepipeline.fixture_current_parts()else{assert false;return}',
 f'let .Ok(st)=kaspa.statustransition.review_join(j,{lit(hx(SP))})else{{assert false;return}}']
 assertions=[]
 for k,r in enumerate(roles):
  z=source[r];h=b.ALL[r]['header'];sp=b.context(r,list(range(24)))[0];ps=j.parents(r)
  ph=None if sp is None else b.ALL[allids.index(sp)]['header']
  pu=None if ph is None else hx(ph['utxoCommitment']);sq=None if ph is None else hx(ph['acceptedIdMerkleRoot'])
  first=None if sp is None else ps[0]==sp
  # Current C's B parent has an unseen past not contained in A's past;
  # A/B lack known selected parent. Target23 has exact single-parent
  # conditional strict-past difference but no source body for row22.
  members=[sp]if r==23 else None
  has=[]if members is None else [x for x in members if x in bodyids]
  missing=[]if members is None else [x for x in members if x not in bodyids]
  txids=[x[1]for x in z['tx']];full=[x[2]for x in z['tx']];pins=[sha(x[0])for x in z['tx']]
  data+=le(r)+blob(z['id'])+blob(hx(h['utxoCommitment']))+blob(hx(h['acceptedIdMerkleRoot']))+le(h['daaScore'])+opt(sp)+opt(pu)+opt(sq)+bytes([0 if first is None else 2 if first else 1])
  data+=(b'\0'if members is None else b'\1'+hashes(members))+b''.join(hashes(x)for x in (has,missing,txids,full,pins,ps))
  assertions.append(f'let c=s.candidates[{k}];assert c.index=={r}&&c.id=={lit(z["id"])}&&c.own_ids=={vec(txids)}&&c.own_full_hashes=={vec(full)}&&c.own_canonical_pins=={vec(pins)}&&c.declared_utxo=={lit(hx(h["utxoCommitment"]))}&&c.declared_sequence=={lit(hx(h["acceptedIdMerkleRoot"]))}&&c.pov_daa=={h["daaScore"]}&&c.accepted_past_roster.is_none()&&c.authenticated_predecessor_root.is_none()&&c.authenticated_successor_root.is_none()&&!c.can_apply_diff&&!c.can_qualify&&c.missing_parent_status=={vec(ps)}')
  assertions.append('assert c.conditional_selected=='+('.None'if sp is None else '.Some('+lit(sp)+')')+'&&c.conditional_merge_members=='+('.None'if members is None else '.Some('+vec(members)+')')+f'&&c.observed_member_bodies=={vec(has)}&&c.missing_member_bodies=={vec(missing)}')
 expected=sha(data)
 print('current immutable original status/body join expected',expected.hex(),'23 own tx IDs with no authenticated accepted-past roster/roots',flush=True)
 t+=[f'let .Ok(r)=review_current(b,i,j,st,v,{lit(expected)})else{{assert false;return}};let s=current_summary(r)',
 f'assert s.digest=={lit(expected)}&&s.candidates.len()==4&&s.observed_own_transactions==23&&s.accepted_rosters_authenticated==0&&!s.write_allowed&&s.no_current_proof&&s.no_processing_pruning&&s.no_full_daa_pmt&&current_authority(r)is .Err(.CurrentAuthority)',*assertions,
 'assert review_current(b,i,j,st,v,Vec.filled(32,0u8))is .Err(.Binding)',
 f'assert review_current(b,[i[2].clone()],j,st,v,{lit(expected)})is .Err(.Scope)','}']
 (d/'tests.blood').write_text('\n'.join(t)+'\n')
def run(w,d,engine,target,blood):
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 for op in (['check',target],['lint',target],['test',target,'--engine',engine,'--timeout','240']):
  subprocess.run([blood,'--db',str(d),*op],cwd=w,env=env,check=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--hydrated',type=Path,required=True);p.add_argument('--rustc',default='rustc');p.add_argument('--blood',default='blood');p.add_argument('--part',choices=['order','archive','current','all'],default='all');a=p.parse_args()
 bp=a.repo
 with tempfile.TemporaryDirectory(prefix='virtual-acceptance-')as q:
  tmp=Path(q);s=overlay(tmp/'source',bp);source=current_src(s,a.hydrated)
  ar,rows,proof=archival(a.reference,bp,s.b)
  ss=[ar[i]for i in ORDER];pov=ar[691]['daa'];cases=[(ss,pov,[(1,)]*4)]
  for p in itertools.permutations(ss[1:]):
   for bits in range(8):cases.append(([ss[0],*p],pov,[(1,)]+[(1,)if bits>>i&1 else ()for i in range(3)]))
  cur=[]
  for i in (0,1):
   r=source[i];cur.append(dict(row=i,id=r['id'],daa=int(s.b.ALL[i]['header']['daaScore']),tx=[dict(raw=t,id=tid,full=f,cb=k==0,fee=k)for k,(t,tid,f)in enumerate(r['tx'])]))
  am=tuple(range(1,len(cur[0]['tx'])));used={t['id']for t in cur[0]['tx']};bm=[i for i,t in enumerate(cur[1]['tx'])if i>0 and t['id']not in used]
  for mask in (bm,bm[::2],bm[1::2],[]):cases.append((cur,max(r['daa']for r in cur)+2,[am,tuple(mask)]))
  if a.part in ('order','all'):
   dig=oracle(a.reference,a.rustc,tmp,cases)
   for e in ('vm','native'):
    w=tmp/e;w.mkdir();d=w/'review';package(d,'kaspa_virtual_acceptance_order',[])
    shutil.copyfile(H/'order.blood',d/'order.blood');(d/'tests.blood').write_text(order_tests(cases,dig))
    (w/'workspace.blood').write_text('Workspace{members:["review"]}')
    run(w,tmp/(e+'db'),e,'review',a.blood);shutil.rmtree(w);shutil.rmtree(tmp/(e+'db'))
  if a.part in ('archive','all'):
   w=tmp/'archive';w.mkdir();archive_stage(w,bp,ar,rows,proof);run(w,tmp/'adb','native','review',a.blood);shutil.rmtree(w);shutil.rmtree(tmp/'adb')
  if a.part in ('current','all'):
   w=tmp/'current';w.mkdir();rd=tmp/'r';rd.mkdir();co=s.oracle(a.reference,a.rustc,rd);pd=tmp/'p';pd.mkdir();priorco=s.j.oracle(a.reference,a.rustc,pd)
   current_stage(w,s,a.reference,source,priorco,co);run(w,tmp/'cdb','native','virtual',a.blood)
if __name__=='__main__':main()
