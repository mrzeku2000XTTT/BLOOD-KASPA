"""Build original-record adapter SOURCE and pin all inputs only; no compiler invocation."""
import argparse,hashlib,io,json,re,tarfile,tomllib
from pathlib import Path
H=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
def read(p,z=None):
 assert p.is_file()and not p.is_symlink(),p
 b=p.read_bytes()
 if z is not None:assert SHA(b)==z,p
 return b
def verify(p,z):
 for l in read(p/'PACKAGE-SHA256.txt',z).decode().splitlines():
  h,n=l.split('  ',1);read(p/n,h)
def old_sources(R,p):
 out={}
 for l in read(p).decode().splitlines():
  h,n=l.split('  ',1);out[n]=read(R/n,h)
 return out
def block(s,label):
 i=s.index(label);a=s.index('{',i);d=1;p=a+1
 while d:
  d+=(s[p]=='{')-(s[p]=='}');p+=1
 return s[i:p]
def tarinspect(p,pin):
 b=read(p,pin);files={}
 with tarfile.open(fileobj=io.BytesIO(b))as t:
  pre=p.name.removesuffix('.crate')
  for m in t.getmembers():
   assert m.name.split('/')[0]==pre and not any(x in ('..','')for x in m.name.split('/')) and (m.isfile()or m.isdir()),m.name
   if m.isfile():files[m.name]=t.extractfile(m).read()
 return files
