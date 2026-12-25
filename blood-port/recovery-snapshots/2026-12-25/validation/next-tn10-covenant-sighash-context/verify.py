#!/usr/bin/env python3
"""Exact compiled stable Rust signature hashes, legacy covariance content pin."""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
pa=argparse.ArgumentParser();pa.add_argument('--upstream',type=Path,required=True);pa.add_argument('--native',action='store_true');a=pa.parse_args()
D=Path(__file__).resolve().parent;B=D.parent;sha=lambda b:hashlib.sha256(b).hexdigest();H=lambda b,k:hashlib.blake2b(b,digest_size=32,key=k).digest();hx=bytes.fromhex;arr=lambda b:'['+','.join(map(str,b))+']';le=lambda n,w=8:n.to_bytes(w,'little');var=lambda x:le(len(x))+x;Z=bytes(32)
def check(p,w):raw=p.read_bytes();assert sha(raw)==w,(p,sha(raw));return raw
commit='2607c4629fe3eddad4e957247c6955358fc96e04'
refs={'consensus/core/src/hashing/sighash.rs':'b510118f3eedd2c9cd18ae872e6c1db9c26e9bd614eefc6bbd183f8ede5275ba','consensus/core/src/hashing/sighash_type.rs':'5ecfca02a95bac103f108fb5633453b98695f269f2bc491383abb0e21aa76916','consensus/core/src/hashing/mod.rs':'06753f6981ab9b0d2a26598ca43e6599886a70fed75f767cb559b66b7bbcf213','crypto/hashes/src/hashers.rs':'752f6e6353b1316732e3141c8ac8a92094be70314e47ea83bb6dd68d5ca951c5','crypto/txscript/src/covenants.rs':'152ff055a603aa50cc24fdf8a8ae281b944892e1c0a55631425652cd54c08ec0','consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs':'820cc3ae6e3f7343154b21c455f21f22fecc3e0ab3324ab00e05abc741b8c847'}
S={}
for f,h in refs.items():
 raw=subprocess.check_output(['git','-C',str(a.upstream),'show',commit+':'+f]);assert raw==check(a.upstream/f,h);S[f]=raw.decode()
