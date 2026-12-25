#!/usr/bin/env python3
"""Source-pinned stable v1 ordinary user-lane continuation content review."""
import argparse,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--native',action='store_true');a=p.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;H=lambda b:hashlib.sha256(b).hexdigest();arr=lambda x:'['+','.join(map(str,x))+']';gid=lambda n:n.to_bytes(8,'little')+bytes(24)
def pin(p,h):b=p.read_bytes();assert H(b)==h,(p,H(b));return b
def source(rel,h):
 f=a.upstream/rel;b=pin(f,h);assert subprocess.check_output(['git','-C',str(a.upstream),'show','2607c4629fe3eddad4e957247c6955358fc96e04:'+rel])==b;return b.decode()
def frozen_prefix(rel,h,stop):
 f=B/rel;s=pin(f,h).decode();z={'__file__':str(f),'__name__':'source_reference_harness'}
 exec(compile(s[:s.index(stop)],str(f),'exec'),z);return z
z=frozen_prefix('next-tn10-covenant-script-context/verify.py','248563828e438716fd8b17bfda953ad9f8a2362f41d6d62a125ed9727dc25304','def gid(n)')
meth=z['meth'];br=z['br'];op=z['op'];rust=z['rust'];rust=rust[:rust.index('fn main(){for l')]
# Remove the no-longer-used legacy fixture constructor (the actual context
# methods stay unchanged).
start=rust.index('fn tx(groups:');end=br(rust,start);rust=rust[:start]+rust[end:]
def r(a,b):
 global rust
 assert rust.count(a)==1,(a,rust.count(a));rust=rust.replace(a,b,1)
iso=source('consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs','820cc3ae6e3f7343154b21c455f21f22fecc3e0ab3324ab00e05abc741b8c847')
utxo=source('consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs','8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786')
txsrc=source('consensus/core/src/tx.rs','23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695')
units=source('consensus/core/src/mass/units.rs','5880e8edea9d193989cad7bb6d1497f05f504b8748713b2aefb78fc327e31098')
assert 'let script_units_limit = input.compute_commit.allowed_script_units();' in utxo and 'let ctx = EngineCtx::new(&self.sig_cache).with_covenants_ctx(&covenants_ctx)' in utxo
r('struct Compute{','#[derive(Clone,Copy)]struct Compute{')
r('struct Transaction{version:u16,inputs:Vec<Input>,outputs:Vec<Output>,entries:Vec<Entry>}', 'struct Transaction{version:u16,inputs:Vec<Input>,outputs:Vec<Output>,entries:Vec<Entry>,subnetwork_id:SubnetworkId,gas:u64,payload:Vec<u8>}impl Transaction{fn tx(&self)->&Self{self}}')
r('enum ScriptSource<\'a>{TxInput{tx:&\'a Transaction},Other}', 'enum ScriptSource<\'a>{TxInput{tx:&\'a Transaction,idx:usize},Other}')
r('CovenantsError),VerifyError,','CovenantsError),InvalidRange{start:usize,end:usize},ElementTooBig(usize,usize),OutOfBoundsSubstring(usize,usize,usize),VerifyError,')
r('Self::VerifyError=>"VerifyError",','Self::OutOfBoundsSubstring(..)=>"Substring",Self::InvalidRange{..}=>"Range",Self::VerifyError=>"VerifyError",')
r('enum TxRuleError{SigopCountInV1','enum TxRuleError{TxHasGas(&\'static str),SubnetworksDisabled(SubnetworkId),UnknownTxVersion(u16),SigopCountInV1')
# Exact pinned lane opcodes, alongside the earlier actual group/conditional bodies.
new=[]
for code,name in [(0xb6,'OpTxSubnetId'),(0xb7,'OpTxGas'),(0xb8,'OpTxPayloadSubstr'),(0xb9,'OpTxInputIndex'),(0xc4,'OpTxPayloadLen')]:
 q=op.index(f'opcode {name}<0x{code:02x}, 1>(self, vm)');new.append(f'{code}=>'+op[op.index('{',q):br(op,q)]+',')
