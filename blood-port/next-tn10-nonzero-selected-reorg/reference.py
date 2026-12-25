#!/usr/bin/env python3
"""Exact source proof of genuine 692→695 selected-path/reverse-forward nonzero reorg."""
import argparse,gzip,hashlib,importlib.util,json,runpy,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;REC=H.parent;D=REC/'next-tn10-virtual-diff-authority';R=REC/'next-tn10-virtual-reorg-authority-bridge';S=REC/'next-tn10-virtual-sequence-commit-review'
def mod(p,name):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=mod(D/'verify.py','prior_diff');r=mod(R/'verify.py','prior_reorg');s=mod(S/'verify.py','prior_notify');sha=p.sha;hx=p.hx;le=p.le;blob=p.blob;hashes=p.hashes
ARCH=p.v.AR
RECON='8017eb3319de0b7308272fb35085e3369c6118243207b2c16286664bc99b7bce'
OLD_REORG='ee991dc924e5096a04270360561ff0588a69fd17687bd0329983672fd0f7c531'
def record(t):
 return {k:(x.hex()if isinstance(x,bytes)else x)for k,x in t.items()if k!='creator'}
def rows_diff(a,b):
 x={p.key(z):z for z in a};y={p.key(z):z for z in b}
 return ([y[k]for k in sorted(y)if k not in x or y[k]!=x[k]],[x[k]for k in sorted(x)if k not in y or y[k]!=x[k]])
def row_pin(rows):
 return sha(b'KBNZUR27'+le(len(rows))+b''.join(p.record_bytes(x)for x in sorted(rows,key=p.key)))
def selected(ids,parents,f,t):
 # Exact full original chain paths; old/new root authority is separate.
 return r.calc(ids,parents,f,t,None,0,0)
def source(repo,up):
 f=up/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';p.pin(f,ARCH)
 with gzip.open(f,'rt')as z:cfg=json.loads(next(z));a=[json.loads(next(z))for _ in range(696)]
 assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200
 ref=repo/'historical-indexed-state-replay/generate_vectors.py';p.pin(ref,RECON)
 rc=runpy.run_path(str(ref),run_name='original_root_replay');f=rc['reconstruct'];env=f.__globals__;env['SEEDS']={688};env['CAPTURE']={691,692,695};env['OWN']={688,691,692,695}
 seeds,steps,own,stats=f(a);assert stats['all_root_matches']==696 and steps[691]['merges']==steps[692]['merges']==[688,690,687,689]
 ids=[hx(z['header']['hash'])for z in a];ix={id:i for i,id in enumerate(ids)}
 parents={i:max((ix[hx(x)]for x in a[i]['header']['parentsByLevel'][0]),key=lambda j:(int(a[j]['header']['blueWork'],16),ids[j]))for i in range(1,len(ids))}
 assert parents[691]==parents[692]==688 and parents[695]==691 and len(steps[695]['merges'])==4
 # Complete original content preimages, including old/new bodies from
 # prior q and the three additional rows (all public original archive).
 ext=b'KBNZR027'+le(5,2)
 for i in (691,692,693,694,695):
  he=rc['hb'](a[i]['header']);tx=[rc['full'](x)for x in a[i]['transactions']]
  assert rc['body']['blake'](he,b'BlockHash')==ids[i] and rc['body']['merkle']([rc['txhash'](x)for x in a[i]['transactions']]).hex()==a[i]['header']['hashMerkleRoot']
  ext+=le(i,2)+le(len(he),4)+he+le(len(tx),2)+b''.join(le(len(t),4)+t for t in tx)
 # Original source receipt complete canonical transaction entries for
 # 695; the prior oracle rechecks original public signatures at all
 # 695 merged ordinary source tx and own context.
 out={i:[record(z)for z in steps[i]['rows']]for i in (691,692,695)};out[688]=[record(z)for z in seeds[688]['rows']]
 for k,rows in out.items():assert len(rows)==len({p.key(z)for z in rows})
 assert row_pin(out[691])==row_pin(out[692])
 diffs=[rows_diff(out[x],out[y])for x,y in ((688,692),(688,691),(691,695),(692,695))]
 # Actual reverse old, forward selected sibling, then forward new.
 assert p.diff_pin(diffs[0])==p.diff_pin(diffs[1]) and p.diff_pin(diffs[2])==p.diff_pin(diffs[3]) and sum(map(len,diffs[3]))>0
 # Independently reconstruct actual source own/spends and expected roots.
 return dict(a=a,ids=ids,parents=parents,steps=steps,rows=out,ext=ext,diffs=diffs,rc=rc,stats=stats)
