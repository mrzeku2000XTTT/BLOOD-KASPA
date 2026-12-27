"""Static-only rebase of exact 105-package archival RPC plan onto final configured daemon.

Every input is read-only. By default only JSON and optional text diff go to
fresh outputs. Optional --overlay-out writes changed and added source files
only, never a compiler DB, combined stage, daemon, or network action.
"""
import argparse,difflib,hashlib,json,os,re,runpy,pathlib as P
sha=lambda b:hashlib.sha256(b).hexdigest()
CONFIG_LEDGER='bc0b5af3e80007db30b3f6f4b88ea9189e46f2834bc5039486836abc3ea9034f'
EXPECTED_ADDED={'daemon-config-pure/config.blood','daemon-config-pure/package.blood','dual/configured_binding.blood','dual/configured_tests.blood','service-binding-pure/binding.blood','service-binding-pure/package.blood'}
EXPECTED_CHANGED={'dual/client.blood','dual/entry.blood','dual/package.blood','native-node/unified_entry.blood','workspace.blood'}
MAIN='5816b4c221bf92e1ea1c3d3c2bf4b27b67c204d7'
HEAD='f874333523cfecdf7c25ccf083117425e1d1a245'
TREE='879fb47af50f71061d9b5bf227eefa76c79c9aeb'
def exact(root,ledger,extra=None):
 rows={}
 for line in ledger.decode().splitlines():
  h,p=line.split('  ',1);assert p not in rows and not P.PurePosixPath(p).is_absolute() and '..' not in P.PurePosixPath(p).parts
  f=root/p;assert f.is_file() and not f.is_symlink() and root.resolve() in f.resolve().parents,p
  b=f.read_bytes();assert sha(b)==h,p
  rows[p]=b
 if extra:
  for path in extra:
   f=root/path;assert f.is_file() and not f.is_symlink();rows[path]=f.read_bytes()
 actual={str(x.relative_to(root))for x in root.rglob('*')if x.is_file()and (x.suffix=='.blood' or x.name=='LICENSE')}
 assert actual==set(rows),(sorted(actual-set(rows)),sorted(set(rows)-actual))
 return rows
def one(s,x,y):
 assert s.count(x)==1,(x,s.count(x))
 return s.replace(x,y)
