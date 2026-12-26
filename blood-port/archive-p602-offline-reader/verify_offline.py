#!/usr/bin/env python3
"""Independent actual native scope5 cold process (no sockets) query and negative tests."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,struct,subprocess,time,sys
from pack_actual import capture,TAPE_SHA
from make_query import tape
P=Path(__file__).resolve().parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n:n.to_bytes(8,'little')
def tree(prefix):
  out={}
  for q in prefix.parent.glob(prefix.name+'-*'):
   key=q.name[len(prefix.name)+1:]
   out[key]=('link',str(q.readlink()))if q.is_symlink()else('file',sha(q.read_bytes()))
  return out
def rawtree(prefix):
 return {x.name[len(prefix.name)+1:]:x.read_bytes()for x in prefix.parent.glob(prefix.name+'-*')}
def canonical(prefix):
 oracle=json.loads((P/'archive-p602-durable-oracle/oracle.json').read_text())
 proof=json.loads((P/'archive-p602-durable-oracle/PHYSICAL-VERIFICATION.json').read_text())
 parse=runpy.run_path(str(P/'archive-intermediate-joint-reader/physical_oracle.py'),run_name='independent_decoder')
 mu=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='independent_commitment')
 b=rawtree(prefix);G=oracle['generations'];expected=dict(oracle['immutable_objects'],**{'active.manifest':G[-1]['digest']})
 assert len(b)==52 and {n:sha(x)for n,x in b.items()}==expected
 rows=[];history=[]
 for g in G:
  m=b['manifest-'+g['digest']];assert sha(m)==g['digest'] and m[:8]==b'KBBSH001' and m[16]==5
  r=[]
  for i,name in enumerate(g['objects']):
   img,rs=parse['unpack_redo'](b[name],g['revision']);assert sha(img)==g['imageDigests'][i] and len(rs)==g['shardCounts'][i]
   for k,v in rs.items():
    assert 34<=len(k)<=37 and k[0]==27 and k[1]>>4==i and (len(k)==34 or k[-1])
    amt,sv,ln=struct.unpack_from('<QHQ',v);daa,coin=struct.unpack_from('<QB',v,18+ln)
    assert len(v)==28+ln and v[-1]==0 and coin in(0,1)
    r.append(k[1:33]+struct.pack('<IQQBHQ',int.from_bytes(k[33:],'little'),daa,amt,coin,sv,ln)+v[18:18+ln])
  r.sort(key=lambda x:x[:36]);payload=b''.join(le(len(x))+x for x in r)
  assert len(r)==g['count'] and len({x[:36]for x in r})==len(r) and mu['muhash'](r)==g['root']
  assert sha(le(len(r))+payload)==g['checkpointPin'] and sha(payload)==g['canonicalSortedDigest']
  removed,added=(len(set(rows[-1])-set(r)),len(set(r)-set(rows[-1])))if rows else(0,0)
  rows.append(r)
  history.append(dict(revision=g['revision'],row=g['row'],generation=g['digest'],previous=g['previous'],blockId=g['id'],root=g['root'],sequence=g['sequence'],utxoRows=g['count'],checkpointPin=g['checkpointPin'],orderedDigest=sha(payload),removed=removed,added=added,deliberateArchiveInverse=g['revision']==2,imageDigests=g['imageDigests']))
 assert rows[0]==rows[2] and history[1]['removed']==history[2]['added'] and history[1]['added']==history[2]['removed'] 
 assert proof['inverse_full_rows_identical'] and [x['root']for x in proof['generations']]==[x['root']for x in history]
 return G,rows,history,b,oracle['archive_state_identity']
def main():
 a=argparse.ArgumentParser()
 for n in ('reader','inputs','actual-prefix','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args()
 assert os.getpid()==1
 net=os.readlink('/proc/self/ns/net');assert net!=o.outer_namespace
 assert len(Path('/proc/net/route').read_text().splitlines())<=1
 assert {l.split(':',1)[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()if ':' in l}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 start=time.monotonic();G,R,H,B,PIN=canonical(o.actual_prefix);before_original=tree(o.actual_prefix)
 o.run_root.mkdir();raw=o.run_root/'actual333.bin';raw.write_bytes(capture());assert sha(raw.read_bytes())==TAPE_SHA
 inputs=[o.inputs/n for n in ('archive.bin','smt-context.bin','headers.bin','metadata.bin','local602.bin')]
 source_before={str(p):sha(p.read_bytes())for p in inputs+[raw]}
 def copy(label,revision=2,pending=False):
  d=o.run_root/label;d.mkdir();prefix=d/'state';names=[]
  for g in G[:revision+1]:names.extend(g['objects']+['manifest-'+g['digest']])
  if pending:names.extend(G[revision+1]['objects'][:2])
  for n in names:(d/('state-'+n)).write_bytes(B[n])
  (d/'state-active.manifest').write_bytes(B['manifest-'+G[revision]['digest']])
  assert len(tree(prefix))==(revision+1)*17+1+(2 if pending else 0)
  return prefix
 full=copy('valid-copy');cases=[]
 def expect(rev,active,mode,query):
  g=G[rev];r=R[rev]
  z=dict(mode='active-archive'if mode else'historical-archive',archiveScope=5,activeGeneration=G[active]['digest'],generation=g['digest'],row=g['row'],revision=rev,blockId=g['id'],root=g['root'],sequence=g['sequence'],utxoRows=g['count'],checkpointPin=g['checkpointPin'],proofReceipt=PIN,capturePin=TAPE_SHA,archivalOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False,currentSpendabilityKnown=False)
  if query[0]=='status':z.update(kind='status',inverseExact=active==2,history=H[:active+1],orderedDigest=H[rev]['orderedDigest'])
  elif query[0]=='lookup':
   id=bytes.fromhex(query[1]);ix=query[2];k=id+ix.to_bytes(4,'little');hit=next((x.hex()for x in r if x[:36]==k),None)
   z.update(kind='lookup',transactionId=query[1],index=ix,canonicalUtxo=hit)
  else:
   off,lim=query[1:];rows=r[off:off+lim];end=off+len(rows);z.update(kind='page',offset=off,total=len(r),returned=len(rows),nextOffset=None if end==len(r)else end,canonicalUtxos=[x.hex()for x in rows])
  return z
 def run(label,rev=2,active=2,mode=True,queries=None,prefix=full,error=None,active_pin=None,pin=None,checkpoint=None,tape_override=None,alter=None,current=False):
  d=o.run_root/('case-'+label);d.mkdir();before=tree(prefix);qs=queries or[['status']]
  q=tape(active_pin or G[active]['digest'],pin or G[rev]['digest'],checkpoint or G[rev]['checkpointPin'],rev,mode,qs)
  if tape_override:q=tape_override(q)
  qfile=d/'query.bin';qfile.write_bytes(q)
  use=[*inputs,raw]
  if alter is not None:
   j=alter;f=d/('bad-'+use[j].name);p=use[j].read_bytes();f.write_bytes(p[:-1]+bytes([p[-1]^1]));use[j]=f
  cmd=[str(o.reader),'query',str(prefix),*map(str,use),str(qfile),'--current'if current else'--archive-skip-pow-only']
  t=time.monotonic();z=subprocess.run(cmd,cwd=d,env={'PATH':'/usr/bin:/bin','HOME':str(d),'TMPDIR':str(d),'LANG':'C'},stdin=subprocess.DEVNULL,capture_output=True,timeout=240)
  (d/'stdout.jsonl').write_bytes(z.stdout);(d/'stderr.txt').write_bytes(z.stderr)
  assert before==tree(prefix) and before_original==tree(o.actual_prefix)
  if error is None:
   expected=[expect(rev,active,mode,x)for x in qs]
   actual=[json.loads(l)for l in z.stdout.splitlines()]
   assert z.returncode==0 and not z.stderr and actual==expected,(label,z.returncode,z.stderr[:1000],str(actual)[:2000],str(expected)[:2000])
  else:
   rc,msg=error;assert z.returncode==rc and not z.stdout and z.stderr==msg,(label,z.returncode,z.stdout[:1000],z.stderr[:1000])
  cases.append(dict(case=label,return_code=z.returncode,diagnostic=z.stderr.decode().strip(),query_sha256=sha(q),stdout_sha256=sha(z.stdout),query_count=len(qs),files=len(before),physical_bytes_unchanged=True,no_partial_output=error is not None,seconds=round(time.monotonic()-t,3)))
  print('PASS',label,'queries',len(qs),'files',len(before),flush=True)
  return [json.loads(l)for l in z.stdout.splitlines()]
 def key(r):return ['lookup',r[:32].hex(),int.from_bytes(r[32:36],'little')]
 # Full reads of all three persisted generations, not merely a few sample hits.
 l0=[['status']]+[['page',i,128]for i in range(0,len(R[0]),128)]+[key(R[0][0]),key(R[0][-1])]
 l1=[['status']]+[['page',i,128]for i in range(0,1024,128)]
 l2=[['status']]+[['page',i,128]for i in range(0,len(R[2]),128)]+[key(R[2][0]),key(R[2][-1])]
 old_only=next(x for x in R[0]if x[:36]not in {i[:36]for i in R[1]});new_only=next(x for x in R[1]if x[:36]not in {i[:36]for i in R[0]})
 g0=run('historical-all-low',rev=0,mode=False,queries=l0+[key(new_only)])
 g1=run('historical-high-first',rev=1,mode=False,queries=l1+[key(old_only),key(new_only)])
 tail=run('historical-high-tail',rev=1,mode=False,queries=[['page',1024,128],['page',len(R[1]),1],key(R[1][-1])])
 g2=run('active-all-inverse',queries=l2+[key(old_only),key(new_only)])
 assert [bytes.fromhex(x)for z in g0 if z['kind']=='page'for x in z['canonicalUtxos']]==R[0]
 assert [bytes.fromhex(x)for z in g1+tail if z['kind']=='page'for x in z['canonicalUtxos']]==R[1]
 assert [bytes.fromhex(x)for z in g2 if z['kind']=='page'for x in z['canonicalUtxos']]==R[2]
 cold=run('cold-active-repeat',queries=[['status'],['page',len(R[2])-3,8],['page',len(R[2]),1],key(R[2][0]),['lookup','00'*32,0]])
 assert cold[0]==g2[0]
 high=copy('genuine-high-copy',1);run('prior-high-active-no-inverse',rev=1,active=1,prefix=high,queries=[['status'],key(new_only),key(old_only)])
 low=copy('genuine-low-partial-stage-copy',0,True);run('unpublished-redo-does-not-select',rev=0,active=0,prefix=low,queries=[['status'],key(old_only),key(new_only)])
 run('active-request-history',rev=1,error=(2,b'Store\n'))
 run('wrong-active-pin',active_pin='11'*32,error=(2,b'Store\n'))
 run('wrong-query-pin',pin='22'*32,error=(2,b'Store\n'))
 run('wrong-checkpoint',checkpoint='33'*32,error=(2,b'Store\n'))
 run('stale-valid-pointer',prefix=high,error=(2,b'Store\n'))
 run('unpublished-generation',rev=1,active=0,mode=False,prefix=low,error=(2,b'Store\n'))
 bad=copy('corrupt-active-shard-copy');f=bad.parent/('state-'+G[2]['objects'][0]);x=f.read_bytes();f.write_bytes(x[:-1]+bytes([x[-1]^1]));run('corrupt-active-shard',prefix=bad,error=(2,b'Store\n'))
 bad=copy('missing-old-shard-copy');(bad.parent/('state-'+G[0]['objects'][4])).unlink();run('missing-old-shard',prefix=bad,error=(2,b'Store\n'))
 bad=copy('corrupt-old-manifest-copy');f=bad.parent/('state-manifest-'+G[1]['digest']);x=f.read_bytes();f.write_bytes(x[:-1]+bytes([x[-1]^1]));run('corrupt-old-manifest',prefix=bad,error=(2,b'Store\n'))
 bad=copy('symlink-pointer-copy');f=bad.parent/'state-active.manifest';f.unlink();f.symlink_to('state-manifest-'+G[2]['digest']);run('symlink-pointer',prefix=bad,error=(2,b'Store\n'))
 bad=copy('symlink-shard-copy');f=bad.parent/('state-'+G[2]['objects'][0]);x=f.read_bytes();f.unlink();target=bad.parent/'same-object';target.write_bytes(x);f.symlink_to(target.name);run('same-byte-symlink-shard',prefix=bad,error=(2,b'Store\n'))
 run('wrong-actual-capture',alter=5,error=(2,b'Capture\n'))
 run('wrong-local-history',alter=4,error=(2,b'History\n'))
 run('late-invalid-offset-no-partial',queries=[['status'],['page',99999,1]],error=(2,b'Page\n'))
 run('trailing-query-byte',tape_override=lambda q:q+b'\x00',error=(2,b'Query\n'))
 run('invalid-page-limit',queries=[['page',0,1]],tape_override=lambda q:q[:-2]+b'\x81\x00',error=(2,b'Query\n'))
 run('explicit-current-mode',current=True,error=(3,b''))
 assert source_before=={str(p):sha(p.read_bytes())for p in inputs+[raw]} and before_original==tree(o.actual_prefix)
 assert len(Path('/proc/net/route').read_text().splitlines())<=1
 receipt=dict(scope='cold read-only original p602 archival scope5 recovery, explicit inverse control only',capture_sha256=TAPE_SHA,actual333_capture_json_sha256=sha((P/'archive-p602-ordinary-replay/ACTUAL-P602-ORDINARY.json').read_bytes()),reader_sha256=sha(o.reader.read_bytes()),case_count=len(cases),positive_count=sum(c['return_code']==0 for c in cases),negative_count=sum(c['return_code']!=0 for c in cases),elapsed_seconds=round(time.monotonic()-start,3),original_file_count=len(before_original),original_file_hashes={k:v[1]for k,v in sorted(before_original.items())},history=H,all_canonical_rows_paged_and_equal=True,inverse_canonical_rows_identical=True,archive_inverse_is_not_original_selected_chain_adoption=True,network_namespace_separate=True,no_external_route=True,original_bytes_unchanged=True,input_bytes_unchanged=True,current_admission_allowed=False,active_current_state_write_allowed=False,current_spendability_known=False,cases=cases)
 o.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print('PASS',len(cases),'fresh offline native processes',receipt['elapsed_seconds'],'seconds',flush=True)
if __name__=='__main__':main()