sig=S['consensus/core/src/hashing/sighash.rs'];ext=S['consensus/core/src/hashing/mod.rs'];typ=S['consensus/core/src/hashing/sighash_type.rs'];hashers=S['crypto/hashes/src/hashers.rs']
assert 'struct TransactionSigningHash => b"TransactionSigningHash"' in hashers and 'struct TransactionSigningHashECDSA => b"TransactionSigningHashECDSA"' in hashers and 'new_with_prefix(DOMAIN_HASH)' in hashers
# Pinned actual Rust sighash functions (all aggregators and both digest
# methods) compiled unchanged, independent openssl keyed BLAKE2b/SHA.
o=check(B/'tn14-pq-sighash-lab/oracle.rs.in','cc8e13183ce47565518e1f6d1097633ed03b58cd4bfb7a3aa4b0a5414bd11451').decode()
o=o[:o.index('#[derive(Clone,Copy)] enum ScriptSource')]
ext=ext[ext.index('pub trait HasherExtensions'):]
flags=typ[typ.index('pub const SIG_HASH_ALL'):typ.index('#[cfg(test)]')].replace(', Serialize, Deserialize','').replace('#[cfg_attr(feature = "wasm32-sdk", wasm_bindgen)]','')
flags='use core::{fmt,ops::BitOr};\n'+flags
func=sig[sig.index('pub fn previous_outputs_hash'):sig.index('#[cfg(test)]')]
assert 'covenant_id' not in func[func.index('pub fn calc_schnorr_signature_hash'):func.index('pub fn calc_ecdsa_signature_hash')]
rust=o.replace('HASHER_EXTENSIONS',ext).replace('SIGFLAGS',flags).replace('SIGHASH_FUNCTIONS',func).replace('struct Entry{amount:u64,script_public_key:ScriptPublicKey}','struct Entry{amount:u64,script_public_key:ScriptPublicKey,covenant_id:Option<Hash>}')
rust+='''
fn unhex(s:&str)->Vec<u8>{if s=="-"{return vec![]}s.as_bytes().chunks(2).map(|x|u8::from_str_radix(std::str::from_utf8(x).unwrap(),16).unwrap()).collect()}
fn hex(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}
fn sha(b:&[u8])->Hash{let mut p=Command::new("openssl").args(["dgst","-sha256","-binary"]).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();p.stdin.take().unwrap().write_all(b).unwrap();let r=p.wait_with_output().unwrap();assert!(r.status.success());Hash(r.stdout.try_into().unwrap())}
struct TransactionSigningHashECDSA(Vec<u8>);
impl TransactionSigningHashECDSA{fn new()->Self{Self(sha(b"TransactionSigningHashECDSA").0.to_vec())}}
impl HasherBase for TransactionSigningHashECDSA{fn update<A:AsRef<[u8]>>(&mut self,d:A)->&mut Self{self.0.extend(d.as_ref());self}}
impl Hasher for TransactionSigningHashECDSA{fn finalize(self)->Hash{sha(&self.0)}}
fn main(){for l in io::stdin().lock().lines(){let l=l.unwrap();let mut p=l.split_whitespace();let ni:usize=p.next().unwrap().parse().unwrap();let no:usize=p.next().unwrap().parse().unwrap();let idx:usize=p.next().unwrap().parse().unwrap();let f:u8=p.next().unwrap().parse().unwrap();let lock:u64=p.next().unwrap().parse().unwrap();let mut ins=vec![];let mut entries=vec![];
 for _ in 0..ni{let txid=Hash(unhex(p.next().unwrap()).try_into().unwrap());let index=p.next().unwrap().parse().unwrap();let sequence=p.next().unwrap().parse().unwrap();let sigops=p.next().unwrap().parse().unwrap();let amount=p.next().unwrap().parse().unwrap();let version=p.next().unwrap().parse().unwrap();let script=unhex(p.next().unwrap());let x=unhex(p.next().unwrap());let cov=if x.is_empty(){None}else{Some(Hash(x.try_into().unwrap()))};ins.push(TransactionInput{previous_outpoint:TransactionOutpoint{transaction_id:txid,index},sequence,compute_commit:ComputeCommit{sigops:Some(sigops)}});entries.push(Entry{amount,script_public_key:ScriptPublicKey{version,script},covenant_id:cov});}
 let mut outs=vec![];for _ in 0..no{let value=p.next().unwrap().parse().unwrap();let version=p.next().unwrap().parse().unwrap();let script=unhex(p.next().unwrap());outs.push(TransactionOutput{value,script_public_key:ScriptPublicKey{version,script},covenant:None})}
 let t=Populated{t:Transaction{version:0,inputs:ins,outputs:outs,lock_time:lock,subnetwork_id:SubnetworkId([0;20]),gas:0,payload:vec![]},e:entries};
 let mode=SigHashType::from_u8(f).unwrap();println!("{} {}",hex(&calc_schnorr_signature_hash(&t,idx,mode,&NoCache).0),hex(&calc_ecdsa_signature_hash(&t,idx,mode,&NoCache).0));}}
'''
# Exact original signed noncovenant archival UTXO fixture. Public data,
# not current authoritative view or a new signature.
arc=a.upstream/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';check(arc,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
with gzip.open(arc,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(603)]
assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200
old=blocks[-1]['transactions'][1];in0=old['inputs'][0];tid=hx(in0['previousOutpoint']['transactionId']);pi=in0['previousOutpoint']['index']
assert old['version']==0 and len(old['inputs'])==1 and in0['sigOpCount']==1
f=check(B/'archive-pruning-wire-utxo-state/utxo-fixture.blood.source','0de1b92c9638255c8d14f6991268b85b09b3af6c15bef65284a7ecac83c18df0').decode()
frame=hx(re.search(r'fn data_frame\(\).*?unhex\(b"([a-f0-9]+)"\)',f)[1])
def vi(b,p):
 x=0
 for i in range(10):
  c=b[p];p+=1;x|=(c&127)<<(7*i)
  if c<128:return x,p
 raise ValueError