def rust_diff(up,rustc,tmp,ref):
 # Compile exact upstream Rust DAA operations and actual multi-edge
 # relative path (old row692, common688, mid691, new695).
 src=p.pin(up/'consensus/core/src/utxo/utxo_diff.rs',p.DIF).decode();col=p.pin(up/'consensus/core/src/utxo/utxo_collection.rs',p.COL).decode();pr=p.pin(up/'consensus/src/pipeline/virtual_processor/processor.rs',p.PROC).decode();st='#[derive('+p.pin(up/'consensus/core/src/blockstatus.rs',p.STATUS).decode().split('#[derive(',1)[1]
 st=st.replace('Serialize, Deserialize, ','').replace('#[cfg(feature = "mem_size")]\nimpl MemSizeEstimator for BlockStatus {}\n','')
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 ct=sec(col,'pub type UtxoCollection','impl UtxoView for UtxoCollection')+sec(col,'impl UtxoCollectionExtensions for UtxoCollection','//\n// Functions for UTXO diff algebra')+sec(col,'pub(super) fn intersection_with_remainder_having_daa_score_in_place','/// Calculates the subtraction between two utxo collections.')
 z=(D/'oracle.template.rs').read_text().replace('/*COLLECTION*/',ct).replace('/*REVERSE_STRUCT*/',sec(src,"pub struct ReversedUtxoDiff<'a>",'impl UtxoDiff {')).replace('/*REVERSE*/',sec(src,'    pub fn as_reversed(','    pub fn to_reversed(')).replace('/*COMPOSE*/',sec(src,'    pub fn with_diff_in_place(','    /// Returns a new UTXO diff with the difference')).replace('/*STATUS*/',st).replace('/*RELATIVE*/',sec(pr,'    fn calculate_utxo_state_relatively(','    fn commit_utxo_state('))
 # Isolated in-memory adapter only changes reachability chain length and
 # stored original diff inputs; the actual method is unmodified.
 z=z.replace('struct Reach{common:Hash,old:Hash,new:Hash}','struct Reach{common:Hash,old:Hash,mid:Hash,new:Hash}')
 z=z.replace('a==b||(a==self.common&&(b==self.old||b==self.new))','a==b||(a==self.common&&(b==self.old||b==self.mid||b==self.new))||(a==self.mid&&b==self.new)')
 z=z.replace('vec![from,to].into_iter()','vec![from,self.mid,to].into_iter()')
 z=z.replace('let new=hash(f.next().unwrap());let a=read_diff(&mut f);let b=read_diff(&mut f);','let mid=hash(f.next().unwrap());let new=hash(f.next().unwrap());let a=read_diff(&mut f);let b=read_diff(&mut f);let c=read_diff(&mut f);')
 z=z.replace('(common,StatusUTXOValid),(new,StatusUTXOValid)','(common,StatusUTXOValid),(mid,StatusUTXOValid),(new,StatusUTXOValid)').replace('Reach{common,old,new}','Reach{common,old,mid,new}').replace('(new,Arc::new(b))','(mid,Arc::new(b)),(new,Arc::new(c))')
 f=tmp/'relative.rs';f.write_text('mod reference{\n'+z+'\n}\nfn main(){reference::main()}');exe=tmp/'relative';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 a,b,c,net=ref['diffs'];i=ref['ids'];line='R '+' '.join(i[j].hex()for j in (692,688,691,695))+' '+p.enc(a)+' '+p.enc(b)+' '+p.enc(c)
 want='REORG '+i[695].hex()+' '+','.join(i[j].hex()for j in (692,691,695))+' '+p.output(net)
 got=subprocess.run([exe],input=line+'\n',text=True,capture_output=True,check=True).stdout.strip();assert got==want,(got,want)
 print('compiled exact Rust calculate_utxo_state_relatively actual cached path reads 692,691,695; DAA-aware nonzero UTXO diff matches complete independent before/after',flush=True)
 # Exact chain-path and selected-index/batch operations using source graph
 # through row695, original selected map adapters (no real DB/state).
 a0=p.pin(up/'consensus/src/processes/traversal_manager.rs',r.TR).decode();b0=p.pin(up/'consensus/src/model/stores/selected_chain.rs',r.SC).decode()
 path=sec(a0,'    pub fn calculate_chain_path(','    pub fn anticone(').replace('self.reachability_service.','self.').replace('self\n            .reachability_service','self')
 apply=sec(b0,'    fn apply_changes(&mut self, batch: &mut WriteBatch, changes: &ChainPath) -> StoreResult<()> {','    fn prune_below_point(')
 commit=sec(pr,'    fn commit_virtual_state(','    /// Caches the DAA and Median time windows')
 code=(R/'oracle.template.rs').read_text().replace('/*PATH*/',path).replace('/*APPLY*/',apply).replace('/*COMMIT*/',commit)
 f=tmp/'path.rs';f.write_text(code);exe=tmp/'path';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 ps=ref['parents'];ids=ref['ids'];lines=[str(len(ps))]+[ids[k].hex()+' '+ids[v].hex()for k,v in ps.items()]
 lines+=[f'{ids[692].hex()} {ids[695].hex()} all 0 {ids[0].hex()}']
 d=selected(ids,ps,692,695);ops=['UTXO','STATE']+[f'{("DR","DF","WR","WF")[k]}:{idx}:{h.hex()}'if k!=4 else f'H:{idx}'for k,idx,h in d['ops']]
 expect='|'.join([','.join(x.hex()for x in d['removed']),','.join(x.hex()for x in d['added']),','.join(ops),str(len(d['after'])-1),','.join(f'{i}:{h.hex()}'for i,h in enumerate(d['after']))])
 got=subprocess.run([exe],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True).stdout.strip();assert got==expect
 assert d['removed']==[ids[692]]and d['added']==[ids[691],ids[695]]and d['common']==ids[688]
 print('compiled exact Rust calculate_chain_path/SelectedChainStore.apply_changes/commit_virtual_state old234→new235 index entries, 7 exact map ops',flush=True)
 return d
