#!/usr/bin/env python3
"""Fresh isolated read-only native processes over actual scope6 + candidate stores."""
from pathlib import Path
import argparse,json,hashlib,os,subprocess,time,sys
from physical_oracle import candidate,joint,rawtree,sha
from make_query import tape
H=Path(__file__).resolve().parent;P=H.parent
def tree(prefix):
 d={}
 for p in prefix.parent.glob(prefix.name+'-*'):
  k=p.name[len(prefix.name)+1:];d[k]=('link',str(p.readlink()))if p.is_symlink()else('file',sha(p.read_bytes()))
 return d
def main():
 a=argparse.ArgumentParser()
 for n in ('reader','local','supplement','actual-candidate','actual-joint','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace
 assert len(Path('/proc/net/route').read_text().splitlines())<=1 and {l.split(':',1)[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()if ':' in l}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 t0=time.monotonic();C,CB,EV=candidate(o.actual_candidate);J,JB,HIST,UT,CHAIN=joint(o.actual_joint)
 G=J['generations'];c=C['generations'][-1];fix=json.loads((P/'archive-dynamic-admission/FIXTURES.json').read_text())
 assert sha(o.local.read_bytes())==C['source']==fix['local_prefix_pin']and sha(o.supplement.read_bytes())==fix['supplement_sha256']
 original=(tree(o.actual_candidate),tree(o.actual_joint));inputs=[sha(o.local.read_bytes()),sha(o.supplement.read_bytes())]
 o.run_root.mkdir();cases=[]
 def ccopy(label,revision=13):
  b=o.run_root/label;b.mkdir();p=b/'candidate'
  for g in C['generations'][:revision+1]:
   n='candidate-manifest-'+g['digest'];(b/('candidate-'+n)).write_bytes(CB[n])
  for e in C['edges'][:C['stops'][revision]]:
   n='candidate-object-'+e['object'];(b/('candidate-'+n)).write_bytes(CB[n])
  if revision==13:ptr=CB['candidate-active']
  else:
   t=b'KBDPTR01'+bytes.fromhex(C['generations'][revision]['digest']);ptr=t+hashlib.sha256(t).digest()
  (b/'candidate-candidate-active').write_bytes(ptr);return p
 def jcopy(label,revision=2,partial=False):
  b=o.run_root/label;b.mkdir();p=b/'joint';names=set()
  for g in G[:revision+1]:
   names.update(g['stateObjects']);names.add('manifest-'+g['digest']);names.add('joint-manifest-'+g['jointGeneration']);names.update('chain-page-'+x['digest']for x in g['mapPages'])
  if partial:n=G[revision+1];names.update(n['stateObjects']);names.add('manifest-'+n['digest']);names.add(n['changedMapObjects'][0])
  for n in names:(b/('joint-'+n)).write_bytes(JB[n])
  (b/'joint-active.manifest').write_bytes(JB['joint-manifest-'+G[revision]['jointGeneration']]);return p
 cp=ccopy('actual-candidate-copy');jp=jcopy('actual-joint-copy')
 def expect(rev,active,mode,q):
  g=G[rev];r=UT[rev];path=CHAIN[rev]
  z=dict(mode='active-archive'if mode else'historical-archive',archiveScope=6,candidateGeneration=c['digest'],candidateTranscript=c['transcriptPin'],candidateReport=c['reportPin'],activeJointGeneration=G[active]['jointGeneration'],jointGeneration=g['jointGeneration'],stateGeneration=g['stateGeneration'],row=g['row'],revision=rev,blockId=g['id'],root=g['root'],sequence=g['sequence'],utxoRows=g['count'],highest=g['highest'],checkpointPin=g['checkpointPin'],archivalOnly=True,recordedCandidateOnly=True,actualLiveReceiveClaim=False,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False,currentSpendabilityKnown=False)
  tag=q[0]
  if tag=='status':z.update(kind=tag,proofReceipt=g['proofReceipt'],chainSource=g['chainSource'],pathPin=g['pathPin'],orderedDigest=HIST[rev]['orderedDigest'],inverseUtxoExact=active==2,inverseMapExact=active==2,localExtraRow=319,localExtraSelected=False,history=HIST[:active+1])
  elif tag=='height':z.update(kind=tag,requestedHeight=q[1],id=path[q[1]]if q[1]<len(path)else None)
  elif tag=='id':z.update(kind=tag,requestedId=q[1],height=path.index(q[1])if q[1]in path else None)
  elif tag=='lookup':
   k=bytes.fromhex(q[1])+q[2].to_bytes(4,'little');z.update(kind=tag,transactionId=q[1],index=q[2],canonicalUtxo=next((v.hex()for v in r if v[:36]==k),None))
  elif tag=='chainPage':
   off,lim=q[1:];n=min(len(path),off+lim);z.update(kind=tag,offset=off,total=len(path),returned=n-off,nextOffset=n if n<len(path)else None,entries=[dict(height=i,id=path[i])for i in range(off,n)])
  else:
   off,lim=q[1:];n=min(len(r),off+lim);z.update(kind=tag,offset=off,total=len(r),returned=n-off,nextOffset=n if n<len(r)else None,canonicalUtxos=[v.hex()for v in r[off:n]])
  return z
 def run(label,rev=2,active=2,mode=True,qs=None,cpfx=cp,jpfx=jp,error=None,candidate_pin=None,active_pin=None,joint_pin=None,state_pin=None,checkpoint=None,tape_override=None,alter=None,current=False):
  b=o.run_root/('case-'+label);b.mkdir();before=(tree(cpfx),tree(jpfx));qs=qs or[['status']]
  g=G[rev];q=tape(candidate_pin or c['digest'],active_pin or G[active]['jointGeneration'],joint_pin or g['jointGeneration'],state_pin or g['stateGeneration'],checkpoint or g['checkpointPin'],rev,mode,qs)
  if tape_override:q=tape_override(q)
  qf=b/'query.bin';qf.write_bytes(q);l=o.local;sup=o.supplement
  if alter:
   f=l if alter=='local'else sup;x=f.read_bytes();bad=b/'altered.bin';bad.write_bytes(x[:-1]+bytes([x[-1]^1]))
   if alter=='local':l=bad
   else:sup=bad
  cmd=[str(o.reader),'query',str(cpfx),str(jpfx),str(l),str(sup),str(qf),'--current'if current else'--archive-skip-pow-only']
  t=time.monotonic();z=subprocess.run(cmd,cwd=b,env={'PATH':'/usr/bin:/bin','HOME':str(b),'TMPDIR':str(b),'LANG':'C'},stdin=subprocess.DEVNULL,capture_output=True,timeout=240)
  (b/'stdout.jsonl').write_bytes(z.stdout);(b/'stderr').write_bytes(z.stderr)
  assert before==(tree(cpfx),tree(jpfx)) and original==(tree(o.actual_candidate),tree(o.actual_joint)) and inputs==[sha(o.local.read_bytes()),sha(o.supplement.read_bytes())]
  if error:
   rc,msg=error;assert z.returncode==rc and not z.stdout and z.stderr==msg,(label,z.returncode,z.stderr,z.stdout[:1000])
  else:
   ex=[expect(rev,active,mode,x)for x in qs];assert z.returncode==0 and not z.stderr,(label,z.returncode,z.stderr,z.stdout[:1000])
   actual=[json.loads(l)for l in z.stdout.splitlines()]
   assert actual==ex,(label,[(k,actual[0].get(k),ex[0].get(k))for k in ex[0]if actual[0].get(k)!=ex[0].get(k)][:3])
  cases.append(dict(case=label,return_code=z.returncode,diagnostic=z.stderr.decode().strip(),query_count=len(qs),candidate_files=len(before[0]),joint_files=len(before[1]),physical_bytes_unchanged=True,stdout_sha256=sha(z.stdout),query_sha256=sha(q),duration=round(time.monotonic()-t,3),no_partial_output=error is not None))
  print('PASS',label,len(qs),'queries',len(before[0]),len(before[1]),'files',flush=True)
  return [json.loads(l)for l in z.stdout.splitlines()]
 def key(x):return ['lookup',x[:32].hex(),int.from_bytes(x[32:36],'little')]
 side=fix['checkpoints']['319']['id'];high=G[1]['id'];oldkey=next(x for x in UT[0]if x[:36]not in {v[:36]for v in UT[1]});newkey=next(x for x in UT[1]if x[:36]not in {v[:36]for v in UT[0]})
 def batch(rev):
  return [['status'],['chainPage',0,128],['chainPage',len(CHAIN[rev]),1],['height',0],['height',len(CHAIN[rev])-1],['height',len(CHAIN[rev])],['id',side],['id',high],['id',CHAIN[rev][0]],key(oldkey),key(newkey),['lookup','00'*32,0]]+[['utxoPage',i,128]for i in range(0,len(UT[rev]),128)]+[['utxoPage',len(UT[rev]),1]]
 for rev in (0,1,2):
  res=run('all-physical-rows-and-chain-'+str(rev),rev=rev,mode=rev==2,qs=batch(rev))
  assert [bytes.fromhex(x)for z in res if z['kind']=='utxoPage'for x in z['canonicalUtxos']]==UT[rev]
  assert [x['id']for z in res if z['kind']=='chainPage'for x in z['entries']]==CHAIN[rev]
 run('cold-active-repeat',qs=[['status'],['chainPage',65,8],['utxoPage',200,8],['id',high],key(newkey)])
 highcopy=jcopy('genuine-high-copy',1);run('physical-high-active-before-inverse',rev=1,active=1,jpfx=highcopy,qs=[['status'],['height',108],['id',high],key(newkey)])
 lowcopy=jcopy('genuine-low-partial-copy',0,True);run('physical-low-partial-before-publish',rev=0,active=0,jpfx=lowcopy,qs=[['status'],['id',high],key(oldkey)])
 run('historical-as-active-refused',rev=1,error=(2,b'JointStore\n'))
 run('wrong-candidate-pin',candidate_pin='11'*32,error=(2,b'Candidate\n'))
 run('wrong-active-joint-pin',active_pin='22'*32,error=(2,b'JointStore\n'))
 run('wrong-state-pin',state_pin='33'*32,error=(2,b'JointStore\n'))
 run('wrong-query-joint-pin',joint_pin='44'*32,error=(2,b'JointStore\n'))
 run('wrong-checkpoint-pin',checkpoint='55'*32,error=(2,b'JointStore\n'))
 run('stale-valid-joint-pointer',jpfx=highcopy,error=(2,b'JointStore\n'))
 run('unpublished-high-state',rev=1,active=0,mode=False,jpfx=lowcopy,error=(2,b'JointStore\n'))
 bad=ccopy('incomplete-candidate-copy',7);run('incomplete-candidate-active',cpfx=bad,error=(2,b'Candidate\n'))
 bad=ccopy('corrupt-candidate-copy');f=bad.parent/('candidate-candidate-object-'+C['edges'][25]['object']);p=f.read_bytes();f.write_bytes(p[:-1]+bytes([p[-1]^1]));run('corrupt-persisted-candidate-body',cpfx=bad,error=(2,b'Candidate\n'))
 bad=ccopy('missing-candidate-generation-copy');(bad.parent/('candidate-candidate-manifest-'+C['generations'][3]['digest'])).unlink();run('missing-candidate-history',cpfx=bad,error=(2,b'Candidate\n'))
 bad=jcopy('corrupt-map-copy');f=bad.parent/('joint-chain-page-'+G[-1]['mapPages'][0]['digest']);p=f.read_bytes();f.write_bytes(p[:-1]+bytes([p[-1]^1]));run('corrupt-map-page',jpfx=bad,error=(2,b'JointStore\n'))
 bad=jcopy('missing-map-copy');(bad.parent/('joint-chain-page-'+G[1]['mapPages'][0]['digest'])).unlink();run('missing-old-map-page',jpfx=bad,error=(2,b'JointStore\n'))
 bad=jcopy('corrupt-old-state-copy');f=bad.parent/('joint-'+G[0]['stateObjects'][0]);p=f.read_bytes();f.write_bytes(p[:-1]+bytes([p[-1]^1]));run('corrupt-old-utxo-object',jpfx=bad,error=(2,b'JointStore\n'))
 bad=jcopy('corrupt-old-joint-copy');f=bad.parent/('joint-joint-manifest-'+G[1]['jointGeneration']);p=f.read_bytes();f.write_bytes(p[:-1]+bytes([p[-1]^1]));run('corrupt-old-joint-manifest',jpfx=bad,error=(2,b'JointStore\n'))
 bad=jcopy('same-bytes-map-link-copy');f=bad.parent/('joint-chain-page-'+G[-1]['mapPages'][0]['digest']);p=f.read_bytes();f.unlink();(bad.parent/'same-page').write_bytes(p);f.symlink_to('same-page');run('same-byte-map-symlink',jpfx=bad,error=(2,b'JointStore\n'))
 run('wrong-local-archive',alter='local',error=(2,b'Local\n'))
 run('wrong-row319-complement',alter='complement',error=(2,b'Complement\n'))
 run('later-invalid-chain-page-no-partial',qs=[['status'],['chainPage',99999,2]],error=(2,b'ChainPage\n'))
 run('later-invalid-utxo-page-no-partial',qs=[['status'],['utxoPage',99999,2]],error=(2,b'UtxoPage\n'))
 run('malformed-trailing-tape',tape_override=lambda q:q+b'\x00',error=(2,b'Query\n'))
 run('overbound-tape-limit',qs=[['chainPage',0,1]],tape_override=lambda q:q[:-2]+b'\x81\x00',error=(2,b'Query\n'))
 run('explicit-current-refused',current=True,error=(3,b''))
 assert original==(tree(o.actual_candidate),tree(o.actual_joint));assert len(Path('/proc/net/route').read_text().splitlines())<=1
 result=dict(scope='actual persisted dynamic recorded candidate and separate original archival scope6 joint cold native reader',reader_sha256=sha(o.reader.read_bytes()),candidate_generation=c['digest'],candidate_transcript=c['transcriptPin'],candidate_report=c['reportPin'],joint_generation=G[-1]['jointGeneration'],actual_observations=len(EV),native_cases=len(cases),positive_cases=sum(x['return_code']==0 for x in cases),negative_cases=sum(x['return_code']!=0 for x in cases),elapsed_seconds=round(time.monotonic()-t0,3),candidate_files=len(CB),joint_files=len(JB),candidate_file_hashes={n:sha(v)for n,v in sorted(CB.items())},joint_file_hashes={n:sha(v)for n,v in sorted(JB.items())},history=HIST,complete_canonical_rows_and_selected_chain_queries_match=True,inverse_utxo_exact=True,inverse_map_exact=True,network_namespace_separate=True,no_external_route=True,source_bytes_unchanged=True,actual_stores_unchanged=True,actual_live_receive_claim=False,current_admission=False,active_current_write=False,current_spendability_known=False,cases=cases)
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS',len(cases),'fresh native scope6 offline processes',result['elapsed_seconds'],'seconds',flush=True)
if __name__=='__main__':main()
