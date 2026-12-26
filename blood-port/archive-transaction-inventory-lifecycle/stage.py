#!/usr/bin/env python3
"""Small overlay on exact prior source-only transaction request scheduler."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;R=P/'archive-transaction-request-scheduler';sys.dont_write_bytecode=True
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
PIN={R/'PACKAGE-SHA256.txt':'7798268b5051d5e78a1868f9eeb96db827ac53bdd8603a79dadeac888d18e08d',R/'STAGED-SHA256.txt':'827d0923b5a670f5fb5847bfe29086f81036cf55b932a8fd164b19934e6fb993',R/'transport.blood':'5c857109859a1c3cfb1b0f24924bff131374c314f40e056e4545c0b45095749c',
 U/'protocol/flows/src/flowcontext/process_queue.rs':'99fc25d02cb454ae315bec51a3a5a6db85a5e31e68ff217c602f4e690dde46e8',U/'protocol/flows/src/flowcontext/transactions.rs':'b98b13501054ef84b9d006739d8342a61facb6226316ac1ccff3658cfe69c71e',U/'mining/src/mempool/mod.rs':'a3db4fd5a3921f86f3676eb0d57e2e3b8dccdd6b90c362922ec18ee2185bc0ad',U/'mining/src/mempool/model/accepted_transactions.rs':'4b21d03451629fc0e2a797b07b194bb7fe4bc8a27ddcec3b36aa5a91410ea6f2',
 P/'historical-indexed-state-replay/generate_vectors.py':'8017eb3319de0b7308272fb35085e3369c6118243207b2c16286664bc99b7bce',P/'historical-transaction-replay-later/generate_vectors.py':'c504951697eb8ed1006ab119c909a391aceb5bf336124c3cc812f27895d8c72b',P/'historical-transaction-acceptance/generate_vectors.py':'387d7c85c3106a6f74ab65f2e278c561492f7ee9e9dfa63d0f181ba77416d18a',P/'utxo-commitment/generate_fixtures.py':'ac8ea26364ddb0679ee5fe58088dfe58ec9f4e539d21d844db8fd56310a61afa',
 P/'script-signature-context/generate_vectors.py':'c86c23e5641db342dc525f1b98fea9f4a11edade9f91b609067341318b9bae3c',
 P/'block-body-validation/generate.py':'d94eb460790fb99d6c5b78bb0a158f273d04c62b00e7ebcb86492593b42974ea',
 P/'peer-rust-reference-loopback/isolation.py':'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c',
 P/'archive-transaction-relay-loopback/fixture-receipt.json':'204adc4f649283d595ddffd65f7d53356ba156cfe340ddaf89fa6e420a18b231',
 U/'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
 U/'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'}
def ledger(root):return ''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file())
def stage(base,root,write=False):
 for f,h in PIN.items():assert sha(f)==h,(f,sha(f))
 assert ledger(base)==(R/'STAGED-SHA256.txt').read_text()
 source=''.join(f'{h}  {f.relative_to(U)}\n'for f,h in sorted(PIN.items()));sf=D/'SOURCE-SHA256.txt'
 if write:sf.write_text(source)
 else:assert sf.read_text()==source
 shutil.copytree(base,root);r=root/'mempool';s=(r/'main.blood').read_text();assert sha(r/'main.blood')==PIN[R/'transport.blood']
 # Do not repeat earlier scheduler test declarations in this different listener.
 (r/'scheduler_tests.blood').unlink()
 # Exact prior isolated transport helper source fragments, not a new
 # transport stack or previous two-peer request test.
 def cut(a,b):return s[s.index(a):s.index(b)]
 h=s[:s.index('priv fn scope_inv(')]+cut('priv fn scope_response(','priv struct ScopeHandler')+cut('priv fn scope_wait(','priv struct ScopeClosed')+cut('priv fn scope_recv(','priv fn scope_wire(')+cut('priv fn scope_now(','priv fn scope_pair(')+cut('priv fn scope_open(','priv fn scope_client(')+cut('priv fn scope_port(','pub fn main(')
 (r/'inventory_helpers.blood').write_text(h)
 x,fixture=runpy.run_path(str(D/'generate.py'),run_name='inventory_public_oracle')['oracle']();assert json.loads((D/'FIXTURES.json').read_text())==x;(r/'inventory_fixture.blood').write_text(fixture)
 for a,b in [('inventory.blood','inventory.blood'),('inventory_tests.blood','inventory_tests.blood'),('inventory_transport.blood','main.blood')]:shutil.copyfile(D/a,r/b)
 for n in ('inventory.blood','main.blood'):
  text=(r/n).read_text()
  for bad in ('observe_archive_mem(','open_archive_mem(','initialize(','write_durable(','broadcast_transactions','validate_and_insert','sign_transaction'):assert bad not in text,(n,bad)
 t=ledger(root);f=D/'STAGED-SHA256.txt'
 if write:f.write_text(t)
 else:assert f.read_text()==t
 print(len(t.splitlines()),'exact previous native scheduler + inventory lifecycle staged sources')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--base',type=Path,required=True);a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();stage(o.base,o.stage,o.write_pins)
