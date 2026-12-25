#!/usr/bin/env python3
"""Exact upstream notification projection, outer KIP21 sequence call, actual archive and current receipt binding."""
import argparse,gzip,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent/'next-tn10-virtual-reorg-authority-bridge'
def module(p,name):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=module(R/'verify.py','prior_reorg');p=r.p;v=p.v;hx=p.hx;le=p.le;blob=p.blob;hashes=p.hashes;lit=p.lit;vec=p.vec;sha=p.sha
J='4bc7c17def498f7e71113ced01e7f861e3961489ea4f8dd17a53a4c3d1ee151b';CJ='8ecbc17562e3ec2318bbbaa6ba6e6666eace7666a04cea1d112daa8e8a08b4b1'
PR=p.PROC;NO='bebccce95840f5a249a2700583e7de6a8a2477a808c1f77ff2fc2f43e739d715';AC='49b3561116e0a01ef7f9574a6d61fa01eea28bbe66d443f0d23b41dbd59541b3'
SEQGEN='a3183adb9d79fd9eb88735425e3d6afcfefde555db92cf29ddfac890d02166fa'
SEQSRC='6562bd76dbb4fcbe3aea99db96dc9b976fd33e2a360681670b10e2da6c3b7af4'
def seq_fixture(root,bp,rustc,tmp):
 f=bp/'next-tn10-seq-commit-context/verify.py';src=p.pin(f,SEQGEN).decode().split('# Actual current captured body (no admitted history).',1)[0]
 g={'__file__':str(f),'__name__':'prior_fixture_generator'}
 argv=sys.argv;sys.argv=[str(f),'--upstream',str(root)]
 try:exec(compile(src,'pinned_prior_sequence_fixture','exec'),g)
 finally:sys.argv=argv
 q=g['q'];par=g['parent'];heads=g['heads'];ids=g['ids'];sp=g['states'][par['sp']]['seq']
 # Verify original sibling692 and exact source/POV compatibility. Candidate timestamp differs.
 with gzip.open(g['arc'],'rt')as z:next(z);a=[json.loads(next(z))for _ in range(693)]
 old=a[692]['header'];new=heads[691];g['head'](old);g['body'](a[692])
 for x in ('blueScore','daaScore','blueWork','parentsByLevel','utxoCommitment','acceptedIdMerkleRoot'):assert old[x]==new[x],x
 assert old['timestamp']!=new['timestamp'] and old['hash']!=new['hash']
 # Exact outer Rust method invokes the actual collector and lane resolver
 # already defined by the pinned predecessor harness. Root provider and
 # final build are isolated adapters. Independent Python root + actual
 # native Blood complete compact lane rebuild below, no Rust DB claim.
 code=g['rust'].split('fn main(){',1)[0].replace('struct Header{blue_work:Work}','struct Header{blue_work:Work,timestamp:u64,blue_score:u64,accepted_id_merkle_root:Hash}')
 ex=(H/'seq-oracle-extension.rs').read_text().replace('/*COMPUTE*/',g['method'](g['rs']['processor'],'compute_seq_commit'))
 const={'SHORT_ID':hx(heads[q['short']]['hash']),'SHORT_SEQ':hx(heads[q['short']]['acceptedIdMerkleRoot']),'PARENT_ID':hx(heads[688]['hash']),'PARENT_SEQ':par['seq'],'PARENT_LANES':par['root'],'CONTEXT':q['ctx'],'NEW_LANES':q['lr']}
 defs='\n'.join(f'const {k}:Hash={g["arr"](x)};'for k,x in const.items())+'\n'
 defs+='const UPDATE_KEYS:[Hash;2]=['+','.join(g["arr"](u['key'])for u in q['updates'])+'];\nconst UPDATE_TIPS:[Hash;2]=['+','.join(g["arr"](u['tip'])for u in q['updates'])+'];\nconst PAYLOADS:[Hash;4]=['+','.join(g["arr"](x)for x in q['pls'])+'];\n'
 runs=['let mut hs=HashMap::new();let mut txs=HashMap::new();let mut acc=vec![];let mut lanes=HashMap::new();']
 for s in q['src']:
  n=ids[s['id'].hex()];h=heads[n]
  runs.append(f'hs.insert({g["arr"](s["id"])},Header{{blue_work:Work({g["arr"](s["work"].rjust(24,bytes(1)))}),timestamp:{h["timestamp"]},blue_score:{h["blueScore"]},accepted_id_merkle_root:{g["arr"](hx(h["acceptedIdMerkleRoot"]))}}});')
  txs=[]
  d={x[0]:x for x in s['accepted']}
  for i in range(max([0]+list(d))+1):
   _,_,ver,lane=d[i] if i in d else (0,bytes(32),1,g['CB'])
   txs.append(f'Tx{{version:{ver},subnetwork_id:Subnet({g["arr"](lane)}),payload:vec!{g["arr"](s["payload"] if i==0 else b"")}}}')
  runs.append('txs.insert('+g["arr"](s['id'])+',vec!['+','.join(txs)+']);acc.push(Acceptance{block_hash:'+g["arr"](s['id'])+',accepted_transactions:vec!['+','.join(f'Accepted{{transaction_id:{g["arr"](tid)},index_within_block:{o}}}'for o,tid,_,_ in s['accepted'])+']});')
 for k,x in par['lanes'].items():runs.append(f'lanes.insert({g["arr"](k)},Version{{data:{g["arr"](x["tip"])},score:{x["last"]},block_hash:[1;32]}});')
 runs.append('let p=Processor{headers_store:HeaderStore(hs),block_transactions_store:BodyStore(txs),smt_stores:SmtStores(lanes),finality_depth:200};let ctx=UtxoProcessingContext{mergeset_acceptance_data:acc};')
 for x in (old,new):runs.append(f'println!("{{}} {{}}",{g["arr"](hx(x["hash"]))}.iter().map(|v|format!("{{v:02x}}")).collect::<String>(),hex(p.compute_seq_commit(&ctx,&GhostdagData{{blue_score:{x["blueScore"]}}},{x["daaScore"]})));')
 file=tmp/'sequence-oracle.rs';file.write_text(code+defs+ex+'\nfn main(){'+'\n'.join(runs)+'\n}');exe=tmp/'sequence-oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',file,'-o',exe],check=True)
 out=subprocess.run([exe],capture_output=True,text=True,check=True).stdout.splitlines();assert out==[x['hash']+' '+q['seq'].hex()for x in (old,new)],out
 print('691 original sequence commitments reconstructed from prior generator; actual canonical sibling692 same selected parent/DAA/blue/source context; exact Rust outer compute_seq_commit runs both contexts; compiled collector+resolver, independent compact root provider:',*out,flush=True)
 # Actual 71-header parent compact witness.
 w='ParentWitness{path:'+vec([g['head'](heads[n])for n in g['path']])+',lanes:['+','.join(f'kaspa.active_sequence.Lane{{id:{lit(x["id"])},key:{lit(k)},tip:{lit(x["tip"])},last_blue:{x["last"]}}}'for k,x in par['lanes'].items())+'],lanes_root:'+lit(par['root'])+',payload_context:'+lit(par['payload_context'])+',parent_seq:'+lit(sp)+',count:2}'
 return g,w
