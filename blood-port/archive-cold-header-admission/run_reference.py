from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,subprocess
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;A=P/'archive-post-elected-header-context';C=P/'contextual-rust-reference-differential';sha=lambda b:hashlib.sha256(b).hexdigest()
def main(prior,inp,stage,rustc,write=False):
 stage.mkdir(parents=True,exist_ok=True);base=stage/'prior'
 runpy.run_path(str(A/'run_reference.py'),run_name='prior_reference')['main'](base,prior,rustc,False)
 for p in base.glob('*.rs'):
  if p.name!='reference.rs':shutil.copyfile(p,stage/p.name)
 # Extend only staged copy, preserve original method body source.
 src=(base/'reference.rs').read_text();prefix,main=src.rsplit('fn main(){',1)
 marker='   pub fn candidate_pmt(';assert marker in prefix
 prefix=prefix.replace(marker,'   pub fn cold_candidate_daa(&self,g:&GhostdagData)->Result<DaaWindow,RuleError>{self.block_daa_window(g)}\n   pub fn cold_candidate_bits(&self,g:&GhostdagData,d:&DaaWindow)->u32{self.difficulty_manager.calculate_difficulty_bits(&d.window,g)}\n'+marker,1)
 reader=main.split(' let lease=num(&mut it);',1)[0];assert 'let pm=post_elected::ParentsManager' in reader
 e=runpy.run_path(str(C/'stage_reference.py'))['extract'];paths={}
 def sel(path,markers,start,end='\n}\n'):
  b=(R/path).read_bytes();paths[path]=sha(b);return start+'\n'+'\n'.join(e(b.decode(),k)for k in markers)+end
 basep='consensus/src/pipeline/header_processor/'
 (stage/'processor_selected.rs').write_text(sel(basep+'processor.rs',['fn process_header(','fn validate_header(','fn validate_trusted_header(','fn build_processing_context(','fn collect_known_direct_parents(','fn ghostdag('],"impl HeaderProcessor<'_>{"))
 (stage/'pre_selected.rs').write_text(sel(basep+'pre_ghostdag_validation.rs',['pub(super) fn validate_header_in_isolation(','pub(super) fn validate_parent_relations(','fn check_header_version(','fn check_block_timestamp_in_isolation(','fn check_parents_limit(','fn check_parents_not_origin(','fn check_parents_exist(','fn check_parents_incest(','fn check_pow_and_calc_block_level('],"impl HeaderProcessor<'_>{"))
 (stage/'pre_pow_selected.rs').write_text(sel(basep+'pre_pow_validation.rs',['pub(super) fn pre_pow_validation(','fn check_pruning_violation(','fn check_difficulty_and_daa_score('],"impl HeaderProcessor<'_>{"))
 path='consensus/core/src/blockstatus.rs';b=(R/path).read_bytes();paths[path]=sha(b);(stage/'blockstatus_selected.rs').write_text('#[derive(Clone,Copy,Debug,Eq,PartialEq)]\n'+e(b.decode(),'pub enum BlockStatus {')+'\nimpl BlockStatus{\n'+e(b.decode(),'pub fn has_block_body(')+'\n}\n')
 (stage/'dependency_selected.rs').write_text(sel('consensus/src/pipeline/deps_manager.rs',['pub fn try_begin('],'impl Dependencies{'))
 tail=(H/'cold_reference.rs').read_text()
 main2=r'''
 assert!(it.next().is_some()); // prior independent post controls consumed separately by original run.
 let raw2=std::fs::read_to_string(&args[4]).unwrap();let mut it=raw2.split_whitespace();assert_eq!(it.next(),Some("KBCOLD01"));let mut out=b"KBCOLD01".to_vec();let n=num(&mut it);le(&mut out,n);
 for i in 0..n{
  let case=num(&mut it);let row=num(&mut it);let _cut=num(&mut it);let _old=num(&mut it);let point=num(&mut it);let strict=num(&mut it)!=0;let own=num(&mut it);let pending=num(&mut it)as usize;let body=num(&mut it)!=0;let clock=num(&mut it);let _omit=num(&mut it);let version=num(&mut it)as u16;let timestamp=num(&mut it);let bits=num(&mut it)as u32;let nonce=num(&mut it);let daa_score=num(&mut it);let blue_score=num(&mut it);let id=Hash(behex(it.next().unwrap()));let proof=Uint256::from_le_bytes(behex(it.next().unwrap()));let statuses=vecn(&mut it,100);
  let ph=(*parents.rows[&keys[row as usize]].header).clone();let header=cold::Header{hash:id,timestamp,version,bits,nonce,daa_score,blue_score,blue_work:ph.blue_work,parents_by_level:ph};let elected=prior_election(row,&keys);let actual=s.get_data(keys[row as usize]).unwrap();assert_eq!(actual.blue_score,elected.blue_score);assert_eq!(actual.blue_work,elected.blue_work);assert_eq!(actual.mergeset_blues,elected.mergeset_blues);assert_eq!(header.parents_by_level.direct_parents(),prior_parents(row,&keys));
  let coldwm=make_wm(&s,&config,Cache::new(),Cache::new(),false);let pp=keys[point as usize];let post=post_elected::HeaderProcessor{depth_manager:&depth,window_manager:post_elected::Window(&coldwm),parents_manager:post_elected::ParentsManager{max_block_level:254,genesis_hash:g,headers_store:&parents,reachability_service:post_elected::ParentReach{past:&past},relations_service:post_elected::Relations},reachability_service:post_elected::ParentReach{past:&past},mergeset_size_limit:64};
  assert_eq!(case,i);let r=cold::run(header,proof,clock,strict,own,&statuses,pending,body,pp,&past,Some(elected),Some(&coldwm),Some(post),false);for v in r.0{le(&mut out,v)};let mut samples:Vec<u64>=r.1.iter().map(|h|ix[h]).collect();samples.sort_by_key(|row|{let id=keys[*row as usize];(s.get_blue_work(id).unwrap(),id)});list(&mut out,&samples)
 }
 let n=num(&mut it);assert_eq!(n,251);le(&mut out,n);for i in 0..n{
  assert_eq!(num(&mut it),i);let id=Hash(behex(it.next().unwrap()));let version=num(&mut it)as u16;let timestamp=num(&mut it);let bits=num(&mut it)as u32;let nonce=num(&mut it);let proof=Uint256::from_le_bytes(behex(it.next().unwrap()));let ps:Vec<Hash>=(0..num(&mut it)).map(|_|Hash(behex(it.next().unwrap()))).collect();let ph=post_elected::Header{hash:id,parents_by_level:post_elected::compress(&[ps.clone()]),timestamp,blue_score:0,blue_work:Uint192::ZERO};let h=cold::Header{hash:id,version,timestamp,bits,nonce,daa_score:0,blue_score:0,blue_work:Uint192::ZERO,parents_by_level:ph};
  let r=cold::run(h,proof,timestamp,true,0,&vec![0;ps.len()],0,false,g,&past,None,None,None,true);assert_eq!(r.0[0],10);assert_eq!(r.0[1],1);assert_eq!(r.0[2],1);assert_eq!(r.0[4],ps.len()as u64);for v in r.0{le(&mut out,v)};let mut samples:Vec<u64>=r.1.iter().map(|h|ix[h]).collect();samples.sort_by_key(|row|{let id=keys[*row as usize];(s.get_blue_work(id).unwrap(),id)});list(&mut out,&samples)
 };assert!(it.next().is_none());std::fs::write(&args[2],out).unwrap();println!("Original cold processor methods, 28 archive model controls and 251 actual TN10 non-skip fixed-proof missing-status cases")
'''
 (stage/'reference.rs').write_text(prefix+tail+'\nfn main(){'+reader+main2+'\n}\n')
 subprocess.run([str(rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(stage/'reference.rs'),'-o',str(stage/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(stage/'reference'),str(prior/'header-reference.txt'),str(stage/'out.bin'),str(stage/'unused'),str(inp/'cold-reference.txt')]
 subprocess.run(cmd,check=True);b=(stage/'out.bin').read_bytes();subprocess.run(cmd,check=True);assert b==(stage/'out.bin').read_bytes()
 f=json.load(open(H/'FIXTURES.json'));assert sha((inp/'cold-reference.txt').read_bytes())==f['reference_input_sha256'];assert b[:8]==b'KBCOLD01';u=[int.from_bytes(b[i:i+8],'little')for i in range(8,len(b),8)];assert u[0]==len(f['cases']);n=u[0];keys=['gate','proof_evaluated','target_passed','level','missing','ghostdag','expected_daa','expected_bits','post_reached','would_invalid','body_forward','would_commit','difficulty_samples'];a=1
 rows=[]
 for c in f['cases']:
  x=dict(c,**dict(zip(keys,u[a:a+len(keys)])));a+=len(keys);n=u[a];a+=1;x['samples']=u[a:a+n];a+=n;assert n==x['difficulty_samples'];rows.append(x)
 assert u[a]==251;a+=1;current=[]
 for _ in range(251):
  x=dict(zip(keys,u[a:a+len(keys)]));a+=len(keys);assert u[a]==0;a+=1;current.append(x)
 assert a==len(u);print('archive gates',[(x['case'],x['row'],x['gate'])for x in rows])
 r=dict(scope='Exact extracted original cold HeaderProcessor process/validate, pre-GHOSTDAG isolation/parent and pre-PoW validation methods, exact original post-PoW called in same original process, independent actual GD and sampled window methods, fixed-proof value input adapter; no database commit, status mutation or current authority.',source_pins=paths,prior_reference_sha256=sha((A/'RUST-REFERENCE.json').read_bytes()),staged={x.name:sha(x.read_bytes())for x in sorted(stage.glob('*.rs'))},out_sha256=sha(b),repeat_exact=True,archive_cases=rows,current_cases=current)
 t=json.dumps(r,indent=2,sort_keys=True)+'\n';p=H/'RUST-REFERENCE.json';p.write_text(t)if write else None
 if not write:assert p.read_text()==t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--write',action='store_true');z=p.parse_args();main(z.prior,z.input,z.stage,z.rustc,z.write)
