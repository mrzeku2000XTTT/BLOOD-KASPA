from pathlib import Path
import hashlib,subprocess,json,re,ast,tempfile,argparse,random,importlib.util
D=Path(__file__).resolve().parent;B=D.parent/'next-tn10-orphan-tx-dependency-review'
G='2607c4629fe3eddad4e957247c6955358fc96e04'
sha=lambda x:hashlib.sha256(x).hexdigest()
PIN={
'mining/src/manager.rs':'c784b12d49a362feee87b237fc53fdd9c58fe4f24ea243ad95fb65a513bf26cc',
'mining/src/mempool/replace_by_fee.rs':'8891f13fd76362fdac6fb45b20dc465b9d7f82f3cda0908d370e66c93a41974e',
'mining/src/mempool/validate_and_insert_transaction.rs':'a7b8a207f65dd2fd87b8c40e5ad2d2106f212ea39d74adc3989a640338638610',
'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
'consensus/core/src/api/args.rs':'bd873bb31279e13ccb392af731eaf9e663bb7e5286863bff9d6ae5fe51a42b3b',
'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695'}
def method(s,start):
 a=s.index(start);b=s.index('{',a);i=b+1;depth=1
 while depth:
  depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
def main(a):
 src={k:subprocess.check_output(['git','-C',str(a.reference),'show',G+':'+k])for k in PIN}
 assert {k:sha(v)for k,v in src.items()}==PIN
 manager=src['mining/src/manager.rs'].decode();rbf=src['mining/src/mempool/replace_by_fee.rs'].decode();post=src['mining/src/mempool/validate_and_insert_transaction.rs'].decode();mass=src['consensus/core/src/mass/mod.rs'].decode();arg=src['consensus/core/src/api/args.rs'].decode();txsrc=src['consensus/core/src/tx.rs'].decode()
 params=src['consensus/core/src/config/params.rs'].decode()
 assert 'block_mass_limits: BlockMassLimits { compute: 500_000, storage: 500_000, transient: 1_000_000 }' in params[params.index('pub const TESTNET_PARAMS:'):]
 order=['TransactionValidationBatchArgs::new()','incoming_transactions.into_iter().map(|x| (x.mtx, x.priority)).unzip()','next_transaction_chunk_upper_bound','validate_mempool_transactions_in_parallel','zip(priorities)','zip(validation_results)','Orphan::Forbidden','accepted: Some(accepted_transaction)','get_unorphaned_transactions_after_accepted_transaction']
 body=method(manager,'fn validate_and_insert_unorphaned_transactions(')
 assert [body.index(x)for x in order]==sorted(body.index(x)for x in order)
 post_order=['validate_transaction_unacceptance(transaction_id)','validate_transaction_not_duplicate(transaction_id)','match validation_result','Orphan::Forbidden','validate_transaction_limits_in_context','validate_transaction_std_in_context','execute_replace_by_fee','limit_transaction_count','add_transaction']
 postbody=method(post,'pub(crate) fn post_validate_and_insert_transaction(')
 assert [postbody.index(x)for x in post_order]==sorted(postbody.index(x)for x in post_order)
 rs='''use std::{collections::HashMap,sync::Arc};
type TransactionId=u64;
#[derive(Clone,Copy)] struct MassCofactors{storage:f64,transient:f64,reference:u64}
#[derive(Clone,Copy)] struct NonContextualMasses{compute_mass:u64,transient_mass:u64}
impl NonContextualMasses{'''+method(mass,'pub fn normalized_max(&self, cofactors: &MassCofactors)')+method(mass,'pub fn normalized_transient(&self, cofactors: &MassCofactors)')+'''}
struct ContextualMasses{storage_mass:u64} impl ContextualMasses{fn new(storage_mass:u64)->Self{Self{storage_mass}}}
struct Mass{non_contextual:NonContextualMasses,contextual:ContextualMasses}
impl Mass{fn new(non_contextual:NonContextualMasses,contextual:ContextualMasses)->Self{Self{non_contextual,contextual}}'''+method(mass[mass.index('impl Mass {'):],'pub fn normalized_max(&self, cofactors: &MassCofactors)')+'''}
#[derive(Clone)] struct Transaction{id:u64,storage:u64} impl Transaction{fn storage_mass(&self)->u64{self.storage}}
#[derive(Clone)] struct MutableTransaction{tx:Arc<Transaction>,calculated_fee:Option<u64>,calculated_non_contextual_masses:Option<NonContextualMasses>}
impl MutableTransaction{fn id(&self)->u64{self.tx.id}'''+method(txsrc,'pub fn calculated_feerate(&self, cofactors: &MassCofactors)')+'''}
struct Config{mempool_mass_cofactors:MassCofactors}
struct Manager{config:Config}
impl Manager{'''+method(manager,'fn next_transaction_chunk_upper_bound(')+'''}
#[derive(Clone,Copy,Debug)] enum RbfPolicy{Forbidden,Allowed,Mandatory}
#[derive(Debug)] enum RuleError{RejectRbfNoDoubleSpend,RejectRbfTooManyDoubleSpendingTransactions,DoubleSpend}
type RuleResult<T>=Result<T,RuleError>;
#[derive(Clone)] struct DoubleSpend{owner_id:u64}
impl From<&DoubleSpend> for RuleError{fn from(_: &DoubleSpend)->Self{Self::DoubleSpend}}
struct MempoolTransaction{mtx:MutableTransaction}
enum TxRemovalReason{ReplacedByFee}
struct Pool{rows:HashMap<u64,MempoolTransaction>,conflicts:Vec<DoubleSpend>}
impl Pool{
 fn check_double_spends(&self,_:&MutableTransaction)->RuleResult<()>{if self.conflicts.is_empty(){Ok(())}else{Err(RuleError::DoubleSpend)}}
 fn get_double_spend_transaction_ids(&self,_:&MutableTransaction)->Vec<DoubleSpend>{self.conflicts.clone()}
 fn get_double_spend_owner(&self,d:&DoubleSpend)->RuleResult<&MempoolTransaction>{self.rows.get(&d.owner_id).ok_or(RuleError::DoubleSpend)}
}
struct Mempool{transaction_pool:Pool,config:Config,removed:Vec<u64>}
impl Mempool{
 fn remove_transaction(&mut self,h:&u64,_:bool,_:TxRemovalReason,_:&str)->RuleResult<()>{self.removed.push(*h);self.transaction_pool.rows.remove(h);Ok(())}
'''+''.join(method(rbf,n)for n in ['pub(super) fn validate_replace_by_fee_policy_constraints(','pub(super) fn execute_replace_by_fee(','fn validate_double_spending_transaction'])+'''}
'''+arg.replace('use crate::HashMap;','').replace('use crate::tx::TransactionId;','').split('#[cfg(all(test')[0]+'''
fn cof()->MassCofactors{MassCofactors{storage:1.0,transient:0.5,reference:500000}}
fn txn(id:u64,fee:Option<u64>,mass:Option<u64>)->MutableTransaction{MutableTransaction{tx:Arc::new(Transaction{id,storage:0}),calculated_fee:fee,calculated_non_contextual_masses:mass.map(|compute_mass|NonContextualMasses{compute_mass,transient_mass:0})}}
fn boundaries(m:&[u64])->Vec<usize>{
 let man=Manager{config:Config{mempool_mass_cofactors:cof()}};
 let rows=m.iter().map(|x|txn(0,None,Some(*x))).collect::<Vec<_>>();
 let mut at=0;let mut out=vec![];
 while let Some(n)=man.next_transaction_chunk_upper_bound(&rows,at){assert!(n>at);out.push(n);at=n}
 out
}
fn rbf(incoming:Option<(u64,u64)>,owners:&[Option<(u64,u64)>],policy:RbfPolicy)->(bool,bool,usize){
 let p=Pool{rows:owners.iter().enumerate().map(|(i,r)|(i as u64,MempoolTransaction{mtx:txn(i as u64,r.map(|x|x.0),r.map(|x|x.1))})).collect(),conflicts:(0..owners.len()).map(|i|DoubleSpend{owner_id:i as u64}).collect()};
 let mut m=Mempool{transaction_pool:p,config:Config{mempool_mass_cofactors:cof()},removed:vec![]};
 let in_tx=txn(99,incoming.map(|x|x.0),incoming.map(|x|x.1));
 let policy_ok=m.validate_replace_by_fee_policy_constraints(&in_tx,policy).is_ok();
 let ok=m.execute_replace_by_fee(&in_tx,policy).is_ok();
 (policy_ok,ok,m.removed.len())
}
fn main(){
'''
 rnd=random.Random(7710);masscases=[[],[1],[500000],[500001,1],[250000,250000],[499999,1,2],[1,499999,1],[0,0],[2**64-1,1],[100000]*5+[55],[499999,2,499998,2]]
 masscases+=[[rnd.randrange(0,500100)for _ in range(rnd.randrange(2,12))]for _ in range(18)]
 norm=[(0,0),(1,1),(0,3),(9,17),(499999,1000000),(0,2**53+1),(0,2**53+3),(0,2**64-1),(2**64-1,2**64-1)]
 ratecases=[((3,1),[(2,1)],False),((2,1),[(2,1)],False),((1,2),[(1,1)],False),((3,1),[(1,1),(2,1)],False),((3,1),[(1,1),(3,1)],False),((3,1),[(1,1),None],False),(None,[(1,1)],False),((2**53+1,1),[(2**53,1)],False),((2**53+2,1),[(2**53,1)],False),((9,1),[(1,1)],True),(None,[],True),(None,[],False),((0,2),[(0,1)],False),((2**64-1,2**64-1),[(1,1)],False)]
 def opt(v):return 'None'if v is None else f'Some(({v[0]}u64,{v[1]}u64))'
 for i,case in enumerate(masscases):rs+=f'println!("M{i}:{{:?}}",boundaries(&{case}));\n'
 for i,(c,t)in enumerate(norm):rs+=f'println!("N{i}:{{}}",(NonContextualMasses{{compute_mass:{c},transient_mass:{t}}}).normalized_max(&cof()));\n'
 for i,(r,owners,forbid)in enumerate(ratecases):
  rs+=f'println!("R{i}:{{:?}}",rbf({opt(r)},&[{",".join(map(opt,owners))}],RbfPolicy::{"Forbidden"if forbid else"Allowed"}));\n'
 rs+='let args=TransactionValidationBatchArgs::new();println!("ARGS:{}",args.get(&42).feerate_threshold.is_none()&&args.get(&99).feerate_threshold.is_none());}\n'
 with tempfile.TemporaryDirectory(prefix='mempool-reval-oracle-')as d:
  t=Path(d);(t/'oracle.rs').write_text(rs.replace('pub(super) fn','pub fn'))
  subprocess.run([str(a.rustc),'--edition=2021','-Awarnings',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
  oracle=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
 result=dict(l.split(':',1)for l in oracle)
 assert result['ARGS']=='true'
 mb=[ast.literal_eval(result[f'M{i}'])for i in range(len(masscases))]
 nr=[int(result[f'N{i}'])for i in range(len(norm))]
 rr=[ast.literal_eval(result[f'R{i}'].replace('true','True').replace('false','False'))for i in range(len(ratecases))]
 for n,(r,owners,forbid)in enumerate(ratecases):
  policy_ok,ok,removed=rr[n];assert policy_ok==(not forbid or not owners)
  assert removed==(len(owners)if ok else 0)
 # Reuse exact prior historical/protoc receipt bytes, independently verify hashes.
 prev=(B/'VECTORS.json').read_bytes();assert sha(prev)=='579be2b30853c4f6011d50ac448b2085e9325655c68c03fc52736ec6b0f5a477'
 old=json.loads(prev);v={}
 for line in (B/'vectors.blood').read_text().splitlines():
  m=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',line)
  if m:
   k=m[1];raw=bytes(ast.literal_eval(m[2]));assert sha(raw)==old['vectors'][k]['sha256'];v[k]=raw
 need=['cap_pin','cap_locator','cap_done','cap_block','cap_body']+[prefix+k for k in ['x','y','z','w','u']for prefix in ['','full_','canonical_','inv_','req_','tx_']]
 V={k:v[k]for k in need}
 p=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(p.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 spec=importlib.util.spec_from_file_location('independent_body_oracle',p);b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
 z=b.parse_tx(V['canonical_z']);parents=[b.parse_tx(V['canonical_'+k])for k in ['x','y']]
 assert b.txid(z)==V['z']and b.b2(V['canonical_z'],b'TransactionHash')==V['full_z']
 size=94+sum(52+len(x[2])for x in z[1])+sum(18+len(o[2])for o in z[2])+len(z[6])
 compute=size+10*sum(2+len(o[2])for o in z[2])+1000*sum(i[4]for i in z[1])
 transient=size*4;nm=max(compute,(transient+1)//2)
 fee=sum(t[2][0][0]for t in parents)-sum(o[0]for o in z[2]);assert fee==317600
 def li(x):return str(x).lower().replace(' ','')
 def rf(x):return '.None' if x is None else f'.Some(Rate{{fee:{x[0]},mass:{x[1]}}})'
 text='// Genuine previously verified historical protocol vectors; synthetic reported RBF rates only.\nnamespace kaspa.mempoolrevalidation\n'
 text+=''.join(f'priv fn v_{k}()->Vec<u8>{{{list(v)}}}\n'for k,v in V.items())
 text+='priv fn v_mass_cases()->Vec<Vec<u64>>{'+li(masscases)+'}\npriv fn v_expected_bounds()->Vec<Vec<u64>>{'+li(mb)+'}\n'
 text+='priv fn v_norm_cases()->Vec<Vec<u64>>{'+li([[c,t,nr[i]]for i,(c,t)in enumerate(norm)])+'}\n'
 text+='priv struct RateFixture{pub incoming:Option<Rate>,pub owners:Vec<Option<Rate>>,pub forbidden:bool,pub passed:bool,pub removed:u64}\n'
 text+='priv fn v_rate_fixtures()->Vec<RateFixture>{['+','.join('RateFixture{incoming:'+rf(r)+',owners:['+','.join(map(rf,owners))+'],forbidden:'+li(f)+',passed:'+li(rr[i][1])+',removed:'+str(rr[i][2])+'}'for i,(r,owners,f)in enumerate(ratecases))+']}\n'
 text+='priv fn v_expected_z()->Vec<u64>{'+li([size,compute,transient,nm,z[7],fee,max(nm,z[7])])+'}\n'
 ledger={'scope':'Actual archived signed x/y/z dependency and pinned prior relay bytes; exact Rust mass chunk/rounding, RBF constraints and all-check-before-removal; rates/conflict ownership synthetic reported only. No mempool/current authority.', 'upstream':G,'source_sha256':PIN,'previous_vectors_sha256':sha(prev),'archive_body_sha256':old['archive_body_sha256'],'post_order':post_order,'manager_order':order,'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_oracle_sha256':sha(rs.encode()),'compiled_rust_oracle_sha256':sha(rs.replace('pub(super) fn','pub fn').encode()),'rust_oracle_output':oracle,'mass_cases':masscases,'normalized_cases':norm,'rbf_cases':ratecases,'actual_z':{'id':V['z'].hex(),'full_hash':V['full_z'].hex(),'size':size,'compute':compute,'transient':transient,'normalized':nm,'declared_storage':z[7],'provisional_fee':fee},'vectors':{k:{'bytes':len(v),'sha256':sha(v)}for k,v in V.items()}}
 for n,txt in [('vectors.blood',text),('VECTORS.json',json.dumps(ledger,indent=2)+'\n')]:
  if a.write:(D/n).write_text(txt)
  else:assert (D/n).read_text()==txt,n
 print('Verified',len(masscases),'Rust chunk groups,',len(norm),'f64 normalized pairs,',len(ratecases),'RBF all-check-before-removal cases, empty args; exact historical z mass/fee',ledger['actual_z'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('--rustc',type=Path,required=True);p.add_argument('--write',action='store_true');main(p.parse_args())