def fields(b):
 p=0
 while p<len(b):
  k,p=vi(b,p)
  if k%8==2:n,p=vi(b,p);assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
  else:assert k%8==0;x,p=vi(b,p);yield k//8,x
row=[]
for _,raw in fields(dict(fields(frame))[25]):
 r=dict(fields(raw));u=dict(fields(r[1]))
 if dict(fields(u[1]))[1]==tid and u.get(2,0)==pi:row.append(dict(fields(r[2])))
assert len(row)==1;row=row[0];spk=dict(fields(row[2]));assert row[1]==21484374 and row[3]==597 and 5 not in row and not row.get(4,0)
# Input stores transaction fields and ordered matching public UTXO data.
def make_in(tid,idx,amount,script,cov=None,seq=0,sigops=1,witness=b'',version=0,daa=0,cb=False):
 return dict(id=tid,index=idx,seq=seq,sigops=sigops,witness=witness,amount=amount,script=script,cov=cov,version=version,daa=daa,cb=cb)
def make_case(m):
 ii=[make_in(bytes([1])*32,0,1000,b'\x51',le(42)+bytes(24),seq=1),make_in(bytes([2])*32,1,2000,b'\x52',le(42)+bytes(24),seq=2,sigops=2)]
 outs=[dict(value=100,version=0,script=b'\x51'),dict(value=200,version=0,script=b'\x52')]
 storage=0;lock=0
 if m==1:ii[0]['cov']=le(7)+bytes(24);ii[1]['cov']=None
 if m==2:ii[0]['cov']=Z;ii[1]['cov']=None
 if m==3:ii[0]['amount']+=1
 if m==4:ii[0]['script']+=b'\x51';ii[0]['version']=1
 if m==5:outs[0]['value']+=7
 if m==6:outs.pop()
 if m==7:ii[1]['seq']+=1;ii[1]['sigops']+=1
 if m==8:storage=11;ii[0]['witness']=b'\x51'
 return dict(ii=ii,outs=outs,storage=storage,lock=lock)
cases=[make_case(i)for i in range(9)]
actual=dict(ii=[make_in(tid,pi,row[1],spk[1],seq=in0['sequence'],sigops=in0['sigOpCount'],witness=hx(in0['signatureScript']),version=spk.get(2,0),daa=row[3])],outs=[dict(value=o['value'],version=int.from_bytes(hx(o['scriptPublicKey'])[:2],'little'),script=hx(o['scriptPublicKey'])[2:])for o in old['outputs']],storage=old['storageMass'],lock=old['lockTime'])
cases.append(actual)
def oo(i):return i['id']+le(i['index'],4)
def spk(v,x):return le(v,2)+var(x)
def outpre(o):return le(o['value'])+spk(o['version'],o['script'])
def txraw(c,full=True):
 ii=c['ii'];outs=c['outs'];raw=le(0,2)+le(len(ii))
 for i in ii:raw+=oo(i)+var(i['witness']if full else b'')+(bytes([i['sigops']])if full else b'')+le(i['seq'])
 raw+=le(len(outs))+b''.join(outpre(o)for o in outs)+le(c['lock'])+bytes(20)+le(0)+le(0)
 if full and c['storage']:raw+=le(c['storage'])
 return raw
def pin(c):
 r=le(len(c['ii']))
 for i in c['ii']:
  r+=oo(i)+le(i['amount'])+spk(i['version'],i['script'])+le(i['daa'])+bytes([i['cb'],1])+bytes([i['cov'] is not None])+(i['cov'] or b'')
 return hashlib.sha256(b'KBV0COVSIG1'+var(txraw(c))+var(r)).digest()
