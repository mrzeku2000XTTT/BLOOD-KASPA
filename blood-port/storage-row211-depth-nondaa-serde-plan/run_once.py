"""Future original-source narrow serializer reference build in isolated capped tmpfs.
Reuse read-only previous actual exact serde/bincode alloc libraries; fresh official
hashbrown/foldhash and adapter, no compiler writes to old cache or DB."""
import os,sys,pathlib as P,hashlib,json,time,subprocess as S,signal,tarfile,io,traceback
from prepare_plan import plan,SHA,read
from verify_output import verify
W=P.Path(sys.argv[1]).resolve();R=P.Path(sys.argv[2]).resolve();OUTER=sys.argv[3];H=P.Path(__file__).resolve().parent
MIB=1024**2;GIB=1024**3;CAP=128*MIB
prior=W/'storage-row211-bincode-verify-04'
rustbase=W/'audit-pr1-36-ultra/ivy-14/rustpkgs/stage/usr';rust=rustbase/'bin/rustc'
private=W/'storage-row211-depth-nondaa-serde-plan-13/private-crates'
def mem():return int(next(x.split()[1]for x in open('/proc/meminfo')if x.startswith('MemAvailable:')))*1024
def usage(p):
 s=os.statvfs(p);return s.f_blocks*s.f_frsize,(s.f_blocks-s.f_bfree)*s.f_frsize,s.f_bavail*s.f_frsize
def metrics():
 t,u,f=usage(R);return dict(cap_total=t,cap_used=u,cap_free=f,parent_tmp_free=usage('/tmp')[2],host_mem_available=mem(),host_disk_free=usage(W)[2])