r('_=>panic!()}}\nfn hex',''.join(new)+'_=>panic!()}}\nfn hex')
rust+='''\n#[derive(Clone,Copy,Debug)]struct SubnetworkId([u8;20]);impl SubnetworkId{fn as_bytes(&self)->&[u8]{&self.0}}
impl From<SubnetworkId> for Vec<u8>{fn from(s:SubnetworkId)->Self{s.0.to_vec()}}
struct NativeSubnetwork;impl NativeSubnetwork{const FIRST_BYTE:u8=0;}
struct CoinbaseSubnetwork;impl CoinbaseSubnetwork{const FIRST_BYTE:u8=1;}
const SUBNETWORK_NAMESPACE_LEN:usize=4;const SUBNETWORK_ZERO_TAIL_LEN:usize=16;const TX_VERSION_TOCCATA:u16=1;const MAX_SCRIPT_ELEMENT_SIZE:usize=1_000_000;
const ZEROES_19:&[u8;19]=&[0;19];\n'''+meth(iso,'check_gas')+'\n'+meth(iso,'check_transaction_subnetwork')+'\n'+meth(iso,'check_transaction_version')+'\n'+meth(op,'substring')+'\n'
rust+=''.join(x+'\n' for x in units.splitlines()if x.startswith('pub const ') and 'fn 'not in x)
rust+=meth(units,'free_script_units_per_input')+'\nimpl ScriptUnits{fn saturating_add(self,n:Self)->Self{Self(self.0.saturating_add(n.0))}}\n'
# Reference method body unchanged; scaffold conversion uses pinned unit constants.
rust+='impl From<Compute> for ScriptUnits{fn from(x:Compute)->Self{if let Some(v)=x.budget{Self(v as u64*SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT)}else{Self(x.sig.unwrap()as u64*SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT)}}}\nimpl Compute{'+meth(txsrc,'allowed_script_units')+'}\n'
rust+='''
fn main(){for l in io::stdin().lock().lines(){let l=l.unwrap();let p:Vec<_>=l.split_whitespace().collect();let version:u16=p[0].parse().unwrap();let subnet=SubnetworkId(unhex(p[1]).try_into().unwrap());let gas:u64=p[2].parse().unwrap();let payload=unhex(p[3]);
let scripts:Vec<_>=p[4].split(',').map(unhex).collect();let budgets:Vec<u16>=p[5].split(',').map(|x|x.parse().unwrap()).collect();let auths:Vec<u16>=p[6].split(',').map(|x|x.parse().unwrap()).collect();let n=scripts.len();let outs=[1000u64,2000u64];
let t=Transaction{version,subnetwork_id:subnet,gas,payload,inputs:(0..n).map(|i|Input{previous_outpoint:i,compute_commit:Compute{sig:if version==0{Some(0)}else{None},budget:if version==0{None}else{Some(budgets[i])}}}).collect(),outputs:auths.iter().map(|&i|Output{covenant:Some(CovenantBinding{covenant_id:id(42),authorizing_input:i})}).collect(),entries:(0..n).map(|_|Entry{covenant_id:Some(id(42))}).collect()};
let cm=calc_storage_mass(false,scripts.iter().map(|s|UtxoCell{amount:100000,plurality:utxo_plurality(&ScriptPublicKey(s.clone()),true)}),outs.into_iter().map(|amount|UtxoCell{amount,plurality:utxo_plurality(&ScriptPublicKey(vec![81]),true)}),1000000000000).unwrap();
let iso=check_gas(&t).and_then(|_|check_transaction_subnetwork(&t)).and_then(|_|check_transaction_version(&t)).and_then(|_|check_tx_version_specific_fields(&t));
if let Err(e)=iso {println!("{} Isolation {}",cm,match e{TxRuleError::TxHasGas(_)=>"Gas",TxRuleError::SubnetworksDisabled(_)=>"Subnet",TxRuleError::UnknownTxVersion(_)=>"Version",_=>"Commit"});continue}
let c=match CovenantsContext::from_tx(&t){Ok(c)=>c,Err(CovenantsError::AuthInputOutOfBounds(..))=>{println!("{} Auth",cm);continue},Err(e)=>panic!("{e:?}")};
let mut reports=vec![];for selected in 0..n{
let mut vm=Vm{script_source:ScriptSource::TxInput{tx:&t,idx:selected},dstack:Stack{inner:vec![],pushed:0},covenants_ctx:CovenantsContext::from_tx(&t).unwrap(),cond_stack:vec![]};
let limit=t.inputs[selected].compute_commit.allowed_script_units().0;let mut m=RuntimeResourceMeter{script_units_limit:ScriptUnits(limit),remaining_script_units:ScriptUnits(limit)};
let surcharge=scripts[selected].len().saturating_sub(35)as u64*100;
let result=m.consume_script_units(ScriptUnits(surcharge)).and_then(|_|run_script(&mut vm,&scripts[selected],&mut m)).and_then(|_|vm.check_error_condition(true));
reports.push(match result{Ok(())=>format!("OK:{}:{}",limit-m.remaining_script_units.0,limit),Err(TxScriptError::ExceededCommittedScriptUnits{used,limit})=>format!("Budget:{}:{}",used,limit),Err(e)=>e.name().into()});}
println!("{} {}",cm,reports.join(","));}}
'''
# Independent compilation of actual consensus Schnorr/ECDSA hash methods,
# reused from the prior exact pinned harness but now with v1 lane fields and
# continuation output markers. OpenSSL is oracle-only public cryptography.
q=frozen_prefix('next-tn10-covenant-sighash-context/verify.py','6aa72f6ae762d44fcd64864cf875d321362032de927d99db44c1ed235c5f95ef','# Exact original signed noncovenant')
digest=q['rust'];digest=digest[:digest.index('fn main(){for l')]
digest+='''
fn main(){for l in io::stdin().lock().lines(){let l=l.unwrap();let p:Vec<_>=l.split_whitespace().collect();assert_eq!(p[0],"1");let scripts:Vec<_>=p[4].split(',').map(unhex).collect();let auths:Vec<u16>=p[6].split(',').map(|x|x.parse().unwrap()).collect();let index:usize=p[7].parse().unwrap();let f:u8=p[8].parse().unwrap();
let t=Populated{t:Transaction{version:1,subnetwork_id:SubnetworkId(unhex(p[1]).try_into().unwrap()),gas:p[2].parse().unwrap(),payload:unhex(p[3]),lock_time:0,inputs:(0..scripts.len()).map(|i|TransactionInput{previous_outpoint:TransactionOutpoint{transaction_id:Hash([(i+1)as u8;32]),index:0},sequence:0,compute_commit:ComputeCommit{sigops:None}}).collect(),outputs:[1000,2000].into_iter().zip(auths).map(|(value,authorizing_input)|TransactionOutput{value,script_public_key:ScriptPublicKey{version:0,script:vec![81]},covenant:Some(Covenant{authorizing_input,covenant_id:Hash(core::array::from_fn(|i|if i==0{42}else{0}))})}).collect()},e:scripts.into_iter().map(|script|Entry{amount:100000,script_public_key:ScriptPublicKey{version:0,script},covenant_id:None}).collect()};
let mode=SigHashType::from_u8(f).unwrap();println!("{} {}",hex(&calc_schnorr_signature_hash(&t,index,mode,&NoCache).0),hex(&calc_ecdsa_signature_hash(&t,index,mode,&NoCache).0));}}
'''
def num(n):
 if n==0:return b'\0'
 if 1<=n<=16:return bytes([80+n])
 if n==-1:return b'\x4f'
 x=abs(n).to_bytes((abs(n).bit_length()+7)//8,'little')
 if x[-1]&128:x+=bytes([128 if n<0 else 0])
 elif n<0:x=x[:-1]+bytes([x[-1]|128])
 return bytes([len(x)])+x
def push(b):assert len(b)<=75;return bytes([len(b)])+b
E=b'\x88';G=gid(42)
def script(lane,gas,payload):
 signed=gas if gas<2**63 else gas-2**64
 s=b'\xb6'+push(lane)+E+b'\xb7'+num(signed)+E+b'\xc4'+num(len(payload))+E
 if payload:s+=b'\0'+num(min(2,len(payload)))+b'\xb8'+push(payload[:2])+E
 return s+b'\xb9\xcf'+push(G)+E+push(G)+b'\xd0\x52'+E+push(G)+b'\xd2\x52'+E+b'\xb9\xcb\x51'+E+b'\xb9\xd6\xb9'+E+b'\x51'
lane=bytes([0,13,0,0])+bytes(16);other=bytes([1,0,7,0])+bytes(16);native=bytes(20)
P=b'\x09\x08\x07';s=script(lane,123,P);short=b'\xb9\xcb\x51\x88\x51'
# Complete input script pairs (not real spends); one failure per transaction
# for unambiguous sequential/parallel outcome. No keys or signatures.
cases=[
 ('complete continuation lane',1,lane,123,P,[s,s],[3,3],[0,1],'OK'),
 ('full u64 gas interpreted as signed opcode',1,other,2**64-1,P,[script(other,2**64-1,P)]*2,[3,3],[0,1],'OK'),
 ('zero gas empty payload on non-system lane',1,lane,0,b'',[script(lane,0,b'')]*2,[3,3],[0,1],'OK'),
 ('one input budget cannot borrow other allowance',1,lane,123,P,[short,s+b'\xb6\x75'*50],[10,0],[0,1],'Budget'),
 ('same per-input script under its own larger budget',1,lane,123,P,[short,s+b'\xb6\x75'*50],[0,8],[0,1],'OK'),
 ('wrong gas violates script',1,lane,122,P,[short,s],[3,3],[0,1],'VerifyError'),
 ('wrong payload violates script',1,lane,123,b'\x09\x06\x07',[short,s],[3,3],[0,1],'VerifyError'),
 ('wrong lane violates script',1,other,123,P,[short,s],[3,3],[0,1],'VerifyError'),
 ('changed continuation authorization out of bounds',1,lane,123,P,[short,s],[3,3],[0,2],'Auth'),
 ('native nonzero gas',1,native,123,P,[short,s],[3,3],[0,1],'Gas'),
 ('invalid namespace tail',1,lane[:-1]+b'\x01',0,P,[short,s],[3,3],[0,1],'Subnet'),
]
def req(c):_,v,l,g,p,s,b,au,_=c;return ' '.join([str(v),l.hex(),str(g),p.hex()or'-',','.join(x.hex()for x in s),','.join(map(str,b)),','.join(map(str,au))])
def tx(c,m):
 _,v,l,g,p,s,b,au,_=c
 return 'kaspa.validation.Tx{version:'+str(v)+',inputs:['+','.join(f'kaspa.validation.Input{{transaction_id:[{i+1}u8;32],index:0,signature_script:[],sequence:0,commit:.Budget({n})}}'for i,n in enumerate(b))+'],outputs:['+','.join(f'kaspa.validation.Output{{value:{value},script_version:0,script:[81],covenant:.Some(kaspa.validation.Covenant{{authorizing_input:{auth},id:{arr(G)}}})}}'for value,auth in zip([1000,2000],au))+'],lock_time:0,subnet:'+arr(l)+',gas:'+str(g)+',payload:'+arr(p)+',storage_mass:'+str(m)+'}'
def view(c):return '['+','.join(f'kaspa.context_validation.UtxoEntry{{transaction_id:[{i+1}u8;32],index:0,unspent:true,amount:100000,script_version:0,script:{arr(s)},block_daa_score:5,is_coinbase:false,covenant_id:.Some({arr(G)})}}'for i,s in reversed(list(enumerate(c[5]))))+']'
cur=json.loads(pin(B/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
csrc,ssrc=runpy.run_path(str(D/'overlay.py'),run_name='new_overlay')['apply'](pin(B/'covenant-context/covenant.blood','2d3df527e258b85b8819e90aabdca3a3531e15e23e6c336b1881fe53f4539f7d'),pin(B/'general-script-execution/general.blood','46604bdb2d86a38a4868a7de4497eae3d9aaad603ff2de35d1309c0731a6e9cf'),B/'next-tn10-covenant-script-context/overlay.py')
assert H(csrc.encode())=='b6b97a70d963e38e0950252aa53a80a2a25101a1b8d71ffb8be680d9cf678f40'
assert H(ssrc.encode())=='4b8278ca1707542b2aadbde2169726b2feae89d4f888ed12b737d06d39b195b2'
# Use exactly the prior independently verified dependency inventory.
sv=pin(B/'next-tn10-covenant-script-context/verify.py','248563828e438716fd8b17bfda953ad9f8a2362f41d6d62a125ed9727dc25304').decode()
m={};exec(sv[sv.index('mods={'):sv.index('with tempfile.TemporaryDirectory')],m);mods=m['mods'];ps=m['ps'];mods.pop('cov')
with tempfile.TemporaryDirectory(prefix='tn10-v1-lane-')as td:
 w=Path(td)
 def compile(name,src,requests):
  (w/(name+'.rs')).write_text(src);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024','-Awarnings',str(w/(name+'.rs')),'-o',str(w/name)],check=True)
  return subprocess.run([str(w/name)],input='\n'.join(requests)+'\n',text=True,capture_output=True,check=True).stdout.splitlines()
 values=compile('oracle',rust,[req(c)for c in cases]);assert len(values)==len(cases)
 modes=[1,2,4,129,130,132];positive=[i for i,c in enumerate(cases)if c[-1]=='OK'];queries=[(j,i,f)for j in positive for i in range(2)for f in (modes if j==0 else [1])]
 ds=compile('digest-oracle',digest,[req(cases[j])+f' {i} {f}'for j,i,f in queries]);assert len(ds)==len(queries)
 dig={key:tuple(bytes.fromhex(x)for x in out.split())for key,out in zip(queries,ds)}
 lines=['namespace kaspa.tn10_v1_lane_script',
 'priv fn context()->kaspa.v1_context.V1Context{kaspa.v1_context.V1Context{header:kaspa.context_validation.HeaderContext{header_daa_score:100,pov_daa_score:100,past_median_time_ms:1000000},post_toccata:true}}']
 for j,(c,val)in enumerate(zip(cases,values)):
  mass,out=val.split(' ',1);m=int(mass);expect=c[-1];results=out.split(',')
  assert (all(x.startswith('OK:')for x in results)if expect=='OK'else any(x.startswith(expect)for x in results)or out=='Isolation '+expect),(c[0],val)
  lines +=[f'priv fn tx{j}()->kaspa.validation.Tx{{{tx(c,m)}}}',f'priv fn view{j}()->Vec<kaspa.context_validation.UtxoEntry>{{{view(c)}}}',f'test "{c[0]}"{{']
  call=f'review_lane_content(tx{j}(),view{j}(),context())'
  if expect=='OK':
   lines +=[f'let .Ok(r)={call} else{{assert false;return}};assert r.content_only&&!r.current_authority&&r.fee==197000&&r.storage_mass=={m}&&r.inputs.len()==2&&r.shared.len()==1&&r.shared[0].input_indices==[0,1]&&r.shared[0].output_indices==[0,1]']
   for i,x in enumerate(results):
    _,used,limit=x.split(':');lines+=[f'assert r.inputs[{i}].execution.input_index=={i}&&r.inputs[{i}].execution.used_script_units=={used}&&r.inputs[{i}].execution.allowed_script_units=={limit}&&r.inputs[{i}].execution.used_sigops==0&&r.inputs[{i}].schnorr_all=={arr(dig[(j,i,1)][0])}']
  elif expect=='Budget':
   _,used,limit=next(x for x in results if x.startswith('Budget:')).split(':');lines+=[f'assert {call} is .Err(.ExceededCommittedScriptUnits({used},{limit}))',f'let .Ok(one)=execute_content(tx{j}(),view{j}(),context(),0) else{{assert false;return}};assert one.allowed_script_units==109999']
  elif expect=='VerifyError':lines+=[f'assert {call} is .Err(.VerifyError)']
  elif expect=='Auth':lines+=[f'assert {call} is .Err(.Covenant(.AuthInputOutOfBounds(1,2)))']
  elif expect=='Gas':lines+=[f'assert {call} is .Err(.Covenant(.Isolation(.GasOnSystemSubnet)))']
  elif expect=='Subnet':lines+=[f'assert {call} is .Err(.Covenant(.Isolation(.SubnetworksDisabled)))']
  lines+=['}']
 # All six hash modes, both input indices, over exact lane payload,
 # gas and continuation output bindings (Schnorr and ECDSA).
 for i in range(2):
  for f in modes:
   s,e=dig[(0,i,f)]
   lines+=[f'test "compiled source user lane sighashes {i}/{f}"{{let .Ok(s)=kaspa.tn10_v1_lane_context.covenant_digest(tx0(),view0(),context(),{i},{f},false) else{{assert false;return}};let .Ok(e)=kaspa.tn10_v1_lane_context.covenant_digest(tx0(),view0(),context(),{i},{f},true) else{{assert false;return}};assert s=={arr(s)}&&e=={arr(e)}}}']
 lines+=['test "unknown previous outputs and activation, wrong mass fail closed"{let c=context();assert review_lane_content(tx0(),[],c) is .Err(.Covenant(.MissingOutpoint(0)));let v=view0();v.push(v[1].clone());assert review_lane_content(tx0(),v,c) is .Err(.Covenant(.AmbiguousOutpoint(0)));let t=tx0();t.storage_mass+=1;assert review_lane_content(t,view0(),c) is .Err(.Covenant(.WrongMass(_,_)));c.post_toccata=false;assert review_lane_content(tx0(),view0(),c) is .Err(.Covenant(.ActivationNotEstablished))}',
 'test "current genuine captured TN10 input still unresolved"{assert execute_current('+arr(bytes.fromhex(cur['header_hex']))+','+arr(bytes.fromhex(cur['hash']))+',['+','.join(arr(bytes.fromhex(x))for x in cur['tx_preimages'])+'],1,0) is .Err(.CurrentAuthorityUnavailable)}']
 print(f'{len(values)} actual compiled Rust contextual lane/isolation/group/mass results, {len(ds)} independent compiled Rust signature hash pairs ({len(ds)*2} digests), exact source pins; current authority refused',flush=True)
 for alias,(base,files)in mods.items():
  folder=w/alias;folder.mkdir();source=B/base
  manifest=(source/'package.blood').read_text()
  if alias=='auth':manifest=manifest.replace('kaspa_context_validation','kaspa_transaction_context_validation')
  (folder/'package.blood').write_text(manifest)
  for f in files.split():(folder/(f+'.blood')).write_bytes(pin(source/(f+'.blood'),ps[alias+'/'+f if f=='parse'or (f=='context'and alias in ['sigcontext','prior'])else f]))
 cov=w/'lane';cov.mkdir();shutil.copyfile(D/'package.blood',cov/'package.blood');(cov/'covenant.blood').write_text(csrc)
 lab=w/'lab';lab.mkdir();shutil.copyfile(D/'interpreter.package.blood.source',lab/'package.blood');(lab/'general.blood').write_text(ssrc);(lab/'tests.blood').write_text('\n'.join(lines)+'\n')
 (w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods)+['lane','lab'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for engine in ['vm']+(['native']if a.native else []):
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',engine,'--timeout','180']+(['--release']if engine=='native'else []),['blood','lint','lab']]:subprocess.run(cmd,cwd=w,env=env,check=True)
