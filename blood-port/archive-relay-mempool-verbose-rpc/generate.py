#!/usr/bin/env python3
"""Independent official converter semantics and exact protoc encodings."""
from pathlib import Path
import argparse,gzip,hashlib,json,runpy,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def lit(b):return '['+','.join(map(str,b))+']'
def octal(h):return '"'+''.join('\\%03o'%v for v in bytes.fromhex(h))+'"'
def address(prefix,ver,payload):
 # Independent cashaddr polynomial and bit grouping, based on pinned
 # crypto/addresses.rs; not derived from Blood address output.
 alphabet='qpzry9x8gf2tvdw0s3jn54khce6mua7l'
 data=bytes([ver])+payload;bits=''.join(f'{x:08b}'for x in data)
 bits+='0'*((-len(bits))%5);digits=[int(bits[i:i+5],2)for i in range(0,len(bits),5)]
 c=1
 for d in [ord(x)&31 for x in prefix]+[0]+digits+[0]*8:
  top=c>>35;c=((c&0x07ffffffff)<<5)^d
  for i,g in enumerate([0x98f2bc8e61,0x79b76d99e2,0xf33e5fb3c4,0xae2eabe2a8,0x1e4f43e470]):
   if top>>i&1:c^=g
 c^=1
 return prefix+':'+''.join(alphabet[d]for d in digits)+''.join(alphabet[(c>>n)&31]for n in range(35,-1,-5))
def script_verbose(version,script):
 if version!=0:return None
 if len(script)==34 and script[0]==32 and script[-1]==0xac:k='pubkey';v=0;payload=script[1:33]
 elif len(script)==35 and script[0]==33 and script[-1]==0xab:k='pubkeyecdsa';v=1;payload=script[1:34]
 elif len(script)==35 and script[:2]==bytes([0xaa,32]) and script[-1]==0x87:k='scripthash';v=8;payload=script[2:34]
 else:return None
 return dict(script_class=k,address=address('kaspadev',v,payload))
