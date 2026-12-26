#!/usr/bin/env python3
"""No peer receive; actual native joint-store read queries and fault cases."""
from pathlib import Path
import argparse,hashlib,json,os,struct,subprocess,time,runpy
from pack_actual import pack as capture_pack,CAP,R
from make_query import pack as tape
from physical_oracle import tree,physical_decode,J,source_headers
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 a=argparse.ArgumentParser()
 for n in ('exe','proof-prefix','state-prefix','source','plan','headers','metadata','local','out'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--actual-log',type=Path);a.add_argument('--outer-network-namespace',required=True);q=a.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=q.outer_network_namespace
 assert [x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
 assert not any(l and not l.startswith('Iface')for l in Path('/proc/net/route').read_text().splitlines())
 start=time.monotonic();out=q.out.resolve();assert not out.exists();out.mkdir(parents=True)
 raw=capture_pack(q.actual_log);raw_path=out/'actual459.bin';raw_path.write_bytes(raw)
 doc=json.loads((J/'oracle.json').read_text());receipt=json.loads(R.read_text());live=next(x for x in receipt['cases']if x['case']=='fresh-resume');assert live['consumer_code']==0 and live['raw_envelopes_equal_prior_capture'] and live['proof_files']==8 and live['state_files']==178
 p0=tree(q.proof_prefix);s0=tree(q.state_prefix);assert {n:sha(b)for n,b in sorted(p0.items())}==live['proof_hashes'] and {n:sha(b)for n,b in sorted(s0.items())}==live['state_hashes']
 # Independent exact immutable source oracle and actual physical decode both.
 x,objects=runpy.run_path(str(J/'oracle.py'),run_name='joint_independent_raw_expected')['build']();assert x==doc
 gen=doc['generations'];want=dict(objects,**{'active.manifest':objects['joint-manifest-'+gen[-1]['jointGeneration']]});assert s0==want
 actual=physical_decode(s0,doc);assert len(actual)==5;ids=source_headers();proof=live['archive_state']['proofGeneration'];active=gen[-1]['jointGeneration'];capture=json.loads(CAP.read_text());assert capture['pins']['packed_pin']==sha(raw)
 source_inputs=[q.source,q.plan,q.headers,q.metadata,q.local];old_inputs={p:sha(p.read_bytes())for p in source_inputs};assert sha(q.source.read_bytes())==capture['pins']['source_pin'] and sha(q.plan.read_bytes())==capture['pins']['trust_plan_pin']
 def copy(label,pdata=p0,sdata=s0):
  d=out/label;d.mkdir();pp=d/'proof';sp=d/'state'
  for pre,data in ((pp,pdata),(sp,sdata)):
   for n,b in data.items():(d/(pre.name+'-'+n)).write_bytes(b)
  return pp,sp
 pair=copy('copied-live');cases=[];positives=[]
 def t(rev,mode,queries,proofpin=proof,activepin=active,jointpin=None,statepin=None):
  g=gen[rev];return tape(proofpin,activepin,jointpin or g['jointGeneration'],statepin or g['stateGeneration'],mode,rev,queries)
 def expected(rev,mode,queries):
  g=gen[rev];path=actual[rev]['selected_ids'];context=dict(mode=mode+'-archive',proofGeneration=proof,activeJointGeneration=active,jointGeneration=g['jointGeneration'],stateGeneration=g['stateGeneration'],row=g['row'],revision=rev,blockId=g['id'],root=g['root'],sequence=g['sequence'],utxoRows=g['count'],highest=g['highest'],archivalOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False,currentSpendabilityKnown=False)
  rows=[]
  for query in queries:
   k=query[0];entry=dict(kind=k,**context)
   if k=='status':entry.update(chainSource=g['chainSource'],checkpointPin=g['checkpointPin'],pathPin=g['pathPin'],proofReceipt=g['proofReceipt'],wholeIdentity=live['archive_state']['identity'],capturePin=sha(raw),smtRoot=capture['pins']['smt_root_pin'])
   elif k=='height':n=query[1];entry.update(requestedHeight=n,id=path[n]if n<len(path)else None)
   elif k=='id':i=query[1];entry.update(requestedId=i,height=path.index(i)if i in path else None)
   elif k=='page':offset,limit=query[1:];end=min(offset+limit,len(path));entries=[dict(height=i,id=path[i])for i in range(offset,end)];entry.update(offset=offset,total=len(path),returned=len(entries),nextOffset=end if end<len(path)else None,entries=entries)
   else:raise AssertionError(k)
   rows.append(entry)
  return rows
 def run(label,data,pair0=pair,want=None,err=None,rc=2,capture_path=raw_path,inputs=source_inputs,flag='--archive-skip-pow-only'):
  pp,sp=pair0;old=(tree(pp),tree(sp));f=out/(label+'.query');f.write_bytes(data);start0=time.monotonic()
  cmd=[str(q.exe.resolve()),'query',str(pp),str(sp),*[str(x.resolve())for x in inputs],str(capture_path.resolve()),str(f),flag]
  r=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=240)
  assert (tree(pp),tree(sp))==old,(label,'store changed')
  if want is not None:
   assert r.returncode==0 and not r.stderr,(label,r.returncode,r.stderr,r.stdout[:400]);result=[json.loads(l)for l in r.stdout.splitlines()];assert result==want,(label,[(i,x,y)for i,(x,y)in enumerate(zip(result,want))if x!=y][:1]);assert r.stdout.endswith('\n')
   x=dict(case=label,code=0,results=len(result),output_sha256=sha(r.stdout.encode()),proof_files=len(old[0]),state_files=len(old[1]));positives.append((label,r.stdout))
  else:
   assert r.returncode==rc and not r.stdout and r.stderr.strip()==err,(label,r.returncode,r.stderr,r.stdout[:400],err);x=dict(case=label,code=rc,error=err or 'argument/read refusal',proof_files=len(old[0]),state_files=len(old[1]))
  x['elapsed_seconds']=round(time.monotonic()-start0,3);cases.append(x);print(x,flush=True)
  return r.stdout
 def queries(rev):
  path=actual[rev]['selected_ids'];n=len(path);sample=[('status',),('height',0),('height',n//2),('height',n-1),('height',n),('height',2**64-1)]
  sample += [('id',i)for i in [path[0],path[n//2],path[-1],ids[256],ids[257],ids[319],ids[320],'00'*32]]
  sample += [('page',i,32)for i in range(0,n,32)]+[('page',n,128),('page',n-1,1)]
  return sample
 active_q=queries(4);active_t=t(4,'active',active_q);w=expected(4,'active',active_q)
 first=run('actual-active',active_t,want=w);again=run('cold-active-identical',active_t,want=w);assert first==again
 for rev in range(5):
  z=queries(rev);run('historical-'+str(rev),t(rev,'historical',z),want=expected(rev,'historical',z))
 # All original selected paths reconstructed exactly from returned logical pages.
 for label,stdout in positives:
  rr=[json.loads(l)for l in stdout.splitlines()];idx=rr[0]['revision'];pages=[x for x in rr if x['kind']=='page'and x['offset']%32==0 and x['returned']>0]
  merged=[z['id']for x in pages for z in x['entries']];assert merged==actual[idx]['selected_ids']
 run('old-as-active',t(2,'active',[('status',)]),err='JointStore')
 run('stale-active-pin',t(4,'active',[('status',)],activepin=gen[1]['jointGeneration']),err='JointStore')
 run('wrong-query-pin',t(4,'historical',[('status',)],jointpin=gen[2]['jointGeneration']),err='JointStore')
 run('wrong-state-pin',t(4,'historical',[('status',)],statepin=gen[2]['stateGeneration']),err='JointStore')
 run('wrong-proof-pin',t(4,'active',[('status',)],proofpin='ab'*32),err='Binding')
 run('later-page-invalid-no-partial-output',t(4,'active',[('status',),('page',gen[4]['highest']+2,1)]),err='Page')
 # Tape and current mode negatives fail before expensive proof replay.
 short=active_t[:140];run('truncated-tape',short,err='Query');run('trailing-tape',active_t+b'\0',err='Query')
 run('malformed-mode',active_t[:136]+b'\x02'+active_t[137:],err='Query');run('malformed-revision',active_t[:137]+b'\x05'+active_t[138:],err='Query')
 run('zero-pin',active_t[:8]+bytes(32)+active_t[40:],err='Query');run('bad-kind',active_t[:140]+b'\xff'+active_t[141:],err='Query')
 h=active_t[:138]+struct.pack('<H',1);run('page-limit-zero',h+b'\4'+struct.pack('<QH',0,0),err='Query');run('page-limit-large',h+b'\4'+struct.pack('<QH',0,129),err='Query')
 h=active_t[:138]+struct.pack('<H',9);run('page-budget',h+(b'\4'+struct.pack('<QH',0,128))*9,err='Query');run('too-large-tape',bytes(2049),err='',rc=3)
 run('current-mode-refused',active_t,err='',rc=3,flag='--current-network')
 wrong=out/'changed-capture.bin';wrong.write_bytes(bytes([raw[0]^1])+raw[1:]);run('wrong-observed-capture',active_t,err='Capture',capture_path=wrong)
 # Real previously live-created bytes copied to isolated negative prefixes.
 def altered(label,name,kind='state',remove=False,replace=None):
  p,s=dict(p0),dict(s0);d=s if kind=='state'else p
  if remove:del d[name]
  elif replace is not None:d[name]=replace
  else:b=d[name];d[name]=bytes([b[0]^1])+b[1:]
  return copy(label,p,s)
 g=gen[-1];old=gen[0]
 run('corrupt-active-utxo-shard',active_t,pair0=altered('bad-utxo',g['objects'][0]),err='JointStore')
 run('missing-active-utxo-shard',active_t,pair0=altered('missing-utxo',g['objects'][1],remove=True),err='JointStore')
 run('corrupt-historical-map-page',active_t,pair0=altered('bad-old-map','chain-page-'+old['mapPages'][0]['digest']),err='JointStore')
 run('missing-active-map-page',active_t,pair0=altered('missing-map','chain-page-'+g['mapPages'][0]['digest'],remove=True),err='JointStore')
 run('corrupt-historical-joint-manifest',active_t,pair0=altered('bad-old-joint','joint-manifest-'+old['jointGeneration']),err='JointStore')
 run('valid-old-active-pointer-refused',active_t,pair0=altered('old-pointer','active.manifest',replace=s0['joint-manifest-'+gen[1]['jointGeneration']]),err='JointStore')
 proof_stage=next(n for n in p0 if n.startswith('stage-'));run('corrupt-proof-stage',active_t,pair0=altered('bad-proof',proof_stage,kind='proof'),err='ProofStore')
 assert tree(q.proof_prefix)==p0 and tree(q.state_prefix)==s0 and tree(pair[0])==p0 and tree(pair[1])==s0 and all(sha(p.read_bytes())==h for p,h in old_inputs.items())
 result=dict(scope='actual original archival joint store fresh offline native reader only',no_peer_receive=True,network_interfaces=['lo'],native_executable_sha256=sha(q.exe.read_bytes()),actual_capture_sha256=sha(raw),actual_live_receipt_sha256=sha(R.read_bytes()),source_joint_oracle_sha256=sha((J/'oracle.json').read_bytes()),physical_decoded=actual,case_count=len(cases),cases=cases,original_proof_files=len(p0),original_joint_state_files=len(s0),original_and_valid_copy_unchanged=True,active_repeat_output_sha256=sha(first.encode()),actual_typed_reader_open=True,active_current_state_write_allowed=False,current_admission_allowed=False,elapsed_seconds=round(time.monotonic()-start,3))
 (out/'verification.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS actual fresh native offline joint reader',len(cases),'checks; all actual store bytes unchanged',flush=True)
if __name__=='__main__':main()