def notify_pin(added,removed,recs,sub):
 out=recs if sub else [];e=bytes(range(5 if sub else 4))
 b=b'KBVSNP01'+blob(e)+hashes(added)+hashes(removed)+le(len(out))
 for bid,sources in out:
  b+=blob(bid)+le(len(sources))
  for sid,txs in sources:b+=blob(sid)+le(len(txs))+b''.join(blob(t)+le(o)for o,t in txs)
 return sha(b)
def oracle_notify(root,rustc,tmp,g):
 proc=p.pin(root/'consensus/src/pipeline/virtual_processor/processor.rs',PR).decode();no=p.pin(root/'consensus/notify/src/notification.rs',NO).decode();ac=p.pin(root/'consensus/core/src/acceptance_data.rs',AC).decode()
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 events=sec(proc,'        // Emit notifications','\n    }')
 whole=proc[:proc.index('        // Emit notifications')];assert whole.rindex('calculate_and_commit_virtual_state(')<whole.rindex('self.pruning_sender.send(')
 calculate=sec(proc,'    fn calculate_and_commit_virtual_state(','    pub(super) fn calculate_virtual_state(')
 assert calculate.index('self.calculate_virtual_state(')<calculate.index(')?;')<calculate.index('self.commit_virtual_state(')
 acceptance=sec(ac,'pub type AcceptanceData','#[derive(Clone, Debug, Serialize, Deserialize)]').replace(', Serialize, Deserialize','')
 notify=sec(no,'pub struct VirtualChainChangedNotification','#[derive(Debug, Clone, Default)]')
 code=(H/'notify-oracle.template.rs').read_text().replace('/*ACCEPTANCE*/',acceptance).replace('/*VC_NOTIFY*/',notify).replace('/*EVENTS*/',events)
 q=g['q'];n=hx(g['heads'][691]['hash']);o=hx(p.OLD);c=hx(g['heads'][688]['hash']);ss=[(s['id'],[(ix,tid)for ix,tid,_,_ in s['accepted']])for s in q['src']]
 # First two actual reorg projection cases; following hypothetical
 # ordering/subscription controls on original identities, not chain claims.
 cases=[([n],[o],[(n,ss)],True),([n],[o],[],False),([n,o],[c],[(n,ss),(o,ss)],True),([o,n],[c],[(o,ss),(n,ss)],True),([],[o],[],True),([],[],[],True),([],[],[],False)]
 feed=[];expected=[]
 for added,removed,recs,sub in cases:
  xx=[str(int(sub)),str(len(added)),*[x.hex()for x in added],str(len(removed)),*[x.hex()for x in removed],str(len(recs))]
  for bid,src in recs:
   xx.extend([bid.hex(),str(len(src))])
   for sid,txs in src:
    xx.extend([sid.hex(),str(len(txs))])
    for i,tid in txs:xx.extend([tid.hex(),str(i)])
  feed.append(' '.join(xx));out='0/1/2/3'
  if sub:
   out+='/4|'+','.join(x.hex()for x in added)+'|'+','.join(x.hex()for x in removed)
   for _,src in recs:out+='|'+';'.join(sid.hex()+':'+','.join(t.hex()+'@'+str(i)for i,t in txs)for sid,txs in src)
  expected.append(out+'#'+(','.join(x.hex()for x in added)if sub else ''))
 file=tmp/'notify-oracle.rs';file.write_text(code);exe=tmp/'notify-oracle';subprocess.run([rustc,'--edition=2024','-A','warnings',file,'-o',exe],check=True)
 got=subprocess.run([exe],input='\n'.join(feed)+'\n',capture_output=True,text=True,check=True).stdout.splitlines();assert got==expected,(got,expected)
 print('exact pinned notification emission block and actual VirtualChainChanged constructor, acceptance structs; 7 cases, including original reorg, non-subscriber no reads, added-order and empty path',flush=True)
 return cases