def evidence(ref):
 a=ref['a'];rc=ref['rc'];ids=ref['ids'];step=ref['steps'][695];be=lambda b:bytes.fromhex(b)
 def slots(i):
  c=ref['steps'][i];ss=[]
  for n,x in enumerate(c['sources']):
   b0=a[x['row']];tx=b0['transactions'];sv=[];fee=x['fees'];sub=int.from_bytes(be(tx[0]['payload'])[8:16],'little')
   for k,t in enumerate(tx):
    tid=rc['tid'](t);h=rc['txhash'](t);f=0 if k==0 else x['accepted'][k-1]['fee']
    sv.append((k,tid,h,f,(0 if n==0 else 2)if k==0 else 1))
   ss.append((x['row'],x['id'],a[x['row']]['header']['daaScore'],a[i]['header']['daaScore'],fee,sub,sv))
  return ss
 b0=slots(691);bn=slots(695);oldproof=[]
 for j,t in enumerate(a[695]['transactions']):
  oldproof.append((j,rc['tid'](t),rc['txhash'](t),0 if j==0 else step['own'][j-1]['fee']))
 payout=[o['value']for o in a[695]['transactions'][0]['outputs']]
 sub=int.from_bytes(be(a[695]['transactions'][0]['payload'])[8:16],'little')
 source=sha(ref['ext']);root=step['root'];prior=ref['steps'][691]['root'];ownfee=sum(z[-1]for z in oldproof)
 d=b'KBNZAD27'+b''.join(blob(z)for z in (source,ids[691],ids[695],prior,root,oldproof[0][2]))+b''.join(le(x)for x in (1164,1172,step['fees'],ownfee,5,0,3,sum(payout),sub))+le(len(payout))+b''.join(le(x)for x in payout)+le(len(bn))
 for row,id,sd,pov,fee,reward,sv in bn:
  d+=le(row)+blob(id)+le(sd)+le(pov)+le(fee)+le(reward)+le(len(sv))
  for k,tid,h,f,o in sv:d+=le(k)+blob(tid)+blob(h)+le(f)+bytes([o])
 d+=le(len(oldproof))
 for k,tid,h,f in oldproof:d+=le(k)+blob(tid)+blob(h)+le(f)
 admission=sha(d)
 rec=[]
 for i,ss in ((691,b0),(695,bn)):
  rec.append((ids[i],[(id,[(k,t)for k,t,h,f,o in sv if o in (0,1)])for row,id,sd,pov,fee,sub,sv in ss]))
 return admission,rec,payout,oldproof
