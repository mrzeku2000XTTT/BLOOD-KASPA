from pathlib import Path
import runpy,shutil,hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent;C=P/'archive-cold-header-admission';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
COPIES={
 'core-workspace/body/parse.blood':'body_parse.blood',
 'core-workspace/txcodec/tx.blood':'tx_preimage.blood',
 'core-workspace/txcodec/blake2.blood':'tx_blake2.blood',
 'core-workspace/txcodec/blake3.blood':'tx_blake3.blood',
 'core-workspace/merkle/tree.blood':'merkle_tree.blood',
 'core-workspace/merkle/branch.blood':'merkle_branch.blood',
 'block-body-validation/body_isolation.blood':'body_isolation.blood',
 'transaction-validation/validation.blood':'transaction_validation.blood',
 'transaction-context-validation/contextual.blood':'tx_contextual.blood',
 'storage-mass/mass.blood':'storage_mass.blood',
 'script-crypto/hash_ops.blood':'script_hashes.blood',
 'script-crypto/sighash.blood':'script_sighash.blood',
 'signature-verification/verify.blood':'signature_verify.blood',
 'script-signature-context/context.blood':'sig_context.blood',
 'coinbase-context-validation/coinbase.blood':'coinbase_reward.blood',
 'coinbase-context-validation/genesis.blood':'coinbase_genesis.blood',
 'coinbase-context-validation/params.blood':'coinbase_params.blood',
 'coinbase-context-validation/subsidies.blood':'coinbase_subsidies.blood',
 'sequence-commit/primitive.blood':'seq_primitive.blood',
 'sequence-commit/short_hash.blood':'seq_shorthash.blood',
 'sequence-commit/tags.blood':'seq_tags.blood',
 'active-sequence-state/state.blood':'seq_active.blood',
 'archive-continuous-pruning-advance/indexed.blood':'sibling_index.blood',
 'archive-continuous-pruning-advance/transactions.blood':'sibling_transactions.blood',
}
def stage(w,write=False):
 runpy.run_path(str(C/'verify.py'),run_name='previous_cold')['stage'](w,False)
 v=w/'virtual';(v/'cold_tests.blood').unlink()
 for a,b in COPIES.items():
  x=(P/a).read_text()
  if b.startswith('sibling_'):x=x.replace('kaspa.advance_transactions','kaspa.sibling_transactions')
  (v/b).write_text(x)
 for n in ['body_pipeline.blood','roster.blood','vectors.blood','tests.blood']:
  if (H/n).exists():shutil.copyfile(H/n,v/('body_'+n if n in ('vectors.blood','tests.blood')else n))
 s=''.join(f'{sha(x)}  {x.relative_to(w)}\n'for x in sorted(w.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if write:p.write_text(s)
 elif p.exists():assert s==p.read_text()
if __name__=='__main__':stage(Path(sys.argv[1]),False)
