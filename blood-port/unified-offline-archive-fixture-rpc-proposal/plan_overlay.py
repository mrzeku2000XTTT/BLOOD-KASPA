"""Source-only deterministic overlay plan against the exact retained stages.

Default only verifies pins, constructs an in-memory overlay, reports source
hashes and package/dependency checks. --overlay-out writes just the new and
changed files into a new independent directory (NOT into either input).
NEVER invokes Blood, a listener, external fetch, daemon or any prior test.
The proposed new stage has not been compiled or executed.
"""
import argparse,hashlib,json,pathlib as P,re,difflib
H=P.Path(__file__).resolve().parent
DAEMON_REV='345ee1c20f12aec5356cf96d8d501c06b51b4b12'
ALIASES={'blood_kaspa_tx_hash_lab':'kaspa_txcodec','kaspa_public_pow_validation':'kaspa_pow'}
SPLIT_AUTH='kaspa_archive_pruning_finality_authority'
COMBINED_COINBASE='kaspa_coinbase_context_validation'
RPC='kaspa_node_rpc_genesis_parity'
FRONT='kaspa_archive_fixture_rpc_front'
DEP= re.compile(r'\bDep\s*\{\s*name\s*:\s*"([^"]+)"')
NS= re.compile(r'^namespace\s+(kaspa\.[A-Za-z_0-9]+)\s*$',re.M)
REF= re.compile(r'\b(kaspa\.[A-Za-z_0-9]+)\.')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return p.read_bytes()
def ledger(root,name):
 entries={}
 for l in (H/name).read_text().splitlines():
  h,n=l.split('  ');assert n not in entries
  b=read(root/n);assert sha(b)==h,(root,n);entries[n]=b
 return entries
def members(raw):
 m=re.search(r'members\s*:\s*(\[.*?\])\s*,\s*toolchain\s*:\s*"0\.0\.22"',raw.decode(),re.S)
 assert m,'workspace';out=json.loads(m.group(1));assert len(out)==len(set(out));return out
def manifest_name(b):
 m=re.search(r'\bname\s*:\s*"([^"]+)"',b.decode());assert m;return m.group(1)
def package_files(raw,loc):
 return {P.PurePosixPath(n).name:b for n,b in raw.items() if str(P.PurePosixPath(n).parent)==loc and n.endswith('.blood')}
def package_map(raw,ws):
 out={}
 for loc in members(ws):
  files=package_files(raw,loc);assert 'package.blood'in files,loc
  n=manifest_name(files['package.blood']);assert n not in out,n
  out[n]=(loc,files)
 return out
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def add_deps(raw,names_with_caps):
 s=raw.decode();exists=set(DEP.findall(s));add=[]
 for name,caps in names_with_caps:
  if name in exists:continue
  add.append('Dep{name:"'+name+'"'+(',caps:['+','.join('.'+x for x in caps)+']'if caps else '')+'}')
  exists.add(name)
 if not add:return raw
 if re.search(r'\bdeps\s*:\s*\[',s):
  return re.sub(r'(\bdeps\s*:\s*\[)',lambda m:m.group(1)+', '.join(add)+', ',s,count=1).encode()
 end=s.rfind('}');assert end!=-1;return (s[:end].rstrip()+',\n deps:['+', '.join(add)+']\n'+s[end:]).encode()
def alias_manifest(raw):
 s=raw.decode()
 # Replace only exact package names appearing as dependencies, not source
 # namespaces or implementation bytes.
 for old,new in ALIASES.items():
  s=re.sub(r'(\bDep\s*\{\s*name\s*:\s*")'+re.escape(old)+r'(")',lambda m:m.group(1)+new+m.group(2),s)
 return s.encode()
def source_namespaces(files):
 return {n for p,b in files.items() if p!='package.blood' for n in NS.findall(b.decode())}
def source_refs(files):
 return {n for p,b in files.items() if p!='package.blood' for n in REF.findall(b.decode())}
