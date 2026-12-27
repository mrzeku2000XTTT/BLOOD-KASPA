"""Exact prior stage; new native node-query CLI; official protoc binary differential."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,gzip
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
PARENT_STAGE='fcd6ed5ea5f14fdcdf7b670828913bba507d3732f3f1a0d1c5abee4713ca8836'
PARENT_VECTOR='60d41073e9a4e1a48d18145b9743f9952a5bce98e27d7e3d7843736ba7c91292'
def verify(cold,w,source,main,rust,blood,protoc,receipt):
 cold=cold.resolve();source=source.resolve();main=main.resolve();rust=rust.resolve();w=w.resolve();blood=blood.resolve();protoc=protoc.resolve()
 w.mkdir(parents=True,exist_ok=False);ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 # Verify the actual just-published parent at current main.
 head=subprocess.check_output(['git','-C',str(main),'rev-parse','e92799b^{commit}'],text=True).strip();assert head=='e92799b88f240d2413a6d310ac3ae37d7d09b0a5'
 original=subprocess.check_output(['git','-C',str(main),'show',head+':blood-port/archive-qualified-smt-joint-store/PACKAGE-SHA256.txt'])
 assert hashlib.sha256(original).hexdigest()=='4a7898e51301a682146fa965de0b4145f6d9d89e31cf3d47e199affeeda8e2f8'
 # Copy only exact prior verified ledger material, not its database or compiler output.
 stage=cold/'STAGED-SHA256.txt';assert sha(stage)==PARENT_STAGE
 for line in stage.read_text().splitlines():
  digest,name=line.split('  ',1);p=Path(name);assert not p.is_absolute()and'..'not in p.parts
  f=cold/'ws'/p;assert sha(f)==digest;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 vfile=cold/'vectors/vectors.json';assert sha(vfile)==PARENT_VECTOR;vec=json.loads(vfile.read_text())
 app=ws/'archive-node-query';app.mkdir()
 for n in ['main.blood','tests.blood','package.blood']:shutil.copyfile(H/n,app/n)
 shutil.copyfile(H/'query_binding.blood',ws/'virtual/query_binding.blood')
 m=ws/'workspace.blood';txt=m.read_text();assert txt.count('"smt"]')==1;m.write_text(txt.replace('"smt"]','"smt","archive-node-query"]'))
 (w/'STAGED-SHA256.txt').write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 iso=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL'];cmd=iso+[str(blood),'--db',str(w/'compiler-db')]
 report={'scope':'Offline native archive-only node query using real accepted archive disk image and actual official KaspadRequest/KaspadResponse messages; not gRPC/networking or synchronization','main':head,'original':'2607c4629fe3eddad4e957247c6955358fc96e04','prior_stage':PARENT_STAGE,'prior_vectors_sha256':PARENT_VECTOR,'runs':[],'cases':[]}
 def run(name,a):
  z=subprocess.run(cmd+a,env=env,cwd=ws,capture_output=True,text=True,timeout=900);out=z.stdout+z.stderr;(logs/(name+'.txt')).write_text(out)
  assert z.returncode==0,(name,out)
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  if a[0]=='lint':assert '0 lint findings'in out
  report['runs'].append(dict(case=name,code=z.returncode,output=out.replace(str(w),'<work>')));print('PASS',name,flush=True)
 run('check',['check','archive-node-query']);run('lint',['lint','archive-node-query'])
 run('vm-parser',['test','archive-node-query','--engine','vm','-k','strict official','--timeout','600'])
 run('native-parser',['test','archive-node-query','--engine','native','--release','-k','strict official','--timeout','600'])
 run('native-sealed-state',['test','virtual','--engine','native','--release','-k','joint archive native sealed','--timeout','900'])
 bin=w/'bloodkaspad-archive-query';run('build-node-cli',['build','kaspa.archive_node_query.main','--release','-o',str(bin)])
 db=ws/'joint-physical.current';base=ws/'joint-base-reference.test';headers=ws/'headers.bin'
 assert sha(db)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f' and sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94'
 # Official compiler checks both envelopes against the exact pinned schemas,
 # independent of Blood request/response byte implementation.
 schema=rust/'rpc/grpc/core/proto';rpc=schema/'rpc.proto';msg=schema/'messages.proto'
 assert sha(rpc)=='0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'
 assert sha(msg)=='d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e'
 for n in ['rpc.proto','messages.proto']:
  assert (source/'rpc/grpc/core/proto'/n).read_bytes()==(schema/n).read_bytes()
 def pb(mode,typ,value):return subprocess.check_output(iso+[str(protoc),f'-I{schema}',f'--{mode}=protowire.{typ}','messages.proto'],input=value,env=env,timeout=30)
 def q(b):return '"'+''.join('\\%03o'%x for x in b)+'"'
 def hx(s):return bytes.fromhex(s)
 with gzip.open(source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','rt')as f:
  cfg=json.loads(next(f));heads=[json.loads(next(f))['header']for _ in range(661)]
 assert cfg['skip_proof_of_work']
 pins=json.loads((source/'blood-port/archive-qualified-smt-batch/FIXTURES.json').read_text())['case']['steps']
 pmap={r:dict(block=hx(heads[r]['hash']),parent=hx(heads[p]['acceptedIdMerkleRoot']),shortcut=hx(heads[456]['acceptedIdMerkleRoot']),payload=hx(s['metadata']['payload'])) for r,p,s in [(657,655,pins[0]),(660,657,pins[1])]}
 work=w/'inputs';work.mkdir()
 def request(row,key,ident):
  return pb('encode','KaspadRequest',f'id: {ident} getSeqCommitLaneProofRequest {{blockHash:{q(pmap[row]["block"])} laneKey:{q(key)}}}'.encode())
 def response(v,ident):
  p=pmap[v['row']];body=f'smtProof:{q(hx(v["proof"]))}'
  if v['tip']is not None:body+=f' laneTip:{q(hx(v["tip"]))} laneBlueScore:{v["score"]}'
  body+=f' payloadAndCtxDigest:{q(p["payload"])} parentSeqCommit:{q(p["parent"])} inactivityShortcut:{q(p["shortcut"])}'
  return pb('encode','KaspadResponse',f'id:{ident} getSeqCommitLaneProofResponse {{{body}}}'.encode())
 cases=0
 def call(label,argv,expected=None,negative=False):
  nonlocal cases
  z=subprocess.run(iso+[str(bin)]+[str(x)for x in argv],cwd=work,env=env,capture_output=True,timeout=60)
  if negative:assert z.returncode==2 and not z.stdout and z.stderr,(label,z.returncode,z.stdout,z.stderr)
  else:assert z.returncode==0 and z.stdout==expected,(label,z.returncode,z.stdout.hex(),None if expected is None else expected.hex(),z.stderr)
  report['cases'].append(dict(case=label,rc=z.returncode,response_sha256=hashlib.sha256(z.stdout).hexdigest(),bytes=len(z.stdout),stderr=z.stderr.decode(errors='replace')))
  cases+=1
 def args(image,header,rq):return ['--archive-skip-pow-only','get-seq-commit-lane-proof',image,header,rq]
 def save(n,raw):p=work/n;p.write_bytes(raw);return p
 for i,v in enumerate(vec):
  row=v['row'];ident=2**64-1 if i==0 else i+1;key=hx(v['key']);rq=save(f'req-{i}.bin',request(row,key,ident));expected=response(v,ident)
  decoded=pb('decode','KaspadResponse',expected);assert b'getSeqCommitLaneProofResponse' in decoded and b'error {'not in decoded
  call(f'final-{row}-{i}',args(db,headers,rq),expected)
  if row==657:call(f'old-{row}-{i}',args(base,headers,rq),expected)
 # Eight independent request/framing and archive-scope controls plus
 # file-bound corruption controls, all rejected without a response.
 v=vec[0];rq=save('normal.bin',request(v['row'],hx(v['key']),7));raw=rq.read_bytes()
 def neg(name,image=db,header=headers,req=rq,alternate=None):call(name,args(image,header,req)if alternate is None else alternate,negative=True)
 neg('missing-explicit-archive-flag',alternate=args(db,headers,rq)[1:])
 neg('unsupported-method',alternate=['--archive-skip-pow-only','get-block-template',db,headers,rq])
 neg('extra-arg',alternate=args(db,headers,rq)+['unexpected'])
 neg('duplicate-id-and-payload',req=save('dup.bin',raw+raw))
 neg('truncated-request',req=save('trunc.bin',raw[:-1]))
 neg('oversized-request',req=save('oversize.bin',raw+b'\0'*200))
 neg('noncanonical-id-varint',req=save('noncanon.bin',bytes([168,6,135,0])+raw[3:]))
 neg('zero-id',req=save('zero.bin',raw[3:]))
 neg('future-660-on-base',image=base,req=save('future.bin',request(660,hx(v['key']),7)))
 # actual equal-state sibling656 and source parent655 both outside query authority.
 for row in [655,656]:
  p=pb('encode','KaspadRequest',f'id:7 getSeqCommitLaneProofRequest {{ blockHash:{q(hx(heads[row]["hash"]))} laneKey:{q(hx(v["key"]))} }}'.encode())
  neg(f'refuse-real-block-{row}',req=save(f'wrong-{row}.bin',p))
 neg('corrupt-image',image=save('badimage.bin',db.read_bytes()[:-1]))
 bad=bytearray(headers.read_bytes());bad[100]^=1
 neg('wrong-source',header=save('badheaders.bin',bad))
 linked=work/'linked';linked.symlink_to(db);neg('symlink-image',image=linked)
 linked=work/'linked-rq';linked.symlink_to(rq);neg('symlink-request',req=linked)
 before=report['cases'];assert cases==75,(cases,len(before))
 # Verify durable output inputs remain unchanged despite all read requests.
 assert sha(db)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f' and sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(headers)=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
 report.update(cli_successful_queries=60,negative_refusals=15,wire_proto_sha256=sha(msg),rpc_proto_sha256=sha(rpc),protoc_version=subprocess.check_output([str(protoc),'--version'],env=env,text=True).strip(),native_binary_sha256=sha(bin),stage_sha256=sha(w/'STAGED-SHA256.txt'),exact_original_response_bytes=True,images_unchanged=True,current_authority=False)
 receipt.write_text(json.dumps(report,indent=2)+'\n');print('PASS official protoc and actual native CLI complete',cases,flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ['cold','work','source','main','rust','blood','protoc','receipt']:a.add_argument('--'+n,type=Path,required=True)
 x=a.parse_args();verify(x.cold,x.work,x.source,x.main,x.rust,x.blood,x.protoc,x.receipt)
