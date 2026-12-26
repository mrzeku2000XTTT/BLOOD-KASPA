from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
from fixture import build,geometry,CASES,VIRTUAL
sha=lambda b:hashlib.sha256(b).hexdigest();C=P/'contextual-rust-reference-differential';assert sha((C/'reference.rs').read_bytes())=='e11bf8925672e814090f1bf3b3ad5bc30aa9e445f55976ddf686041c1bc55621' and sha((C/'stage_reference.py').read_bytes())=='bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799';prior=runpy.run_path(str(C/'stage_reference.py'),run_name='prior_original_methods');extract=prior['extract']
UP={'consensus/src/processes/sync/mod.rs':'6fd4c4e8ff27381ffcf31dc93523443f9ab25d57b4e397fe297fa7b9b79c31fc','consensus/src/processes/traversal_manager.rs':'f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae','consensus/src/model/stores/ghostdag.rs':'9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4','consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73','consensus/src/pipeline/deps_manager.rs':'cf305e3b73f0737bcee74f2aedea644ce94f0dfa7ecf2ea314c4513ad0a9da57','consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb','consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d'}
def original(out):
 a={}
 for p,h in UP.items():b=(R/p).read_bytes();assert sha(b)==h,p;a[p]=b.decode()
 sync,tr,gd,stat,de,virt,con=[a[p]for p in UP];prior['stage'](R,out)
 f=out/'ghostdag_selected.rs';g=f.read_text();gm=extract(gd,'impl GhostdagData {');more='\n'+'\n'.join(extract(gm,x)for x in ['pub fn ascending_mergeset_without_selected_parent','pub fn consensus_ordered_mergeset<'])+'\n';i=g.rindex('\n}');f.write_text(g[:i]+more+g[i:]);
 mm=lambda src,names:'\n'.join(extract(src,x)for x in names)
 s=mm(sync,['pub fn antipast_hashes_between(','pub fn find_highest_common_chain_block(','pub fn get_missing_block_body_hashes(']);t=mm(tr,['pub fn anticone(','fn antipast_traversal(']);status=extract(stat,'pub enum BlockStatus {')+'\nimpl BlockStatus{\n'+mm(stat,['pub fn has_block_header(','pub fn is_header_only(','pub fn has_block_body(','pub fn is_utxo_valid_or_pending(','pub fn is_valid(','pub fn is_invalid('])+'\n}\n';task=mm(de,['pub enum BlockTask {','impl BlockTask {','struct BlockTaskInternal {','impl BlockTaskInternal {','enum TaskQueue {','impl TaskQueue {','struct BlockTaskGroup {','impl BlockTaskGroup {','pub(crate) struct BlockTaskDependencyManager {'])+'\nimpl BlockTaskDependencyManager{\n'+mm(de,['pub fn new() -> Self {','pub fn register(','pub fn try_begin(','pub fn end<F>'])+'\n}\n'
 v=extract(virt,'fn calculate_utxo_state_relatively(')
 # Actual catchup body-missing anticone placement is the exact source
 # sequence; local model composes original exact anticone then point.
 assert 'anticone.push(new_pruning_point);'in con and '.anticone(new_pruning_point, [syncer_sink].into_iter(), None)?'in con
 code='impl SyncReference<\'_>{\n'+s+'\n}\nimpl Traversal<\'_>{\n'+t+'\n}\n#[derive(Clone,Copy,Debug,Eq,PartialEq)]\n'+status+'\n'+task
 (out/'schedule_selected.rs').write_text(code);(out/'virtual_selected.rs').write_text('impl VirtualReference<\'_>{\n'+v+'\n}\n')
 prefix=(C/'reference.rs').read_text().split('fn main(){',1)[0];(out/'reference.rs').write_text(prefix+(H/'reference_tail.rs').read_text())
 return dict(original_selected_sha256=sha(code.encode()),original_virtual_method_sha256=sha(v.encode()),original_mergeset_additions_sha256=sha(more.encode()))
def compare(d):
 b=(d/'results.bin').read_bytes();assert b[:8]==b'KBRSOUT1';p=8
 def u():
  nonlocal p;assert p+8<=len(b);v=int.from_bytes(b[p:p+8],'little');p+=8;return v
 def vec():return [u()for _ in range(u())]
 assert u()==len(CASES);out=[]
 for i,case in enumerate(CASES):
  row=[u()for _ in range(6)];assert row[:5]==[i,*case];point,high,cut,mode=case;gate=row[-1];expected=1 if mode==5 else 2 if mode==6 else 3 if mode==4 else 0;assert gate==expected
  ordinary=vec();trusted=vec();queue=[u()for _ in range(4)];digest=sha((d/f'queue-{i}.bin').read_bytes())if queue[0]else None
  if mode==5:assert trusted and trusted[-1]==point and not ordinary
  if mode==4:assert not ordinary # actual original query's implicit monotonicity assumption
  out.append(dict(case=i,point=point,high=high,cutoff=cut,mode=mode,gate=gate,original_missing=ordinary,trusted_restore=trusted,queue=queue,queue_digest=digest))
 assert u()==len(VIRTUAL);v=[]
 for i,case in enumerate(VIRTUAL):
  assert [u()for _ in range(5)]==[i,*case];r=[vec()for _ in range(5)];v.append(dict(case=i,point=case[0],from_row=case[1],to_row=case[2],mode=case[3],split=r[0][0],endpoint=r[0][1],missing_reverse=r[0][2],reverse=r[1],reused=r[2],validate=r[3],disqualified=r[4]))
 assert p==len(b)
 return dict(header_geometry=geometry(d),scope='Original complete source-only selected DAG and explicit modeled status/task/diff callbacks; no current proof, actual UTXO state, actual writes, peer or sync authority',body_cases=out,virtual_cases=v,result_sha256=sha(b),actual_runtime_status=False,actual_db_write=False,current_admission=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);a=p.parse_args();d=a.stage;d.mkdir(parents=True,exist_ok=True);pin=build(d/'input.txt');m=original(d);subprocess.run([str(a.rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(d/'reference.rs'),'-o',str(d/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'));cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(d/'reference'),str(d/'input.txt'),str(d)];subprocess.run(cmd,check=True);r=compare(d);subprocess.run(cmd,check=True);assert compare(d)==r;r.update(m,source_pins=UP,input_sha256=pin,deterministic_original_repeat=True,private_net_pid_namespace=True,observed_binary_sha256=sha((d/'reference').read_bytes()));(d/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('exact original result',r['result_sha256'],[(x['case'],x['gate'],len(x['original_missing']),x['queue'])for x in r['body_cases']],[(x['case'],x['split'],x['endpoint'],len(x['validate']),len(x['disqualified']))for x in r['virtual_cases']])
if __name__=='__main__':main()