def rust_notify(root,rustc,tmp,ref,records):
 proc=p.pin(root/'consensus/src/pipeline/virtual_processor/processor.rs',s.PR).decode();no=p.pin(root/'consensus/notify/src/notification.rs',s.NO).decode();ac=p.pin(root/'consensus/core/src/acceptance_data.rs',s.AC).decode()
 sec=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]
 events=sec(proc,'        // Emit notifications',chr(10)+'    }')
 acceptance=sec(ac,'pub type AcceptanceData','#[derive(Clone, Debug, Serialize, Deserialize)]').replace(', Serialize, Deserialize','')
 notify=sec(no,'pub struct VirtualChainChangedNotification','#[derive(Debug, Clone, Default)]')
 code=(S/'notify-oracle.template.rs').read_text().replace('/*ACCEPTANCE*/',acceptance).replace('/*VC_NOTIFY*/',notify).replace('/*EVENTS*/',events)
 f=tmp/'notify.rs';f.write_text(code);exe=tmp/'notify';subprocess.run([rustc,'--edition=2024','-A','warnings',f,'-o',exe],check=True)
 ids=ref['ids'];aa=[ids[691],ids[695]];rr=[ids[692]];xx=['1',str(len(aa)),*[i.hex()for i in aa],str(len(rr)),*[i.hex()for i in rr],str(len(records))]
 for bid,src in records:
  xx.extend([bid.hex(),str(len(src))])
  for sid,txs in src:
   xx.extend([sid.hex(),str(len(txs))])
   for i,tid in txs:xx.extend([tid.hex(),str(i)])
 expect='0/1/2/3/4|'+','.join(x.hex()for x in aa)+'|'+','.join(x.hex()for x in rr)
 for _,src in records:expect+='|'+';'.join(sid.hex()+':'+','.join(t.hex()+'@'+str(i)for i,t in txs)for sid,txs in src)
 expect+='#'+','.join(x.hex()for x in aa)
 got=subprocess.run([exe],input=' '.join(xx)+chr(10),text=True,capture_output=True,check=True).stdout.strip();assert got==expect,(got,expect)
 print('compiled exact Rust notification block: new691 then695, 2 actual added-source reads and 10 original accepted IDs, removed692 never read',flush=True)
 return s.notify_pin(aa,rr,records,True)
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--rustc',default='rustc');q.add_argument('--output',type=Path);a=q.parse_args()
 x=source(a.repo,a.reference);ad,rec,payout,own=evidence(x)
 with tempfile.TemporaryDirectory(prefix='nonzero-reorg-ref-')as f:
  d=rust_diff(a.reference,a.rustc,Path(f),x);nf=rust_notify(a.reference,a.rustc,Path(f),x,rec)
 i=x['ids'];step=x['steps'][695];base=x['steps'][692];new=x['steps'][695]
 print('original 696 roots validated, reorg common/old/mid/new',*(i[j].hex()for j in (688,692,691,695)),'ordered sources',step['merges'],flush=True)
 print('actual old/new past roots',base['root'].hex(),new['root'].hex(),'rows',base['row_count'],new['row_count'],'own/source fees',sum(s['fee']for s in step['own']),step['fees'],'ordinary accepted',step['accepted'],flush=True)
 print('source extension',len(x['ext']),sha(x['ext']).hex(),'old, common, mid, new full row pins',*(row_pin(x['rows'][k]).hex()for k in (692,688,691,695)),flush=True)
 print('forward old,mid,new,net diff pins',*((len(a),len(r),p.diff_pin((a,r)).hex())for a,r in x['diffs']),'selected index old/new',r.index_pin(d['before']).hex(),r.index_pin(d['after']).hex(),'path plan',d['pin'].hex(),flush=True)
 print('original 695 own coinbase, ordinary hash/ID fee',[(k,tid.hex(),fh.hex(),fee)for k,tid,fh,fee in own],'actual source payouts',payout,flush=True)
 print('695 declared sequence',x['a'][695]['header']['acceptedIdMerkleRoot'],'admission pin',ad.hex(),'2-record exact notification pin',nf.hex(),flush=True)
 xp=b'KBNZRE27'+b''.join(blob(z)for z in (hx(OLD_REORG),sha(x['ext']),*[i[k]for k in (688,692,691,695)],*[hx(x['a'][k]['header']['utxoCommitment'])for k in (688,692,691,695)],*[row_pin(x['rows'][k])for k in (688,692,691,695)],*[p.diff_pin(v)for v in x['diffs']],r.index_pin(d['before']),r.index_pin(d['after']),d['pin'],ad,nf,hx(x['a'][695]['header']['acceptedIdMerkleRoot'])))
 xp+=hashes(d['removed'])+hashes(d['added'])+le(len(d['ops']))+b''.join(bytes([k])+le(idx)+blob(h)for k,idx,h in d['ops'])+b''.join(le(k)for k in (233,234,1164,1172,4,12,5,6,1))
 print('combined bounded archive nonzero selected-state receipt',sha(xp).hex(),flush=True)
 if a.output:
  if a.output.exists():assert a.output.read_bytes()==x['ext']
  else:a.output.write_bytes(x['ext'])
if __name__=='__main__':main()
