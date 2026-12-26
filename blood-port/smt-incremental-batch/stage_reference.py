#!/usr/bin/env python3
"""Exact original method extraction; derive annotations/import and semantic store adapters only."""
import argparse,hashlib,pathlib,runpy,re,json
H=pathlib.Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda z:hashlib.sha256(z).hexdigest()
extract=runpy.run_path(str(P/'ghostdag-rust-reference-differential/stage_reference.py'),run_name='extractor')['extract']
def stage(out):
 out.mkdir(parents=True,exist_ok=True)
 src={}
 paths=['crypto/smt/src/tree.rs','crypto/smt/src/store.rs','crypto/smt/src/lib.rs','crypto/hashes/src/hashers.rs','consensus/seq-commit/src/hashing.rs','consensus/smt-store/src/processor.rs','consensus/smt-store/src/keys.rs','consensus/smt-store/src/branch_version_store.rs','consensus/smt-store/src/lane_version_store.rs','consensus/smt-store/src/score_index.rs','consensus/smt-store/src/reverse_blue_score.rs','database/src/registry.rs','consensus/src/model/stores/smt_metadata.rs','blood-port/pruning-snapshot-rust-reference-differential/reference.rs','blood-port/ghostdag-rust-reference-differential/stage_reference.py']
 for x in paths:src[x]=(R/x).read_text()
 tree,store,lib,hashers,hashing,processor,*_=src.values()
 pre=src[paths[-2]]
 code=pre[pre.index('#[derive(Clone,Copy,Default,Eq,PartialEq,Ord,PartialOrd,Hash,Debug)]pub struct Hash'):pre.index('#[link(name="libsodium.so.23"')]
 sel={'hash_adapter.rs':code,'hashers.rs':'\n'.join(extract(hashers,k)for k in ('pub trait HasherBase {','pub trait Hasher:','macro_rules! blake3_hasher {','macro_rules! impl_hasher {'))+'\n'+extract(hashers,'blake3_hasher! {')+'\n','hash_vectors.rs':extract(hashers,'fn run_test_vector<')+'\n'+extract(hashers,'fn test_blake3_vectors(')+'\n','smt_lib.rs':'\n'.join(extract(lib,k)for k in ['pub fn hash_node<','pub fn bit_at(','pub trait SmtHasher:']),'leaf_hash.rs':extract(hashing,'pub fn smt_leaf_hash(')}
 sel['hashers.rs']=sel['hashers.rs'].replace('macro_rules! impl_hasher','#[macro_export]\nmacro_rules! impl_hasher')
 # All relevant original store logic including canonical BranchKey, node codec,
 # sorted leaf updates and BTreeSmtStore. Remove unavailable zerocopy derives only.
 sel['store.rs']=re.sub(r'^\s*zerocopy::\w+,\n','',store.split('#[cfg(test)]',1)[0],flags=re.M).replace('//!','//')
 # Exact original pure update functions; avoid unrelated proof/test imports.
 sel['tree.rs']=tree[tree.index('pub type SmtNodeChanges'):tree.index('#[cfg(test)]\nmod tests')]
 # Exact original build, flush, leaf-change handling. Visibility only: expose
 # the diff to harness even if source methods later modularized.
 sel['processor.rs']='\n'.join([extract(processor,"struct VersionedBranchReader<'a,"), '#[derive(Clone, Copy, Debug, PartialEq, Eq)]\n'+extract(processor,'pub struct SmtReadBounds'),extract(processor,'impl SmtReadBounds'),extract(processor,'impl<F: Fn(Hash) -> bool> SmtStore'),extract(processor,'pub struct BlockLaneChanges'),extract(processor,'impl BlockLaneChanges'),extract(processor,"pub struct SmtProcessor<'a>"),extract(processor,"impl<'a> SmtProcessor<'a>"),extract(processor,'pub struct SmtBuild'),extract(processor,'impl SmtBuild')])
 # Pinned physical format from original registry and metadata fields.
 assert all(f'{name} = {p}' in src['database/src/registry.rs']for name,p in [('SmtBranchVersions',71),('SmtLaneVersions',73),('SmtScoreIndex',74),('SmtSeqCommitMeta',76)])
 for k,v in sel.items():(out/k).write_text(v)
 (out/'reference.rs').write_text((H/'reference.rs').read_text())
 return {'original':{x:sha((R/x).read_bytes())for x in paths},'staged':{x.name:sha(x.read_bytes())for x in sorted(out.glob('*.rs'))}}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=pathlib.Path);v=a.parse_args();print(json.dumps(stage(v.stage),sort_keys=True,indent=2))