def plan(W):
 R=W/'rusty-kaspa-reference-resume';prior=W/'storage-row211-bincode-verify-04';p=prior/'package'
 d=W/'storage-row211-depth-nondaa-proposal-06/package'
 native=W/'storage-row211-layout-native-verified-12/package'
 j=W/'header211-independent-verification-01/package';physical=W/'storage-row211-owner-check-02/package'
 for a,z in [(p,'97c2e14647547649540913273210d3a293cfcc3b0c4da3b2468007a950d9bce6'),
 (d,'1238c7c1bf36db2ceace7c78da5a1168fcb2863afb62ecdef61ed95529dd9c53'),
 (native,'aa699aad2b7f9db494ee5dcd2b349a72922f592b241a199dc6340e71cd522fe5'),
 (physical,'b48943c027d101230d000c0b13fb9669e07315ee8569bf1e59575bc9e882a78e')]:verify(a,z)
 srcs=old_sources(R,p/'ORIGINAL-SOURCES-SHA256.txt');srcs.update(old_sources(R,d/'RUST-SHA256.txt'))
 core=srcs['consensus/core/src/lib.rs'].decode();orig=srcs['consensus/core/src/blockhash.rs'].decode();ds=srcs['consensus/src/model/stores/depth.rs'].decode()
 daa=srcs['consensus/src/model/stores/daa.rs'].decode();access=srcs['database/src/access.rs'].decode();reg=srcs['database/src/registry.rs'].decode()
 hashes=srcs['crypto/hashes/src/lib.rs'].decode()
 assert 'CachedDbAccess<Hash, Arc<BlockHashSet>, BlockHasher>'in daa and 'DatabaseStorePrefixes::NonDaaMergeset.into()'in daa
 assert 'CachedDbAccess<Hash, BlockDepthInfo, BlockHasher>'in ds and 'DatabaseStorePrefixes::BlockDepth.into()'in ds
 assert 'let bin_data = bincode::serialize(&data)?;'in block(access,'pub fn write(&self')
 assert re.search(r'NonDaaMergeset\s*=\s*3,',reg)and re.search(r'BlockDepth\s*=\s*4,',reg)
 model=json.loads(read(d/'EXPECTED-LAYOUT.json','171d136e015f98e9e37562b0e787d8abac91b29cfaa5534561488cad5187a2b6'))
 n=json.loads(read(native/'VERIFICATION.json','5c7d6029d3c475d66cb72b4ae20901fa86ca7a22c2c73bf74515b970bf0acee1'))
 assert n['supplied_layout_verified']and n['actual_native_receipt']['modeled_03_04_only']and not n['actual_physical_full_records']
 store=json.loads(read(physical/'VERIFY.json'));assert store['physical_families']['03']==store['physical_families']['04']==0
 g=json.loads(read(j/'frozen-proposal/EXPECTED-GD-ROW.json'));dep=json.loads(read(j/'frozen-proposal/depth/EXPECTED-DEPTH-ROW.json'))
 sem=json.loads(read(j/'NATIVE-REVIEW.json','2a6e687dc4c1955f791269b3e6ec1a0303a257c373cf77dd85c38af0e831de9f'))
 assert g['id']==dep['id']==model['id']==store['row211'] and g['point']==dep['point']==206
 assert g['non_daa']==[] and model['actual_prior_non_daa_empty']
 assert dep['merge_origin']and dep['finality_origin']and dep['merge_root']is None and dep['finality']is None
 assert model['processing_point']==g['point_id']!=model['declared_point']==g['declared_pruning']
 assert model['source_declared_depth_hashes']==[dep['reference_merge_root'],dep['reference_finality']]
 assert sem['pins']['join_pin']==model['join_pin']==store['semantic_expected_join_pin']
 assert model['non_daa_key']=='03'+g['id']and model['depth_key']=='04'+g['id']
 # Exact official Cargo.lock archive integrity and feature definitions.
 lock=tomllib.loads(srcs['Cargo.lock'].decode());cargo=tomllib.loads(srcs['Cargo.toml'].decode())
 feat=cargo['workspace']['dependencies']['hashbrown']
 assert feat=={'version':'0.15','default-features':False,'features':['default-hasher','inline-more','serde']}
 pins={}
 for line in read(p/'CRATES-SHA256.txt').decode().splitlines():
  z,name=line.split('  ',1);pins[name]=z;read(prior/'crates'/name,z)
 pins.update({'hashbrown-0.15.5.crate':'9229cfe53dfd69f0609a49f65461bd93001ea1ef889cd5529dd176593f5338a1',
 'foldhash-0.1.5.crate':'d9c4f5dac5e15c24eb999c26181a6ca40b39fe946cbe4c263c7209467bc83af2'})
 for name,z in pins.items():
  c,v=name.removesuffix('.crate').rsplit('-',1);match=[a for a in lock['package']if a['name']==c and a['version']==v]
  assert len(match)==1 and match[0]['checksum']==z,name
 private=W/'storage-row211-depth-nondaa-serde-plan-13/private-crates'
 hf=tarinspect(private/'hashbrown-0.15.5.crate',pins['hashbrown-0.15.5.crate'])
 ff=tarinspect(private/'foldhash-0.1.5.crate',pins['foldhash-0.1.5.crate'])
 st=hf['hashbrown-0.15.5/src/external_trait_impls/serde.rs'].decode()
 assert 'serializer.collect_seq(self)'in st and 'values.insert(value);'in st and 'cmp::min(hint.unwrap_or(0), 4096)'in st
 hc=tomllib.loads(hf['hashbrown-0.15.5/Cargo.toml'].decode());fc=tomllib.loads(ff['foldhash-0.1.5/Cargo.toml'].decode())
 assert hc['package']['edition']==fc['package']['edition']=='2021' and hc['features']['default-hasher']==['dep:foldhash']
 assert not hc['dependencies']['foldhash']['default-features']
 assert not hc['dependencies']['serde']['default-features']
 # Extract narrow exact binary hash methods from actual previously compiled
 # source, preserving disclosed Rust1.85.1 equivalent chunks shim.
 adapter=read(prior/'adapter.rs','939f60ec8db9efe4caed84686c6bccc19d194c492aba5fc449920a05b6eaa6a2').decode()
 prefix=adapter[:adapter.index('#[derive(Clone,Copy,Default,Debug,Eq,PartialEq)]\npub struct Uint192')]
 old='use std::{sync::Arc,collections::{HashMap,HashSet},hash::{Hash as CoreHash,Hasher as CoreHasher,Hasher,BuildHasher}};'
 assert prefix.count(old)==1
 reexport=re.search(r'pub type HashSet<T, S = std::hash::RandomState> = hashbrown::HashSet<T, S>;',core)[0]
 prefix=prefix.replace(old,'use std::{sync::Arc,hash::{Hash as CoreHash,Hasher as CoreHasher,Hasher,BuildHasher}};\n'+reexport)
 hashsize=re.search(r'pub const HASH_SIZE: usize = 32;',hashes)[0]
 frombytes=block(hashes,'pub const fn from_bytes(bytes: [u8; HASH_SIZE])')
 hasher=re.search(r'#\[derive\(Default, Clone, Copy\)\]\npub struct BlockHasher\(u64\);',core)[0]
 blks=[prefix,hashsize,'impl Hash{'+frombytes+'}',hasher,block(core,'impl Hasher for BlockHasher'),block(core,'impl BuildHasher for BlockHasher'),
 re.search(r'pub type BlockHashSet = HashSet<Hash, BlockHasher>;',core)[0]]
 for line in ('pub const NONE: Hash = Hash::from_bytes([0u8; HASH_SIZE]);','pub const ORIGIN: Hash = Hash::from_bytes([0xfe; HASH_SIZE]);'):
  assert line in orig;blks.append(line)
 decl=block(ds,'struct BlockDepthInfo')
 assert decl=='struct BlockDepthInfo {\n    merge_depth_root: Hash,\n    finality_point: Hash,\n}'
 ix=ds.index(decl);assert ds[:ix].endswith('#[derive(Clone, Copy, Serialize, Deserialize)]\n')
 blks+=['#[derive(Clone, Copy, Serialize, Deserialize)]\n'+decl,block(adapter,'fn strict<T:serde::de::DeserializeOwned>')]
 consts={'ROW211':g['id'],'PROCESSING_POINT':model['processing_point'],'DECLARED_POINT':model['declared_point']}
 for k,v in consts.items():blks.append(f'const {k}:&str="{v}";')
 blks.append('const PARENTS:[&str;3]=['+','.join(json.dumps(id)for id in g['direct_parents'])+'];')
 blks.append('const DECLARED_DEPTH_ROOTS:[&str;2]=['+','.join(json.dumps(id)for id in model['source_declared_depth_hashes'])+'];')
 blks.append(read(H/'reference_tail.rs').decode())
 art='\n'.join(blks).encode()
 rustbase=W/'audit-pr1-36-ultra/ivy-14/rustpkgs/stage/usr'
 linked={
 str((prior/'alloc-exact/libbincode.rlib').relative_to(W)):'c81a0349947322e7f7988b84811a4abe4a0db74f964a5175db250f931cad000e',
 str((prior/'alloc-exact/libserde.rlib').relative_to(W)):'c340aa91a8dc6ec728e615fd4922e79ef65329321d89e46338b849bcbc7b82c2',
 str((prior/'alloc-exact/libserde_core.rlib').relative_to(W)):'9f7f2430e7ebe1765ccbd7e73b148dbc33c5cc3e533ac4d84fb94dbf710a5186',
 str((prior/'build/libserde_derive.so').relative_to(W)):'ebb8a97b90eaea93d33a00cbadd21272d6ad56351763cba1fb29fb882951eb21',
 str((rustbase/'bin/rustc').relative_to(W)):'b4e139165f4f075f9a3fb4b20e7e4898472f08304961706072752d4aa11522b1',
 str((rustbase/'lib/x86_64-linux-gnu/librustc_driver-2ac4dc0e5fac42cf.so').relative_to(W)):'8d984e01d92e91bf9c8b93917513f4d88a90326aaedf93413921b6c666c2f4b3',
 str((rustbase/'lib/rustlib/x86_64-unknown-linux-gnu/lib/libstd-075959f2f3bb421b.rlib').relative_to(W)):'c309704ff431e9be56b748c9ca8b5d73a497d9f5e54b3740fc5ecf1ea91f1334'}
 for a,z in linked.items():read(W/a,z)
 return {
 'status':'SOURCE_ONLY_EXACT_HASHBROWN_REFERENCE_UNCOMPILED',
 'adapter_sha256':SHA(art),'adapter_bytes':len(art),'upstream_sources_sha256':{n:SHA(b)for n,b in sorted(srcs.items())},'crate_archives_sha256':pins,
 'new_crates_source_files':len(hf)+len(ff),'new_private_archives_bytes':sum((private/k).stat().st_size for k in ('hashbrown-0.15.5.crate','foldhash-0.1.5.crate')),
 'hashbrown_feature_flags':feat['features'],'hashbrown_serde_impl_sha256':SHA(st.encode()),'foldhash_default_features':False,'previous_reference_links_sha256':linked,
 'prior_model_receipt_sha256':SHA(read(d/'EXPECTED-LAYOUT.json')),'prior_blood_native_layout_receipt_sha256':n['actual_native_receipt_sha256'],
 'actual_original_serializer_executed':False,'hashbrown_original_set_not_std':True,'full_original_node_executed':False,'model_context_only':True,
 'row211':g['id'],'processing_point':model['processing_point'],'declared_point':model['declared_point'],'direct_parents':g['direct_parents'],'declared_depth_roots':model['source_declared_depth_hashes'],
 'expected_empty_non_daa_sha256':model['non_daa_layout_sha'],'expected_modeled_origin_depth_sha256':model['depth_layout_sha'],
 'expected_set_positive_serializations':8,'expected_depth_serializations':6,'expected_prefix_refusals':[672,384],'expected_strict_trailing_refusals':14,
 'expected_default_trailing_accepts':14,'expected_duplicate_sequence_dedup':True,'expected_huge_count_refusal':True,
 'actual_physical_03_04_count':0,'actual_write':False,'actual_status':False,'current_admission':False
 },art
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('workspace',type=Path);p.add_argument('--adapter-out',type=Path);a=p.parse_args()
 r,b=plan(a.workspace.resolve())
 if a.adapter_out:
  with a.adapter_out.open('xb')as f:f.write(b)
 print(json.dumps(r,sort_keys=True,indent=2))