def same_source(b,files):return any(n!='package.blood' and b==v for n,v in files.items())
def patch(daemon,archive):
 d=ledger(daemon,'DAEMON-STAGED-SHA256.txt')
 a=ledger(archive,'ARCHIVE-STAGED-SHA256.txt')
 aw=ledger(archive,'ARCHIVE-WORKSPACE-SHA256.txt')['workspace.blood']
 dw=d['workspace.blood']
 dp=package_map(d,dw);ap=package_map(a,aw);assert len(dp)==83 and len(ap)==63
 assert d['rpc-parity/parity.blood']==a['rpc-parity/parity.blood']
 assert d['rpc-lab/protocol.blood']==a['rpc-lab/protocol.blood']
 # Canonical daemon namespace owners are preserved unmodified.
 owner={}
 for n,(_,files) in dp.items():
  for ns in source_namespaces(files):
   owner.setdefault(ns,set()).add(n)
 additions={};overlap=[];unique=[];ignored=[];added_dirs=[]
 def setfile(path,b):
  assert path not in additions,path;additions[path]=b
 for pkg,(loc,files) in sorted(ap.items()):
  src={n:b for n,b in files.items()if n!='package.blood'}
  if pkg in ALIASES:
   dst,base=dp[ALIASES[pkg]]
   assert all(same_source(b,base)for b in src.values()),pkg
   overlap.append(dict(source=pkg,target=ALIASES[pkg],archive_dir=loc,daemon_dir=dst,action='canonical alias, byte-identical source retained'))
   continue
  if pkg in dp:
   dst,base=dp[pkg]
   for name,b in src.items():
    if same_source(b,base):continue
    if pkg==RPC:
     assert name in ('vectors.blood','local_dispatch.blood','scoped_tests.blood','lab_fixture.blood','parity_tests.blood','scoped_dispatch.blood'),name
     # Only existing frame dispatch owner is transferred with narrow patch;
     # no synthetic current provider, standalone main or test fixture.
     if name=='scoped_dispatch.blood':
      assert sha(b)=='58194d12428c374c0568bbff573ace7981f723164ea209e2506a392825b41b48'
      setfile(dst+'/scoped_dispatch.blood',read(H/'scoped_dispatch.proposed.blood'))
     else:ignored.append(dict(source=loc+'/'+name,reason='archival standalone current fixture/test not needed by actual daemon front'))
     continue
    if pkg==COMBINED_COINBASE:
     assert same_source(b,dp['kaspa_coinbase_reward'][1]),name
     continue
    if pkg=='kaspa_peer_message_stream' and name=='stream.blood':
     # New archive methods use only the existing grpc_record codec; no
     # peer decoder/router needed for their local binary-record input.
     ignored.append(dict(source=loc+'/'+name,reason='unused standalone peer stream owner; daemon current envelope kept'))
     continue
    raise AssertionError(('shared package drift',pkg,name))
   overlap.append(dict(source=pkg,target=pkg,archive_dir=loc,daemon_dir=dst,action='reuse existing daemon owner; only explicit scoped RPC bridge added' if pkg==RPC else 'reuse canonical exact algorithm files'))
   continue
  # Archive-only package identities have distinct destinations, even
  # when archive stage original directory name collides with daemon.
  dst='qualified-'+loc
  assert dst not in members(dw)
  if pkg==SPLIT_AUTH:
   for name,owner_pkg in [('header.blood','kaspa_header_parser'),('hash.blood','kaspa_header_parser'),('parse.blood','kaspa_header_parser'),('work.blood','kaspa_block_work')]:
    assert same_source(src[name],dp[owner_pkg][1]),(pkg,name)
    ignored.append(dict(source=loc+'/'+name,reason='exact existing canonical '+owner_pkg))
    src.pop(name)
  # All new archive implementation namespaces must be genuinely new,
  # never duplicate existing daemon-owned canonical names.
  ns=source_namespaces(src)
  assert not (ns&owner.keys()),(pkg,ns&owner.keys())
  manifest=alias_manifest(files['package.blood'])
  refs=source_refs(src)
  # Previously combined package manifests made these canonical
  # namespaces reachable through a single dependency. In the actual
  # daemon their owners are separate and get precise direct deps.
  additions_deps=[]
  for n,package in [('kaspa.header','kaspa_header_parser'),('kaspa.hash','kaspa_header_parser'),('kaspa.blockwork','kaspa_block_work'),('kaspa.coinbase_reward','kaspa_coinbase_reward'),('kaspa.consensus_params','kaspa_coinbase_reward'),('kaspa.covenant_lane_body','kaspa_covenant_lane_body_guard')]:
   if n in refs:additions_deps.append((package,()))
  manifest=add_deps(manifest,additions_deps)
  assert manifest_name(manifest)==pkg and not re.search(rb'\bentry\s*:',manifest)
  setfile(dst+'/package.blood',manifest)
  for name,b in src.items():
   assert not re.search(rb'(?m)^pub\s+fn\s+main\s*\(',b),(pkg,name)
   setfile(dst+'/'+name,b)
  added_dirs.append(dst)
  unique.append(dict(package=pkg,archive_dir=loc,new_daemon_dir=dst,namespace=sorted(ns),source_count=len(src),deps=DEP.findall(manifest.decode())))
  for n in ns:owner[n]={pkg}
 # Precise existing current pure owner unchanged; add only two
 # dependencies to its already-Fs-capable package.
 setfile('rpc-parity/package.blood',add_deps(d['rpc-parity/package.blood'],[
   ('kaspa_grpc_record',()),('kaspa_archive_persistent_chain_index',('Fs',))]))
 # Native front receives one narrow Fs/Env/Stdio package, no Net in that
 # package, no duplicate main. Existing root entry one additive branch.
 newdir='archive-fixture-front';added_dirs.append(newdir)
 setfile(newdir+'/package.blood',read(H/'archive_fixture_front.package.blood'))
 setfile(newdir+'/command.blood',read(H/'archive_fixture_front.blood'))
 setfile(newdir+'/command_tests.blood',read(H/'archive_fixture_front_tests.blood'))
 assert FRONT not in dp and FRONT not in ap
 setfile('native-node/package.blood',add_deps(d['native-node/package.blood'],[(FRONT,('Fs','Env','Stdio'))]))
 s=d['native-node/unified_entry.blood'].decode()
 t=once(s,'  if std.sys.Env.arg(0)==.Some("--offline-acquire"){','''  if std.sys.Env.arg(0)==.Some("--offline-archive-fixture-rpc"){
   return kaspa.archive_fixture_rpc.command()
  }
  if std.sys.Env.arg(0)==.Some("--offline-acquire"){''')
 t=once(t,'client <loopback-port> <10|11> identity|gzip (local fixture requester)")','client <loopback-port> <10|11> identity|gzip (local fixture requester)\\n--offline-archive-fixture-rpc <archive-dir> <read-pin> <request-file> --custom450-222-only (read-only original archive fixture)")')
 setfile('native-node/unified_entry.blood',t.encode())
 nw=('Workspace { members: '+json.dumps(sorted(set(members(dw)+added_dirs)))+', toolchain: "0.0.22" }\n').encode()
 setfile('workspace.blood',nw)
 # Static full package dependency/name/namespace checks on memory map.
 after=dict(d,**additions)
 final=package_map(after,nw);assert len(final)==len(dp)+len(unique)+1
 graph={n:DEP.findall(files['package.blood'].decode())for n,(_,files) in final.items()}
 missing={n:[p for p in deps if p not in final]for n,deps in graph.items()}
 missing={n:v for n,v in missing.items()if v};assert not missing,missing
 seen=set();stack=set()
 def visit(n):
  assert n not in stack,('dependency cycle',n)
  if n in seen:return
  stack.add(n)
  for p in graph[n]:visit(p)
  stack.remove(n);seen.add(n)
 for n in graph:visit(n)
 nsmap={}
 for n,(_,files) in final.items():
  for ns in source_namespaces(files):
   nsmap.setdefault(ns,set()).add(n)
 for ns,owners in owner.items():assert nsmap.get(ns)==owners,(ns,owners,nsmap.get(ns))
 assert set(nsmap)-set(owner)=={"kaspa.archive_fixture_rpc"}
 # Static direct-reference cross-check of newly imported packages and new
 # archive-facing source. Existing namespaces are looked up by exact
 # current ownership; never guess direct dependency from folder name.
 ref_warnings={}
 for n in [q['package']for q in unique]+[RPC,FRONT]:
  loc,files=final[n]
  selected=files if n!=RPC else {'scoped_dispatch.blood':files['scoped_dispatch.blood']}
  missing_refs=sorted({x+":"+("|".join(sorted(nsmap[x]))) for x in source_refs(selected) if x in nsmap and n not in nsmap[x] and not (nsmap[x]&set(graph[n]))})
  if missing_refs:ref_warnings[n]=missing_refs
 # All current runtime/handler body, peer roster, archive lifecycle
 # authority files and previous algorithms remain byte-identical.
 changed_existing=sorted(n for n in additions if n in d)
 assert changed_existing==['native-node/package.blood','native-node/unified_entry.blood','rpc-parity/package.blood','workspace.blood'],changed_existing
 for p in ('dual/entry.blood','dual/state.blood','dual/lifecycle_bind.blood','rpc-parity/parity.blood','rpc-lab/protocol.blood','authority/authority.blood','native-node-core/node.blood','native-acquire/acquisition_node.blood'):
  assert d[p]==after[p]
 diff=''.join(difflib.unified_diff(d['native-node/unified_entry.blood'].decode().splitlines(True),additions['native-node/unified_entry.blood'].decode().splitlines(True),fromfile='daemon/native-node/unified_entry.blood',tofile='proposed/native-node/unified_entry.blood'))
 report=dict(baseline_commit=DAEMON_REV,archive_staged_sha_file=sha(read(H/'ARCHIVE-STAGED-SHA256.txt')),daemon_staged_sha_file=sha(read(H/'DAEMON-STAGED-SHA256.txt')),
   original_daemon_packages=len(dp),original_archive_packages=len(ap),original_shared_package_names=len(dp.keys()&ap.keys()),final_packages=len(final),
   unique_archive_packages=unique,reused_and_aliased_packages=overlap,ignored_verified_duplicates_or_test_sources=ignored,
   changed_existing=changed_existing,new_files_count=len(additions)-len(changed_existing),proposed_overlay_bytes=sum(len(v)for v in additions.values()),
   overlay_sha256={n:sha(b)for n,b in sorted(additions.items())},static_dependency_graph=graph,static_direct_reference_warnings=ref_warnings,
   current_rpc_handler_and_parity_source_unchanged=True,scope='explicit private offline archive fixture Custom450-222 only',
   source_only_proposal=True,compiled=False,native_tested=False,public_network=False,entry_diff=diff)
 return additions,report
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('daemon-stage','archive-stage','plan'):p.add_argument('--'+n,type=P.Path,required=True)
 p.add_argument('--overlay-out',type=P.Path,help='Optional fresh directory for only proposal additions/changes; no base mutation')
 a=p.parse_args();daemon=a.daemon_stage.resolve();archive=a.archive_stage.resolve()
 files,report=patch(daemon,archive)
 if a.overlay_out is not None:
  out=a.overlay_out.resolve()
  assert not(out==daemon or out==archive or daemon in out.parents or archive in out.parents),'must be separate fresh directory'
  out.mkdir(parents=True,exist_ok=False)
  for name,b in sorted(files.items()):
   f=out/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  report['overlay_materialized']=True
 else:report['overlay_materialized']=False
 a.plan.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
 print('source-only plan',report['final_packages'],'packages',len(report['changed_existing']),'existing file overlays',report['new_files_count'],'additions',report['proposed_overlay_bytes'],'bytes. UNCOMPILED; warnings',report['static_direct_reference_warnings'])