def added_lit(recs):
 return '['+','.join(f'Added{{id:{lit(bid)},sources:['+','.join(f'Source{{id:{lit(sid)},accepted:['+','.join(f'Accepted{{id:{lit(t)},ordinal:{i}}}'for i,t in txs)+']}'for sid,txs in src)+']}'for bid,src in recs)+']'
def pure_tests(cases):
 t=['namespace kaspa.virtualseq','test "actual Rust notification ordering, accepted source ordinals and subscribed reads" {']
 for a,r,d,s in cases:
  t+=['{',f'let .Ok(x)=preview({vec(a)},{vec(r)},{added_lit(d)},{str(s).lower()})else{{assert false;return}}',
      f'assert x.digest=={lit(notify_pin(a,r,d,s))}&&x.events=={list(range(5 if s else 4))}&&x.source_reads=={len(d)if s else 0}&&x.added=={vec(a)}&&x.removed=={vec(r)}','}']
 a,r,ds,s=cases[0];t+=['}','test "missing or substituted acceptance refuses; no subscription performs no reads" {',
 f'let d:Vec<Added>={added_lit(ds)};let a={vec(a)};let r={vec(r)}',
 'assert preview(a,r,[],true)is .Err(.Order);let x=d.clone();x[0].id=r[0].clone();assert preview(a,r,x,true)is .Err(.Order)',
 'let x=d.clone();x[0].sources[1].accepted[0].ordinal=0;assert preview(a,r,x,true)is .Err(.Order)',
 'let x=d.clone();x[0].sources[0].accepted[1].id=x[0].sources[0].accepted[0].id.clone();assert preview(a,r,x,true)is .Err(.Identity)',
 'let .Ok(x)=preview(a,r,d,false)else{assert false;return};assert x.acceptance.len()==0&&x.source_reads==0&&x.events==[0u8,1,2,3]','}']
 return '\n'.join(t)+'\n'