def produce(a):
 old=a.legacy_proposal
 # All exact original pin and algorithm checks repeated and no modified files.
 for line in (old/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,p=line.split('  ',1);assert sha((old/p).read_bytes())==h,p
 m=runpy.run_path(str(old/'plan_overlay.py'))
 baseline=exact(a.legacy_stage,(old/'DAEMON-STAGED-SHA256.txt').read_bytes())
 arows=exact(a.qualified_stage,(old/'ARCHIVE-STAGED-SHA256.txt').read_bytes(),['workspace.blood'])
 assert sha(arows['workspace.blood'])==(old/'ARCHIVE-WORKSPACE-SHA256.txt').read_text().split('  ',1)[0]
 files,prior=m['patch'](a.legacy_stage,a.qualified_stage)
 prior['overlay_materialized']=False
 assert prior==json.loads((old/'PROPOSAL.json').read_text())
 l=a.configured_ledger.read_bytes();assert sha(l)==CONFIG_LEDGER
 actual=exact(a.configured_stage,l)
 assert len(baseline)==368 and len(actual)==374 and len(arows)==212
 assert set(actual)-set(baseline)==EXPECTED_ADDED
 assert not set(baseline)-set(actual)
 assert {p for p in set(actual)&set(baseline) if actual[p]!=baseline[p]}==EXPECTED_CHANGED
 # ONLY the configured main/help and workspace need rebasing. The other
 # two existing overlay paths are exactly the same as prior pre-config.
 assert actual['native-node/package.blood']==baseline['native-node/package.blood']
 assert actual['rpc-parity/package.blood']==baseline['rpc-parity/package.blood']
 original=dict(files)
 entry=actual['native-node/unified_entry.blood'].decode()
 newentry=one(entry,'  if std.sys.Env.arg(0)==.Some("--offline-acquire"){','''  if std.sys.Env.arg(0)==.Some("--offline-archive-fixture-rpc"){
   return kaspa.archive_fixture_rpc.command()
  }
  if std.sys.Env.arg(0)==.Some("--offline-acquire"){''')
 h='client <loopback-port> <10|11> identity|gzip (local fixture requester)")'
 newentry=one(newentry,h,h[:-2]+'\\n--offline-archive-fixture-rpc <archive-dir> <read-pin> <request-file> --custom450-222-only (read-only original archive fixture)")')
 assert 'serve-configured-recover' in newentry
 # Exact reverse of only two substitutions recovers configured owner.
 recovered=one(newentry,'  if std.sys.Env.arg(0)==.Some("--offline-archive-fixture-rpc"){\n   return kaspa.archive_fixture_rpc.command()\n  }\n','')
 recovered=one(recovered,'\\n--offline-archive-fixture-rpc <archive-dir> <read-pin> <request-file> --custom450-222-only (read-only original archive fixture)','')
 assert recovered==entry
 files['native-node/unified_entry.blood']=newentry.encode()
 members=m['members'];package_map=m['package_map'];source_namespaces=m['source_namespaces'];source_refs=m['source_refs'];DEP=m['DEP']
 prior_members=set(members(baseline['workspace.blood']))
 archived_members=set(members(original['workspace.blood']))-prior_members
 config_members=set(members(actual['workspace.blood']))
 assert config_members-prior_members=={'daemon-config-pure','service-binding-pure'}
 assert len(config_members)==85 and not (archived_members&config_members)
 files['workspace.blood']=('Workspace { members: '+json.dumps(sorted(config_members|archived_members))+', toolchain: "0.0.22" }\n').encode()
 assert {p for p in files if files[p]!=original[p]}=={'native-node/unified_entry.blood','workspace.blood'}
 assert not (set(files)&EXPECTED_ADDED)
 final=dict(actual,**files);ex={p:sha(v) for p,v in files.items()}
 changed={p for p in files if p in actual};assert changed==set(prior['changed_existing'])
 assert all(final[p]==actual[p]for p in actual if p not in changed)
 bmap=package_map(actual,actual['workspace.blood'])
 fmap=package_map(final,final['workspace.blood'])
 assert len(bmap)==85 and len(fmap)==107
 graph={n:DEP.findall(fs['package.blood'].decode()) for n,(_,fs) in fmap.items()}
 assert all(len(set(ds))==len(ds)for ds in graph.values()),'duplicate dependencies'
 assert all(set(ds)<=set(graph)for ds in graph.values())
 seen=set();stack=set()
 def visit(n):
  assert n not in stack,('cycle',n)
  if n in seen:return
  stack.add(n)
  for p in graph[n]:visit(p)
  stack.remove(n);seen.add(n)
 for n in graph:visit(n)
 nsmap={}
 for name,(_,fs) in fmap.items():
  for ns in source_namespaces(fs):nsmap.setdefault(ns,set()).add(name)
 bnsmap={}
 for name,(_,fs) in bmap.items():
  for ns in source_namespaces(fs):bnsmap.setdefault(ns,set()).add(name)
 assert all(nsmap[n]==v for n,v in bnsmap.items()),'namespace reassignment'
 assert 'kaspa.archive_fixture_rpc'in nsmap
 assert not any(n in nsmap and len(nsmap[n])>1 for n in set(nsmap)-set(bnsmap))
 # Only new overlay code or archive packages checked for lexical refs.
 # Unknown textual refs are flagged separately from absent direct deps.
 tests=[x['package']for x in prior['unique_archive_packages']]+['kaspa_node_rpc_genesis_parity','kaspa_archive_fixture_rpc_front']
 missing={};unknown={}
 for name in tests:
  _,fs=fmap[name]
  if name=='kaspa_node_rpc_genesis_parity':fs={'scoped_dispatch.blood':fs['scoped_dispatch.blood']}
  ref=source_refs(fs)
  no_owner=sorted(ref-set(nsmap))
  no_dep=sorted(n for n in ref&set(nsmap)if name not in nsmap[n] and not nsmap[n]&set(graph[name]))
  if no_owner:unknown[name]=no_owner
  if no_dep:missing[name]=no_dep
 # Ensure genuine dual/local config owners plus their source files preserved.
 for p in EXPECTED_ADDED|{'dual/client.blood','dual/entry.blood','dual/package.blood','dual/state.blood','dual/lifecycle_bind.blood','rpc-parity/parity.blood','rpc-lab/protocol.blood'}:assert final[p]==actual[p],p
 entrydiff=''.join(difflib.unified_diff(entry.splitlines(True),newentry.splitlines(True),fromfile='configured/native-node/unified_entry.blood',tofile='proposed/native-node/unified_entry.blood'))
 report={
  'status':'SOURCE_ONLY_CONFIGURED_REBASE_UNCOMPILED','latest_merge':MAIN,'exact_reviewed_pr125_head':HEAD,'reviewed_tree':TREE,
  'configured_stage_ledger_sha256':sha(l),'old_plan_sha256':sha((old/'PROPOSAL.json').read_bytes()),
  'legacy_daemon_pinned_files':len(baseline),'configured_daemon_pinned_files':len(actual),'archive_pinned_files_including_workspace':len(arows),
  'configured_stage_added':sorted(EXPECTED_ADDED),'configured_stage_changed':sorted(EXPECTED_CHANGED),
  'legacy_plan_overlay_rebased_files':['native-node/unified_entry.blood','workspace.blood'],
  'configured_daemon_packages':len(bmap),'final_packages':len(fmap),'unchanged_configured_source_files':len(actual)-len(changed),
  'changed_existing':sorted(changed),'new_files_count':len(files)-len(changed),'proposed_overlay_bytes':sum(len(v)for v in files.values()),
  'overlay_sha256':dict(sorted(ex.items())),'expected_combined_stage_sha256':{p:sha(v) for p,v in sorted(final.items())},
  'static_dependency_graph':graph,'static_direct_reference_warnings':missing,'unresolved_lexical_namespaces':unknown,
  'entry_diff':entrydiff,'current_and_configured_handlers_preserved':True,'scope':'offline read-only Custom450-222 fixture only, no public peers',
  'compile_or_runtime_run':False,'overlay_materialized':False,'combined_stage_materialized':False}
 assert not missing
 assert not unknown, unknown
 return files,report
def main():
 p=argparse.ArgumentParser()
 for n in ('legacy-proposal','legacy-stage','configured-stage','qualified-stage','configured-ledger','plan'):p.add_argument('--'+n,required=True,type=P.Path)
 p.add_argument('--entry-diff',type=P.Path);p.add_argument('--overlay-out',type=P.Path)
 a=p.parse_args()
 files,r=produce(a)
 for v in (a.plan,a.entry_diff,a.overlay_out):
  if v:assert not v.exists(),v
 if a.overlay_out:
  out=a.overlay_out.resolve()
  assert all(out!=x.resolve() and x.resolve() not in out.parents for x in (a.legacy_proposal,a.legacy_stage,a.configured_stage,a.qualified_stage))
  out.mkdir(parents=True,exist_ok=False)
  for p,b in files.items():
   f=out/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  r['overlay_materialized']=True
 a.plan.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 if a.entry_diff:a.entry_diff.write_text(r['entry_diff'])
 print('PASS source-only configured rebase:',r['final_packages'],'packages',r['new_files_count'],'additions',r['proposed_overlay_bytes'],'bytes; no compile')
if __name__=='__main__':main()
