#!/usr/bin/env python3
"""Native raw physical read-side proof on exact independent original states.
No typed ChainWitness/Reader constructed. Prior typed storage source verifies
same generations independently, new public adapter delegates shared helpers.
"""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,os,selectors,subprocess,time
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-joint-physical-crash-lab';O=P/'archive-full-selected-chain-regression-oracle'
sha=lambda b:hashlib.sha256(b).hexdigest()
def files(p):
 out={}
 for x in p.parent.glob(p.name+'-*'):
  assert x.is_file() and not x.is_symlink();out[x.name[len(p.name)+1:]]=x.read_bytes()
 return out
def main():
 a=argparse.ArgumentParser()
 for name in ('reader','writer','input-prefix','out'):a.add_argument('--'+name,type=Path,required=True)
 a.add_argument('--outer-network-namespace',required=True);q=a.parse_args()
 assert os.readlink('/proc/self/ns/net')!=q.outer_network_namespace
 assert [x.split(':')[0].strip() for x in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
 reader,writer,inp,out=[getattr(q,n).resolve()for n in ('reader','writer','input_prefix','out')]
 assert not out.exists();out.mkdir(parents=True);p=out/'archive'
 oracle=json.loads((OLD/'oracle.json').read_text());gen=oracle['generations'];obj=files(inp)
 assert {k:sha(v)for k,v in obj.items()}==oracle['objects']
 source=json.loads(gzip.decompress(base64.b64decode((O/'source-receipt.json.gz.b64').read_bytes())))
 paths=[source['selectchains'][str(g['row'])]['selected_ids']for g in gen];cases=[];t0=time.monotonic();pins=[]
 def expected(step):
  d={n:obj[n]for n in gen[step]['all_objects_so_far']};d['active.manifest']=obj['chain-manifest-'+gen[step]['joint']];return d
 def publish(i):
  r=subprocess.run([str(writer),'publish',str(p),str(inp),str(i),'--raw-archive-physical-lab-only'],capture_output=True,text=True,timeout=90)
  assert r.returncode==0 and not r.stderr and gen[i]['joint']in r.stdout and files(p)==expected(i),(i,r.returncode,r.stdout,r.stderr)
 def labargs(cmd,i,mode,flag='--raw-archive-query-only'):
  return [str(reader),cmd,str(p),str(i),mode,flag]
 def dump(i,mode,err=None,code=2,flag='--raw-archive-query-only'):
  old=files(p);s=time.monotonic();r=subprocess.run(labargs('dump',i,mode,flag),capture_output=True,text=True,timeout=90)
  if err is None:
   expected_text=f"RAW QUERY PHYSICAL ONLY {i} {mode} {gen[i]['joint']}\n"+''.join(f'{n} {v}\n' for n,v in enumerate(paths[i]))
   assert r.returncode==0 and not r.stderr and r.stdout==expected_text,(i,mode,r.returncode,r.stdout[:200],r.stderr)
   x=dict(case='full exact both-direction/pass page lookups',generation=i,row=gen[i]['row'],mode=mode,chain_entries=len(paths[i]),output_sha256=sha(r.stdout.encode()),page_boundaries=[b for b in (127,255,383,511,639)if b+1<len(paths[i])],root=gen[i]['root'],joint=gen[i]['joint'])
  else:
   assert r.returncode==code and not r.stdout and r.stderr.strip()==err,(i,mode,code,r.returncode,r.stdout[:100],r.stderr)
   x=dict(case='refusal',mode=mode,generation=i,error=err or 'argument refusal',code=code)
  assert files(p)==old;x.update(unchanged_files=len(old),elapsed_seconds=round(time.monotonic()-s,3));cases.append(x);print(x,flush=True)
 def start(i,mode):
  child=subprocess.Popen(labargs('hold',i,mode),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   with selectors.DefaultSelector() as sel:
    sel.register(child.stdout,selectors.EVENT_READ);assert sel.select(90)
   line=child.stdout.readline();assert line==f"RAW QUERY OPEN {i} {gen[i]['joint']}\n".encode() and child.poll()is None,line
  except BaseException:
   child.kill();child.communicate();raise
  return child
 def finish(child,i,mode,label,err=None):
  old=files(p);r,e=child.communicate(b'go\n',timeout=90)
  if err is None:
   assert child.returncode==0 and not e and r==f'RAW QUERY STILL VALID {i} {paths[i][0]}\n'.encode(),(child.returncode,r,e)
  else:assert child.returncode==2 and not r and e.strip()==err.encode(),(child.returncode,r,e)
  assert files(p)==old
  x=dict(case=label,generation=i,mode=mode,code=child.returncode,refusal=err,unchanged_files=len(old));cases.append(x);print(x,flush=True)
 publish(0);dump(0,'active');dump(0,'historical')
 active=start(0,'active');historic=start(0,'historical')
 try:
  publish(1);finish(active,0,'active','held active reader refuses actual successor pointer after map-only equal-root sibling','Stale');finish(historic,0,'historical','held explicit immutable old generation still readable after actual successor')
 finally:
  for x in (active,historic):
   if x.poll()is None:x.kill();x.communicate()
 dump(1,'active');dump(0,'active','Stale');dump(0,'historical')
 for i in range(2,6):
  publish(i);dump(i,'active');dump(i-1,'active','Stale');dump(i-1,'historical')
 for i in range(6):dump(i,'historical')
 dump(5,'current','',code=3);dump(5,'active','',code=3,flag='--current-network')
 # Post-open exact corruption controls, not merely open-time revalidation.
 w=source['checkpoints'][5]
 tests=[('active','chain-page-'+w['map_pages'][0]['object_sha256'],'Corrupt','forward page corrupted after open'),
        ('active','chain-page-'+w['map_pages'][40+(int(paths[5][0][:2],16)>>2)]['object_sha256'],'Missing','reverse page missing after open'),
        ('historical','chain-manifest-'+gen[5]['joint'],'Corrupt','immutable joint manifest changed after open'),
        ('active','manifest-'+gen[5]['state'],'Corrupt','bound UTXO state manifest changed after open')]
 for mode,name,err,label in tests:
  c=start(5,mode);f=p.parent/(p.name+'-'+name);b=f.read_bytes()
  try:
   if err=='Missing':f.unlink()
   else:f.write_bytes(bytes([b[0]^1])+b[1:])
   finish(c,5,mode,label,err)
  finally:
   f.write_bytes(b)
   if c.poll()is None:c.kill();c.communicate()
 assert files(p)==expected(5)and files(inp)==obj
 report=dict(scope='raw original physical reader test only; typed open delegates real sealed prior ChainWitness and exact chain_load, no new typed witness minted',case_count=len(cases),cases=cases,original_route=[g['row']for g in gen],final_exact_files=len(files(p)),every_source_byte_unchanged=True,actual_final_pointer=gen[5]['joint'],current_admission_allowed=False,typed_reader_minted_by_raw_lab=False,all_archive_generations=len(gen),raw_original_entries_tested=sum(len(x)for x in paths),reader_binary_sha256=sha(reader.read_bytes()),writer_binary_sha256=sha(writer.read_bytes()),independent_source_receipt_sha256=sha((O/'source-receipt.json.gz.b64').read_bytes()),original_physical_receipt_sha256=sha((OLD/'VERIFICATION.json').read_bytes()),loopback_only=True,elapsed_seconds=round(time.monotonic()-t0,3))
 (out/'verification.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print('PASS native exact joint read-only physical lab',len(cases),'checks',flush=True)
if __name__=='__main__':main()
