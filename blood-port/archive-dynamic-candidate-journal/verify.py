#!/usr/bin/env python3
"""Fresh-process actual observed dynamic transcript journal, crash/restore/tampering."""
from pathlib import Path
import argparse,json,hashlib,os,subprocess,signal,selectors,time,sys
from oracle import build,source,edge_bytes,le,h,hx,sha
H=Path(__file__).resolve().parent;P=H.parent
def tape(ev):
 return b'KBDOBS01'+le(len(ev),2)+b''.join(bytes([e['direction']=='recv'])+le(e['wire_bytes'],4)+hx(e['wire_hex'])for e in ev)
def tree(prefix):
 d={}
 for f in prefix.parent.glob(prefix.name+'-*'):
  k=f.name[len(prefix.name)+1:];d[k]=('link',str(f.readlink()))if f.is_symlink()else('file',f.read_bytes())
 return d
def compare(prefix,expected):
 a=tree(prefix);assert a=={n:('file',b)for n,b in expected.items()},(list(set(a)-set(expected)),list(set(expected)-set(a)),[(n,sha(a[n][1]),sha(b))for n,b in expected.items()if n in a and a[n]!=('file',b)][:4])
def main():
 a=argparse.ArgumentParser()
 for n in ('journal','local','run-root','receipt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args()
 assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=o.outer_namespace
 assert len(Path('/proc/net/route').read_text().splitlines())<=1
 assert {l.split(':',1)[0].strip()for l in Path('/proc/net/dev').read_text().splitlines()if ':' in l}=={'lo'}
 try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
 except(OSError,AttributeError):pass
 d,trees,objects,manifests,ev=build();assert d==json.loads((H/'oracle.json').read_text())
 G=d['generations'];edges=d['edges'];stops=d['stops'];assert sha(o.local.read_bytes())==d['source'];original=o.local.read_bytes()
 o.run_root.mkdir();st=o.run_root/'durable';st.mkdir();prefix=st/'journal';cases=[];t0=time.monotonic()
 def expected(rev):return dict(generation=G[rev],history=G[:rev+1],edges=edges[:stops[rev]])
 def invoke(label,action,rev,p=prefix,prior=None,data=None,expect_error=None,want=None,kill=None,local=None,extra=None):
  base=o.run_root/('case-'+label);base.mkdir()
  env={'PATH':'/usr/bin:/bin','HOME':str(base),'TMPDIR':str(base),'LANG':'C'}
  cmd=[str(o.journal),action,str(p),str(local or o.local)]
  if action!='init':cmd.append(prior or G[rev]['digest'])
  if data is not None:f=base/'events.bin';f.write_bytes(data);cmd.append(str(f))
  cmd.append(extra or '--archive-candidate-only')
  before=tree(p);t=time.monotonic()
  if kill:
   child=subprocess.Popen(cmd,cwd=base,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
   out=b''
   try:
    with selectors.DefaultSelector()as sel:
     sel.register(child.stdout,selectors.EVENT_READ);end=time.monotonic()+120
     while b'\n'not in out:
      assert child.poll()is None and time.monotonic()<end
      if sel.select(.2):out+=os.read(child.stdout.fileno(),65536);assert len(out)<100000
    text=f'CANDIDATE BARRIER {action} {G[rev+1]["digest"]} '.encode()
    assert out.startswith(text) and json.loads(out[len(text):])==G[rev] and child.poll()is None
    compare(p,want);child.kill();tail,err=child.communicate(timeout=30);out+=tail
    assert child.returncode==-signal.SIGKILL and not err;rc=child.returncode
   finally:
    if child.poll()is None:child.kill();child.communicate(timeout=30)
  else:
   z=subprocess.run(cmd,cwd=base,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
   out,err,rc=z.stdout,z.stderr,z.returncode
   if expect_error is not None:
    code,msg=expect_error;assert rc==code and not out and err==msg,(label,rc,err,out[:1000])
    assert tree(p)==before
   else:
    assert rc==0 and not err,(label,rc,err,out[:1000]);actual=json.loads(out);ex=expected(rev)
    assert actual==ex,(label,[(k,actual['generation'].get(k),ex['generation'].get(k))for k in ex['generation']if actual['generation'].get(k)!=ex['generation'].get(k)],str(actual)[:1000])
  if want is not None:compare(p,want)
  assert o.local.read_bytes()==original and len(Path('/proc/net/route').read_text().splitlines())<=1
  (base/'stdout').write_bytes(out);(base/'stderr').write_bytes(err)
  cases.append(dict(case=label,action=action,revision=rev,return_code=rc,diagnostic=err.decode().strip(),actual_sigkill=bool(kill),files=len(tree(p)),bytes_unchanged=tree(p)==before,stdout_sha256=sha(out),duration=round(time.monotonic()-t,3)))
  print('PASS',label,'revision',rev,'events',stops[rev],'files',len(tree(p)),flush=True)
 def inp(rev):return tape(ev[stops[rev-1]:stops[rev]])
 def staged(rev,n,complete):
  want=dict(trees[rev-1]);delta=edges[stops[rev-1]:stops[rev]]
  for e in delta[:n]:k='candidate-object-'+e['object'];want[k]=objects[k]
  if complete:k='candidate-manifest-'+G[rev]['digest'];want[k]=manifests[k]
  return want
 invoke('init','init',0,want=trees[0]);invoke('init-idempotent','init',0,want=trees[0])
 for rev in range(1,len(G)):
  if rev in (8,11):
   action='stage-two'if rev==8 else 'stage-all';want=staged(rev,2 if rev==8 else stops[rev]-stops[rev-1],rev==11)
   invoke('kill-before-pointer-'+str(rev),action,rev-1,prior=G[rev-1]['digest'],data=inp(rev),want=want,kill=True)
   invoke('cold-old-after-kill-'+str(rev),'status',rev-1,want=want)
  invoke('advance-'+str(rev),'advance',rev,prior=G[rev-1]['digest'],data=inp(rev),want=trees[rev])
  if rev in (1,5,6,7,8,11):invoke('cold-prefix-'+str(rev),'status',rev,want=trees[rev])
 end=len(G)-1
 invoke('cold-complete','status',end,want=trees[-1])
 invoke('exact-retry-final','advance',end,prior=G[end-1]['digest'],data=inp(end),want=trees[-1])
 invoke('stale-old-append','advance',end,prior=G[1]['digest'],data=inp(2),expect_error=(2,b'Stale\n'))
 # Copies use only actual content already written by actual native process,
 # not generated positive physical state.
 final=tree(prefix)
 def copy(label,rev=end):
  b=o.run_root/label;b.mkdir();p=b/'journal'
  for k,v in trees[rev].items():
   if k=='candidate-active':(b/('journal-'+k)).write_bytes(v)
   else:assert final[k]==('file',v);(b/('journal-'+k)).write_bytes(final[k][1])
  return p
 bad=copy('stale-pointer-copy');(bad.parent/'journal-candidate-active').write_bytes(trees[-2]['candidate-active']);invoke('valid-stale-pointer','status',end,p=bad,expect_error=(2,b'Stale\n'))
 bad=copy('old-object-corrupt-copy');k='candidate-object-'+edges[1]['object'];f=bad.parent/('journal-'+k);raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]));invoke('old-object-corrupt','status',end,p=bad,expect_error=(2,b'Corrupt\n'))
 bad=copy('old-manifest-missing-copy');(bad.parent/('journal-candidate-manifest-'+G[3]['digest'])).unlink();invoke('missing-old-manifest','status',end,p=bad,expect_error=(2,b'Missing\n'))
 bad=copy('symlink-object-copy');k='candidate-object-'+edges[-1]['object'];f=bad.parent/('journal-'+k);raw=f.read_bytes();f.unlink();(bad.parent/'same-object').write_bytes(raw);f.symlink_to('same-object');invoke('same-byte-symlink-object','status',end,p=bad,expect_error=(2,b'Missing\n'))
 bad=copy('corrupt-pointer-copy');f=bad.parent/'journal-candidate-active';raw=f.read_bytes();f.write_bytes(raw[:-1]+bytes([raw[-1]^1]));invoke('corrupt-pointer','status',end,p=bad,expect_error=(2,b'Corrupt\n'))
 bad=copy('forged-edge-copy');f=bad.parent/('journal-candidate-manifest-'+G[end]['digest']);raw=bytearray(f.read_bytes())
 idx=next(i for i,e in enumerate(edges[stops[end-1]:stops[end]])if e['incoming']);offset=170+idx*53+37
 raw[offset:offset+8]=le(0);raw[-32:]=h(raw[:-32]);pin=sha(raw);(bad.parent/('journal-candidate-manifest-'+pin)).write_bytes(raw);q=b'KBDPTR01'+hx(pin);(bad.parent/'journal-candidate-active').write_bytes(q+h(q));invoke('self-consistent-forged-edge','status',end,p=bad,prior=pin,expect_error=(2,b'Binding\n'))
 bad=copy('forged-summary-copy');f=bad.parent/('journal-candidate-manifest-'+G[end]['digest']);raw=bytearray(f.read_bytes());raw[136]^=1;raw[-32:]=h(raw[:-32]);pin=sha(raw);(bad.parent/('journal-candidate-manifest-'+pin)).write_bytes(raw);q=b'KBDPTR01'+hx(pin);(bad.parent/'journal-candidate-active').write_bytes(q+h(q));invoke('self-consistent-forged-summary','status',end,p=bad,prior=pin,expect_error=(2,b'Binding\n'))
 # Previous actual native malformed-response fixtures; no writes from whole
 # transaction, even when a valid preceding send is present in same batch.
 actual,fix,raw=source()
 loc=next(c for c in actual['cases']if c['case']=='locator-route')['events'];bad=copy('negative-locator-copy',0)
 invoke('actual-wrong-locator-route','advance',0,p=bad,prior=G[0]['digest'],data=tape(loc),expect_error=(2,b'Order\n'))
 unknown=next(c for c in actual['cases']if c['case']=='unknown-intersection')['events'];invoke('actual-unknown-intersection','advance',0,p=bad,prior=G[0]['digest'],data=tape(unknown),expect_error=(2,b'Graph\n'))
 wrong=next(c for c in actual['cases']if c['case']=='body-route')['events'][-1];bad=copy('negative-body-copy',7)
 invoke('actual-wrong-body-route','advance',7,p=bad,prior=G[7]['digest'],data=tape([wrong]),expect_error=(2,b'Order\n'))
 bad=copy('duplicate-body-copy',8);invoke('duplicate-previous-body','advance',8,p=bad,prior=G[8]['digest'],data=tape([ev[27]]),expect_error=(2,b'Body\n'))
 invoke('post-terminal-append','advance',end,prior=G[end]['digest'],data=tape([ev[0]]),expect_error=(2,b'Terminal\n'))
 invoke('truncated-tape','advance',end,prior=G[end]['digest'],data=inp(end)[:-1],expect_error=(2,b'Input\n'))
 local=o.run_root/'wrong-local.bin';local.write_bytes(original[:-1]+bytes([original[-1]^1]));invoke('wrong-independent-local','status',end,local=local,expect_error=(2,b'Local\n'))
 invoke('explicit-current-mode','status',end,extra='--current',expect_error=(3,b''))
 compare(prefix,trees[-1]);assert o.local.read_bytes()==original
 result=dict(scope=d['scope'],native_binary_sha256=sha(o.journal.read_bytes()),actual_capture_sha256=d['capture_sha256'],local_source_sha=d['source'],case_count=len(cases),actual_sigkill_count=sum(c['actual_sigkill']for c in cases),elapsed_seconds=round(time.monotonic()-t0,3),committed_generations=len(G),stops=stops,exact_final_file_hashes=d['final_file_hashes'],unique_objects=d['unique_objects'],final_files=d['final_files'],final_generation=G[-1],actual_events=146,distinct_body_candidates=108,original_remote_context_missing_319=True,external_network_route=False,original_input_unchanged=True,all_prior_generation_bytes_exact=True,live_receive_claim=False,current_admission=False,archival_state_applied=False,cases=cases)
 o.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print('PASS',len(cases),'native processes',result['elapsed_seconds'],'seconds',flush=True)
if __name__=='__main__':main()
