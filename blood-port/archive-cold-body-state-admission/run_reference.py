from pathlib import Path
import argparse,hashlib,json,runpy,subprocess,os
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def main(inp,out,rustc,write=False):
 out.mkdir(parents=True,exist_ok=True);e=runpy.run_path(str(P/'contextual-rust-reference-differential/stage_reference.py'))['extract'];pins={}
 def file(p):
  b=(R/p).read_bytes();pins[p]=sha(b);return b.decode()
 def emit(name,p,ms,head,tail='\n}\n'):
  txt=file(p);(out/name).write_text(head+'\n'+'\n'.join(e(txt,m)for m in ms)+tail)
 dep='consensus/src/pipeline/deps_manager.rs';emit('dep_selected.rs',dep,['pub fn try_begin('],'impl Dependencies{')
 status=file('consensus/core/src/blockstatus.rs');(out/'status_selected.rs').write_text('#[derive(Clone,Copy,Debug,Eq,PartialEq)]\n'+e(status,'pub enum BlockStatus {')+'\nimpl BlockStatus{\n'+e(status,'pub fn has_block_body(')+'\n}\n')
 pro='consensus/src/pipeline/body_processor/';emit('processor_selected.rs',pro+'processor.rs',['fn process_body(','fn validate_body('],'impl BlockBodyProcessor{')
 emit('isolation_selected.rs',pro+'body_validation_in_isolation.rs',['pub fn validate_body_in_isolation(','fn check_has_transactions(','fn check_hash_merkle_root(','fn check_only_one_coinbase(','fn check_transactions_in_isolation(','fn check_block_mass(','fn check_block_double_spends(','fn check_no_chained_transactions(','fn check_duplicate_transactions('],'impl BlockBodyProcessor{')
 emit('context_selected.rs',pro+'body_validation_in_context.rs',['pub fn validate_body_in_context(','pub fn validate_trusted_body_in_context(','fn check_block_transactions_in_context(','fn check_parent_bodies_exist(','fn check_coinbase_blue_score_and_subsidy('],'impl BlockBodyProcessor{')
 lock=file('consensus/src/processes/transaction_validator/tx_validation_in_header_context.rs');constants=file('consensus/core/src/constants.rs');line=next(x for x in constants.splitlines()if 'pub const LOCK_TIME_THRESHOLD:' in x)
 # Original lock-time method body unchanged; trace invocation at wrapper.
 # validate_tx_in_header_context itself is included exactly; adapter records
 # count by original get_lock_time_type calls (source-only trace injection).
 a='\n'.join(e(lock,m)for m in ('pub(crate) fn validate_tx_in_header_context(','pub(crate) fn get_lock_time_type(','fn check_tx_is_finalized('))
 # Record calls in original wrapper without changing rule body: use a
 # separately named original implementation + adapter invocation.
 a=a.replace('pub(crate) fn validate_tx_in_header_context(','fn original_validate_tx_in_header_context(',1)
 (out/'lock_selected.rs').write_text(line+'\n'+e(lock,'pub(crate) enum LockTimeType')+'\n'+e(lock,'pub(crate) enum LockTimeArg')+'\nimpl TransactionValidator{\n'+a+'\nfn validate_tx_in_header_context(&self,tx:&Transaction,arg:LockTimeArg)->TxResult<()>{TX_CONTEXT.set(TX_CONTEXT.get()+1);self.original_validate_tx_in_header_context(tx,arg)}\n}\n')
 co=file('consensus/src/processes/coinbase.rs');consts=co[co.index('const LENGTH_OF_BLUE_SCORE'):co.index('#[derive(Clone)]')];table=co[co.index('const SUBSIDY_BY_MONTH_TABLE:'):];table=table[:table.index('];')+2]
 (out/'coinbase_selected.rs').write_text(consts+'\n'+table+'\n#[derive(Clone)]\n'+e(co,'pub struct CoinbaseManager {')+'\n'+e(co,"struct PayloadParser<'a> {")+'\n'+e(co,"impl<'a> PayloadParser<'a> {")+'\nimpl CoinbaseManager{\n'+ '\n'.join(e(co,m)for m in ('pub fn new(','pub fn deserialize_coinbase_payload','pub fn calc_block_subsidy(','fn subsidy_month('))+'\n}\n')
 (out/'reference.rs').write_text((H/'reference.rs').read_text());subprocess.run([str(rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(out/'reference.rs'),'-o',str(out/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(out/'reference'),str(inp/'reference.txt'),str(out/'out.bin')];subprocess.run(cmd,check=True);b=(out/'out.bin').read_bytes();subprocess.run(cmd,check=True);assert b==(out/'out.bin').read_bytes();assert b[:8]==b'KBCBRF01';n=int.from_bytes(b[8:16],'little');a=[int.from_bytes(b[j:j+8],'little')for j in range(16,len(b),8)];keys=['case','row','mode','gate','merkle_called','missing_count','coinbase_called','locks_checked','would_invalid','would_commit','would_forward','compute','transient','storage'];assert n==14 and len(a)==n*len(keys);cases=[dict(zip(keys,a[i:i+len(keys)]))for i in range(0,len(a),len(keys))]
 f=json.load(open(H/'FIXTURES.json'));assert sha((inp/'reference.txt').read_bytes())==f['original_reference_input_sha256'];assert [x['gate']for x in cases]==[x['mode']for x in f['body_cases']]
 r=dict(scope='Exact original dependency try_begin, body processor process_body/validate_body, full body isolation and contextual ordering, original coinbase deserialize/subsidy and locktime methods. Read-only semantic adapters for original transaction isolation/noncontextual mass and independently measured fixed body root; actual native Blood verifies crypto, mass and rooted narrow state separately. No actual persisted status or original full DB/virtual commit.',source_pins=pins,staged={p.name:sha(p.read_bytes())for p in sorted(out.glob('*.rs'))},output_sha256=sha(b),repeat_exact=True,private_pid_net=True,cases=cases);s=json.dumps(r,indent=2,sort_keys=True)+'\n';p=H/'RUST-REFERENCE.json';p.write_text(s)if write else None
 if not write:assert s==p.read_text()
 print('reference gates',[(x['row'],x['gate'],x['would_invalid'],x['would_commit'],x['would_forward'])for x in cases],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();main(a.input,a.out,a.rustc,a.write)
