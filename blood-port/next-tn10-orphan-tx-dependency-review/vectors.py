"""Compile exact upstream output-index orphan notification on genuine archive dependencies."""
import argparse,ast,hashlib,importlib.util,json,os,pathlib,re,shutil,subprocess,sys,tempfile
D=pathlib.Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--port-root',type=pathlib.Path,required=True);p.add_argument('--upstream',type=pathlib.Path,required=True);p.add_argument('--rustc',type=pathlib.Path,required=True);p.add_argument('--verify',action='store_true');a=p.parse_args()
os.environ['BLOOD_RESTORED_PORT_ROOT']=str(a.port_root);sys.dont_write_bytecode=True
O=D.parent/'next-tn10-postbody-regression/body_oracle.py';assert sha(O.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
s=importlib.util.spec_from_file_location('orphan_content_oracle',O);b=importlib.util.module_from_spec(s);s.loader.exec_module(b);h=b.h
_,archive,meta=b.sources();v={};txs={};info={}
chosen={'x':(21,2),'y':(21,1),'z':(37,1),'w':(62,2),'u':(62,1)}
for name,(row,ordinal) in chosen.items():
 r=archive[row];raw=bytes.fromhex(r['preimages'][ordinal]);t=b.parse_tx(raw);id=b.txid(t);full=b.b2(raw,b'TransactionHash')
 assert id.hex()==r['transaction_ids'][ordinal]and full.hex()==r['full_hashes'][ordinal]
 assert t[0]==0 and t[4]==bytes(20) and t[1] and all(x[2] for x in t[1])
 v[name]=id;v['full_'+name]=full;v['canonical_'+name]=raw;txs[name]=t
 info[name]={'row':row,'ordinal':ordinal,'id':id.hex(),'full_hash':full.hex(),'inputs':len(t[1]),'outputs':len(t[2])}
assert [(i[0],i[1])for i in txs['z'][1]]==[(v['x'],0),(v['y'],0)] and len(txs['w'][1])==88 and txs['w'][1][0][:2]==(v['z'],1)
T=D.parent/'next-tn10-tx-relay-progression';assert sha((T/'VECTORS.json').read_bytes())=='4ed976cea234270c146c344f0e2eab72382b313028e16a731fa4332b6184dce3'
m=json.loads((T/'VECTORS.json').read_text())
for l in (T/'vectors.blood').read_text().splitlines():
 z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',l)
 if z and z.group(1) in ['cap_pin','cap_locator','cap_done','cap_block','cap_body']:
  raw=bytes(ast.literal_eval(z.group(2)));assert sha(raw)==m['vectors'][z.group(1)]['sha256'];v[z.group(1)]=raw
G='2607c4629fe3eddad4e957247c6955358fc96e04';pins={}
def src(k):
 raw=subprocess.check_output(['git','-C',str(a.upstream),'show',G+':'+k]);pins[k]=sha(raw);return raw
def method(s,k):
 lo=s.index(k);start=s.index('{',lo);i=start+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[lo:i]
flow=src('mining/src/mempool/validate_and_insert_transaction.rs').decode();src('mining/src/mempool/model/orphan_pool.rs')
src('mining/src/mempool/populate_entries_and_try_validate.rs');src('mining/src/manager.rs')
txsrc=src('consensus/core/src/tx.rs').decode();const=src('consensus/core/src/constants.rs').decode()
exact=method(flow,'pub(crate) fn get_unorphaned_transactions_after_accepted_transaction(')
rbf=method(flow,'pub(crate) fn get_orphan_transaction_rbf_policy(')
unorphan=method(flow,'fn unorphan_transaction(')
assert 'remove_orphan(transaction_id, false' in unorphan and 'validate_transaction_unacceptance' in unorphan and 'validate_replace_by_fee_policy_constraints' in unorphan
verifiable=method(txsrc,'pub fn is_verifiable(&self)')
marker=re.search(r'pub const UNACCEPTED_DAA_SCORE: u64 = u64::MAX;',const).group(0)
# Typed local stubs preserve exact method bodies, with fixture rows and
# no consensus validation authority or network. Unorphan stub returns
# removed candidate for revalidation, not an accepted transaction.
rs='''use std::sync::Arc;
type TransactionId=[u8;32];
#[derive(Clone,Copy,Eq,PartialEq)] struct TransactionOutpoint{transaction_id:TransactionId,index:u32}
impl TransactionOutpoint{fn new(transaction_id:TransactionId,index:u32)->Self{Self{transaction_id,index}}}
#[derive(Clone)] struct Input{previous_outpoint:TransactionOutpoint}
#[derive(Clone)] struct ScriptPublicKey{version:u16,script:Vec<u8>}
#[derive(Clone,Copy)] struct Covenant{covenant_id:TransactionId}
#[derive(Clone)] struct Output{value:u64,script_public_key:ScriptPublicKey,covenant:Option<Covenant>}
#[derive(Clone)] struct Transaction{id:TransactionId,inputs:Vec<Input>,outputs:Vec<Output>}
impl Transaction{fn id(&self)->TransactionId{self.id}}
#[derive(Clone)] struct UtxoEntry{value:u64,script:ScriptPublicKey,daa:u64,coinbase:bool,covenant:Option<TransactionId>}
impl UtxoEntry{fn new(value:u64,script:ScriptPublicKey,daa:u64,coinbase:bool,covenant:Option<TransactionId>)->Self{Self{value,script,daa,coinbase,covenant}}}
#[derive(Clone)] struct MutableTransaction{tx:Arc<Transaction>,entries:Vec<Option<UtxoEntry>>}
impl MutableTransaction{'''+verifiable+'''}
#[derive(Clone)] struct MempoolTransaction{mtx:MutableTransaction}impl MempoolTransaction{fn id(&self)->TransactionId{self.mtx.tx.id()}}
struct OrphanPool{rows:Vec<MempoolTransaction>}
impl OrphanPool{fn outpoint_orphan_mut(&mut self,p:&TransactionOutpoint)->Option<&mut MempoolTransaction>{self.rows.iter_mut().find(|x|x.mtx.tx.inputs.iter().any(|i|i.previous_outpoint==*p))}}
enum RuleError{RejectAlreadyAccepted(TransactionId),Other}
#[derive(Debug,PartialEq)] enum Priority{High,Low}
#[derive(Debug,PartialEq)] enum RbfPolicy{Forbidden,Allowed}
macro_rules! debug {($($t:tt)*)=>{{}};} macro_rules! info {($($t:tt)*)=>{{}};}
'''+marker+'''
struct Mempool{orphan_pool:OrphanPool}
impl Mempool{
 fn unorphan_transaction(&mut self,id:&TransactionId)->Result<MempoolTransaction,RuleError>{
  match self.orphan_pool.rows.iter().position(|x|x.id()==*id){Some(i)=>Ok(self.orphan_pool.rows.remove(i)),None=>Err(RuleError::Other)}
 }
'''+exact+rbf+'''
}
fn hex(xs:&[u8])->String{xs.iter().map(|x|format!("{:02x}",x)).collect()}
fn show_entries(xs:&[Option<UtxoEntry>])->String{xs.iter().enumerate().filter_map(|(i,x)|x.as_ref().map(|e|format!("{}:{}:{}:{}:{}:{}:{}",i,e.value,e.script.version,hex(&e.script.script),e.daa,e.coinbase,e.covenant.is_some()))).collect::<Vec<_>>().join(",")}
fn show(mp:&mut Mempool,t:&Transaction){
 let out=mp.get_unorphaned_transactions_after_accepted_transaction(t);
 let ready=out.iter().map(|x|format!("{}[{}]",hex(&x.id()),show_entries(&x.mtx.entries))).collect::<Vec<_>>().join(";");
 let pool=mp.orphan_pool.rows.iter().map(|x|format!("{}[{}]",hex(&x.id()),show_entries(&x.mtx.entries))).collect::<Vec<_>>().join(";");
 println!("{}|{}",ready,pool);
}
fn candidate(t:&Transaction)->MempoolTransaction{MempoolTransaction{mtx:MutableTransaction{tx:Arc::new(t.clone()),entries:vec![None;t.inputs.len()]}}}
fn main(){
'''
def lit(x):return '['+','.join(map(str,x))+']'
for name,t in txs.items():
 ins=','.join(f'Input{{previous_outpoint:TransactionOutpoint::new({lit(x[0])},{x[1]})}}'for x in t[1])
 outs=','.join(f'Output{{value:{x[0]}u64,script_public_key:ScriptPublicKey{{version:{x[1]},script:vec!{lit(x[2])}}},covenant:None}}'for x in t[2])
 rs+=f'let {name}=Transaction{{id:{lit(v[name])},inputs:vec![{ins}],outputs:vec![{outs}]}};\n'
rs+='''let mut mp=Mempool{orphan_pool:OrphanPool{rows:vec![candidate(&z),candidate(&w)]}};
 show(&mut mp,&x);show(&mut mp,&y);show(&mut mp,&x);show(&mut mp,&z);show(&mut mp,&u);
 let mut mp=Mempool{orphan_pool:OrphanPool{rows:vec![candidate(&z),candidate(&w)]}};
 show(&mut mp,&y);show(&mut mp,&x);
 println!("{:?}|{:?}",Mempool::get_orphan_transaction_rbf_policy(Priority::Low),Mempool::get_orphan_transaction_rbf_policy(Priority::High));
}
'''
protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
with tempfile.TemporaryDirectory(prefix='orphan-tx-oracle-') as td:
 t=pathlib.Path(td);(t/'oracle.rs').write_text(rs)
 subprocess.run([str(a.rustc),'--edition=2021',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
 result=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
 def entry(j,name,oi):
  value,sv,script=txs[name][2][oi];return f'{j}:{value}:{sv}:{script.hex()}:{2**64-1}:false:false'
 z=v['z'].hex();w=v['w'].hex();xe=entry(0,'x',0);ye=entry(1,'y',0);ze=entry(0,'z',1)
 expect=[f'|{z}[{xe}];{w}[]',f'{z}[{xe},{ye}]|{w}[]',f'|{w}[]',f'|{w}[{ze}]',f'|{w}[{ze}]',f'|{z}[{ye}];{w}[]',f'{z}[{xe},{ye}]|{w}[]','Allowed|Forbidden']
 assert result==expect,(result,expect)
 for k in ['messages.proto','p2p.proto']:(t/k).write_bytes(src('protocol/p2p/proto/'+k))
 def env(n,txt):return subprocess.check_output([protoc,'-I'+str(t),'--encode=protowire.KaspadMessage','messages.proto'],input=f'{n} {{ {txt} }}'.encode())
 for name,tv in txs.items():
  v['inv_'+name]=env('invTransactions',h.htext('ids',v[name]))
  v['req_'+name]=env('requestTransactions',h.htext('ids',v[name]))
  v['tx_'+name]=env('transaction',b.txtext(tv))
  for i,o in enumerate(tv[2]):v[f'out_{name}{i}_script']=o[2]
out='namespace kaspa.orphantxreview\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}'for k,x in v.items())+'\n'
doc={'scope':'Five genuine historical signed ordinary v0 transactions including exact two-parent and 88-input descendant dependencies; original protobuf reconstructed relay vectors, exact extracted Rust orphan-output notification and RBF policy, stateless typed fixtures no actual admission.','upstream':G,'source_sha256':pins,'archive_body_sha256':meta['sha256'],'transactions':info,'rustc':subprocess.check_output([str(a.rustc),'--version'],text=True).strip(),'rust_oracle_sha256':sha(rs.encode()),'reference_events':result,'vectors':{k:{'sha256':sha(x),'bytes':len(x)}for k,x in v.items()}}
if a.verify:
 assert (D/'vectors.blood').read_text()==out and json.loads((D/'VECTORS.json').read_text())==doc
else:
 (D/'vectors.blood').write_text(out);(D/'VECTORS.json').write_text(json.dumps(doc,indent=2)+'\n')
print(len(result),'exact compiled Rust dependency/scheduling events;',len(v),'canonical/protoc vectors')