def ref(c,i,mode):
 h=lambda b:H(b,b'TransactionSigningHash');p=c['ii'][i];out=c['outs'];base=mode&7;anyone=bool(mode&128)
 pre=le(0,2)+(Z if anyone else h(b''.join(oo(x)for x in c['ii'])))+(Z if anyone or base!=1 else h(b''.join(le(x['seq'])for x in c['ii'])))+(Z if anyone else h(bytes(x['sigops']for x in c['ii'])))
 pre+=oo(p)+spk(p['version'],p['script'])+le(p['amount'])+le(p['seq'])+bytes([p['sigops']])
 pre+=(Z if base==2 or base==4 and i>=len(out)else h(outpre(out[i])if base==4 else b''.join(outpre(x)for x in out)))+le(c['lock'])+bytes(20)+le(0)+Z+bytes([mode])
 sh=h(pre);ec=hashlib.sha256(hashlib.sha256(b'TransactionSigningHashECDSA').digest()+sh).digest()
 return pre,sh,ec
assert ref(actual,0,1)[1].hex()=='a8e903373dba5d453b2b213bffa66a95d84241117bde2f51aa67150c3e6bb432'
pv=actual['ii'][0];witness=pv['witness'];check(B/'signature-verification/generate_vectors.py','4883c5231e5766d7fdb6493cd918e704ad48a5ead76179144345586d3cc1a40d');sigverify=runpy.run_path(str(B/'signature-verification/generate_vectors.py'),run_name='public_reference_sig');assert sigverify['verify']('schnorr',pv['script'][1:-1],ref(actual,0,1)[1],witness[1:-1])=='Valid'
def line(c,i,m):
 w=[str(len(c['ii'])),str(len(c['outs'])),str(i),str(m),str(c['lock'])]
 for x in c['ii']:w += [x['id'].hex(),str(x['index']),str(x['seq']),str(x['sigops']),str(x['amount']),str(x['version']),x['script'].hex()or'-',x['cov'].hex()if x['cov']is not None else '-']
 for o in c['outs']:w += [str(o['value']),str(o['version']),o['script'].hex()or'-']
 return ' '.join(w)
req=[];values=[]
for j,c in enumerate(cases):
 for i in range(len(c['ii'])):
  for m in [1,2,4,129,130,132]:
   req.append(line(c,i,m));values.append((j,i,m,*ref(c,i,m)))
# Actual invariant: cov ID changes group and evidence pin, not consensus hash.
for j in (1,2,8):
 assert pin(cases[j])!=pin(cases[0])
 for i in range(2):
  for m in [1,2,4,129,130,132]:assert ref(cases[j],i,m)==ref(cases[0],i,m)
def inp(i):return f'kaspa.validation.Input{{transaction_id:{arr(i["id"])},index:{i["index"]},signature_script:{arr(i["witness"])},sequence:{i["seq"]},commit:.Sigops({i["sigops"]})}}'
def out(o):return f'kaspa.validation.Output{{value:{o["value"]},script_version:{o["version"]},script:{arr(o["script"])},covenant:.None}}'
def entry(i):
 cov='.None'if i['cov']is None else f'.Some({arr(i["cov"])})'
 return f'kaspa.context_validation.UtxoEntry{{transaction_id:{arr(i["id"])},index:{i["index"]},unspent:true,amount:{i["amount"]},script_version:{i["version"]},script:{arr(i["script"])},block_daa_score:{i["daa"]},is_coinbase:{str(i["cb"]).lower()},covenant_id:{cov}}}'
lines=['namespace kaspa.tn10_covenant_sighash']
for j,c in enumerate(cases):
 lines += [f'priv fn tx{j}()->kaspa.validation.Tx{{kaspa.validation.Tx{{version:0,inputs:[{",".join(inp(i)for i in c["ii"])}],outputs:[{",".join(out(o)for o in c["outs"])}],lock_time:{c["lock"]},subnet:[0u8;20],gas:0,payload:[],storage_mass:{c["storage"]}}}}}',
 f'priv fn view{j}()->Vec<kaspa.context_validation.UtxoEntry>{{['+','.join(entry(i)for i in reversed(c['ii']))+']}']
