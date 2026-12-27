"""Independent pinned Rust archived color semantics and original reward regression.
Oracle uses direct-parent topological earliest-merger search in actual archived
source from the prior independent test; never native result as expected input."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,struct,subprocess as S
H=Path(__file__).resolve().parent
CURRENT='/protowire.RPC/MessageStream';PREFIX='/blood.archive.v1.ChainArchive/MessageStream_'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):b=p.read_bytes();assert sha(b)==h,p;return b
def fr(b):return struct.pack('>BI',0,len(b))+b
def unframe(b):
 out=[];p=0
 while p<len(b):
  assert len(b)-p>=5;flag,n=struct.unpack_from('>BI',b,p);p+=5
  assert flag==0 and 0<n<=4096 and n<=len(b)-p
  out.append(b[p:p+n]);p+=n
 return out
def run(exe,writer,base,root,rust,prior,query,rpc,dispatch,reward,outer):
 assert os.readlink('/proc/self/ns/net')!=outer
 for line in (H/'RUST-SOURCE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');pin(rust/n,h)
 for line in (H/'REWARD-PRIOR-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');pin(reward/n,h)
 original,proto,roundtrip,error,reward_request,reward_expected,ids=runpy.run_path(str(reward/'verify_reward_rpc.py'))['oracle'](root,rust,prior,query,rpc)
 def request(n,h):return proto('KaspadRequest',f'id:{n} getCurrentBlockColorRequest {{hash:"{h}"}}')
 def merger_error(n,h):return error(n,'getCurrentBlockColorResponse',f"Block {h.lower()} doesn't have any merger block.")
 def color_case(n,row,tip):
  h=ids[row];_,_,rc=reward_expected(n,row,tip)
  c=rc['color']
  if c=='UNKNOWN':ans=merger_error(n,h)
  else:ans=proto('KaspadResponse',f'id:{n} getCurrentBlockColorResponse {{blue:{str(c=="BLUE").lower()}}}')
  return request(n,h),ans,dict(row=row,tip=tip,color=c,merger=rc.get('merger'),mergerHash=rc.get('mergerHash'))
 f=root/'node-rpc-genesis-parity/FIXTURES.json'
 row=next(x for x in (dispatch/'CURRENT-SOURCE-SHA256.txt').read_text().splitlines() if x.endswith('node-rpc-genesis-parity/FIXTURES.json'));fix=json.loads(pin(f,row.split()[0]))
 current=[(bytes.fromhex(x['request']),bytes.fromhex(x['response']))for x in fix['pairs']]
 base.mkdir();req_path=base.parent/'request.grpc';checks=[];colors=[];calls=0;reward_count=0
 files=['qualified.idx','active.cp','active.wal']
 def snap():return {n:(base/n).read_bytes()for n in files if (base/n).exists()}
 def write(mode):
  nonlocal calls
  p=S.run([str(writer),mode],cwd=base,capture_output=True,timeout=120);calls+=1
  assert p.returncode==0 and p.stdout==b'OK_PRIVATE_WRITER\n' and not p.stderr
  checks.append(dict(case='separate fixture writer '+mode,files={n:sha(v)for n,v in snap().items()}))
 def batch(name,path,pairs,err=None):
  nonlocal calls
  raw=b''.join(fr(a)for a,_ in pairs);before=snap();req_path.write_bytes(raw)
  p=S.run([str(exe),path,str(req_path)],cwd=base,capture_output=True,timeout=120);calls+=1
  assert snap()==before,name
  if err:
   assert p.returncode==2 and not p.stdout and p.stderr.decode().strip()==err,(name,p.returncode,p.stdout[:80],p.stderr)
   checks.append(dict(case=name,path=path,request_sha=sha(raw),refusal=err,files_unchanged=True));return
  ans=b''.join(fr(x)for _,x in pairs)
  assert p.returncode==0 and not p.stderr and p.stdout==ans,(name,p.returncode,p.stderr,sha(p.stdout),sha(ans))
  responses=unframe(p.stdout);assert len(responses)==len(pairs)
  for b in responses:roundtrip(b)
  checks.append(dict(case=name,path=path,request_sha=sha(raw),response_sha=sha(p.stdout),messages=len(responses),response_bytes=len(p.stdout),official_roundtrip=True,files_unchanged=True))
 for j,mode in enumerate(('init','advance','sibling')):
  write(mode);g=original['generations'][j];tip=g['view']['row'];path=PREFIX+g['view']['readIdentity'];color_pairs=[];reward_pairs=[]
  for row in range(213,223):
   req,ans,r=color_case(400+row,row,tip);colors.append(r);color_pairs.append((req,ans))
   req,ans,_=reward_expected(600+row,row,tip);reward_pairs.append((req,ans))
  batch(f'actual archived color at selected tip {tip}',path,color_pairs)
  # No regression from sharing the original receipt traversal for reward.
  batch(f'original exact reward regression at selected tip {tip}',path,reward_pairs);reward_count+=len(reward_pairs)
  batch(f'current prior exact parity after archive queries at {tip}',CURRENT,current)
  batch('current color method unsupported, no partial current output',CURRENT,[current[0],(color_pairs[0][0],None)],err='unsupported')
  if j:batch('stale archive color identity refuses',PREFIX+original['generations'][j-1]['view']['readIdentity'],[color_pairs[0]],err='stale archive identity')
  # Actual retained sink has no later merger, including uppercase canonicalization.
  batch('uppercase real sink hash is canonicalized in original error',path,[(request(800+j,ids[tip].upper()),merger_error(800+j,ids[tip]))])
 g=original['generations'][-1];path=PREFIX+g['view']['readIdentity']
 batch('earlier row outside bounded color coverage and unknown archive hash',path,[
   (request(810,ids[212]),error(810,'getCurrentBlockColorResponse','archival color context outside bounded receipt coverage')),
   (request(811,'ff'*32),merger_error(811,'ff'*32))])
 bad=proto('KaspadRequest','id:812 getCurrentBlockColorRequest {hash:"bad"}')
 batch('malformed color hash after valid frame, no partial output',path,[(request(813,ids[220]),None),(bad,None)],err='malformed request')
 # Empty oneof body / duplicate hash input rejected strictly before any output.
 bad2=proto('KaspadRequest','id:814 getCurrentBlockColorRequest {}')
 batch('missing color hash, no output',path,[(bad2,None)],err='malformed request')
 r220=[x for x in colors if x['row']==220];assert len(r220)==3 and r220[0]['color']=='UNKNOWN'
 assert r220[1]['color']=='BLUE' and r220[1]['merger']==222 and r220[2]['color']=='BLUE' and r220[2]['merger']==221
 blue=[x for x in colors if x['color']=='BLUE'];unknown=[x for x in colors if x['color']=='UNKNOWN'];assert blue and unknown and len(blue)+len(unknown)==len(colors)
 return dict(scope='official GetCurrentBlockColor archived original complete bounded rows213–222 only, read-only, no current authority',
   actual_native_processes=calls,real_scoped_color_responses=len(colors),blue_color_responses=len(blue),merger_not_found_responses=len(unknown),red_color_responses=0,
   original_known_unknown_uppercase_checks=3,exact_reward_regression_replies=reward_count,existing_current_parity_replies=42,current_color_refusals=3,read_only_disk_mutations=0,
   original_color_receipts=colors,checks=checks)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('exe','writer','out','blood-port','rust','prior','query','rpc','dispatch','reward'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--outer',required=True);a=p.parse_args()
 result=run(*(getattr(a,n).resolve() for n in ('exe','writer','out','blood_port','rust','prior','query','rpc','dispatch','reward')),a.outer)
 (a.out.parent/'color-receipt.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('PASS',result['actual_native_processes'],'native processes',result['real_scoped_color_responses'],'color messages',result['blue_color_responses'],'blue',result['merger_not_found_responses'],'merger errors',result['exact_reward_regression_replies'],'unchanged reward responses')
