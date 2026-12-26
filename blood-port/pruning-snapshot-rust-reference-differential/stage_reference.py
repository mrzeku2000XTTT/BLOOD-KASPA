#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,runpy,argparse,re
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'ghostdag-rust-reference-differential';assert sha((Q/'stage_reference.py').read_bytes())=='6d2ccf67ae43dcd3d2f9ff7bc9f3c025bb40ab0eb46c05c174a512e6250e5673'
extract=runpy.run_path(str(Q/'stage_reference.py'),run_name='original_extractor')['extract']
PINS={
'consensus/seq-commit/src/verify.rs':'b62cb3d58c82e26ca55dd73362ece291748e0d3d7cc787fafb809905a31c7be8',
'consensus/seq-commit/src/hashing.rs':'e69eb032711b40df1f4524c3a2d165c821beedf92a689a4762e2c80ce192c46b',
'consensus/seq-commit/src/types.rs':'fc875a98ff879234bb86b3fa316c043c103781b26d079f55677e92a902d12b26',
'crypto/smt/src/lib.rs':'b42d0afe0bb9933907bf2ec090bd00ae75b2570c895830e9362431007a3ca4de',
'crypto/smt/src/proof.rs':'90905e784f09e0dddd302e92507c4204ce4a14464a2c11dda381de5b21fdc611',
'crypto/smt/src/streaming.rs':'63d454b1c28266478e20887a0288778254e7c2906ba3d921a9898cfcb5860842',
'crypto/smt/src/store.rs':'60e160c1d435d59ef1e8d2db03c4de7d54ca6aec95ce628e0b7fc76909989879',
'crypto/smt/build.rs':'93f801556dcda7bbeca79eee86f788556f9d8145626bb54f6a6a4c0cd6763bf1',
'crypto/hashes/src/hashers.rs':'752f6e6353b1316732e3141c8ac8a92094be70314e47ea83bb6dd68d5ca951c5',
'consensus/smt-store/src/streaming_import/mod.rs':'eb44e2abd74cea1690fe3a3e9338b486c5866fb76a1f62db610ca11b856d09af',
'consensus/smt-store/src/streaming_import/db_sink.rs':'a6cbb07cbdc9ab39a3da8cd51628badcb88b43fd6d59b3a0295624e8941e7a15',
'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'consensus/core/src/muhash.rs':'ef858f066b7c427822d6b52a534ebd5745024b7d091de830511e468b05ccc376',
'consensus/core/src/hashing/mod.rs':'06753f6981ab9b0d2a26598ca43e6599886a70fed75f767cb559b66b7bbcf213',
'crypto/muhash/src/lib.rs':'0a7997c771bc56afadbef8d65d344f471f936852f3ed4cee0bf0626ac90f9aef',
'crypto/muhash/src/u3072.rs':'12ad9d85c527f2c9473e8a48a726862b91ecfbc3a2ff264d87e77dacdb7b5008',
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
'protocol/flows/src/ibd/streams.rs':'3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8'}
def stage(r,o):
 o.mkdir(parents=True,exist_ok=True);a={}
 for k,v in PINS.items():b=(r/k).read_bytes();assert sha(b)==v,k;a[k]=b.decode()
 verify,hashing,types,lib,proof,stream,store,build,hashers,importer,sink,cons,virt,utm,hashext,muhash,u3072,flow,streams=a.values()
 # Dependency derive/macro annotations only, original method bodies intact.
 def errors(s):return '\n'.join(l for l in s.replace(', thiserror::Error','').replace('#[from] ','').splitlines()if not l.strip().startswith('#[error('))
 def body(s):return s.split('#[cfg(test)]',1)[0]
 sel={}
 sel['hashers.rs']='\n'.join(extract(hashers,k)for k in ('pub trait HasherBase {','pub trait Hasher:','macro_rules! blake2b_hasher {','macro_rules! blake3_hasher {','macro_rules! impl_hasher {'))+'\n'+extract(hashers,'blake3_hasher! {')+'\nblake2b_hasher!{ struct MuHashElementHash=>b"MuHashElement", struct MuHashFinalizeHash=>b"MuHashFinalize" }\n'
 sel['hashers.rs']=sel['hashers.rs'].replace('macro_rules! impl_hasher','#[macro_export]\nmacro_rules! impl_hasher')
 sel['hash_vectors.rs']=extract(hashers,'fn run_test_vector<')+'\n'+extract(hashers,'fn test_blake3_vectors(')+'\n'
 sel['hashing.rs']='use super::*;\n'+ '\n'.join(extract(hashing,k)for k in ['pub fn lane_key(','pub fn activity_root_hash(','pub fn smt_leaf_hash(','pub fn seq_state_root(','pub fn seq_commit('])
 sel['types.rs']=types.replace('use kaspa_hashes::Hash;','use crate::Hash;').replace('//!','//')
 sel['verify.rs']=errors(body(verify)).replace('//!','//').replace('use crate::hashing::','use crate::hashing::').replace('kaspa_smt::proof::','crate::proof::')
 sel['store.rs']='use crate::Hash;\n#[derive(Clone,Copy,Debug,PartialEq,Eq,PartialOrd,Ord,Hash)]\n'+extract(store,'pub struct BranchKey {')+'\n'+extract(store,'impl BranchKey {')+'\n#[derive(Clone,Copy,Debug,PartialEq,Eq)]\n'+extract(store,'pub struct CollapsedLeaf {')+'\n#[derive(Clone,Copy,Debug,PartialEq,Eq)]\n'+extract(store,'pub enum Node {')+'\n'
 sel['smt_lib.rs']='\n'.join(extract(lib,k)for k in ['pub fn hash_node<','pub fn bit_at(','pub trait SmtHasher:'])+'\n'+extract(build,'fn compute_empty_hashes(')
 sel['proof.rs']=errors(body(proof)).replace('//!','//')
 sel['streaming.rs']=body(stream).replace('//!','//')
 # Full original streaming importer + original DB sink, with imports
 # adapted to our semantic DB backend. All loop and method bodies exact.
 token='pub struct StreamingImportResult {'
 sel['importer.rs']='use super::*;\nuse std::time::Instant;\nuse std::collections::BTreeMap;\n'+importer[importer.index(token):]
 sel['db_sink.rs']='use super::*;\nuse std::collections::HashMap;\n'+sink[sink.index("pub(crate) struct DbSink<'a>"):].replace('kaspa_smt::','crate::')
 # Full original outer SMT import, no actual RocksDB tasks.
 sel['outer.rs']='impl ConsensusImport{\n'+extract(cons,'fn import_pruning_point_smt(')+'\n}\n'
 # Genuine original first UTXO import checks (prefix only). No actual
 # transaction validation or physical state writes after root verification.
 fun=extract(virt,'pub fn import_pruning_point_utxo_set(');split=fun.index('        {\n            // Set the pruning point utxoset position')
 sel['utxo_gate.rs']='impl ConsensusImport{\n'+fun[:split]+'        Ok(())\n    }\n}\n'
 # Original snapshot MuHash code + original U3072 multiplication,
 # denominator=one only. External dependency implementations explicit.
 sel['u3072.rs']=u3072.split('#[cfg(test)]',1)[0].replace('use serde::{Deserialize, Serialize};','').replace('use kaspa_math::Uint3072;','use crate::Uint3072;')
 for k in ['impl Serialize for U3072 {',"impl<'de> Deserialize<'de> for U3072 {"]:sel['u3072.rs']=sel['u3072.rs'].replace(extract(sel['u3072.rs'],k),'')
 sel['muhash.rs']='use crate::{u3072::U3072,Hash,Hasher,HasherBase,MuHashElementHash,MuHashFinalizeHash,ChaCha20Rng};\npub const ELEMENT_BIT_SIZE:usize=3072;pub const ELEMENT_BYTE_SIZE:usize=384;pub const SERIALIZED_MUHASH_SIZE:usize=384;\n#[derive(Clone,Debug)]\n'+extract(muhash,'pub struct MuHash {')+'\nimpl MuHash{\n'+'\n'.join(extract(muhash,k)for k in ['pub fn new() -> Self {','pub fn add_element_builder(','pub fn combine(','pub fn finalize(&mut self)','fn normalize(','pub fn serialize('])+'\n}\n'+extract(muhash,"pub struct MuHashElementBuilder<'a> {")+'\n'+extract(muhash,"impl HasherBase for MuHashElementBuilder<'_> {")+'\n'+extract(muhash,"impl<'a> MuHashElementBuilder<'a> {")
 sel['utxo_hash.rs']=extract(utm,'fn write_utxo(')+'\nimpl MuHashExtensions for MuHash{\n'+extract(utm[utm.index('impl MuHashExtensions for MuHash'):],'fn add_utxo(')+'\n'+extract(utm[utm.index('impl MuHashExtensions for MuHash'):],'fn from_utxo(')+'\n}\n'
 sel['hash_ext.rs']='impl<T:HasherBase> HasherExtensions for T{\n'+'\n'.join(extract(hashext[hashext.index('impl<T: HasherBase> HasherExtensions'):],k)for k in ['fn write_len(','fn write_bool(','fn write_var_bytes('])+'\n}\n'
 # Original selected function for inactivity shortcut if exact actual
 # canonical chain supplied; used by fixture gate (no live authority).
 # Exact synchronous wire-chunk shape and sampling section of original
 # async next_chunk; route receipt/ACK orchestration is deliberately out
 # of scope. Data fields supplied from actual independently decoded wire.
 parse=extract(streams,'pub async fn next_chunk(')
 block=parse[parse.index('        if payload.entries.is_empty()'):parse.index('        #[allow(clippy::arithmetic_side_effects, reason = "ARITH-SAFETY(COUNTER)")]',parse.index('        if payload.entries.is_empty()'))]
 sel['wire_shape.rs']='impl LaneParsing{fn parse(&mut self,payload:WireLaneChunk)->Result<Vec<ImportLane>,ProtocolError>{\n'+block+'Ok(lanes)\n}\n}\n'
 sel['shortcut.rs']='impl HeaderContext{\n'+extract(virt,'pub fn inactivity_shortcut_block_for_pov(')+'\n}\n'
 for k,v in sel.items():(o/k).write_text(v)
 (o/'reference.rs').write_text((H/'reference.rs').read_text())
 (o/'RUST-SOURCE-PINS.json').write_text(json.dumps(dict(original=PINS,extractor=sha((Q/'stage_reference.py').read_bytes()),staged={p.name:sha(p.read_bytes())for p in sorted(o.glob('*.rs'))}),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);x=a.parse_args();stage(P.parent,x.stage)
