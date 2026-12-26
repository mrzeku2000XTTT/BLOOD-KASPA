#!/usr/bin/env python3
"""Compile exact original Rust prove/child_branch_key/store trait and
prior verified original hash/proof implementation. Semantic local tree
adapter, not full RocksDB/current node. No cargo/network/installer."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p,w):assert sha(p.read_bytes())==w,p;return p
def main():
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();d=o.stage.resolve();d.mkdir()
 Q=P/'pruning-snapshot-rust-reference-differential'
 stage=runpy.run_path(str(pin(Q/'stage_reference.py','87120aca4bbd11abfeb2e5c01f0fc657be99b696108dc108b70945608459eec1')),run_name='prior_original_smt_stager')
 stage['stage'](R,d)
 assert (d/'RUST-SOURCE-PINS.json').read_bytes()==pin(Q/'RUST-SOURCE-PINS.json','a7e98d08674d4ce034dd158cba5b881e4ae5d43617f2c786a11cb8545e5a9509').read_bytes()
 src=pin(R/'crypto/smt/src/tree.rs','732d7b417e59da1fd187b26a5b1513389f33471c2e2d688ea6f3096950731663').read_text();store=pin(R/'crypto/smt/src/store.rs','60e160c1d435d59ef1e8d2db03c4de7d54ca6aec95ce628e0b7fc76909989879').read_text()
 extract=stage['extract'];proof=extract(src,'pub fn prove(&self, key: &Hash)');branch=extract(src,'fn child_branch_key(');trait=extract(store,'pub trait SmtStore {')
 original=trait+'\n'+branch+'\nimpl<H:SmtHasher,S:SmtStore> ProofAdapter<H,S>{\n'+proof+'\n}\n'
 (d/'lane_tree_original.rs').write_text(original)
 prefix=pin(Q/'reference.rs','791e088b157f8eb0a005015ba8d066b6ca6d5da86fbb33a53b6e7d863c16874a').read_text().split('// Only inverse of denominator=1 is used',1)[0]
 (d/'lane_reference.rs').write_text(prefix+'\n'+(H/'reference_tail.rs').read_text())
 q=runpy.run_path(str(H/'rpc_oracle.py'),run_name='independent_original_lane_proof');_,vec=q['manifest']()
 inputs=str(len(vec))+'\n'+''.join(' '.join([n,str(len(xs)),*(v.hex()for a in xs for v in a),k.hex()])+'\n'for n,xs,k,r,p in vec)
 (d/'input.txt').write_text(inputs)
 env=dict(os.environ,RUSTC_BOOTSTRAP='1')
 compiler=subprocess.check_output([str(o.rustc.resolve()),'--version'],env=env,text=True).strip()
 subprocess.run([str(o.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(d/'lane_reference.rs'),'-o',str(d/'lane-reference')],env=env,check=True)
 subprocess.run([str(d/'lane-reference'),str(d/'input.txt'),str(d/'output.txt')],check=True)
 expected=''.join(f'{n} {r.hex()} {p.hex()}\n'for n,xs,k,r,p in vec)
 assert (d/'output.txt').read_text()==expected
 result=dict(scope='compiled original Rust prove(), SmtStore trait, branch key, original OwnedSmtProof serialization/verify over semantic in-memory tree; no RocksDB or current network authority',compiler=compiler,original_tree_sha256=sha(src.encode()),original_store_sha256=sha(store.encode()),original_prove_method_sha256=sha(proof.encode()),original_child_branch_method_sha256=sha(branch.encode()),original_store_trait_sha256=sha(trait.encode()),exact_extracted_source_sha256=sha(original.encode()),adapter_source_sha256=sha((d/'lane_reference.rs').read_bytes()),prior_hash_and_proof_source_pins_sha256=sha((d/'RUST-SOURCE-PINS.json').read_bytes()),vector_count=len(vec),original_archival_proof_occurrences=len(vec)-6,synthetic_math_vectors=6,input_sha256=sha(inputs.encode()),actual_rust_output_sha256=sha((d/'output.txt').read_bytes()),independent_expected_sha256=sha(expected.encode()),all_exact=True,binary_sha256=sha((d/'lane-reference').read_bytes()))
 output=H/'RUST-REFERENCE.json';raw=json.dumps(result,indent=2)+'\n'
 if o.record:output.write_text(raw)
 else:
  prior=json.loads(output.read_text());assert all(result[k]==prior[k]for k in result if k not in ('binary_sha256','compiler')),(result,prior)
 print('Exact compiled original canonical proof differential',len(vec),result['actual_rust_output_sha256'])
if __name__=='__main__':main()
