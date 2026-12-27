"""Independently generated official/custom status protobuf; native read-only server on actual prior reset scope6 store.
No acquisition peer process or public network; copies only exact previously measured native physical objects.
"""
from pathlib import Path
import os,sys,json,gzip,hashlib,subprocess as sp,argparse,time,re,runpy,shutil
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--prior-run',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--run-root',type=Path,required=True);p.add_argument('--grpc-site',type=Path);p.add_argument('--protoc',default='protoc');a=p.parse_args();M=a.repo.resolve()/'blood-port';U=a.upstream.resolve();A=a.prior_run.resolve();W=a.run_root.resolve();W.mkdir(parents=True,exist_ok=False);sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex
iso=runpy.run_path(str(M/'peer-rust-reference-loopback/isolation.py'));net,check_routes=iso['activate'](os.environ['OUTER_NETNS'])
if a.grpc_site:sys.path.insert(0,str(a.grpc_site.resolve()))
import grpc,google.protobuf
assert grpc.__version__=='1.71.0' and google.protobuf.__version__=='5.29.5'
# Official independent v2.3.0 schema, no previous native-produced response used as oracle.
schema=U/'rpc/grpc/core/proto';assert sha((schema/'messages.proto').read_bytes())=='d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e';assert sha((schema/'rpc.proto').read_bytes())=='0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06';proto=W/'proto';proto.mkdir()
sp.check_call([str(a.protoc),'-I'+str(schema),'--python_out='+str(proto),'rpc.proto','messages.proto']);sp.check_call([str(a.protoc),'-I'+str(H),'--python_out='+str(proto),'status.proto']);sys.path.insert(0,str(proto));import rpc_pb2 as rpc;import messages_pb2 as ms;import status_pb2 as cs
# Verify exact previously independent old scope6 and candidate expectations.
J=M/'archive-dynamic-joint-replay';C=M/'archive-dynamic-candidate-journal';R=M/'archive-dynamic-joint-cold-reader'
assert sha((J/'oracle.json').read_bytes())=='adc1e6c23597398e2b0559f63194153e80d6acc86804c5753a8d8d9603180055';assert sha((C/'oracle.json').read_bytes())=='ee2f266660eceb6de57231599d3209f97713f42f3804ea66dc7e681d3fc7c62a';assert sha((R/'make_query.py').read_bytes())=='30e0125b4f2d50f0209a1a07f8166f9003e15fda5100f74468fdab327046071f'
D=json.loads((J/'oracle.json').read_text());c=json.loads((C/'oracle.json').read_text());g=D['generations'];cg=c['generations'][-1];assert len(g)==3 and len(D['immutable_objects'])==155 and cg['digest']=='5b93c11b8e8a1271620254bb55d7b0d04be49321e9a28ee771e06d61302accce'
prior=json.loads((A/'joint-receipt.json').read_text());assert prior['archive_proof_identity']==D['archive_proof_identity'] and prior['source_pin']==D['source_pin'] and prior['actual_sigkills']==1 and prior['actual_network_events']==1338 and prior['final_files']==156 and prior['recorded_candidate_files']==157 and prior['recorded_candidate_native_calls']==14 and prior['inverse_exact_rows_maps'] and len(prior['cold_native'])==3 and not prior['current_authority']
assert [r['native_exit_code']for r in prior['cold_native']]==[0,2,0];assert [prior['cold_native'][i]['joint_generation']for i in (0,2)]==[g[1]['jointGeneration'],g[2]['jointGeneration']]
physical=M/'archive-intermediate-joint-reader/physical_oracle.py';assert sha(physical.read_bytes())=='7df5610e263ce5c8555d5d8767f78e676eaede071023f9bc3156bc7be4d37bb5';tree=runpy.run_path(str(physical))['tree'];hashes=lambda p:{n:sha(b)for n,b in tree(p).items()}
original=A/'store/joint';recorded=A/'cold-work/observed';local=A/'local-prefix.bin';extra=A/'local319-archive.bin';orig=tree(original);obs=tree(recorded);orig_digest=hashes(original);obs_digest=hashes(recorded);assert orig_digest==prior['final_immutable_object_hashes']==dict(D['immutable_objects'],**{'active.manifest':g[2]['jointGeneration']}) and obs_digest==c['final_file_hashes']
assert sha(local.read_bytes())=='cd78fbcb5f17bb74fb460153674c20b37ffa57fabe4a9f49be5ef3aa1883ef5e' and sha(extra.read_bytes())=='e7a866f950fd06ff284bfe17403958695efb4af3a46b1ebb29b959e3509775ff';local_digest=sha(local.read_bytes());extra_digest=sha(extra.read_bytes())
source=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(source.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
with gzip.open(source,'rt')as f:cfg=json.loads(next(f));assert cfg['skip_proof_of_work'];rows=[json.loads(next(f))for _ in range(321)]
# Reconstruct exact verified high/inverse physical copies solely from actual
# native original immutable files. Active pointer bytes are the actual prior
# native joint-manifest bytes from the measured high/inverse generation.
copies={};maps={};want={};acc=set()
for i,z in enumerate(g):
 acc.update(z['stateObjects']+z['changedMapObjects']+['manifest-'+z['digest'],'joint-manifest-'+z['jointGeneration']]);
 if i==0:continue
 d=W/('copy-'+str(i));d.mkdir();j=d/'joint';cp=d/'candidate'
 for k in sorted(acc):(d/('joint-'+k)).write_bytes(orig[k])
 (d/'joint-active.manifest').write_bytes(orig['joint-manifest-'+z['jointGeneration']]);want[i]=dict({k:D['immutable_objects'][k]for k in acc},**{'active.manifest':z['jointGeneration']});assert hashes(j)==want[i]
 for k,b in obs.items():(d/('candidate-'+k)).write_bytes(b)
 assert hashes(cp)==obs_digest;copies[i]=j;maps[i]=cp
assert [len(want[i])for i in (1,2)]==[108,156]

def check_all():
 assert hashes(original)==orig_digest and hashes(recorded)==obs_digest and sha(local.read_bytes())==local_digest and sha(extra.read_bytes())==extra_digest
 for i in (1,2):assert hashes(copies[i])==want[i] and hashes(maps[i])==obs_digest
 check_routes()
check_all()
def ser(m):return m.SerializeToString(deterministic=True)
def custom_req(pin,id):return ser(cs.ColdArchiveStatusRequest(joint_generation=hx(pin),id=id))
def custom_reply(rev,id):
 z=g[rev];h=rows[z['row']]['header'];assert h['hash']==z['id'] and h['utxoCommitment']==z['root'] and h['acceptedIdMerkleRoot']==z['sequence'];v=cs.ColdArchiveStatusResponse(joint_generation=hx(z['jointGeneration']),revision=rev,scope='Custom450 skip-PoW cold archive; no current virtual authority',original_sink_row=z['row'],original_sink_hash=hx(h['hash']),original_sink_blue_score=h['blueScore'],original_sink_daa_score=h['daaScore'],disk_verified_utxo_root=hx(z['root']),original_sequence_commitment=hx(z['sequence']),state_generation=hx(z['digest']),checkpoint_pin=hx(z['checkpointPin']),selected_height=z['highest'],selected_records_including_genesis=len(z['selectedIDs']),verified_utxo_rows=z['count'],source_pin=hx(D['source_pin']),archive_proof_identity=hx(D['archive_proof_identity']),recorded_candidate_generation=hx(cg['digest']),recorded_transcript_pin=hx(cg['transcriptPin']),recorded_report_pin=hx(cg['reportPin']),selected_path_pin=hx(z['pathPin']),local_prefix_source=hx(local_digest),local_only_side_companion=hx(extra_digest),inverse_exact=rev==2,archival_only=True,skip_pow=True,recorded_candidate_only=True)
 v.summary_pin=hashlib.sha256(b'KBCSTATUS1'+ser(v)).digest();v.id=id;return ser(v)
def request(name,id):
 q=ms.KaspadRequest(id=id);getattr(q,name).SetInParent();return ser(q)
def response(name,id,**kw):
 q=ms.KaspadResponse(id=id);child=getattr(q,name);child.SetInParent()
 for k,v in kw.items():setattr(child,k,v)
 return ser(q)
def refusal(name,id,text):q=ms.KaspadResponse(id=id);getattr(q,name).error.message=text;return ser(q)
SINK='GetSinkRequest';BLUE='getSinkBlueScoreRequest';COUNT='getBlockCountRequest';DAG='getBlockDagInfoRequest';COUNT_ERR='archival coverage is not estimated block count; current virtual DAA and retention root unavailable';DAG_ERR='current virtual parents, difficulty, past median time, DAA and pruning authority unavailable'
status_codes={0:grpc.StatusCode.OK,3:grpc.StatusCode.INVALID_ARGUMENT,9:grpc.StatusCode.FAILED_PRECONDITION,12:grpc.StatusCode.UNIMPLEMENTED}
def rpc_call(port,path,req):
 responses=[];code=grpc.StatusCode.OK
 with grpc.insecure_channel(f'127.0.0.1:{port}',options=[('grpc.max_receive_message_length',524288),('grpc.max_send_message_length',524288)])as channel:
  call=channel.stream_stream(path,request_serializer=lambda b:b,response_deserializer=lambda b:b)
  try:
   for z in call(iter(req),timeout=60):responses.append(z)
  except grpc.RpcError as exc:code=exc.code()
 return code,responses

def query_tape(path,rev,candidate=None,override=None):
 z=g[rev];pin=z['jointGeneration'];state=z['digest'];check=z['checkpointPin'];r=cs.ColdArchiveStatusRequest()
 # Use original cold query format KBDJQR01, one status query; routing pins
 # exactly match previous independently validated state and candidate.
 q=b'KBDJQR01'+b''.join(hx(x)for x in (candidate or cg['digest'],override or pin,pin,state,check))+bytes([0,rev])+b'\x01\x00\x01';path.write_bytes(q)
def wait_line(child,out,regex,seconds=90):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  m=re.search(regex,out.read_text(),re.M)
  if m:return m
  assert child.poll()is None,(child.returncode,out.read_text()[-1800:]);time.sleep(.025)
 raise AssertionError(('timeout',regex,out.read_text()[-1800:]))
def command(rev,cp,joint,tape,extra_file,connections,action='serve-status'):
 return [str(a.binary.resolve()),action,str(cp),str(joint),str(local),str(extra_file),str(tape),str(connections),'--archive-skip-pow-read-only-copy']
records=[];summary=[]
for rev in (1,2):
 z=g[rev];h=rows[z['row']]['header'];pin=z['jointGeneration'];wrong=g[3-rev]['jointGeneration'];official='/blood.archive.v1.ColdChainArchive/MessageStream_'+pin;status='/blood.archive.v1.ColdChainArchive/ReadStatus_'+pin;wrong_route='/blood.archive.v1.ColdChainArchive/ReadStatus_'+wrong
 requests=[request(SINK,1),request(BLUE,2),request(COUNT,3),request(DAG,4)];replies=[response('GetSinkResponse',1,sink=z['id']),response('getSinkBlueScoreResponse',2,blueScore=h['blueScore']),refusal('getBlockCountResponse',3,COUNT_ERR),refusal('getBlockDagInfoResponse',4,DAG_ERR)]
 cases=[('official_archive_sink_and_typed_current_refusals',official,requests,0,replies,False),('explicit_status',status,[custom_req(pin,5),custom_req(pin,6)],0,[custom_reply(rev,5),custom_reply(rev,6)],True),('standard_current_path','/protowire.RPC/MessageStream',[request(SINK,1)],12,[],False),('wrong_generation_route',wrong_route,[custom_req(wrong,5)],12,[],True),('wrong_generation_body',status,[custom_req(wrong,5)],9,[],True),('current_sync_refused',official,[request('getSyncStatusRequest',8)],12,[],False),('submission_refused',official,[request('submitBlockRequest',9)],12,[],False),('getblock_not_in_scope',official,[request('getBlockRequest',10)],12,[],False)]
 if rev==1:cases += [('duplicate_id_after_valid',status,[custom_req(pin,5),custom_req(pin,5)],3,[],True),('malformed_after_valid',official,[request(SINK,1),b'\x80'],3,[],False),('wrong_schema',status,[request(SINK,1)],3,[],True),('bound_after_16',status,[custom_req(pin,i+1)for i in range(17)],3,[],True)]
 home=W/('server-'+str(rev));home.mkdir();tape=home/'pin.bin';query_tape(tape,rev);out=home/'stdout';err=home/'stderr';env=iso['isolated_env'](home/'env');check_all()
 with out.open('wb')as so,err.open('wb')as se:
  child=sp.Popen(command(rev,maps[rev],copies[rev],tape,extra,len(cases)),env=env,cwd=home,stdin=sp.DEVNULL,stdout=so,stderr=se,start_new_session=True)
  try:
   ready=wait_line(child,out,rf'^COLD SCOPE6 RPC READY 127\.0\.0\.1 (\d+) PID {child.pid} REV {rev} JOINT {pin} archivalOnly=true currentAdmission=false$');port=int(ready[1]);assert port>=1024
   for k,(name,path,req,want_code,want_reply,is_custom)in enumerate(cases,1):
    check_all();code,actual=rpc_call(port,path,req);assert code==status_codes[want_code] and actual==want_reply,(rev,name,code,want_code,len(actual),[sha(x)for x in actual],[sha(x)for x in want_reply],err.read_text(),out.read_text()[-500:]);
    for data in actual:
     decoded=cs.ColdArchiveStatusResponse.FromString(data)if is_custom else ms.KaspadResponse.FromString(data);assert ser(decoded)==data
     if is_custom:assert decoded.archival_only and decoded.skip_pow and decoded.recorded_candidate_only and not decoded.current_admission_allowed and not decoded.active_current_state_write_allowed and not decoded.current_spendability_known and not decoded.actual_live_receive_claim and not decoded.current_virtual_authority and decoded.inverse_exact==(rev==2)
    wait_line(child,out,rf'^COLD SCOPE6 RPC CONNECTION {k} CLOSED PID {child.pid}$');check_all();records.append(dict(revision=rev,case=name,grpc_status=want_code,actual_responses=len(actual),exact_response_hashes=[sha(x)for x in actual],original_state_files_unchanged=len(want[rev]),recorded_candidate_files_unchanged=len(obs_digest),separate_native_server_pid=child.pid,client_pid=os.getpid()));print(rev,name,'grpc',want_code,'responses',len(actual),flush=True)
   assert child.wait(timeout=90)==0 and not err.read_text() and 'readOnly=true currentAdmission=false'in out.read_text()
  finally:
   if child.poll()is None:child.kill();child.wait(timeout=10)
 check_all();summary.append(dict(revision=rev,row=z['row'],joint_generation=pin,root=z['root'],selected_records=len(z['selectedIDs']),utxos=z['count'],official_refusals=2,custom_status_summary_pin=cs.ColdArchiveStatusResponse.FromString(custom_reply(rev,5)).summary_pin.hex(),server_pid=child.pid))
# Wrong pin, local wrong companion, stale high revision at inverse marker,
# and writer command attempts must refuse before an actual socket opens.
preflight=[];bad=W/'wrong-companion.bin';b=extra.read_bytes();bad.write_bytes(b[:-1]+bytes([b[-1]^1]));tape=W/'preflight.bin'
for name,rev,cp,j,side,candidate,override,action,code in [('wrong_candidate',1,maps[1],copies[1],extra,'11'*32,None,'serve-status',2),('wrong_companion',1,maps[1],copies[1],bad,None,None,'serve-status',2),('stale_high_at_inverse',1,maps[2],copies[2],extra,None,None,'serve-status',2),('wrong_active_generation',2,maps[2],copies[2],extra,None,'22'*32,'serve-status',2),('writer_action',1,maps[1],copies[1],extra,None,None,'reverse',3)]:
 query_tape(tape,rev,candidate,override);q=sp.run(command(rev,cp,j,tape,side,1,action),cwd=W,capture_output=True,text=True,timeout=180);assert q.returncode==code and not q.stdout and 'READY'not in q.stderr,(name,q.returncode,q.stdout,q.stderr);check_all();preflight.append(dict(case=name,exit=q.returncode,no_listener=True,unchanged=True));print('preflight',name,q.returncode,'no listener',flush=True)
# An actual separate content-corruption copy may not open a listener.
damage=W/'old-object-corruption';damage.mkdir();dj=damage/'joint';actual=tree(copies[2]);
for n,b in actual.items():(damage/('joint-'+n)).write_bytes(b)
f=damage/('joint-'+g[0]['stateObjects'][0]);b=f.read_bytes();f.write_bytes(b[:-1]+bytes([b[-1]^1]));before=hashes(dj);query_tape(tape,2);q=sp.run(command(2,maps[2],dj,tape,extra,1),cwd=W,capture_output=True,text=True,timeout=180);assert q.returncode==2 and not q.stdout and 'READY' not in q.stderr and hashes(dj)==before;preflight.append(dict(case='old_immutable_redo_corrupt',exit=2,no_listener=True,unchanged=True));print('preflight old immutable redo corrupt',q.returncode,'no listener',flush=True)
check_all();receipt=dict(scope='Actual no-acquisition private scope6 cold archive status from reset-derived native persisted joint and recorded candidate stores; exact prior independent official and custom protobuf responses',native_binary_sha256=sha(a.binary.read_bytes()),actual_prior_receipt_sha256=sha((A/'joint-receipt.json').read_bytes()),fresh_isolated_namespace=True,external_route=False,public_peer=False,acquisition_peer_dialed=False,read_only=True,current_admission=False,total_native_rpc_connections=len(records),total_official_responses=sum(r['actual_responses']for r in records if r['case']=='official_archive_sink_and_typed_current_refusals'),total_custom_responses=sum(r['actual_responses']for r in records if r['case']=='explicit_status'),zero_response_negative_connections=sum(r['actual_responses']==0 for r in records),cases=records,preflights=preflight,archived_states=summary,original_final_state_files_unchanged=len(orig_digest),original_candidate_files_unchanged=len(obs_digest),native_server_count=2)
(W/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print('PASS',len(records),'real native h2c RPC connections and',len(preflight),'preflight refusals; original and both copies unchanged',flush=True)
