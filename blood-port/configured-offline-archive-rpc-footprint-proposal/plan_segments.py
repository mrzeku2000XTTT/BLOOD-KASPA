"""Source-only configured-daemon build segmentation and fixture footprint analysis.

Reads a verified corrected 475-file source stage; never creates a build,
cache, combined stage, code generation, subprocess, or network connection.
"""
import argparse,hashlib,json,re,pathlib as P
SHA=lambda b:hashlib.sha256(b).hexdigest()
FINAL_MANIFEST='2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab'
PARENT_PLAN='eaad842cffa2184c2798142e03cea18c5fbe054279d9a9e682671593b661dd8d'
FRONT='kaspa_archive_fixture_rpc_front';NATIVE='kaspa_tn10_unified_native_front'
DEP=re.compile(r'\bDep\s*\{\s*name\s*:\s*"([^"]+)"')
NAME=re.compile(r'\bname\s*:\s*"([^"]+)"')
NAMESPACE=re.compile(r'^\s*namespace\s+(kaspa\.[A-Za-z0-9_]+)\s*$',re.M)
FUNC=re.compile(rb'(?m)^\s*(?:priv\s+|pub\s+)?fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(')
# Test-only executable entry. Reuses exact checked command with all argument,
# authority, path, batch, no-write guards. Not a production second server.
ENTRY=b'// Private integration-test driver only; exact command owner.\nnamespace kaspa.archive_fixture_rpc\npub fn artifact_test_main()->u8{provide {std.sys.Host}{command()}}\n'
def main():
 p=argparse.ArgumentParser()
 for n in ('stage','final-manifest','parent-plan','out'):p.add_argument('--'+n,type=P.Path,required=True)
 a=p.parse_args();out=a.out;assert not out.exists()
 ledger=a.final_manifest.read_bytes();assert SHA(ledger)==FINAL_MANIFEST
 pp=a.parent_plan.read_bytes();assert SHA(pp)==PARENT_PLAN
 expected={n:h for h,n in (l.split('  ',1)for l in ledger.decode().splitlines())}
 files={}
 for n,h in expected.items():
  f=a.stage/n;assert f.is_file() and not f.is_symlink() and a.stage.resolve() in f.resolve().parents
  data=f.read_bytes();assert SHA(data)==h,n;files[n]=data
 assert len(files)==475
 pplan=json.loads(pp);graph=pplan['static_dependency_graph']
 # Map source packages exactly from workspace entries. No path aliases,
 # test-dependency or external source path omitted in the selected closure.
 members=json.loads(re.search(rb'members\s*:\s*(\[.*?\])\s*,\s*toolchain\s*:\s*"0\.0\.22"',files['workspace.blood'],re.S)[1])
 dirs={};manifests={}
 for loc in members:
  s=files[loc+'/package.blood'].decode();n=NAME.search(s)[1];assert n not in dirs
  dirs[n]=loc;manifests[n]=s
  assert DEP.findall(s)==graph[n]
 assert len(dirs)==107 and set(dirs)==set(graph)
 def closure(root):
  out=set()
  def visit(n):
   if n in out:return
   out.add(n)
   for k in graph[n]:visit(k)
  visit(root)
  return out
 def source_paths(pkgs):
  # Actual first-party nested packages (e.g pkg/tls/io) are assigned by
  # longest workspace directory prefix, so no omitted file/double count.
  all_dirs=sorted(dirs.items(),key=lambda nv:len(nv[1]),reverse=True)
  found={}
  for path,b in files.items():
   if not path.endswith('.blood')or path=='workspace.blood':continue
   owner=next((n for n,d in all_dirs if path.startswith(d+'/')),None)
   if owner in pkgs:found[path]=b
  return found
 arc=closure(FRONT);current=closure(NATIVE);mainonly=current-arc
 assert len(arc)==65 and len(current)==106 and arc<=current
 arc_files=source_paths(arc);main_files=source_paths(current);only_files=source_paths(mainonly)
 assert len(arc_files)==207 and set(arc_files).isdisjoint(only_files)
 assert set(arc_files)|set(only_files)==set(main_files)
 assert not any('test_deps:' in manifests[n] or 'source:' in manifests[n] or re.search(r'\.Net\b',manifests[n]) for n in arc)
 assert not any(dirs[n].startswith('pkg/')for n in arc)
 # Exact curated test stage adds only this one command entry and workspace.
 workspace=('Workspace { members: '+json.dumps(sorted(dirs[n]for n in arc))+', toolchain: "0.0.22" }\n').encode()
 driver_path='archive-fixture-front/driver_test_entry.blood'
 assert driver_path not in files
 driver_stage={**arc_files,'LICENSE':files['LICENSE'],'workspace.blood':workspace,driver_path:ENTRY}
 assert len(driver_stage)==210
 # Future combined native projection: only runtime triple678 / pin are
 # referenced by actual configured source recovery (standalone original
 # query CLI/full fixture generator is not in this production stage).
 qpath='query/full_fixture.blood';raw=files[qpath]
 defs=list(FUNC.finditer(raw));names=[m[1].decode() for m in defs];assert len(names)==18 and names[-2:]==['triple678','triple678_pin']
 pattern=re.compile(r'\b('+'|'.join(re.escape(n)for n in names)+r')\s*\(')
 external={}
 for path,b in files.items():
  if path==qpath or not path.endswith('.blood'):continue
  text=b.decode()
  names_here=NAMESPACE.findall(text)
  if 'kaspa.tn10_node_query'in names_here:
   hits=sorted(set(pattern.findall(text)))
   # body8 etc unrelated small fixture definitions do not count because
   # only names defined by full_fixture are in pattern.
  else:
   hits=sorted(set(re.findall(r'kaspa\.tn10_node_query\.('+'|'.join(re.escape(n)for n in names)+r')\s*\(',text)))
  if hits:external[path]=hits
 assert external=={'query/recovery.blood':['triple678','triple678_pin']},external
 prefix=raw[:defs[0].start()]
 assert prefix.strip()==b'namespace kaspa.tn10_node_query'
 tail=raw[defs[-2].start():]
 retained=prefix+tail
 assert [m[1].decode()for m in FUNC.finditer(retained)]==names[-2:]
 # Retained functions contain no reference to omitted function names.
 assert set(pattern.findall(retained.decode()))==set(names[-2:])
 per=[]
 for n in sorted(mainonly):
  paths=source_paths({n});per.append({'package':n,'path':dirs[n],'files':len(paths),'bytes':sum(len(v)for v in paths.values())})
 per.sort(key=lambda x:x['bytes'],reverse=True)
 # All of this is unexecuted source-only projection, not an authority change.
 result={'status':'SOURCE_ONLY_SEGMENTATION_PROPOSAL_UNRUN','corrected_stage_manifest_sha256':SHA(ledger),'configured_parent_plan_sha256':SHA(pp),
   'full_workspace_packages':107,'native_main_transitive_packages':len(current),'native_main_source_files':len(main_files),'native_main_source_bytes':sum(len(v)for v in main_files.values()),
   'archive_driver_transitive_packages':len(arc),'archive_driver_original_source_files':len(arc_files),'archive_driver_original_source_bytes':sum(len(v)for v in arc_files.values()),
   'archive_driver_workspace_files_including_license_and_entry':len(driver_stage),'archive_driver_workspace_bytes_including_license_and_entry':sum(len(v)for v in driver_stage.values()),
   'archive_driver_packages':{n:dirs[n]for n in sorted(arc)},'archive_driver_src_hashes':{n:SHA(v)for n,v in sorted(driver_stage.items())},
   'archive_driver_derivation':{'workspace':'new exact closure membership only','entry':driver_path,'entry_function':'kaspa.archive_fixture_rpc.artifact_test_main','all_other_files':'exact corrected configured stage'},
   'native_only_package_count':len(mainonly),'native_only_source_files':len(only_files),'native_only_source_bytes':sum(len(v)for v in only_files.values()),'native_only_owners_by_bytes':per,
   'query_fixture_projection':{'path':qpath,'original_sha256':SHA(raw),'original_bytes':len(raw),'original_function_names':names,'runtime_external_reference_names':external,
     'retained_sha256':SHA(retained),'retained_bytes':len(retained),'retained_names':names[-2:],'omitted_names_preserved_in_original_query_stage':names[:-2],'input_reduction_bytes':len(raw)-len(retained),
     'claim':'lexical call reference check only; exact retained native recovery fixture tail; not compiler reachability or runtime proof'},
   'compiled_or_stage_materialized':False,'native_tested':False,'public_network':False}
 out.mkdir()
 (out/'SEGMENTATION.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 (out/'archive-driver-entry.blood.proposal').write_bytes(ENTRY)
 (out/'archive-driver-workspace.blood.proposal').write_bytes(workspace)
 (out/'retained-query-fixture.blood.proposal').write_bytes(retained)
 print('PASS static',len(arc),'archive closure packages',len(driver_stage),'files including proposed entry; native',len(current),'packages')
 print('Projected retained fixture',len(raw),'->',len(retained),'bytes; all original inputs untouched; no compiler')
if __name__=='__main__':main()