for k in range(0,len(values),6):
 lines+=[f'test "actual compiled legacy covenant populated context case {k}"{{']
 for j,i,m,pre,s,e in values[k:k+6]:
  c=cases[j];cid=c['ii'][i]['cov'];group=[n for n,x in enumerate(c['ii'])if cid is not None and x['cov']==cid];covered=0 if m&7==2 else (1 if i<len(c['outs'])else 0)if m&7==4 else len(c['outs'])
  cov='.None'if cid is None else f'.Some({arr(cid)})'
  lines += [f'let .Ok(q)=review_content(tx{j}(),view{j}(),{i},{m}) else{{assert false;return}};let r=report(q)',
   f'assert r.context_pin=={arr(pin(c))}&&r.txid=={arr(H(txraw(c,False),b"TransactionID"))}&&r.full_hash=={arr(H(txraw(c),b"TransactionHash"))}&&r.input_index=={i}&&r.mode=={m}',
   f'assert r.schnorr=={arr(s)}&&r.ecdsa=={arr(e)}&&r.preimage=={arr(pre)}&&r.covenant_id=={cov}&&r.group=={arr(group)}&&r.covered_outputs=={covered}&&r.content_only&&!r.current_accepted_past_authenticated&&!r.spend_authorized']
 lines+=['}']