def archive_stage(w,bp,ar,rows,proof,old,real,c,ids,g,witness,cases):
 r.archive_stage(w,bp,ar,rows,proof,old,real,c,ids)
 d=w/'diff/tests.blood';s=d.read_text()
 # Retain actual receipt AND exact already verified input objects; never
 # create a fake private receipt or duplicate prior source code.
 d.write_text(s.replace('->Option<ArchiveReceipt>','->Option<(ArchiveReceipt,kaspa.virtualacceptance.ArchiveReceipt,kaspa.historical_indexed.ArchiveBlock,Vec<kaspa.utxostate.Record>,Vec<kaspa.historical_indexed.ArchiveBlock>,kaspa.historical_indexed.ArchiveBlock,kaspa.historical_indexed.ArchiveBlock)>').replace(';.Some(r)}',';.Some((r,prior,p,rows,m,old,new))}'))
 d=w/'reorg/tests.blood';s=d.read_text().split('test "actual rooted old sibling archive chain index changes despite equal UTXO roots" {',1)[1].split(';let s=journal_summary(p)',1)[0].replace('assert false;return','return .None').replace('let .Some(prior)=kaspa.virtualdiff.fixture_diff()','let .Some((prior,accepted,parent,rows,merged,old,new))=kaspa.virtualdiff.fixture_diff()')
 d.write_text('namespace kaspa.virtualreorg\npub fn fixture_journal()->Option<(JournalPlan,kaspa.virtualacceptance.ArchiveReceipt,kaspa.historical_indexed.ArchiveBlock,Vec<kaspa.utxostate.Record>,Vec<kaspa.historical_indexed.ArchiveBlock>,kaspa.historical_indexed.ArchiveBlock,kaspa.historical_indexed.ArchiveBlock)>{'+s+';.Some((p,accepted,parent,rows,merged,old,new))}\n')
 # Fixture helper directly refers to dependency of previous dependency;
 # declare explicit test-stage deps, no changes to upstream modules.
 pkg=w/'reorg/package.blood';s=pkg.read_text().replace('Dep{name:"kaspa_virtual_diff_archive"}','Dep{name:"kaspa_virtual_diff_archive"},Dep{name:"kaspa_virtual_acceptance_archive"},Dep{name:"kaspa_historical_indexed_state_replay"}');pkg.write_text(s)
 # Reuse exact rooted compact sequence verifier and its actual dependencies.
 mods={'roster':('next-tn10-tx-context-integration','roster'),'seq':('sequence-commit','primitive short_hash tags'),'active':('active-sequence-state','state'),'seqcontext':('next-tn10-seq-commit-context','context')}
 for alias,(folder,names) in mods.items():
  q=w/alias;q.mkdir();s=(bp/folder/'package.blood').read_text();(q/'package.blood').write_text(s.replace('  toolchain: "0.0.22"\n','')if alias=='seq'else s)
  for name in names.split():shutil.copyfile(bp/folder/(name+'.blood'),q/(name+'.blood'))
  r.add_member(w,alias)
 p.pin(w/'seqcontext/context.blood',SEQSRC)
 (w/'seqcontext/witness.blood').write_text('namespace kaspa.tn10_seq_context\n'+next(x for x in (H/'notify.blood').read_text().splitlines() if x.startswith('fn hx('))+'\npub fn fixture_parent()->ParentWitness{'+witness+'}\n')
 a=w/'bridge';v.package(a,'kaspa_virtual_sequence_archive',['kaspa_virtual_reorg_archive','kaspa_virtual_acceptance_archive','kaspa_next_tn10_seq_commit_context','kaspa_historical_indexed_state_replay','kaspa_header_parser','kaspa_body','kaspa_sequence_commit']);r.add_member(w,'bridge')
 for name in ('notify.blood','archive.blood'):shutil.copyfile(H/name,a/name)
 q=g['q'];par=g['parent'];n=cases[0];notify=notify_pin(*n)
 data=b'KBVSAR01'+b''.join(blob(x)for x in (hx(J),hx(p.ARCH_PRIOR),ids[688],ids[692],ids[691],ar[691]['root'],par['seq'],q['seq'],par['root'],q['lr'],q['ar'],q['sr'],hx(g['heads'][q['short']]['hash']),q['ctx'],notify,hx(PR),hx(NO)))
 receipt=sha(data);print('actual sibling journal+KIP21 acceptance order receipt',receipt.hex(),'notification plan',notify.hex(),'lane root',q['lr'].hex(),'activity root',q['ar'].hex(),flush=True)
 t=['namespace kaspa.virtualseq','test "same-root same-sequence siblings reorg exact added acceptance, virtual own sequence remains unavailable" {',
 'let .Some((j,a,p,rows,m,o,n))=kaspa.virtualreorg.fixture_journal()else{assert false;return}',
 'let w=kaspa.tn10_seq_context.fixture_parent()',
 f'let .Ok(p0)=review_archive(j,a,w,p,rows,m,o,n,{lit(receipt)})else{{assert false;return}};let s=summary(p0)',
 f'assert s.digest=={lit(receipt)}&&s.old_sequence=={lit(q["seq"])}&&s.new_sequence==s.old_sequence&&s.lanes_root=={lit(q["lr"])}&&s.activity_root=={lit(q["ar"])}&&s.state_root=={lit(q["sr"])}&&s.acceptance.digest=={lit(notify)}&&s.acceptance.source_reads==1',
 'assert s.same_sequence_different_sink&&s.virtual_own_sequence.is_none()&&!s.virtual_own_smt_persisted&&!s.notification_dispatch_allowed&&!s.commit_allowed&&current_authority(p0)is .Err(.Authority)',
 'let wrong=o.clone();wrong.header=n.header.clone();assert review_archive(j,a,w,p,rows,m,wrong,n,Vec.filled(32,0u8))is .Err(.Identity)','}']
 (a/'tests.blood').write_text('\n'.join(t)+'\n')