def mass(t,cfg):
 # Official Rust transaction_estimated_serialized_size, v0, constants
 # and original DEVNET archive parameter overrides.
 assert t['version']==0
 size=2+8+8+8+20+8+32+8+len(bytes.fromhex(t['payload']))
 sigops=0;spks=0
 for i in t['inputs']:
  size+=32+4+8+len(bytes.fromhex(i['signatureScript']))+8;sigops+=i['sigOpCount'];assert i['computeBudget']==0
 for o in t['outputs']:
  assert o['covenant']is None
  ln=len(bytes.fromhex(o['scriptPublicKey']))-2;size+=8+2+8+ln;spks+=2+ln
 return dict(estimated_size=size,compute_mass=size*cfg['mass_per_tx_byte']+spks*cfg['mass_per_script_pub_key_byte']+sigops*1000,transient_mass=size*4,storage_mass=t['storageMass'])
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args()
 sys.dont_write_bytecode=True
 previous=P/'archive-relay-mempool-rpc/rpc-fixtures.json';assert sha(previous)=='a28057b233e52b075965cd1cc4cb31fc436073b68c56e263182bafc5d1c8faab'
 prior=P/'archive-transaction-relay-loopback/fixture-receipt.json';assert sha(prior)=='204adc4f649283d595ddffd65f7d53356ba156cfe340ddaf89fa6e420a18b231'
 source=P/'archive-mempool-lifecycle/fixture-receipt.json';assert sha(source)=='d2c5d2ec5e63e9d45e0ceaa75e7e8fb6a5aeb7850ef5e6431273ff92a8e096e1'
 watch=P/'wallet-watch-unsigned/fixture-manifest.json';assert sha(watch)=='e4b6942636a1b97c7dd27a3ade8f81e7d386e49de6e961fc3887f07a098ab7bf'
 j=json.loads(previous.read_text());ref=j['reference_sha256']
 ref.update({
 'rpc/grpc/core/src/convert/tx.rs':'8894e6ba0615eb1ef0ef3e775fe21cecc126cea9b501afde2a65b8035e4cddc8',
 'rpc/grpc/core/src/convert/mempool.rs':'61c4f7ac4f290caccdf2b2c09bd9c72f307f49f812ab45caf73ce3dd718f9a95',
 'rpc/core/src/convert/tx.rs':'ad3c1f4dc656baea65db077ee941cbe1aec4f1abdd3c6e294f3100514d777645',
 'rpc/core/src/model/tx.rs':'43e9e228d498f8bc97580c15bc95df63ca57f4fe8d778cd318bb5bd630c80963',
 'testing/integration/src/consensus_integration_tests.rs':'e285030fa4a016de54ad62dbd2b93f3482e4ad3f459319898bc8d0aafd4bcab4',
 'crypto/txscript/src/script_class.rs':'7199dfe439441e3c25cabc25b73d0afe065122828ea2bb864257a4cb49bd9b66',
 'crypto/txscript/src/standard.rs':'4b7f6132bc927c8daffdfd9d704cd55c338f9e15498c3a9ec39f79f0074ae765',
 'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
 'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
 'crypto/addresses/src/lib.rs':'a48237ab5f01140b5ad9a71588d303fd66fba8ef340054c76e4de5c0a569203c'})
 for n,h in ref.items():assert sha(R/n)==h,n
 p=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(p)=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(l)for l in f]
 assert cfg['skip_proof_of_work'] and (cfg['mass_per_tx_byte'],cfg['mass_per_script_pub_key_byte'],cfg['mass_per_sig_op'])==(1,10,1000)
 proto=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert proto;schema=R/'rpc/grpc/core/proto'
 def enc(kind,t,wrapped=False,file=None):
  fname=file or ('archive_mempool.proto'if wrapped else'messages.proto')
  return subprocess.run([proto,'--experimental_allow_proto3_optional','-I',str(H),'-I',str(schema),'--encode='+kind,fname],input=t.encode(),capture_output=True,check=True).stdout
 def txtext(t,q):
  m=mass(t,cfg);out=[f'version:{t["version"]} lockTime:{t["lockTime"]} subnetworkId:"{t["subnetworkId"]}" gas:{t["gas"]} payload:"{t["payload"]}" storage_mass:{t["storageMass"]}']
  for i in t['inputs']:
   pt=i['previousOutpoint'];out.append(f'inputs{{previousOutpoint{{transactionId:"{pt["transactionId"]}" index:{pt["index"]}}} signatureScript:"{i["signatureScript"]}" sequence:{i["sequence"]} sigOpCount:{i["sigOpCount"]}}}')
  vs=[]
  for o in t['outputs']:
   raw=bytes.fromhex(o['scriptPublicKey']);v=int.from_bytes(raw[:2],'little');s=raw[2:];d=script_verbose(v,s);vs.append(d)
   assert d['address']==json.loads(watch.read_text())['watch']
   out.append(f'outputs{{amount:{o["value"]} scriptPublicKey{{version:{v} scriptPublicKey:"{s.hex()}"}} verboseData{{scriptPublicKeyType:"{d["script_class"]}" scriptPublicKeyAddress:"{d["address"]}"}}}}')
  out.append(f'verboseData{{transactionId:"{q["id"]}" hash:"{q["full"]}" computeMass:{m["compute_mass"]} blockHash:"{"00"*32}" blockTime:0}}')
  return ' '.join(out),m,vs
 structural=runpy.run_path(str(P/'tn10-mempool-readonly-rpc/generate_archive.py'),run_name='verbose_structural_reference')['encode_tx_text']
 txs=json.loads(prior.read_text())['transactions'];ids=[q['id']for q in txs];entries={};details=[]
 for q in txs:
  t=blocks[q['row']]['transactions'][1];txt,m,vs=txtext(t,q)
  is_orphan=q['row']==1984
  assert (m['compute_mass']==1624)if not is_orphan else m['compute_mass']==2036
  entries[q['id']]=f'fee:{0 if is_orphan else 1} isOrphan:{str(is_orphan).lower()} transaction{{{txt}}}'
  wire=enc('protowire.RpcMempoolEntry',entries[q['id']],file='rpc.proto')
  plain=enc('protowire.RpcMempoolEntry',f'fee:{0 if is_orphan else 1} isOrphan:{str(is_orphan).lower()} transaction{{{structural(t)}}}',file='rpc.proto')
  details.append(dict(id=q['id'],full_hash=q['full'],row=q['row'],fee=None if is_orphan else 1,wire_fee=0 if is_orphan else 1,orphan=is_orphan,block_hash='00'*32,block_time=0,input_verbose=None,output_verbose=vs,masses=m,wire=wire.hex(),structural_wire=plain.hex()))
 for f in j['cases']:
  rs=f['ready'];row=f['row'];rr=f['root'];gg=f['generation'];count=len(rs)
  vals={
   'list':(101,'Entries',rs,None),'all':(0,'Entries',rs,None),'orphans_only':(2**64-1,'Entries',[],None),
   'entry_B_upper':(104,'Entry',[ids[2]],None),'entry_A':(105,'Entry',[ids[0]]if row==4996 else[],None if row==4996 else'Transaction '+ids[0]+' not found'),
   'missing_orphan':(106,'Entry',[],'Transaction '+ids[3]+' not found'),'invalid_filter':(107,'Entries',[],'transaction query must either not filter transactions or include orphans'),
   'invalid_ID':(108,'Entry',[],'Invalid mempool transaction ID')}
  for q in f['queries']:
   if q['name']not in vals:continue
   n,method,values,error=vals[q['name']]
   body='id:'+str(n)+' getMempool'+method+'Response{'
   if error:body+='error{message:"'+error+'"}'
   else:
    for v in values:body+=('entry{'if method=='Entry'else'entries{')+entries[v]+'}'
   body+='}'
   text=f'archive_row:{row} utxo_root:{octal(rr)} durable_generation:{octal(gg)} historical_only:true rpc{{{body}}} ready_count:{count} tracked_count:{count} converter_verbose_verified:true network_profile:"devnet"'
   q['response']=enc('blood.archive.v1.ArchiveMempoolResponse',text,True).hex()
 j.update(scope='full relevant pinned Rust mempool converter verbose fields inside explicit Devnet archive root wrapper; current official RPC refusal unchanged',previous_fixture_sha256=sha(previous),reference_sha256=ref,verbose_entries=details)
 # Exact known public state O is absent at row4996. Test-only isolated
 # separate recipient pool with explicitly observed counterfactual orphan.
 raw=json.loads(source.read_text())['original_source_records'][3]['raw_hex']
 orphan=details[3];assert orphan['orphan']
 tests=['namespace kaspa.rpc_transaction_admission','test "native verbose genuine original counterfactual orphan exact official protobuf" {',
 ' provide{std.sys.Host}{','  let dir=std.test.TempDir.new()?;defer std.test.TempDir.close_quiet(move dir)',
 '  let path=dir.join("verbose-orphan")?',
 '  let .Some(f)=kaspa.archive_indexed_disk.lifecycle_test_fixture() else{assert false;return}',
 '  let .Ok(p)=kaspa.archive_indexed_disk.initial(f.w0) else{assert false;return}',
 '  let .Ok(_)=kaspa.archive_indexed_disk.initialize(path,p,f.w0) else{assert false;return}',
 '  let .Ok(s)=kaspa.mempool_validation.open_archive_mem(path,f.w0,f.old_proof,kaspa.mempool_validation.permissive_policy()) else{assert false;return}',
 '  let .Ok(n)=kaspa.mempool_validation.observe_archive_mem(s,'+lit(bytes.fromhex(raw))+') else{assert false;return}',
 '  let .Ok(r)=kaspa.mempool_validation.inspect_archive_mem(n) else{assert false;return}',
 '  assert r.ready==0&&r.orphan==1&&r.row==4996&&r.root=='+lit(bytes.fromhex(j['cases'][0]['root']))+'&&r.generation=='+lit(bytes.fromhex(j['cases'][0]['generation'])),
 '  let .Ok(v)=kaspa.mempool_validation.archive_verbose_review(n,r.row,r.root,r.generation,kaspa.mempool_validation.FixtureFlags{include_orphan_pool:true,filter_transaction_pool:true},.Some('+lit(bytes.fromhex(orphan['id']))+')) else{assert false;return}',
 '  assert v.entries.len()==1&&v.historical_only&&!v.current_membership',
 '  let e=v.entries[0];assert kaspa.mempool_validation.fixture_entry_orphan(e)&&kaspa.mempool_validation.fixture_entry_fee(e).is_none()&&kaspa.mempool_validation.fixture_entry_missing(e).len()==1',
 '  assert kaspa.mempool_validation.fixture_entry_compute_mass(e)==.Some('+str(orphan['masses']['compute_mass'])+')',
 '  assert fixture_mempool_entry_wire(e)==.Ok('+lit(bytes.fromhex(orphan['structural_wire']))+')',
 '  assert fixture_mempool_entry_verbose_wire(e)==.Ok('+lit(bytes.fromhex(orphan['wire']))+')',
 ' }','}',
 'test "vm verbose output class address exact official protobuf" {']
 for script in (bytes([32])+bytes.fromhex('faf635b55a0dfd8344370b504d282c8dbdf585b0a77ac04cec49229f39a7aa89')+bytes([0xac]),bytes([33,2])+bytes(range(32))+bytes([0xab]),bytes([0xaa,32])+bytes(range(32))+bytes([0x87])):
  v=script_verbose(0,script);w=enc('protowire.RpcTransactionOutputVerboseData',f'scriptPublicKeyType:"{v["script_class"]}" scriptPublicKeyAddress:"{v["address"]}"',file='rpc.proto')
  tests.append(' assert verbose_output(0,'+lit(script)+')==.Ok(.Some('+lit(w)+'))')
 tests+=[' assert verbose_output(0,[81])==.Ok(.None)',' assert verbose_output(1,[81])==.Ok(.None)','}']
 for n,s in [('rpc-fixtures.json',json.dumps(j,indent=2,sort_keys=True)+'\n'),('verbose_tests.blood','\n'.join(tests)+'\n')]:
  if o.check:assert (H/n).read_text()==s,n
  else:(H/n).write_text(s)
 print('Independent exact official protobuf with native converter fields: 3 ready witnesses, 1 genuine missing-input orphan, 39 RPC cases, 3 script classes plus omission controls')
if __name__=='__main__':main()
