"""Use exact prior staged decoder + captured official genesis frames; no sockets or daemon."""
import argparse,hashlib,importlib.util,sys,subprocess,os,tempfile,json,shutil,re
from pathlib import Path
H=Path(__file__).resolve().parent
PINS={'protocol/flows/src/ibd/proof.rs':'a814063d2b6ae03797d202363d8759f0094c57f60c26481fab545be71b557303','protocol/p2p/src/common.rs':'d3624c8823f3d08bc2e584e9473154ebda327b9ff401a470bde92e106043c9a6','rpc/core/src/api/rpc.rs':'ef930ef23833d8dc153a562324b8b9e285ce7ae56ae577a2e31e704431df0089','rpc/core/src/api/ops.rs':'f9059321595bec6b991f2d6fa5063f3920bace72fef40c2580508593dbf869d4','rpc/service/src/service.rs':'0b0a85b1f6dd61bcd916d9b4d0f825e0dc586b51c15fb9eb9f258c9a111ce079','rpc/wrpc/client/Resolvers.toml':'f7d9a3a30abc02565fd33b42c6af58b314e2c06b1cf8467c5c6c8670a32212a2','rpc/wrpc/client/src/resolver.rs':'6be301a7ee82ea594c0399c5fe39867b0cb932587240c8595643f928ae6dce5c','blood-port/peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json':'f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def verify(src,up,root,blood,protoc):
 for p,pin in PINS.items():assert sha(((src if p.startswith("blood-port/") else up)/p).read_bytes())==pin,p
 # Verify exact public RPC method inventory, not a claim about arbitrary endpoints.
 rpc=(up/'rpc/core/src/api/ops.rs').read_text()
 assert 'GetSeqCommitLaneProof' in rpc and 'PruningPointProof' not in rpc
 service=(up/'rpc/service/src/service.rs').read_text()
 assert re.search(r'async fn get_headers_call\(.*?\{\s*Err\(RpcError::NotImplemented\)\s*\}',service,re.S)
 # Read exact upstream constants to independently test the clock boundaries.
 proof=(up/'protocol/flows/src/ibd/proof.rs').read_text()
 first=int(re.search(r'let mut timeout = Duration::from_secs\((\d+)\)',proof)[1])*1000
 total=int(re.search(r'MAX_PRUNING_POINT_PROOF_RECEIVE_TIME: Duration = Duration::from_secs\((\d+)\)',proof)[1])*1000
 more=int(re.search(r'DEFAULT_TIMEOUT: Duration = Duration::from_secs\((\d+)\)',(up/'protocol/p2p/src/common.rs').read_text())[1])*1000
 assert re.search(r'started_at.elapsed\(\) > MAX_PRUNING_POINT_PROOF_RECEIVE_TIME',proof)
 # Compose exact prior source-only stage using its own manifest checks.
 d=src/'blood-port/peer-pruning-wire-sync';s=importlib.util.spec_from_file_location('old_wire',d/'verify_pruning.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
 m.stage(root)
 capture=json.loads((d/'ACTUAL-GENESIS-PROOF.json').read_text());frames=capture['frames'][:252]
 assert all(x['field']==64 for x in frames[:-1]) and frames[-1]['field']==65
 assert all(sha(bytes.fromhex(x['wire_hex']))==x['wire_sha256'] for x in frames)
 f=(root/'wire');shutil.copyfile(H/'receive_budget.blood',f/'receive_budget.blood')
 def v(h):return str(list(bytes.fromhex(h)))
 # Request envelope bytes from the official protobuf compiler, with the
 # isolated official reference capture's actual route; also un-routed live shape.
 def request(route):
  return str(list(subprocess.check_output([protoc,'-I'+str(up/'protocol/p2p/proto'),'--encode=protowire.KaspadMessage','messages.proto'],input=f'requestPruningPointProof{{}} request_id:{route}'.encode())))
 gen=capture['configured_genesis'];point='640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5'
 allframes=[v(x['wire_hex']) for x in frames]
 lines=['namespace kaspa.pruningwire',f'priv fn gen()->Vec<u8>{{{v(gen)}}}',f'priv fn current()->Vec<u8>{{{v(point)}}}',f'priv fn req()->Vec<u8>{{{request(71)}}}',f'priv fn req_zero()->Vec<u8>{{{request(0)}}}',f'priv fn frame0()->Vec<u8>{{{allframes[0]}}}',f'priv fn frame1()->Vec<u8>{{{allframes[1]}}}',f'priv fn frame2()->Vec<u8>{{{allframes[2]}}}',f'priv fn all_frames()->Vec<Vec<u8>>{{[{",".join(allframes)}]}}']
 lines+=[f'priv fn start_local(p:[u8],bytes:u64,packets:u64)->Option<BudgetedProof>{{let .Ok(v)=begin_budgeted(11,71,p,req(),0,bytes,packets) else{{return .None}};.Some(move v)}}',
  f'test "upstream proof clock constants" {{assert INITIAL_PROOF_WAIT_MS=={first};assert MORE_PROOF_WAIT_MS=={more};assert TOTAL_PROOF_WAIT_MS=={total}}}',
  'test "v11 capture request binding and un-routed request" {assert begin_budgeted(10,71,gen(),req(),0,65536,252) is .Err(.Config);assert begin_budgeted(11,72,gen(),req(),0,65536,252) is .Err(.Request);assert begin_budgeted(11,0,current(),req_zero(),0,65536,252) is .Ok}',
  f'test "first proof may take almost 600 seconds but not the deadline" {{let .Some(r)=start_local(gen(),65536,252) else{{assert false;return}};assert receive_budgeted(mut r,frame0(),{first-1}) is .Ok(.Data);let .Some(s)=start_local(gen(),65536,252) else{{assert false;return}};assert receive_budgeted(mut s,frame0(),{first}) is .Err(.FirstTimeout);assert budget_review(s).is_none()}}',
  f'test "next chunk has 120 second deadline" {{let .Some(r)=start_local(gen(),65536,252) else{{assert false;return}};assert receive_budgeted(mut r,frame0(),{first-1}) is .Ok(.Data);assert receive_budgeted(mut r,frame1(),{first-1+more}) is .Err(.ChunkTimeout);assert budget_review(r).is_none()}}',
  f'test "total 900 second budget despite per chunk progress" {{let .Some(r)=start_local(gen(),65536,252) else{{assert false;return}};assert receive_budgeted(mut r,frame0(),{first-1}) is .Ok(.Data);assert receive_budgeted(mut r,frame1(),{first-1+more-1}) is .Ok(.Data);assert receive_budgeted(mut r,frame2(),{first-1+2*(more-1)}) is .Ok(.Data);let frames=all_frames();assert receive_budgeted(mut r,frames[3],{total+1}) is .Err(.TotalTimeout);assert budget_review(r).is_none()}}',
  'test "proof clock regression after actual first chunk" {let .Some(r)=start_local(gen(),65536,252) else{assert false;return};assert receive_budgeted(mut r,frame0(),1) is .Ok(.Data);assert receive_budgeted(mut r,frame1(),0) is .Err(.Clock)}',
  'test "wire byte budget refused before parsing and packet cap" {let .Some(r)=start_local(gen(),frame0().len()-1,252) else{assert false;return};assert receive_budgeted(mut r,frame0(),1) is .Err(.Bounds);assert budget_bytes(r)==0;let .Some(s)=start_local(gen(),65536,1) else{assert false;return};assert receive_budgeted(mut s,frame0(),1) is .Ok(.Data);assert receive_budgeted(mut s,frame1(),2) is .Err(.Bounds);assert budget_packets(s)==1}',
  'test "actual official genesis capture parsed only as configured-genesis evidence" {let .Some(r)=start_local(gen(),65536,252) else{assert false;return};let frames=all_frames();for i in 0..frames.len(){assert receive_budgeted(mut r,frames[i],i+500000) is .Ok};let .Some(review)=budget_review(r) else{assert false;return};assert proof_chunks(review)==251&&proof_refs(review)==251&&proof_headers(review).len()==1&&proof_point(review)==gen()&&!proof_import_allowed(review);assert budget_packets(r)==252;assert budget_bytes(r)==43550}',
  'test "actual known genesis cannot satisfy current archive declared point" {let .Some(r)=start_local(current(),65536,252) else{assert false;return};let frames=all_frames();for i in 0..251{assert receive_budgeted(mut r,frames[i],i+500000) is .Ok(.Data)};assert receive_budgeted(mut r,frames[251],500251) is .Err(.Wire(.Point));assert budget_review(r).is_none()}',
  'test "abort prevents further receives" {let .Some(r)=start_local(gen(),65536,252) else{assert false;return};budget_abort(mut r);assert receive_budgeted(mut r,frame0(),1) is .Err(.Terminal);assert budget_review(r).is_none()}']
 (f/'budget_generated.blood').write_text('\n'.join(lines)+'\n')
 # All added tests have distinct names; run only this bounded subset by prefix.
 p=f/'budget_generated.blood';p.write_text(p.read_text().replace('test "','test "budget '))
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(root.parent/'cache'),PYTHONDONTWRITEBYTECODE='1')
 for a in [['check','wire'],['lint','wire'],['test','wire','--engine','vm','-k','budget '],['test','wire','--engine','native','--release','-k','budget ']]:
  subprocess.run([blood,*a],cwd=root,env=env,check=True)
 print(json.dumps(dict(reference='2607c4629fe3eddad4e957247c6955358fc96e04',referenceSources=PINS,actualGenProofFrames=252,testsPerEngine=10,firstTimeoutMs=first,chunkTimeoutMs=more,totalTimeoutMs=total,network=False,genesisAsCurrentRefused=True)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--upstream',type=Path,required=True);a=p.parse_args();sys.dont_write_bytecode=True
 with tempfile.TemporaryDirectory(prefix='proof-rcv-budget-') as temp:
  d=Path(temp)/'ws';d.mkdir();verify(a.source,a.upstream,d,os.environ.get('BLOOD','blood'),os.environ.get('PROTOC')or shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'))