def current_stage(w,st,root,source,priorco,co):
 r.current_stage(w,st,root,source,priorco,co)
 d=w/'reorg/tests.blood';s=d.read_text().split('test "current source exact prior receipt cannot issue any virtual journal actions" {',1)[1].split(';let s=summary(r)',1)[0].replace('assert false;return','return .None')
 d.write_text('namespace kaspa.virtualreorgcurrent\npub fn fixture_current_journal()->Option<Receipt>{'+s+';.Some(r)}\n')
 a=w/'bridge';v.package(a,'kaspa_virtual_sequence_current',['kaspa_virtual_reorg_current']);shutil.copyfile(H/'current.blood',a/'current.blood');r.add_member(w,'bridge')
 j=st.j;roles=[0,1,2,23];counts=[len(j.parents(i))for i in roles];ids=[j.ident(i)for i in roles]
 expected=sha(b'KBVSCU01'+b''.join(blob(hx(x))for x in (CJ,j.SOURCE,j.GEN,PR,NO))+hashes(ids)+le(4)+b''.join(le(x)for x in counts))
 print('current exact sequence and notification refusal',expected.hex(),flush=True)
 t=['namespace kaspa.virtualseqcurrent','test "actual current journal refusal prevents virtual sequence and notification" {',
 'let .Some(p)=kaspa.virtualreorgcurrent.fixture_current_journal()else{assert false;return}',
 f'let .Ok(r)=review(p,{lit(expected)})else{{assert false;return}};let s=summary(r)',
 f'assert s.digest=={lit(expected)}&&s.ids=={vec(ids)}&&s.unresolved_status_counts=={counts}&&!s.selected_sequence_authenticated&&s.virtual_own_sequence.is_none()&&!s.accepted_notification_allowed&&!s.current_smt_write&&!s.commit_allowed&&current_authority(r)is .Err(.Authority)',
 'assert review(p,Vec.filled(32,0u8))is .Err(.Binding)','}'];(a/'tests.blood').write_text('\n'.join(t)+'\n')
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--hydrated',type=Path,required=True);q.add_argument('--rustc',default='rustc');q.add_argument('--blood',default='blood');q.add_argument('--part',choices=['notify','archive','current','all'],default='all');a=q.parse_args()
 with tempfile.TemporaryDirectory(prefix='virtual-seq-')as f:
  t=Path(f)
  if a.part in ('notify','archive','all'):
   g,witness=seq_fixture(a.reference,a.repo,a.rustc,t);cases=oracle_notify(a.reference,a.rustc,t,g)
  if a.part in ('notify','all'):
   for e in ('vm','native'):
    w=t/e;w.mkdir();d=w/'bridge';v.package(d,'kaspa_virtual_seq_notify',[]);shutil.copyfile(H/'notify.blood',d/'notify.blood');(d/'tests.blood').write_text(pure_tests(cases));(w/'workspace.blood').write_text('Workspace{members:["bridge"]}')
    v.run(w,t/(e+'db'),e,'bridge',a.blood);shutil.rmtree(w);shutil.rmtree(t/(e+'db'))
  if a.part in ('archive','all','current'):
   st=v.overlay(t/'source',a.repo);source=v.current_src(st,a.hydrated)
  if a.part in ('archive','all'):
   ids,parents=r.archive_ids(a.reference,a.repo);cx=r.calc(ids,parents,692,691,None,0,0)
   ar,rows,proof=v.archival(a.reference,a.repo,st.b);old=p.old_sibling(a.reference,a.repo,st.b,ar);real=p.actual_diff(proof)
   w=t/'archive';w.mkdir();archive_stage(w,a.repo,ar,rows,proof,old,real,cx,ids,g,witness,cases);v.run(w,t/'adb','native','bridge',a.blood);shutil.rmtree(w);shutil.rmtree(t/'adb')
  if a.part in ('current','all'):
   w=t/'current';w.mkdir();rd=t/'r';rd.mkdir();co=st.oracle(a.reference,a.rustc,rd);pd=t/'p';pd.mkdir();priorco=st.j.oracle(a.reference,a.rustc,pd);current_stage(w,st,a.reference,source,priorco,co);v.run(w,t/'cdb','native','bridge',a.blood)
if __name__=='__main__':main()
