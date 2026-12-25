"""Source-only integration of the exact independently verified trusted diagnostic.

The new command is literal localhost only; public-proof-once and all
earlier current/refusal gates are left unchanged. No fixture server,
raw captured proof/trusted frames, or externally asserted trusted
authorization module is added to the consumer.
"""
import argparse,hashlib,json,re,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
BASE='f213ef835e877b8fe1170740fe4eacbc2c2fdfed7e5f597b1899fe0599c6735a'
PINS={
 'peer-rust-reference-sync-loopback/app/genesis_vectors.blood':'8b5d0adfc66e1f41fbbfd285774af00cec85022ea74afc4c4d9b409b41b70d1e',
 'peer-pruning-wire-sync/app/client.blood':'1eb0e1e8a6d7ce614086977f98dfffbf43250dbdb45944409941c207c5ec8d37',  # exact original helper hex, complete file pin injected after stage review
 'pruning-trusted-data-transport/wire.blood':'aef0aa01f9055aed7ae9ef839c7aa6f7205841a7e34e1fc64f692027d29f9b23',
 'pruning-trusted-data-transport/package.blood':'8f9a232b7965888ac830f31fb280e0be9d99f4618a9301a360c64e8e08c0b273',
 'next-tn10-trusted-inbound-framing/capture.blood':'f580bc47feb1efbf8320404e489f4490e5940c4f660f1937fbe00522ee83f33b',
 'next-tn10-trusted-inbound-framing/package.blood':'26aeb829dc34b89e0c67deee46a56ab019c06e793270e58a920c6efd15b41d25',
 'next-tn10-trusted-wire-transport/trusted_reference.blood':'e1d3bac12fb2a0fd75d0958207b825f71ae0e176edb5853578ca927b842f6509'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 t=p.read_text();assert t.count(a)==1,(p,a);p.write_text(t.replace(a,b))
def install(ws):
 assert ledger(ws)==BASE,'Unexpected complete combined base'
 for n,x in PINS.items():assert x and sha(P/n)==x,n
 client=ws/'proof-client';ac=ws/'native-acquire'
 public_paths=[client/'client.blood',client/'public_connector.blood',ac/'public_progression.blood']
 public_hashes={str(f.relative_to(ws)):sha(f)for f in public_paths}
 # Reuse the exact verified codec, NOT trustedwire.session's external
 # boolean authority interface or any candidate/fixture driver.
 for name,source,names in [('trusted-wire','pruning-trusted-data-transport',('wire.blood','package.blood')),('trusted-inbound','next-tn10-trusted-inbound-framing',('capture.blood','package.blood'))]:
  d=ws/name;d.mkdir()
  for n in names:shutil.copyfile(P/source/n,d/n)
 shutil.copyfile(P/'next-tn10-trusted-wire-transport/trusted_reference.blood',client/'trusted_reference.blood')
 helpers=(P/'peer-rust-reference-sync-loopback/app/genesis_vectors.blood').read_text().splitlines()
 exact=[next(line for line in helpers if line.startswith('priv fn '+name+'('))for name in('genesis_hash','genesis_canonical_header')]
 hex_fn=next(line for line in(P/'peer-pruning-wire-sync/app/client.blood').read_text().splitlines()if line.startswith('priv fn hex('))
 # Original localhost handshake wrapper: forwards exact loopback bytes to
 # the already checked selected-IP factor, preserving previous predicates.
 wrapper='''priv fn budget_handshake(mut ch:grpc.Channel,tx:grpc.CallSender,rx:grpc.CallReceiver,p:u32,replay:bool) needs {std.sys.Net,std.sys.Poll,std.sys.Clock} fails {grpc.Status}{
 budget_handshake_at(mut ch,tx,rx,p,replay,[127,0,0,1])?
}'''
 (client/'trusted_helpers.blood').write_text('namespace kaspa.reference\n'+'\n'.join(exact+[hex_fn,wrapper])+'\n')
 shutil.copyfile(H/'trusted_progression.blood',ac/'trusted_progression.blood')
 replace(client/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_trusted_inbound_framing"},Dep{name:"kaspa_pruning_trusted_data_transport"},')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_pruning_trusted_data_transport"},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("public-proof-once"){return kaspa.tn10_native_acquisition.public_proof_once_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("loopback-trusted-diagnostic"){return kaspa.tn10_native_acquisition.loopback_trusted_diagnostic_command()}')
 replace(f,' public-proof-once LOOKAHEAD_PIN LOCATOR SHA ALLOWLIST SHA HOST PORT MODE --approve-one-proof-request',' public-proof-once LOOKAHEAD_PIN LOCATOR SHA ALLOWLIST SHA HOST PORT MODE --approve-one-proof-request\\n--offline-acquire PREFIX ROSTER SHA loopback-trusted-diagnostic LOOKAHEAD_PIN LOCATOR SHA PORT --genesis-diagnostic-only')
 w=ws/'workspace.blood';t=w.read_text();q=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',t);assert q
 members=json.loads(q[1]);assert not {'trusted-wire','trusted-inbound'}&set(members);members+=['trusted-wire','trusted-inbound']
 w.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
 assert public_hashes=={str(f.relative_to(ws)):sha(f)for f in public_paths}
 final=ledger(ws);assert final=="d3a6173247e11ba020f897458f8f970b40811e87819493828253c9ddc162be05","Unexpected combined trusted source stage"
 return dict(base_source_ledger=BASE,combined_source_ledger=final,public_proof_only_inputs_unchanged=public_hashes,pinned_integration_inputs=PINS)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'))
 receipt=install(a.out);assert ledger(a.prior)==BASE;print(json.dumps(receipt,indent=2))
