"""Read retained compiler media/known candidate tool files and current capacity.
No executable invocation, loader query, compiler/check/lint/test/clock/socket,
no download, no extraction or build. Prior tool versions are prior observations.
"""
import argparse, hashlib, json, os
from pathlib import Path
import tarfile

BUNDLE='f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b'
BLOOD='00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88'
CLANG='0a3c55936ac43954fbe4914e6e73b577ca9e35e75d89ef13d3e28c187f41ca1a'
LLD='7a2fd87d82662beac4371a1a21067b37cd4b7d43777aa61c089d85c45f772f6e'
RESOURCE='17c7f0b3b505d08a4f489f6e269be1bfad346821cead9030623582be58a64e7e'

def digest_file(p):
    h=hashlib.sha256();size=0
    with Path(p).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block);size+=len(block)
    return {'bytes':size,'sha256':h.hexdigest()}

def digest_mem(b):return hashlib.sha256(b).hexdigest()
def digest_stream(f):
    h=hashlib.sha256();size=0
    for block in iter(lambda:f.read(1024*1024),b''):
        h.update(block);size+=len(block)
    return {'bytes':size,'sha256':h.hexdigest()}

def capacity(workspace):
    fs=os.statvfs(workspace);mem={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        k,v=line.split(':',1)
        if k in ('MemTotal','MemAvailable','SwapTotal','SwapFree'):
            mem[k+'_bytes']=int(v.split()[0])*1024
    cg={}
    for n in ('memory.max','memory.current','cpu.max','pids.max','pids.current','cpuset.cpus.effective'):
        p=Path('/sys/fs/cgroup')/n
        cg[n]=p.read_text().strip() if p.is_file() else None
    return {'workspace_capacity_bytes':fs.f_blocks*fs.f_frsize,'workspace_free_available_bytes':fs.f_bavail*fs.f_frsize,'memory':mem,'cpu_affinity_count':len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,'logical_cpu_count':os.cpu_count(),'cgroup_v2_read_path_values':cg,'cgroup_values_unavailable_do_not_imply_no_limit':True,'host_machine':os.uname().machine,'measurement_scope':'current statvfs, /proc/meminfo, process CPU affinity and optional cgroup v2 files; no execution of candidate and no clock query. Future isolated executor capacity may differ.'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--retained-toolchain-root',type=Path,required=True)
    p.add_argument('--prior-tool-observation',type=Path,required=True)
    p.add_argument('--workspace-capacity-root',type=Path,required=True)
    a=p.parse_args();root=a.retained_toolchain_root.resolve(strict=True)
    prior_raw=a.prior_tool_observation.read_bytes();prior=json.loads(prior_raw)
    arc=root/'blood-0.0.22-linux-x86_64.tar.gz';dist=root/'blood-dist'
    bundle=digest_file(arc);assert bundle=={'bytes':132112845,'sha256':BUNDLE}
    expected=prior['current_distribution']['members'];rows={}
    with tarfile.open(arc,'r:gz') as t:
        members=t.getmembers()
        assert len(members)==86 and sum(m.isdir() for m in members)==19
        for m in members:
            rel=Path(m.name);assert not rel.is_absolute() and '..' not in rel.parts
            if m.isdir():continue
            assert m.isfile() and m.name not in rows
            stream=t.extractfile(m);assert stream is not None
            row=digest_stream(stream);stream.close();assert row['bytes']==m.size
            actual=digest_file(dist/rel)
            assert actual==row and row=={k:expected[m.name][k] for k in ('bytes','sha256')}
            rows[m.name]=row
    assert len(rows)==67 and set(rows)==set(expected)
    fs=[f for f in dist.rglob('*') if f.is_file()]
    assert all(not f.is_symlink() for f in fs) and {f.relative_to(dist).as_posix() for f in fs}==set(rows)
    assert rows['blood']['sha256']==BLOOD
    retained=root/'debian/usr-root/usr/lib/llvm-19'
    selected={'blood_dist_executable':digest_file(dist/'blood'),'blood_sysroot':digest_file(dist/'std-store/sysroot.k2'),
              'retained_clang_executable':digest_file(retained/'bin/clang'),
              'retained_lld_executable':digest_file(retained/'bin/ld.lld')}
    assert selected['retained_clang_executable']['sha256']==CLANG and selected['retained_lld_executable']['sha256']==LLD
    rpath=retained/'lib/clang/19';resource=[]
    for f in sorted((f for f in rpath.rglob('*') if f.is_file()),key=lambda x:x.relative_to(rpath).as_posix()):
        rel=f.relative_to(rpath).as_posix();resource.append(digest_file(f)['sha256']+'  '+rel+'\n')
    resource_sha=digest_mem(''.join(resource).encode());assert len(resource)==241 and resource_sha==RESOURCE
    tools=prior['current_tools_and_dynamic_dependencies'];candidate={}
    def map_path(name):
        if name.startswith('<RETAINED_TOOLCHAIN>/'):
            return root/name[len('<RETAINED_TOOLCHAIN>/'):]
        return Path(name)
    def add_candidate(label,record):
        if 'sha256' not in record or not record.get('path') or not record.get('sha256'):return
        obs=digest_file(map_path(record['path']));assert obs=={k:record[k] for k in ('bytes','sha256')},label
        # Only file basename or SONAME, no personal or local filesystem path.
        candidate[label]={'file_basename':Path(record['path']).name,**obs,'matches_preexisting_current_file_pin':True}
    for name,record in tools.items():
        add_candidate(name,record)
        for d in record.get('current_transitive_loader_resolution',[]):
            add_candidate(name+':prior_candidate:'+d['soname'],d)
    for name,record in prior['current_link_input_candidates_not_historical_link_map'].items():
        add_candidate('prior_candidate_link_input:'+name,record)
    index=prior['retained_Debian_index'];archives={}
    for rec in index['matching_archive_packages']:
        data=digest_file(root/'debian'/rec['name']);assert data=={k:rec[k] for k in ('bytes','sha256')}
        archives[rec['name']]=data
    for filename,key in [('Packages.xz','Packages_xz_sha256'),('Release','Release_sha256'),('Release.gpg','Release_gpg_sha256')]:
        data=digest_file(root/'debian'/filename);assert data['sha256']==index[key];archives[filename]=data
    osrel={}
    for line in Path('/etc/os-release').read_text().splitlines():
        if '=' in line:
            k,v=line.split('=',1)
            if k in ('ID','VERSION_ID','VERSION_CODENAME','PRETTY_NAME'):osrel[k]=v.strip('"')
    measured=capacity(a.workspace_capacity_root)
    receipt={'scope':'CURRENT_STATIC_REHASH_ONLY_NO_EXECUTION','prior_observation_sha256':digest_mem(prior_raw),
      'official_bundle_pinned':bundle,'archive_members_67_exact_local_and_previous_pin':rows,
      'unpacked_distribution_exact_no_extra_regular_files':True,'std_resource_file_count':len(resource),
      'std_resource_manifest_sha256':resource_sha,'selected_tool_file_hashes':selected,
      'previous_loader_and_link_input_file_candidate_hashes_only':candidate,
      'candidate_files_are_not_current_dynamic_loaded_closure':True,
      'retained_debian_archives_and_index_file_hashes':archives,'new_debian_signature_check_performed':False,
      'prior_recorded_tool_versions_not_current_executable_query':{k:prior['current_compiler_metadata'][k] for k in ('blood_version','clang_version','lld_version')},
      'current_host_os_release_read':osrel,'current_capacity':measured,
      'actual_current_compiler_version_query':None,'actual_current_toolchain_invocation':False,
      'actual_future_target_cpu_or_codegen_link_argv':None,'actual_future_loaded_library_closure':None,
      'actual_future_isolation_resource_cap_enforced':None,'actual_current_clock_query':False,
      'actual_compiler_calls':0,'actual_test_cases':0,'actual_native_builds':0,'actual_socket_cases':0,
      'prior_producer_digest_discrepancy_resolved':False,'no_prior_binary_reuse_or_equality_waiver':True}
    print(json.dumps(receipt,indent=2,sort_keys=True))

if __name__=='__main__':main()