lines += ['test "explicitly reject changed/missing source and invalid hash mode/index"{assert review_content(tx0(),[],0,1) is .Err(.Context(.Missing(0)));let v=view0();v[0].unspent=false;assert review_content(tx0(),v,0,1) is .Err(.Context(.Missing(1)));v[0].unspent=true;let z=v[0];v.push(z.clone());assert review_content(tx0(),v,0,1) is .Err(.Context(.Ambiguous(1)));assert review_content(tx0(),view0(),2,1) is .Err(.Input);assert review_content(tx0(),view0(),0,3) is .Err(.Mode)}',
'test "covenant metadata change alters separate pin and group but not consensus hash, view reorder stable"{let .Ok(a)=review_content(tx0(),view0(),0,1) else{assert false;return};let .Ok(b)=review_content(tx1(),view1(),0,1) else{assert false;return};let r=report(a);let q=report(b);assert r.schnorr==q.schnorr&&r.ecdsa==q.ecdsa&&r.context_pin!=q.context_pin&&r.group==[0,1]&&q.group==[0]&&!r.spend_authorized&&!q.spend_authorized;let v=view0();let .Ok(z)=review_content(tx0(),[v[1].clone(),v[0].clone()],0,132) else{assert false;return};assert report(z).context_pin==r.context_pin}']
cur=json.loads(check(B/'cli-replay/public-tn10-same-block/vectors.json','4aeef040618301b3c9c16afab79e003a67cd3f7403d900cb94beed3f09bf2f49'))[0]
lines+=['test "actual current body and selected input cannot create a signature hash authority"{let .Ok(r)=wait_current('+arr(hx(cur['header_hex']))+','+arr(hx(cur['hash']))+',['+','.join(arr(hx(x))for x in cur['tx_preimages'])+'],1,0) else{assert false;return};assert r.source_body_checked&&!r.selected_context_authenticated&&!r.spent_output_authenticated&&!r.opcode_execution_allowed&&!r.live_admission}']
# Exact previous required package files; no modification to them.
mods={'header':('core-workspace/header','header hash parse'),'body':('core-workspace/body','parse'),'codec':('core-workspace/txcodec','tx blake2 blake3'),'merkle':('core-workspace/merkle','branch tree'),'txval':('transaction-validation','validation'),'bodyval':('block-body-validation','body_isolation'),'roster':('next-tn10-tx-context-integration','roster'),'prior':('next-tn10-covenant-context-parity','context'),'script':('script-validation','script'),'authorization':('next-tn10-covenant-authorization-context','authorization'),'crypto':('script-crypto','sighash hash_ops')}
ps={'header':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5','hash':'9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059','header/parse':'d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424','body/parse':'89fdf2092b964dd90cbde4bc461f1ba27ad14a151fc15251747a09422c995f18','tx':'ca8a7aa4a443f76ff08bab5716e802858a638eb0061a0638aaa9c31fc5bdfed6','blake2':'8410602c9f3401d1b5bdbb05fd92177b46df2374a781cfd78518da1bec1c81ee','blake3':'df1419d4973226f1871053b86bb0c7113db039984d79668b0a0b32ef0b873942','branch':'cfdc5ff91633b32eebb150d5c43536d8ad79bc6c3b83288c4e0c46d34cd10c07','tree':'8857bbca798605a735753af0ce13224ea5237e9dece78d000522b09130dab4db','validation':'337a5972c0db5f5cf9f5355c513c21acdf57b7c53151a334a35e5ccab678ed1d','body_isolation':'2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc','roster':'0f6652c1db00c507df1237f6532cf2c3eecf738437194fec4f2cf4732a320784','context':'5f6eb5c1e02fa6fc6982f2cc98af7a3189fe4bf09affb1ff6dca6ebd07a04f1e','script':'f5bdfb1aae6b6a16531dcad51b9cbce6c6bbef233722b71347d92e66985a0783','authorization':'83b41b0ec9264af83e6b3caf68fd9496f3e74f7c0b93efc966844df6580b619e','sighash':'c73ec9ff2214c74d85cd1807809c7073068aa82b1e1612b30c4862d31ee57f92','hash_ops':'4dce9c87a1a36a14ce474825d01dda0ecf21a5972e35f3955fc52878cce91528'}
with tempfile.TemporaryDirectory(prefix='tn10-legacy-cov-sighash-')as td:
 w=Path(td);(w/'oracle.rs').write_text(rust);subprocess.run([os.environ.get('RUSTC','rustc'),'--edition','2024','-Awarnings',str(w/'oracle.rs'),'-o',str(w/'oracle')],check=True)
 out=subprocess.run([str(w/'oracle')],input='\n'.join(req)+'\n',text=True,capture_output=True,check=True).stdout.splitlines();want=[s.hex()+' '+e.hex()for _,_,_,_,s,e in values];assert out==want,next(((i,x,y)for i,(x,y)in enumerate(zip(out,want))if x!=y),None)
 print(f'{len(values)} actual compiled stable Rust signature-hash pairs = {2*len(values)} matching digests; all six modes, both input indexes, archive original signed witness; independent canonical preimage and evidence pin',flush=True)
 for alias,(base,files)in mods.items():
  d=w/alias;d.mkdir();source=B/base;shutil.copyfile(source/'package.blood',d/'package.blood')
  for f in files.split():(d/(f+'.blood')).write_bytes(check(source/(f+'.blood'),ps[alias+'/'+f if f=='parse'else f]))
 old=check(B/'transaction-context-validation/contextual.blood','bf176ccad53ae6c0f535389470949f7d6c5b2168c1bb9fd8719e45a0de87c27e').decode();i=old.index('pub struct UtxoEntry');j=old.index('}',i)+1
 (w/'utxo').mkdir();(w/'utxo/package.blood').write_text('Package {name:"kaspa_context_validation",src:".",caps:[]}\n');(w/'utxo/utxo.blood').write_text('namespace kaspa.context_validation\n'+old[i:j]+'\n')
 lab=w/'lab';lab.mkdir()
 for f in ('package.blood','context.blood'):shutil.copyfile(D/f,lab/f)
 (lab/'tests.blood').write_text('\n'.join(lines)+'\n');(w/'workspace.blood').write_text('Workspace {members:'+json.dumps(list(mods)+['utxo','lab'])+',toolchain:"0.0.22"}\n')
 env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
 for backend in ['vm']+(['native']if a.native else []):
  for cmd in [['blood','check','lab'],['blood','test','lab','--engine',backend,'--timeout','180']+(['--release']if backend=='native'else []),['blood','lint','lab']]:
   subprocess.run(cmd,cwd=w,env=env,check=True)