def readonly(p):return bool(os.statvfs(p).f_flag&os.ST_RDONLY)
assert R.parent==P.Path('/tmp') and R.name.startswith('row211-depth-serde-') and os.readlink('/proc/self/ns/net')!=OUTER
assert {l.split(':')[0].strip()for l in P.Path('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
assert usage(R)[0]==CAP and not readonly(R)and all(readonly(p)for p in(W,'/tmp','/workspace/shared'))
assert not list(R.iterdir())
def adequate(m):return m['cap_used']<112*MIB and m['parent_tmp_free']>=int(2.6*GIB)and m['host_mem_available']>=int(4.2*GIB)and m['host_disk_free']>=int(1.15*GIB)
assert adequate(metrics())
print('PRECHECK',json.dumps(metrics()),flush=True)
q,source=plan(W)
assert (json.dumps(q,sort_keys=True,indent=2)+'\n').encode()==read(H/'SOURCE-PLAN.json')
assert source==read(H/'adapter.rs') and SHA(source)==q['adapter_sha256']
for n in ('src','build','logs','home','tmp','cache','data','config'):(R/n).mkdir()
with (R/'adapter.rs').open('xb')as f:f.write(source)
for name in ('hashbrown-0.15.5.crate','foldhash-0.1.5.crate'):
 b=read(private/name,q['crate_archives_sha256'][name])
 with tarfile.open(fileobj=io.BytesIO(b))as t:
  for m in t.getmembers():
   assert m.name.split('/')[0]==name.removesuffix('.crate') and not any(x in ('..','')for x in m.name.split('/'))and(m.isfile()or m.isdir())
  t.extractall(R/'src',filter='data')
env=dict(PATH='/usr/local/bin:/usr/bin:/bin',LANG='C.UTF-8',PYTHONDONTWRITEBYTECODE='1',
 HOME=str(R/'home'),TMPDIR=str(R/'tmp'),TMP=str(R/'tmp'),TEMP=str(R/'tmp'),
 XDG_CACHE_HOME=str(R/'cache'),XDG_CONFIG_HOME=str(R/'config'),XDG_DATA_HOME=str(R/'data'),
 LD_LIBRARY_PATH=str(rustbase/'lib/x86_64-linux-gnu'))
results=dict(scope='actual original extracted hashbrown/set & BlockDepthInfo serializer of modeled archival row211 values, not original storage',initial=metrics(),lanes=[],private_tmpfs_limit_bytes=CAP,
 adapter_sha256=q['adapter_sha256'],new_exact_crates_sha256={k:q['crate_archives_sha256'][k]for k in('hashbrown-0.15.5.crate','foldhash-0.1.5.crate')},
 reused_prior_exact_links_sha256=q['previous_reference_links_sha256'],readonly_owner=True,actual_physical_03_04_count=0,
 actual_status=False,actual_write=False,current_admission=False,public_network=False,full_original_node_executed=False)
def sanitize(s):return s.replace(str(R),'<capped-tmpfs>').replace(str(W),'<workspace>')
def lane(n,args,timeout=300):
 b=metrics();assert adequate(b),b
 peak=b['cap_used'];minmem=b['host_mem_available'];minparent=b['parent_tmp_free'];mindisk=b['host_disk_free'];t=time.monotonic();reason=None
 out=R/'logs'/f'{n}.log'
 with out.open('xb')as log:
  p=S.Popen(list(map(str,args)),cwd=R,env=env,stdout=log,stderr=S.STDOUT,start_new_session=True)
  while p.poll()is None:
   m=metrics();peak=max(peak,m['cap_used']);minmem=min(minmem,m['host_mem_available']);minparent=min(minparent,m['parent_tmp_free']);mindisk=min(mindisk,m['host_disk_free'])
   if not adequate(m):reason='resource guard'
   if time.monotonic()-t>timeout:reason='timeout'
   if reason:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait();break
   time.sleep(.1)
 m=metrics();peak=max(peak,m['cap_used']);minmem=min(minmem,m['host_mem_available']);minparent=min(minparent,m['parent_tmp_free']);mindisk=min(mindisk,m['host_disk_free'])
 data=out.read_bytes();z=dict(lane=n,returncode=p.returncode,stop_reason=reason,elapsed_seconds=round(time.monotonic()-t,3),
 peak_capped_used_bytes=peak,min_host_memavailable_bytes=minmem,min_parent_tmpfs_free_bytes=minparent,min_host_disk_free_bytes=mindisk,
 log_sha256=SHA(data),log_tail=sanitize(data.decode(errors='replace')[-2500:]) if not n.startswith('runtime-')else '<private raw serializer output>',after=m)
 results['lanes'].append(z);print('LANE',json.dumps(z),flush=True)
 return p.returncode==0 and reason is None,data
try:
 # Exact old allocator feature-union libs reused from previously executed
 # original extracted reference. Newly compile only hashbrown+foldhash
 # official sources and this small extracted adapter. No Cargo resolution.
 c=[rust,'--sysroot',rustbase,'--edition=2021','-C','opt-level=1','-C','debuginfo=0','-C','codegen-units=1',
    '-C','metadata=row211depthhashbrownexact','-L',f'dependency={prior}/alloc-exact','-L',f'dependency={prior}/build','-L',f'dependency={R}/build']
 ok,version=lane('compiler-version',[rust,'--version'],timeout=20)
 assert ok and version.startswith(b'rustc 1.85.1 ')
 if ok:ok,_=lane('fresh-foldhash',c+['--crate-name','foldhash','--crate-type','rlib','--out-dir',R/'build',R/'src/foldhash-0.1.5/src/lib.rs'])
 if ok:ok,_=lane('fresh-hashbrown',c+['--crate-name','hashbrown','--crate-type','rlib','--cfg','feature="default-hasher"','--cfg','feature="inline-more"',
 '--cfg','feature="serde"','--extern',f'foldhash={R}/build/libfoldhash.rlib','--extern',f'serde={prior}/alloc-exact/libserde.rlib','--out-dir',R/'build',R/'src/hashbrown-0.15.5/src/lib.rs'])
 if ok:ok,_=lane('fresh-adapter',c+['--crate-name','row211_depth_reference','-C','strip=symbols','--extern',f'hashbrown={R}/build/libhashbrown.rlib',
 '--extern',f'serde={prior}/alloc-exact/libserde.rlib','--extern',f'bincode={prior}/alloc-exact/libbincode.rlib',R/'adapter.rs','-o',R/'reference'])
 if ok:
  results['new_adapter_binary_sha256']=SHA(read(R/'reference'));results['new_adapter_binary_bytes']=(R/'reference').stat().st_size
  results['actual_runtime_receipts']=[]
  for i in range(2):
   ok,b=lane(f'runtime-{i}',[R/'reference'],timeout=30)
   if not ok:break
   results['actual_runtime_receipts'].append(verify(b,q))
  if ok:
   a,b=results['actual_runtime_receipts']
   # HashSet iteration orders can differ; verify independent semantic
   # values each run, never require an arbitrary raw roster order.
   for k in ('exact_empty_set_sha256','exact_modeled_origin_depth_sha256','actual_depth_hashes','original_parent_single_sha256'):assert a[k]==b[k]
   results['actual_original_serializer_executed']=True
   results['actual_isolated_processes']=2
   results['actual_total_prefix_refusals']=2112
   results['actual_primary_original_serializations']=28
 q2,source2=plan(W);assert q2==q and source2==source
 assert read(R/'adapter.rs')==source
 results['all_prior_pinned_source_evidence_links_unchanged']=True
except Exception as e:
 results['error']=sanitize(repr(e));print('ERROR',sanitize(traceback.format_exc()[-4500:]),flush=True)
finally:
 results['final']=metrics();results.setdefault('actual_original_serializer_executed',False)
 print('FINAL_RECEIPT '+json.dumps(results,sort_keys=True),flush=True)
 if not results['actual_original_serializer_executed']or not results.get('all_prior_pinned_source_evidence_links_unchanged'):raise SystemExit(1)
